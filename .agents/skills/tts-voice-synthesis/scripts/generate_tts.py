#!/usr/bin/env python3
"""
generate_tts.py — TTS 配音生成脚本（决策执行层）

读取 Agent 生成的 tts_config.yaml，逐 scene 调用 mimo-tts 生成音频，
按顺序拼接为完整配音 narration.wav，并更新 episode.yaml。

本脚本不直接调用 MiMo TTS API，而是通过 subprocess 调用 mimo-tts skill。

用法：
  # 主模式：读取配置文件
  python3 generate_tts.py --config episodes/xxx/tts_config.yaml \
    --storyboard episodes/xxx/routes/whiteboard/storyboard/storyboard.json \
    --srt episodes/xxx/rewrite/rewrite.srt

  # 快速模式：无 tts_config，用默认音色统一生成
  python3 generate_tts.py --srt episodes/xxx/rewrite/rewrite.srt \
    --voice-style "温暖磁性的男声"

  # 预览模式
  python3 generate_tts.py --config ... --storyboard ... --srt ... --dry-run

  # 跳过已有
  python3 generate_tts.py --config ... --storyboard ... --srt ... --skip-existing
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    import yaml
except ImportError:
    print("错误：需要 pyyaml 库。请运行 pip3 install pyyaml", file=sys.stderr)
    sys.exit(1)


# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

MAX_TEXT_LENGTH = 4096
DEFAULT_VOICE_STYLE = "温暖磁性的男声，语速平稳，带点轻松幽默"
DEFAULT_MODEL = "mimo-v2.5-tts-voiceclone"

# SRT 解析正则
SRT_TIMECODE_RE = re.compile(
    r"(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})"
)

# 中文标点断句（用于 4096 字符超长文本自动分段）
SENTENCE_BREAKS = re.compile(r'(?<=[。！？；\n])')

# 时长记录相关
RECORD_TIMING_DATA: List[Dict] = []  # 全局暂存，供 main() 写出


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------


def load_env(env_file: Optional[str] = None, mimo_tts_dir: Optional[Path] = None):
    """加载 .env 文件（不覆盖已有环境变量）。

    优先级：
    1. --env-file 参数
    2. mimo-tts skill 的 .env（API 配置统一在此维护）
    3. 项目根目录 .env
    """
    candidates = []
    if env_file:
        candidates.append(Path(env_file))
    if mimo_tts_dir:
        candidates.append(mimo_tts_dir / ".env")
    candidates.extend([
        Path(__file__).resolve().parent.parent.parent / "mimo-tts" / ".env",
        Path.cwd() / ".env",
    ])
    for env_path in candidates:
        if env_path.is_file():
            with open(env_path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, _, value = line.partition("=")
                    key = key.strip()
                    value = value.strip().strip('"').strip("'")
                    os.environ.setdefault(key, value)
            break


def parse_srt(srt_path: Path) -> List[Dict]:
    """解析 SRT 文件，返回 cue 列表。"""
    content = srt_path.read_text(encoding="utf-8-sig", errors="replace")
    blocks = re.split(r"\n\s*\n", content.strip())

    cues = []
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue

        timecode_idx = None
        for i, line in enumerate(lines):
            if "-->" in line:
                timecode_idx = i
                break

        if timecode_idx is None:
            continue

        match = SRT_TIMECODE_RE.search(lines[timecode_idx])
        if not match:
            continue

        h1, m1, s1, ms1, h2, m2, s2, ms2 = [int(x) for x in match.groups()]
        start_ms = h1 * 3600000 + m1 * 60000 + s1 * 1000 + ms1
        end_ms = h2 * 3600000 + m2 * 60000 + s2 * 1000 + ms2

        text_lines = []
        for i in range(timecode_idx + 1, len(lines)):
            if not re.match(r"^\d+$", lines[i]):
                text_lines.append(lines[i])

        text = " ".join(text_lines).strip()
        if text:
            cues.append({
                "index": len(cues) + 1,
                "start_ms": start_ms,
                "end_ms": end_ms,
                "text": text,
            })

    return cues


def parse_storyboard(storyboard_path: Path) -> Dict:
    """解析 storyboard.json，返回完整结构。"""
    with open(storyboard_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_tts_config(config_path: Path) -> Dict:
    """加载 tts_config.yaml。"""
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def find_mimo_tts_dir(override: Optional[str] = None) -> Path:
    """查找 mimo-tts skill 目录。"""
    if override:
        p = Path(override)
        if p.is_dir():
            return p
        print(f"错误：指定的 mimo-tts 目录不存在: {override}", file=sys.stderr)
        sys.exit(1)

    # 自动推导：tts-voice-synthesis 的兄弟目录
    skill_dir = Path(__file__).resolve().parent.parent.parent / "mimo-tts"
    if skill_dir.is_dir():
        return skill_dir

    print("错误：找不到 mimo-tts skill 目录。请用 --mimo-tts-dir 指定。", file=sys.stderr)
    sys.exit(1)


def find_episode_dir(srt_path: Path) -> Optional[Path]:
    """从 SRT 路径推导 episode 目录。"""
    # srt 通常在 <episode>/rewrite/rewrite.srt
    candidate = srt_path.parent.parent
    if (candidate / "episode.yaml").exists():
        return candidate
    return None


def split_long_text(text: str, max_len: int = MAX_TEXT_LENGTH) -> List[str]:
    """将超长文本在标点处断句分段，每段不超过 max_len 字符。"""
    if len(text) <= max_len:
        return [text]

    segments = []
    sentences = SENTENCE_BREAKS.split(text)
    current = ""

    for sentence in sentences:
        if len(current) + len(sentence) > max_len:
            if current:
                segments.append(current)
            # 如果单句就超长，强制按字符截断
            while len(sentence) > max_len:
                segments.append(sentence[:max_len])
                sentence = sentence[max_len:]
            current = sentence
        else:
            current += sentence

    if current:
        segments.append(current)

    return segments


def inject_tags(text: str, style_tag: Optional[str] = None,
                audio_tags: Optional[List[str]] = None) -> str:
    """将 style_tag 和 audio_tags 注入到文本中。"""
    result = text

    # style_tag 放在开头：(标签)文本
    if style_tag:
        result = f"({style_tag}){result}"

    # audio_tags 追加在末尾：文本[标签1][标签2]
    if audio_tags:
        for tag in audio_tags:
            result = f"{result}[{tag}]"

    return result


# ---------------------------------------------------------------------------
# 核心逻辑
# ---------------------------------------------------------------------------


def build_scene_tasks(
    tts_config: Dict,
    storyboard: Dict,
    srt_cues: List[Dict],
) -> List[Dict]:
    """
    构建每个 scene 的生成任务。

    Returns:
        list of dict: [{
            "scene_id": str,
            "narrative_function": str,
            "voice_style": str,
            "text_segments": [str],  # 可能有多段（超长文本分段后）
            "style_tag": str | None,
            "audio_tags": list,
            "start_ms": int,
            "duration_ms": int,
        }]
    """
    global_config = tts_config.get("global", {})
    scenes_config = tts_config.get("scenes", [])
    clone_audio = global_config.get("clone_audio")

    # 构建 scene_id -> config 映射
    scene_config_map = {}
    for sc in scenes_config:
        scene_config_map[sc["scene_id"]] = sc

    tasks = []
    storyboard_scenes = storyboard.get("scenes", [])

    for sb_scene in storyboard_scenes:
        scene_id = sb_scene["id"]
        sc = scene_config_map.get(scene_id, {})

        # 确定 voice_style：scene 级 > global 级
        voice_style = sc.get("voice_style") or global_config.get("voice_style", DEFAULT_VOICE_STYLE)

        # 拼接该 scene 所有 segments 的文本
        segment_texts = []
        for seg in sb_scene.get("segments", []):
            text = seg.get("text", "").strip()
            if text:
                segment_texts.append(text)
        scene_text = "".join(segment_texts)

        if not scene_text:
            continue

        # 注入标签
        style_tag = sc.get("style_tag")
        audio_tags = sc.get("audio_tags") or []
        tagged_text = inject_tags(scene_text, style_tag, audio_tags)

        # 超长文本分段
        text_segments = split_long_text(tagged_text)

        tasks.append({
            "scene_id": scene_id,
            "narrative_function": sc.get("narrative_function", ""),
            "voice_style": voice_style,
            "clone_audio": clone_audio,
            "text_segments": text_segments,
            "style_tag": style_tag,
            "audio_tags": audio_tags,
            "start_ms": sb_scene.get("startTime", 0),
            "duration_ms": sb_scene.get("duration", 0),
        })

    return tasks


def build_quick_tasks(
    srt_cues: List[Dict],
    voice_style: str,
) -> List[Dict]:
    """
    快速模式：按 SRT cue 逐条生成，不区分 scene。
    每条 cue 是一个 task。
    """
    tasks = []
    for cue in srt_cues:
        tagged_text = inject_tags(cue["text"])
        text_segments = split_long_text(tagged_text)

        tasks.append({
            "scene_id": f"cue_{cue['index']:03d}",
            "narrative_function": "",
            "voice_style": voice_style,
            "clone_audio": None,
            "text_segments": text_segments,
            "style_tag": None,
            "audio_tags": [],
            "start_ms": cue["start_ms"],
            "duration_ms": cue["end_ms"] - cue["start_ms"],
        })

    return tasks


def _get_audio_duration_ms(audio_path: Path) -> int:
    """使用 ffprobe 获取音频时长（毫秒），失败返回 0。"""
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)],
            capture_output=True, text=True, timeout=30,
        )
        if result.returncode == 0:
            return int(float(result.stdout.strip()) * 1000)
    except Exception:
        pass
    return 0


def call_mimo_tts(
    text: str,
    voice_style: str,
    output_path: Path,
    mimo_tts_script: Path,
    model: str = DEFAULT_MODEL,
    clone_audio: Optional[str] = None,
    dry_run: bool = False,
) -> Tuple[bool, int]:
    """
    调用 mimo-tts skill 生成单段音频。

    Returns:
        Tuple[bool, int]: (成功与否, 音频时长毫秒)
    """
    cmd = [
        sys.executable, str(mimo_tts_script), "synthesize",
        "--text", text,
        "--output", str(output_path),
    ]

    # clone 模型需要 --clone-audio
    if clone_audio:
        cmd.extend(["--clone-audio", str(clone_audio)])

    # design 模型需要 --voice-style
    if "voicedesign" in model:
        cmd.extend(["--voice-style", voice_style])
    elif voice_style:
        # preset 模型也可以传 --voice-style 作为风格指令
        cmd.extend(["--voice-style", voice_style])

    if dry_run:
        print(f"  [DRY RUN] {' '.join(cmd[:6])}...")
        print(f"    voice_style: {voice_style[:80]}...")
        print(f"    text ({len(text)} chars): {text[:100]}...")
        return True, 0

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode == 0:
            duration_ms = _get_audio_duration_ms(output_path)
            return True, duration_ms
        else:
            print(f"  mimo-tts 错误: {result.stderr.strip()}", file=sys.stderr)
            return False, 0
    except subprocess.TimeoutExpired:
        print(f"  mimo-tts 超时 (120s)", file=sys.stderr)
        return False, 0
    except Exception as e:
        print(f"  mimo-tts 调用异常: {e}", file=sys.stderr)
        return False, 0


def merge_wav_files_ffmpeg(wav_files: List[Path], output_path: Path) -> bool:
    """使用 ffmpeg concat 合并多个 WAV 文件。"""
    if not wav_files:
        return False

    # 创建 concat 列表文件
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        concat_file = f.name
        for wav in wav_files:
            f.write(f"file '{wav.resolve()}'\n")

    try:
        cmd = [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", concat_file,
            "-c", "copy",
            str(output_path),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if result.returncode == 0:
            return True

        # ffmpeg concat -c copy 失败时，回退到重编码
        print(f"  ffmpeg concat copy 失败，回退到重编码...", file=sys.stderr)
        cmd = [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", concat_file,
            "-acodec", "pcm_s16le",
            "-ar", "24000",
            "-ac", "1",
            str(output_path),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return result.returncode == 0
    finally:
        os.unlink(concat_file)


def merge_wav_files_pyav(wav_files: List[Path], output_path: Path) -> bool:
    """使用 PyAV 合并多个 WAV 文件（ffmpeg 不可用时的回退方案）。"""
    try:
        import av
        import numpy as np
        import soundfile as sf
    except ImportError:
        print("  错误：ffmpeg 不可用且未安装 PyAV/soundfile", file=sys.stderr)
        return False

    all_audio = []
    sample_rate = None

    for wav_file in wav_files:
        try:
            data, sr = sf.read(str(wav_file), dtype="float32")
            if sample_rate is None:
                sample_rate = sr
            all_audio.append(data)
        except Exception as e:
            print(f"  读取 {wav_file} 失败: {e}", file=sys.stderr)
            return False

    if not all_audio:
        return False

    merged = np.concatenate(all_audio)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(output_path), merged, sample_rate or 24000)
    return True


def merge_audio_files(wav_files: List[Path], output_path: Path) -> bool:
    """合并音频文件，优先 ffmpeg，失败回退 PyAV。"""
    if merge_wav_files_ffmpeg(wav_files, output_path):
        return True
    print("  ffmpeg 合并失败，尝试 PyAV...", file=sys.stderr)
    return merge_wav_files_pyav(wav_files, output_path)


def update_episode_yaml(
    episode_dir: Path,
    tts_config: Dict,
    audio_path: Path,
    total_duration_ms: int,
    scene_count: int,
):
    """更新 episode.yaml 的 tts 字段。"""
    yaml_path = episode_dir / "episode.yaml"
    if not yaml_path.exists():
        print(f"  警告：episode.yaml 不存在: {yaml_path}", file=sys.stderr)
        return

    try:
        with open(yaml_path, "r", encoding="utf-8") as f:
            episode_data = yaml.safe_load(f) or {}

        meta = tts_config.get("meta", {})
        global_config = tts_config.get("global", {})

        episode_data["tts"] = {
            "provider": "mimo",
            "model": global_config.get("model", DEFAULT_MODEL),
            "config_path": "tts_config.yaml",
            "audio_path": str(audio_path.relative_to(episode_dir)),
            "generated_at": datetime.now().isoformat(),
            "duration_ms": total_duration_ms,
            "scene_count": scene_count,
            "overall_persona": meta.get("overall_persona", ""),
            "emotional_arc": meta.get("emotional_arc", ""),
        }

        with open(yaml_path, "w", encoding="utf-8") as f:
            yaml.dump(episode_data, f, allow_unicode=True, default_flow_style=False)

        print(f"  ✓ 已更新 {yaml_path}")
    except Exception as e:
        print(f"  更新 episode.yaml 失败: {e}", file=sys.stderr)


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="TTS 配音生成（决策执行层）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--config", help="tts_config.yaml 路径")
    parser.add_argument("--storyboard", help="storyboard.json 路径")
    parser.add_argument("--srt", help="rewrite.srt 路径")
    parser.add_argument("--voice-style", help="快速模式：统一音色描述")
    parser.add_argument("--clone-audio", help="快速模式：音色克隆参考音频路径（mp3/wav）")
    parser.add_argument("--output-dir", help="输出目录（默认：srt 同级的 ../audio）")
    parser.add_argument("--mimo-tts-dir", help="mimo-tts skill 目录")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"MiMo TTS 模型（默认：{DEFAULT_MODEL}）")
    parser.add_argument("--skip-existing", action="store_true", help="跳过已有的 narration.wav")
    parser.add_argument("--dry-run", action="store_true", help="预览模式，不实际调用 API")
    parser.add_argument("--env-file", help=".env 文件路径")
    parser.add_argument("--segments-only", action="store_true", help="只生成分段音频，不合并")
    parser.add_argument("--retry", type=int, default=3, help="单段失败重试次数（默认 3）")
    parser.add_argument("--record-timing", help="输出 tts_timing.json 路径（记录每个 scene 的目标/实际时长）")

    args = parser.parse_args()

    # 加载环境变量（优先使用 mimo-tts 的 .env）
    mimo_tts_dir = find_mimo_tts_dir(args.mimo_tts_dir)
    load_env(args.env_file, mimo_tts_dir)

    # mimo-tts 脚本路径
    mimo_tts_script = mimo_tts_dir / "scripts" / "mimo_tts.py"
    if not mimo_tts_script.exists():
        print(f"错误：mimo-tts 脚本不存在: {mimo_tts_script}", file=sys.stderr)
        sys.exit(1)

    # 确定模式
    config_mode = args.config is not None

    if config_mode:
        # 主模式：读取 tts_config + storyboard
        config_path = Path(args.config)
        if not config_path.exists():
            print(f"错误：tts_config.yaml 不存在: {config_path}", file=sys.stderr)
            sys.exit(1)

        if not args.storyboard:
            print("错误：主模式需要 --storyboard 参数", file=sys.stderr)
            sys.exit(1)

        storyboard_path = Path(args.storyboard)
        if not storyboard_path.exists():
            print(f"错误：storyboard.json 不存在: {storyboard_path}", file=sys.stderr)
            sys.exit(1)

        tts_config = load_tts_config(config_path)
        storyboard = parse_storyboard(storyboard_path)

        # 确定输出目录
        if args.output_dir:
            output_dir = Path(args.output_dir)
        elif args.srt:
            output_dir = Path(args.srt).parent.parent / "audio"
        else:
            output_dir = config_path.parent / "audio"

        # 确定 episode 目录
        episode_dir = None
        if args.srt:
            episode_dir = find_episode_dir(Path(args.srt))
        if not episode_dir:
            episode_dir = config_path.parent

    else:
        # 快速模式：只需要 SRT
        if not args.srt:
            print("错误：需要 --config 或 --srt 参数", file=sys.stderr)
            parser.print_help()
            sys.exit(1)

        srt_path = Path(args.srt)
        if not srt_path.exists():
            print(f"错误：SRT 文件不存在: {srt_path}", file=sys.stderr)
            sys.exit(1)

        clone_audio_path = args.clone_audio
        # 默认使用 assets/voices/base.mp3 作为克隆音色
        if not clone_audio_path:
            default_clone = Path(__file__).resolve().parent.parent.parent.parent / "assets" / "voices" / "base.mp3"
            if default_clone.exists():
                clone_audio_path = str(default_clone)
        tts_config = {
            "global": {
                "model": "mimo-v2.5-tts-voiceclone" if clone_audio_path else args.model,
                "voice_style": args.voice_style or DEFAULT_VOICE_STYLE,
                "clone_audio": clone_audio_path,
            },
            "meta": {
                "overall_persona": "快速模式",
                "emotional_arc": "统一风格",
                "analyzed_at": datetime.now().isoformat(),
            },
        }
        storyboard = None

        if args.output_dir:
            output_dir = Path(args.output_dir)
        else:
            output_dir = srt_path.parent.parent / "audio"

        episode_dir = find_episode_dir(srt_path)

    # 准备输出路径
    output_dir.mkdir(parents=True, exist_ok=True)
    narration_path = output_dir / "narration.wav"
    segments_dir = output_dir / "segments"

    # 检查是否跳过
    if args.skip_existing and narration_path.exists():
        print(f"✓ 音频已存在: {narration_path}")
        print("  使用 --skip-existing=false 重新生成")
        return

    # 构建任务
    if config_mode and storyboard:
        srt_cues = []
        if args.srt:
            srt_cues = parse_srt(Path(args.srt))
        tasks = build_scene_tasks(tts_config, storyboard, srt_cues)
    else:
        srt_cues = parse_srt(Path(args.srt))
        tasks = build_quick_tasks(srt_cues, tts_config["global"]["voice_style"])

    if not tasks:
        print("错误：没有生成任何任务", file=sys.stderr)
        sys.exit(1)

    # 打印计划
    global_config = tts_config.get("global", {})
    meta = tts_config.get("meta", {})

    print("=" * 60)
    print("TTS Voice Synthesis — 配音生成")
    print("=" * 60)
    print(f"模式: {'配置模式' if config_mode else '快速模式'}")
    print(f"模型: {global_config.get('model', DEFAULT_MODEL)}")
    print(f"全局音色: {global_config.get('voice_style', DEFAULT_VOICE_STYLE)[:60]}...")
    if meta.get("overall_persona"):
        print(f"人设: {meta['overall_persona']}")
    if meta.get("emotional_arc"):
        print(f"情感弧线: {meta['emotional_arc']}")
    print(f"场景数: {len(tasks)}")
    print(f"输出目录: {output_dir}")
    print()

    if args.dry_run:
        print("=== DRY RUN ===")
        print()
        for i, task in enumerate(tasks):
            total_text = "".join(task["text_segments"])
            print(f"[{i+1}/{len(tasks)}] {task['scene_id']}")
            if task["narrative_function"]:
                print(f"  叙事功能: {task['narrative_function']}")
            print(f"  音色: {task['voice_style'][:60]}...")
            if task["style_tag"]:
                print(f"  风格标签: ({task['style_tag']})")
            if task["audio_tags"]:
                print(f"  音频标签: {task['audio_tags']}")
            print(f"  文本 ({len(total_text)} chars): {total_text[:80]}...")
            if len(task["text_segments"]) > 1:
                print(f"  分段数: {len(task['text_segments'])}（超长文本自动断句）")
            print()
        print(f"总计 {len(tasks)} 个场景，{sum(len(t['text_segments']) for t in tasks)} 次 API 调用")
        return

    # 检查 MIMO_API_KEY
    api_key = os.environ.get("MIMO_API_KEY", "").strip()
    if not api_key:
        print("错误：未设置 MIMO_API_KEY。请在环境变量或 .env 文件中配置。", file=sys.stderr)
        sys.exit(1)

    # 逐 scene 生成音频
    segments_dir.mkdir(parents=True, exist_ok=True)
    all_wav_files = []
    success_count = 0
    fail_count = 0
    total_calls = 0

    print("开始生成音频...")
    print("-" * 60)

    for i, task in enumerate(tasks):
        scene_id = task["scene_id"]
        voice_style = task["voice_style"]

        # 该 scene 可能有多段（超长文本分段）
        scene_wav_files = []

        for seg_idx, text_seg in enumerate(task["text_segments"]):
            total_calls += 1

            if len(task["text_segments"]) > 1:
                wav_name = f"{scene_id}_part{seg_idx+1:02d}.wav"
            else:
                wav_name = f"{scene_id}.wav"

            wav_path = segments_dir / wav_name

            # 跳过已存在的分段
            if wav_path.exists() and args.skip_existing:
                scene_wav_files.append(wav_path)
                success_count += 1
                continue

            print(f"  [{i+1}/{len(tasks)}] {scene_id}", end="")
            if len(task["text_segments"]) > 1:
                print(f" (part {seg_idx+1}/{len(task['text_segments'])})", end="")
            if task["narrative_function"]:
                print(f" [{task['narrative_function']}]", end="")
            print(f" — {text_seg[:40]}...")

            # 重试逻辑
            seg_duration_ms = 0
            for attempt in range(args.retry):
                ok, seg_duration_ms = call_mimo_tts(text_seg, voice_style, wav_path, mimo_tts_script, global_config.get("model", DEFAULT_MODEL), clone_audio=task.get("clone_audio"))
                if ok:
                    scene_wav_files.append(wav_path)
                    success_count += 1
                    break
                if attempt < args.retry - 1:
                    print(f"    重试 {attempt + 1}/{args.retry}...")
                    time.sleep(1)
            else:
                fail_count += 1
                print(f"    ✗ 失败: {scene_id}")

            # API 限流保护
            time.sleep(0.5)

        # 记录该 scene 的时长信息（供 --record-timing 使用）
        scene_actual_ms = sum(
            _get_audio_duration_ms(f) for f in scene_wav_files
        ) if scene_wav_files else 0
        RECORD_TIMING_DATA.append({
            "scene_id": scene_id,
            "target_duration_ms": task.get("duration_ms", 0),
            "actual_duration_ms": scene_actual_ms,
            "audio_path": str(segments_dir / f"{scene_id}.wav") if len(task["text_segments"]) == 1 else "",
            "text": "".join(task["text_segments"]),
            "narrative_function": task.get("narrative_function", ""),
        })

        all_wav_files.extend(scene_wav_files)

    print("-" * 60)
    print(f"生成完成: {success_count} 成功, {fail_count} 失败, 共 {total_calls} 次调用")

    if fail_count > 0:
        print(f"警告: {fail_count} 段音频生成失败", file=sys.stderr)

    # 合并音频
    if not args.segments_only and all_wav_files:
        print()
        print("合并音频...")

        if merge_audio_files(all_wav_files, narration_path):
            file_size = narration_path.stat().st_size
            print(f"✓ 合并完成: {narration_path}")
            print(f"  大小: {file_size} bytes ({file_size/1024/1024:.1f} MB)")

            # 计算总时长
            total_duration_ms = max(t.get("start_ms", 0) + t.get("duration_ms", 0) for t in tasks)

            # 更新 episode.yaml
            if episode_dir:
                print()
                print("更新 episode.yaml...")
                update_episode_yaml(
                    episode_dir,
                    tts_config,
                    narration_path,
                    total_duration_ms,
                    len(tasks),
                )
        else:
            print("✗ 合并失败", file=sys.stderr)
            sys.exit(1)

    # 写出 tts_timing.json
    if args.record_timing:
        # 补全 audio_path（单段场景）
        for item in RECORD_TIMING_DATA:
            if not item["audio_path"]:
                item["audio_path"] = f"segments/{item['scene_id']}.wav"
        timing_output = {
            "generated_at": datetime.now().isoformat(),
            "total_scenes": len(RECORD_TIMING_DATA),
            "scenes": RECORD_TIMING_DATA,
        }
        timing_path = Path(args.record_timing)
        timing_path.parent.mkdir(parents=True, exist_ok=True)
        with open(timing_path, "w", encoding="utf-8") as f:
            json.dump(timing_output, f, ensure_ascii=False, indent=2)
        print(f"  ✓ 时长记录: {timing_path}")

    print()
    print("=" * 60)
    print("TTS 配音生成完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
