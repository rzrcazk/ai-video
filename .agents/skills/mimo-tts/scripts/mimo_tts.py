#!/usr/bin/env python3
"""
MiMo TTS 底层 API 调用工具

纯 API wrapper，不包含任何业务逻辑（不读 SRT、不写 episode.yaml）。
提供三种模型的统一调用接口：预置音色 / 音色描述 / 音色克隆。

用法：
  # 非流式（返回 WAV 文件路径）
  python3 mimo_tts.py synthesize --text "你好世界" --output out.wav

  # 音色描述模式
  python3 mimo_tts.py synthesize --text "你好世界" --voice-style "沉稳磁性的男声" --output out.wav

  # 预置音色模式
  python3 mimo_tts.py synthesize --text "你好世界" --preset-voice 冰糖 --output out.wav

  # 音色克隆模式
  python3 mimo_tts.py synthesize --text "你好世界" --clone-audio voice.mp3 --output out.wav

  # 流式模式
  python3 mimo_tts.py synthesize --text "你好世界" --voice-style "温柔女声" --stream --output out.wav

  # 从文件读取文本
  python3 mimo_tts.py synthesize --text-file script.txt --voice-style "活力青年男声" --output out.wav

  # 音频标签控制（标签放在 assistant content 中）
  python3 mimo_tts.py synthesize --text "(磁性)夜已经深了，城市还在呼吸。" --output out.wav

  # 列出预置音色
  python3 mimo_tts.py list-voices

  # 测试 API 连通性
  python3 mimo_tts.py ping
"""

import argparse
import base64
import json
import os
import sys
import time
from pathlib import Path

try:
    import requests
except ImportError:
    print("错误：需要 requests 库。请运行 pip install requests", file=sys.stderr)
    sys.exit(1)

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

DEFAULT_BASE_URL = "https://api.xiaomimimo.com/v1"
DEFAULT_TIMEOUT = 120
MAX_TEXT_LENGTH = 4096
STREAM_SAMPLE_RATE = 24000

MODELS = {
    "preset": "mimo-v2.5-tts",
    "design": "mimo-v2.5-tts-voicedesign",
    "clone": "mimo-v2.5-tts-voiceclone",
}

PRESET_VOICES = {
    "MiMo-默认": {"id": "mimo_default", "lang": "自适应", "gender": "—"},
    "冰糖": {"id": "冰糖", "lang": "中文", "gender": "女性"},
    "茉莉": {"id": "茉莉", "lang": "中文", "gender": "女性"},
    "苏打": {"id": "苏打", "lang": "中文", "gender": "男性"},
    "白桦": {"id": "白桦", "lang": "中文", "gender": "男性"},
    "Mia": {"id": "Mia", "lang": "英文", "gender": "女性"},
    "Chloe": {"id": "Chloe", "lang": "英文", "gender": "女性"},
    "Milo": {"id": "Milo", "lang": "英文", "gender": "男性"},
    "Dean": {"id": "Dean", "lang": "英文", "gender": "男性"},
}

STYLE_TAGS = {
    "基础情绪": "开心 / 悲伤 / 愤怒 / 恐惧 / 惊讶 / 兴奋 / 委屈 / 平静 / 冷漠",
    "复合情绪": "怅然 / 欣慰 / 无奈 / 愧疚 / 释然 / 嫉妒 / 厌倦 / 忐忑 / 动情",
    "整体语调": "温柔 / 高冷 / 活泼 / 严肃 / 慵懒 / 俏皮 / 深沉 / 干练 / 凌厉",
    "音色定位": "磁性 / 醇厚 / 清亮 / 空灵 / 稚嫩 / 苍老 / 甜美 / 沙哑 / 醇雅",
    "人设腔调": "夹子音 / 御姐音 / 正太音 / 大叔音 / 台湾腔",
    "方言": "东北话 / 四川话 / 河南话 / 粤语",
    "角色扮演": "孙悟空 / 林黛玉",
    "唱歌": "唱歌 / sing / singing",
}

