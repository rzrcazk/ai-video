#!/usr/bin/env python3
"""
calibrate_tts.py — TTS 时长校准脚本

读取 generate_tts.py 产出的 tts_timing.json，对每个 scene 计算与目标时长的偏差，
对偏差 >10% 的场景使用 ffmpeg atempo 调速（0.9x-1.1x），输出校准后的完整音频
和校准报告。

调速后偏差仍 >10% 的场景记录到 calibration_report.json，供 Agent 自动回写
storyboard.json 中对应 scene 的文本。

用法：
  python3 calibrate_tts.py --timing <tts_timing.json> --output-dir <audio_dir>

输入：
  - tts_timing.json（由 generate_tts.py --record-timing 生成）

输出：
  - narration_calibrated.wav：校准后的完整配音
  - tts_timing_calibrated.json：校准后的时长明细
  - calibration_report.json：需要回写 SRT 的场景清单（如有）
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple


# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

MIN_SPEED_FACTOR = 0.9
MAX_SPEED_FACTOR = 1.1
DEVIATION_THRESHOLD = 0.10  # 10%
SRT_REWRITE_THRESHOLD = 0.10
CHARS_PER_SECOND = 4.5  # 中文语速约 4-5 字/秒


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------


def get_audio_duration_ms(audio_path: Path) -> int:
    """使用 ffprobe 获取音频时长（毫秒）。"""
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            return int(float(result.stdout.strip()) * 1000)
    except Exception:
        pass
    return 0


def adjust_audio_speed(
    input_path: Path, output_path: Path, speed_factor: float,
) -> bool:
    """
    使用 ffmpeg atempo 调整音频速度。
    atempo 范围 0.5-2.0，保持音调不变。
    """
    if not input_path.exists():
        print(f"  错误：音频文件不存在: {input_path}", file=sys.stderr)
        return False

    speed_factor = max(MIN_SPEED_FACTOR, min(MAX_SPEED_FACTOR, speed_factor))

    # 偏差极小时直接复制
    if abs(speed_factor - 1.0) < 0.005:
        shutil.copy2(str(input_path), str(output_path))
        return True

    cmd = [
        "ffmpeg", "-y",
        "-i", str(input_path),
        "-filter:a", f"atempo={speed_factor:.4f}",
        "-vn",
        str(output_path),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        return result.returncode == 0 and output_path.exists()
    except Exception as e:
        print(f"  ffmpeg atempo 失败: {e}", file=sys.stderr)
        return False


def merge_wav_files(wav_files: List[Path], output_path: Path) -> bool:
    """使用 ffmpeg concat 合并多个 WAV 文件。"""
    if not wav_files:
        return False

    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        concat_file = f.name
        for wav in wav_files:
            f.write(f"file '{wav.resolve()}'\n")

    try:
        cmd = [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", concat_file, "-c", "copy", str(output_path),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode == 0 and output_path.exists():
            return True

        # 回退到重编码
        cmd = [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", concat_file,
            "-acodec", "pcm_s16le", "-ar", "24000", "-ac", "1",
            str(output_path),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        return result.returncode == 0
    finally:
        os.unlink(concat_file)


def compute_deviation(actual_ms: int, target_ms: int) -> float:
    """计算偏差比例。正数表示偏长，负数表示偏短。"""
    if target_ms <= 0:
        return 0.0
    return (actual_ms - target_ms) / target_ms


def clamp_speed_factor(factor: float) -> float:
    return max(MIN_SPEED_FACTOR, min(MAX_SPEED_FACTOR, factor))


# ---------------------------------------------------------------------------
# 核心逻辑
# ---------------------------------------------------------------------------


def calibrate_scenes(
    timing_data: Dict, segments_dir: Path, calibrated_dir: Path,
) -> Tuple[List[Dict], List[Dict]]:
    """
    校准每个 scene 的音频时长。
    Returns: (calibrated_scenes, scenes_needing_rewrite)
    """
    calibrated_dir.mkdir(parents=True, exist_ok=True)
    calibrated_scenes = []
    scenes_needing_rewrite = []
    scenes = timing_data.get("scenes", [])
    total = len(scenes)

    for i, scene in enumerate(scenes):
        scene_id = scene["scene_id"]
        target_ms = scene["target_duration_ms"]
        actual_ms = scene["actual_duration_ms"]
        audio_rel_path = scene["audio_path"]
        text = scene.get("text", "")

        audio_path = segments_dir / audio_rel_path
        if not audio_path.exists():
            audio_path = Path(audio_rel_path)

        deviation = compute_deviation(actual_ms, target_ms)
        abs_deviation = abs(deviation)

        calibrated_scene = {
            "scene_id": scene_id,
            "target_duration_ms": target_ms,
            "original_actual_ms": actual_ms,
            "original_deviation": round(deviation, 4),
            "audio_path": str(audio_path),
            "calibrated": False,
            "speed_factor": 1.0,
            "calibrated_actual_ms": actual_ms,
            "calibrated_deviation": round(deviation, 4),
            "needs_srt_rewrite": False,
        }

        if abs_deviation <= DEVIATION_THRESHOLD:
            print(f"  [{i+1}/{total}] {scene_id}: 偏差 {deviation:+.1%}，无需调整")
            calibrated_scene["calibrated_audio_path"] = str(audio_path)
            calibrated_scenes.append(calibrated_scene)
            continue

        raw_speed_factor = actual_ms / target_ms if target_ms > 0 else 1.0
        clamped_factor = clamp_speed_factor(raw_speed_factor)

        calibrated_filename = f"{scene_id}_calibrated.wav"
        calibrated_path = calibrated_dir / calibrated_filename

        print(
            f"  [{i+1}/{total}] {scene_id}: "
            f"偏差 {deviation:+.1%}，调速 {clamped_factor:.3f}x"
            f"（{actual_ms}ms → 目标 {target_ms}ms）",
            end="",
        )

        if adjust_audio_speed(audio_path, calibrated_path, clamped_factor):
            calibrated_ms = get_audio_duration_ms(calibrated_path)
            calibrated_deviation = compute_deviation(calibrated_ms, target_ms)

            calibrated_scene["calibrated"] = True
            calibrated_scene["speed_factor"] = round(clamped_factor, 4)
            calibrated_scene["calibrated_actual_ms"] = calibrated_ms
            calibrated_scene["calibrated_deviation"] = round(calibrated_deviation, 4)
            calibrated_scene["calibrated_audio_path"] = str(calibrated_path)

            if abs(calibrated_deviation) > SRT_REWRITE_THRESHOLD:
                calibrated_scene["needs_srt_rewrite"] = True
                target_seconds = target_ms / 1000
                recommended_max_chars = int(target_seconds * CHARS_PER_SECOND)

                rewrite_info = {
                    "scene_id": scene_id,
                    "target_duration_ms": target_ms,
                    "original_actual_ms": actual_ms,
                    "speed_factor_used": round(clamped_factor, 4),
                    "adjusted_duration_ms": calibrated_ms,
                    "deviation_after_adjust": round(calibrated_deviation, 4),
                    "current_text": text,
                    "current_char_count": len(text),
                    "recommended_max_chars": recommended_max_chars,
                }

                if calibrated_deviation > 0:
                    rewrite_info["suggestion"] = (
                        f"文本过长（{len(text)}字/{target_seconds:.1f}秒），"
                        f"建议精简至 {recommended_max_chars} 字以内或拆分为两个 scene"
                    )
                else:
                    rewrite_info["suggestion"] = (
                        f"文本过短（{len(text)}字/{target_seconds:.1f}秒），"
                        f"建议补充至 {recommended_max_chars} 字左右"
                    )

                scenes_needing_rewrite.append(rewrite_info)
                print(f" → 偏差 {calibrated_deviation:+.1%}，需回写 SRT")
            else:
                print(f" → 偏差 {calibrated_deviation:+.1%}，✓")
        else:
            calibrated_scene["calibrated_audio_path"] = str(audio_path)
            calibrated_scene["needs_srt_rewrite"] = True
            scenes_needing_rewrite.append({
                "scene_id": scene_id,
                "target_duration_ms": target_ms,
                "original_actual_ms": actual_ms,
                "error": "ffmpeg atempo 调速失败",
                "current_text": text,
            })
            print(f" → 调速失败，需回写 SRT")

        calibrated_scenes.append(calibrated_scene)

    return calibrated_scenes, scenes_needing_rewrite


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------


def main():
    global MIN_SPEED_FACTOR, MAX_SPEED_FACTOR, DEVIATION_THRESHOLD, SRT_REWRITE_THRESHOLD
    parser = argparse.ArgumentParser(
        description="TTS 时长校准：按场景调速（0.9x-1.1x），超阈值场景记录供 Agent 回写 SRT",
    )
    parser.add_argument("--timing", required=True, help="tts_timing.json 路径")
    parser.add_argument("--output-dir", required=True, help="输出目录")
    parser.add_argument("--segments-dir", help="原始分段音频目录（默认推导）")
    parser.add_argument("--min-speed", type=float, default=MIN_SPEED_FACTOR)
    parser.add_argument("--max-speed", type=float, default=MAX_SPEED_FACTOR)
    parser.add_argument("--threshold", type=float, default=DEVIATION_THRESHOLD)
    parser.add_argument("--dry-run", action="store_true", help="预览模式")

    args = parser.parse_args()

    MIN_SPEED_FACTOR = args.min_speed
    MAX_SPEED_FACTOR = args.max_speed
    DEVIATION_THRESHOLD = args.threshold
    SRT_REWRITE_THRESHOLD = args.threshold

    timing_path = Path(args.timing)
    if not timing_path.exists():
        print(f"错误：tts_timing.json 不存在: {timing_path}", file=sys.stderr)
        sys.exit(1)

    with open(timing_path, "r", encoding="utf-8") as f:
        timing_data = json.load(f)

    scenes = timing_data.get("scenes", [])
    if not scenes:
        print("错误：tts_timing.json 中没有场景数据", file=sys.stderr)
        sys.exit(1)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if args.segments_dir:
        segments_dir = Path(args.segments_dir)
    else:
        segments_dir = timing_path.parent / "segments"

    calibrated_dir = output_dir / "calibrated"

    print("=" * 60)
    print("TTS 时长校准")
    print("=" * 60)
    print(f"场景数: {len(scenes)}")
    print(f"速度范围: [{MIN_SPEED_FACTOR}, {MAX_SPEED_FACTOR}]")
    print(f"偏差阈值: {DEVIATION_THRESHOLD:.0%}")
    print(f"分段目录: {segments_dir}")
    print(f"输出目录: {output_dir}")
    print()

    if args.dry_run:
        print("=== DRY RUN ===")
        for scene in scenes:
            deviation = compute_deviation(
                scene["actual_duration_ms"], scene["target_duration_ms"],
            )
            needs_adjust = abs(deviation) > DEVIATION_THRESHOLD
            raw_factor = (
                scene["actual_duration_ms"] / scene["target_duration_ms"]
                if scene["target_duration_ms"] > 0 else 1.0
            )
            clamped = clamp_speed_factor(raw_factor)
            status = "需要调速" if needs_adjust else "无需调整"
            print(
                f"  {scene['scene_id']}: "
                f"目标 {scene['target_duration_ms']}ms, "
                f"实际 {scene['actual_duration_ms']}ms, "
                f"偏差 {deviation:+.1%}, {status}"
                + (f", 因子 {clamped:.3f}x" if needs_adjust else "")
            )
        return

    print("开始校准...")
    print("-" * 60)

    calibrated_scenes, scenes_needing_rewrite = calibrate_scenes(
        timing_data, segments_dir, calibrated_dir,
    )

    print("-" * 60)

    # 合并校准后的音频
    calibrated_audio_paths = []
    for scene in calibrated_scenes:
        audio_path = Path(scene["calibrated_audio_path"])
        if audio_path.exists():
            calibrated_audio_paths.append(audio_path)

    narration_calibrated = output_dir / "narration_calibrated.wav"
    if calibrated_audio_paths:
        print()
        print("合并校准后的音频...")
        if merge_wav_files(calibrated_audio_paths, narration_calibrated):
            file_size = narration_calibrated.stat().st_size
            total_ms = sum(s["calibrated_actual_ms"] for s in calibrated_scenes)
            print(f"✓ 合并完成: {narration_calibrated}")
            print(f"  大小: {file_size / 1024 / 1024:.1f} MB")
            print(f"  总时长: {total_ms / 1000:.1f}s")
        else:
            print("✗ 合并失败", file=sys.stderr)
            sys.exit(1)
    else:
        print("错误：没有可合并的校准音频", file=sys.stderr)
        sys.exit(1)

    # 写出 tts_timing_calibrated.json
    calibrated_timing = {
        "calibrated_at": datetime.now().isoformat(),
        "total_scenes": len(calibrated_scenes),
        "narration_path": str(narration_calibrated),
        "speed_range": [MIN_SPEED_FACTOR, MAX_SPEED_FACTOR],
        "deviation_threshold": DEVIATION_THRESHOLD,
        "scenes": calibrated_scenes,
    }
    calibrated_timing_path = output_dir / "tts_timing_calibrated.json"
    with open(calibrated_timing_path, "w", encoding="utf-8") as f:
        json.dump(calibrated_timing, f, ensure_ascii=False, indent=2)
    print(f"✓ 校准时长明细: {calibrated_timing_path}")

    # 写出 calibration_report.json
    report = {
        "generated_at": datetime.now().isoformat(),
        "needs_srt_rewrite": len(scenes_needing_rewrite) > 0,
        "total_scenes": len(calibrated_scenes),
        "scenes_needing_rewrite_count": len(scenes_needing_rewrite),
        "scenes_to_rewrite": scenes_needing_rewrite,
    }
    report_path = output_dir / "calibration_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print()
    print("=" * 60)
    if scenes_needing_rewrite:
        print(f"校准完成，但 {len(scenes_needing_rewrite)} 个场景需要回写 SRT：")
        for rw in scenes_needing_rewrite:
            print(f"  - {rw['scene_id']}: {rw.get('suggestion', rw.get('error', '未知'))}")
        print(f"  详细信息: {report_path}")
        print("  Agent 应读取此报告，修改 storyboard.json 后重新生成这些场景的音频。")
    else:
        print("校准完成，所有场景偏差均在阈值内。")
    print("=" * 60)

    if scenes_needing_rewrite:
        sys.exit(2)


if __name__ == "__main__":
    main()