AUDIO_TAGS = {
    "语速与节奏": "吸气 / 深呼吸 / 叹气 / 长叹一口气 / 喘息 / 屏息",
    "情绪状态": "紧张 / 害怕 / 激动 / 疲惫 / 委屈 / 撒娇 / 心虚 / 震惊 / 不耐烦",
    "语音特征": "颤抖 / 声音颤抖 / 变调 / 破音 / 鼻音 / 气声 / 沙哑",
    "哭笑表达": "笑 / 轻笑 / 大笑 / 冷笑 / 抽泣 / 呜咽 / 哽咽 / 嚎啕大哭",
}


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------


def load_env():
    """从 .env 文件加载环境变量（不覆盖已有的）。"""
    env_candidates = [
        Path(__file__).resolve().parent.parent / ".env",
        Path.cwd() / ".env",
    ]
    for env_path in env_candidates:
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


def get_api_key():
    """获取 API Key，优先级：环境变量 > .env 文件。"""
    key = os.environ.get("MIMO_API_KEY", "").strip()
    if not key:
        load_env()
        key = os.environ.get("MIMO_API_KEY", "").strip()
    return key


def get_base_url():
    """获取 API Base URL。"""
    load_env()
    return os.environ.get("MIMO_BASE_URL", DEFAULT_BASE_URL).strip().rstrip("/")


def validate_text(text: str) -> str:
    """校验文本长度。"""
    if not text or not text.strip():
        print("错误：合成文本不能为空", file=sys.stderr)
        sys.exit(1)
    if len(text) > MAX_TEXT_LENGTH:
        print(
            f"错误：文本长度 {len(text)} 超过上限 {MAX_TEXT_LENGTH} 字符。"
            "请分段后调用。",
            file=sys.stderr,
        )
        sys.exit(1)
    return text.strip()


def encode_audio_base64(audio_path: str) -> str:
    """读取音频文件并编码为带 MIME 前缀的 base64 字符串。"""
    p = Path(audio_path)
    if not p.is_file():
        print(f"错误：音频文件不存在: {audio_path}", file=sys.stderr)
        sys.exit(1)

    size_mb = p.stat().st_size / (1024 * 1024)
    if size_mb > 10:
        print(f"错误：音频文件 {size_mb:.1f}MB 超过 10MB 限制", file=sys.stderr)
        sys.exit(1)

    suffix = p.suffix.lower()
    mime_map = {".mp3": "audio/mpeg", ".wav": "audio/wav"}
    mime = mime_map.get(suffix)
    if not mime:
        print(f"错误：不支持的音频格式 {suffix}，仅支持 mp3 和 wav", file=sys.stderr)
        sys.exit(1)

    with open(p, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    return f"data:{mime};base64,{b64}"


def save_wav(audio_b64: str, output_path: str):
    """将 base64 编码的音频数据保存为文件。"""
    audio_bytes = base64.b64decode(audio_b64)
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "wb") as f:
        f.write(audio_bytes)
    return str(out.resolve())


def build_messages(text: str, voice_style: str = None, model_key: str = "preset"):
    """构建 messages 数组。

    - voiceclone 模型：user content 为空字符串
    - preset 模型：user content 为可选风格指令
    - design 模型：user content 为必填音色描述
    """
    if model_key == "clone":
        user_content = ""
    elif model_key == "design":
        if not voice_style:
            print("错误：design 模型需要 --voice-style 参数", file=sys.stderr)
            sys.exit(1)
        user_content = voice_style
    else:
        # preset 模型
        user_content = voice_style if voice_style else "请朗读以下文字"

    return [
        {"role": "user", "content": user_content},
        {"role": "assistant", "content": text},
    ]


def build_audio_param(
    model_key: str,
    output_format: str = "wav",
    preset_voice: str = None,
    clone_audio_path: str = None,
    optimize_text: bool = False,
):
    """构建 audio 参数对象。"""
    audio = {"format": output_format}

    if model_key == "preset":
        voice_id = "mimo_default"
        if preset_voice:
            if preset_voice in PRESET_VOICES:
                voice_id = PRESET_VOICES[preset_voice]["id"]
            else:
                voice_id = preset_voice
        audio["voice"] = voice_id

    elif model_key == "clone":
        if not clone_audio_path:
            print("错误：clone 模型需要 --clone-audio 参数", file=sys.stderr)
            sys.exit(1)
        audio["voice"] = encode_audio_base64(clone_audio_path)

    elif model_key == "design":
        if optimize_text:
            audio["optimize_text_preview"] = True

    return audio


# ---------------------------------------------------------------------------
# API 调用
# ---------------------------------------------------------------------------


def call_api(
    messages: list,
    model: str,
    audio: dict,
    stream: bool = False,
    timeout: int = DEFAULT_TIMEOUT,
) -> dict:
    """调用 MiMo TTS API。"""
    api_key = get_api_key()
    if not api_key:
        print(
            "错误：未设置 MIMO_API_KEY。请在环境变量或 .env 文件中配置。",
            file=sys.stderr,
        )
        sys.exit(1)

    base_url = get_base_url()
    url = f"{base_url}/chat/completions"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": model,
        "messages": messages,
        "audio": audio,
        "stream": stream,
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
    except requests.exceptions.ConnectionError:
        print(f"错误：无法连接到 {url}，请检查网络", file=sys.stderr)
        sys.exit(1)
    except requests.exceptions.Timeout:
        print(f"错误：请求超时（{timeout}s）", file=sys.stderr)
        sys.exit(1)

    if resp.status_code == 401:
        print("错误：API Key 无效 (401 Unauthorized)", file=sys.stderr)
        sys.exit(1)
    if resp.status_code == 400:
        try:
            detail = resp.json().get("error", {}).get("message", resp.text)
        except Exception:
            detail = resp.text
        print(f"错误：请求参数错误 (400): {detail}", file=sys.stderr)
        sys.exit(1)
    if resp.status_code == 429:
        print("错误：请求频率超限 (429)，请稍后重试", file=sys.stderr)
        sys.exit(1)

    resp.raise_for_status()
    return resp.json()


def synthesize_non_stream(
    messages: list,
    model: str,
    audio: dict,
    output_path: str,
    timeout: int = DEFAULT_TIMEOUT,
) -> str:
    """非流式合成，返回保存的文件路径。"""
    result = call_api(messages, model, audio, stream=False, timeout=timeout)

    try:
        audio_data = result["choices"][0]["message"]["audio"]["data"]
    except (KeyError, IndexError) as e:
        print(f"错误：API 响应格式异常: {e}", file=sys.stderr)
        print(f"响应内容: {json.dumps(result, ensure_ascii=False, indent=2)}", file=sys.stderr)
        sys.exit(1)

    saved = save_wav(audio_data, output_path)

    # 输出元信息
    usage = result.get("usage", {})
    info = {
        "file": saved,
        "model": result.get("model", model),
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "total_tokens": usage.get("total_tokens"),
    }
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return saved


def synthesize_stream(
    messages: list,
    model: str,
    audio: dict,
    output_path: str,
    timeout: int = DEFAULT_TIMEOUT,
) -> str:
    """流式合成，返回保存的文件路径。"""
    api_key = get_api_key()
    if not api_key:
        print("错误：未设置 MIMO_API_KEY", file=sys.stderr)
        sys.exit(1)

    base_url = get_base_url()
    url = f"{base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": messages,
        "audio": {**audio, "format": "pcm16"},
        "stream": True,
    }

    try:
        resp = requests.post(
            url, headers=headers, json=payload, timeout=timeout, stream=True
        )
    except requests.exceptions.ConnectionError:
        print(f"错误：无法连接到 {url}", file=sys.stderr)
        sys.exit(1)
    except requests.exceptions.Timeout:
        print(f"错误：请求超时（{timeout}s）", file=sys.stderr)
        sys.exit(1)

    if resp.status_code != 200:
        print(f"错误：API 返回 {resp.status_code}: {resp.text}", file=sys.stderr)
        sys.exit(1)

    # 收集 PCM chunks
    pcm_chunks = []
    chunk_count = 0

    for line in resp.iter_lines():
        if not line:
            continue
        line = line.decode("utf-8", errors="replace")
        if not line.startswith("data: "):
            continue
        data_str = line[6:]
        if data_str.strip() == "[DONE]":
            break
        try:
            chunk = json.loads(data_str)
        except json.JSONDecodeError:
            continue

        choices = chunk.get("choices", [])
        if not choices:
            continue
        delta = choices[0].get("delta", {})
        audio_obj = delta.get("audio")
        if audio_obj and isinstance(audio_obj, dict):
            pcm_b64 = audio_obj.get("data", "")
            if pcm_b64:
                pcm_bytes = base64.b64decode(pcm_b64)
                pcm_chunks.append(pcm_bytes)
                chunk_count += 1
                if chunk_count % 10 == 0:
                    print(f"  已接收 {chunk_count} 个音频片段...", file=sys.stderr)

    if not pcm_chunks:
        print("错误：未接收到任何音频数据", file=sys.stderr)
        sys.exit(1)

    # 合并 PCM 并保存为 WAV
    try:
        import numpy as np
        import soundfile as sf

        all_pcm = b"".join(pcm_chunks)
        np_pcm = np.frombuffer(all_pcm, dtype=np.int16).astype(np.float32) / 32768.0
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(out), np_pcm, samplerate=STREAM_SAMPLE_RATE)
        saved = str(out.resolve())
    except ImportError:
        # 如果没有 numpy/soundfile，直接写 raw PCM
        out = Path(output_path).with_suffix(".pcm")
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "wb") as f:
            for chunk in pcm_chunks:
                f.write(chunk)
        saved = str(out.resolve())
        print(
            f"提示：未安装 numpy+soundfile，已保存为 raw PCM 文件: {saved}",
            file=sys.stderr,
        )
        print(f"提示：可用 ffmpeg 转换: ffmpeg -f s16le -ar {STREAM_SAMPLE_RATE} -ac 1 -i {saved} output.wav",
              file=sys.stderr)

    info = {
        "file": saved,
        "model": model,
        "stream": True,
        "chunks_received": chunk_count,
        "sample_rate": STREAM_SAMPLE_RATE,
    }
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return saved


# ---------------------------------------------------------------------------
# CLI 命令
# ---------------------------------------------------------------------------


def cmd_synthesize(args):
    """执行语音合成。"""
    # 读取文本
    if args.text_file:
        p = Path(args.text_file)
        if not p.is_file():
            print(f"错误：文本文件不存在: {args.text_file}", file=sys.stderr)
            sys.exit(1)
        text = p.read_text(encoding="utf-8")
    elif args.text:
        text = args.text
    else:
        print("错误：需要 --text 或 --text-file 参数", file=sys.stderr)
        sys.exit(1)

    text = validate_text(text)

    # 确定模型类型
    if args.clone_audio:
        model_key = "clone"
    elif args.voice_style and not args.preset_voice:
        model_key = "design"
    else:
        model_key = "preset"

    # 允许 --model 显式覆盖
    if args.model:
        model_map = {"preset": "preset", "design": "design", "clone": "clone"}
        model_key = model_map.get(args.model, model_key)

    model = MODELS[model_key]
    output_format = "pcm16" if args.stream else "wav"

    messages = build_messages(text, voice_style=args.voice_style, model_key=model_key)
    audio_param = build_audio_param(
        model_key,
        output_format=output_format,
        preset_voice=args.preset_voice,
        clone_audio_path=args.clone_audio,
        optimize_text=args.optimize_text,
    )

    output_path = args.output or "tts_output.wav"
    timeout = args.timeout or DEFAULT_TIMEOUT

    if args.dry_run:
        print("=== DRY RUN ===")
        print(f"模型: {model}")
        print(f"模式: {'流式' if args.stream else '非流式'}")
        print(f"输出: {output_path}")
        print(f"Messages: {json.dumps(messages, ensure_ascii=False, indent=2)}")
        print(f"Audio: {json.dumps(audio_param, ensure_ascii=False, indent=2)}")
        return

    if args.stream:
        synthesize_stream(messages, model, audio_param, output_path, timeout=timeout)
    else:
        synthesize_non_stream(messages, model, audio_param, output_path, timeout=timeout)


def cmd_list_voices(args):
    """列出预置音色。"""
    if args.json:
        print(json.dumps(PRESET_VOICES, ensure_ascii=False, indent=2))
        return

    print("预置音色列表")
    print("=" * 50)
    print(f"{'音色名':<12} {'Voice ID':<14} {'语言':<8} {'性别'}")
    print("-" * 50)
    for name, info in PRESET_VOICES.items():
        print(f"{name:<12} {info['id']:<14} {info['lang']:<8} {info['gender']}")

    if args.show_styles:
        print("\n风格标签速查表")
        print("=" * 50)
        for category, examples in STYLE_TAGS.items():
            print(f"\n【{category}】{examples}")

        print("\n\n音频标签速查表")
        print("=" * 50)
        for category, examples in AUDIO_TAGS.items():
            print(f"\n【{category}】{examples}")


def cmd_ping(args):
    """测试 API 连通性。"""
    api_key = get_api_key()
    if not api_key:
        print("错误：未设置 MIMO_API_KEY", file=sys.stderr)
        sys.exit(1)

    base_url = get_base_url()
    text = args.text or "你好，这是一个连通性测试。"
    voice_style = args.voice_style or "请用自然的语气朗读"

    model = MODELS["design"]
    messages = [
        {"role": "user", "content": voice_style},
        {"role": "assistant", "content": text},
    ]
    audio_param = {"format": "wav"}

    print(f"测试连接: {base_url}")
    print(f"模型: {model}")
    print(f"文本: {text}")
    print()

    start = time.time()
    result = call_api(messages, model, audio_param, stream=False, timeout=30)
    elapsed = time.time() - start

    audio_data = result.get("choices", [{}])[0].get("message", {}).get("audio", {}).get("data", "")
    audio_size = len(base64.b64decode(audio_data)) if audio_data else 0

    print(f"✅ 连接成功 ({elapsed:.1f}s)")
    print(f"   音频大小: {audio_size / 1024:.1f} KB")

    if args.save_test:
        saved = save_wav(audio_data, args.save_test)
        print(f"   保存到: {saved}")


# ---------------------------------------------------------------------------
# 主入口
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="MiMo TTS 底层 API 调用工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", help="可用命令")

    # --- synthesize ---
    p_syn = sub.add_parser("synthesize", help="语音合成", aliases=["syn", "tts"])
    p_syn.add_argument("--text", "-t", help="要合成的文本")
    p_syn.add_argument("--text-file", "-f", help="从文件读取文本")
    p_syn.add_argument("--voice-style", "-v", help="音色描述（design 模型）或风格指令（preset 模型）")
    p_syn.add_argument("--preset-voice", "-p", help="预置音色名称（如 冰糖、苏打）")
    p_syn.add_argument("--clone-audio", "-c", help="音色克隆参考音频路径（mp3/wav）")
    p_syn.add_argument("--model", "-m", choices=["preset", "design", "clone"], help="显式指定模型类型")
    p_syn.add_argument("--output", "-o", help="输出文件路径（默认 tts_output.wav）")
    p_syn.add_argument("--stream", "-s", action="store_true", help="使用流式模式")
    p_syn.add_argument("--optimize-text", action="store_true", help="design 模型：智能润色文本")
    p_syn.add_argument("--timeout", type=int, help=f"超时秒数（默认 {DEFAULT_TIMEOUT}）")
    p_syn.add_argument("--dry-run", action="store_true", help="仅打印请求，不实际调用")
    p_syn.set_defaults(func=cmd_synthesize)

    # --- list-voices ---
    p_list = sub.add_parser("list-voices", help="列出预置音色", aliases=["voices", "ls"])
    p_list.add_argument("--json", "-j", action="store_true", help="JSON 格式输出")
    p_list.add_argument("--show-styles", action="store_true", help="同时显示风格标签速查表")
    p_list.set_defaults(func=cmd_list_voices)

    # --- ping ---
    p_ping = sub.add_parser("ping", help="测试 API 连通性")
    p_ping.add_argument("--text", help="测试文本")
    p_ping.add_argument("--voice-style", help="测试音色描述")
    p_ping.add_argument("--save-test", help="保存测试音频到指定路径")
    p_ping.set_defaults(func=cmd_ping)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(0)

    args.func(args)


if __name__ == "__main__":
    main()
