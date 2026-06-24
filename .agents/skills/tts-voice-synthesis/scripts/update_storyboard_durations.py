#!/usr/bin/env python3
"""
update_storyboard_durations.py — 用 TTS 实际时长更新 storyboard.json 的 duration

读取 tts_timing.json 中每个 scene 的 actual_duration_ms，替换 storyboard.json
中对应 scene 的 duration，并重新计算 startTime、segments 的 relativeStart
和 relativeDuration，使 segments 均匀填满新的 duration。

原始 storyboard 备份为 storyboard.before_tts_sync.json。

用法：
  python3 update_storyboard_durations.py \
    --timing <tts_timing.json> \
    --storyboard <storyboard.json>

可选：
  --dry-run    只打印变更，不写入文件
"""

import argparse
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path


def load_json(path: Path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def rescale_segments(segments: list, old_duration: int, new_duration: int) -> list:
    """按比例调整 segments 的 relativeStart 和 relativeDuration，填满 new_duration。"""
    if not segments or old_duration <= 0 or new_duration <= 0:
        return segments

    ratio = new_duration / old_duration
    result = []

    for i, seg in enumerate(segments):
        new_start = int(seg["relativeStart"] * ratio)
        new_dur = int(seg["relativeDuration"] * ratio)

        # 保证最后一个 segment 的结束时间精确等于 new_duration
        if i == len(segments) - 1:
            new_dur = new_duration - new_start

        # 防止 duration 为 0
        if new_dur <= 0:
            new_dur = 1

        result.append({
            **seg,
            "relativeStart": new_start,
            "relativeDuration": new_dur,
        })

    return result


def main():
    parser = argparse.ArgumentParser(
        description="用 TTS 实际时长更新 storyboard.json 的 duration"
    )
    parser.add_argument("--timing", required=True, help="tts_timing.json 路径")
    parser.add_argument("--storyboard", required=True, help="storyboard.json 路径")
    parser.add_argument("--dry-run", action="store_true", help="只打印变更，不写入文件")
    args = parser.parse_args()

    timing_path = Path(args.timing)
    sb_path = Path(args.storyboard)

    if not timing_path.exists():
        print(f"错误：timing 文件不存在: {timing_path}", file=sys.stderr)
        sys.exit(1)
    if not sb_path.exists():
        print(f"错误：storyboard 文件不存在: {sb_path}", file=sys.stderr)
        sys.exit(1)

    timing_data = load_json(timing_path)
    sb_data = load_json(sb_path)

    # 构建 scene_id -> actual_duration_ms 映射
    timing_map = {}
    for scene in timing_data.get("scenes", []):
        scene_id = scene["scene_id"]
        actual_ms = scene.get("actual_duration_ms", 0)
        if actual_ms > 0:
            timing_map[scene_id] = actual_ms

    scenes = sb_data.get("scenes", [])
    if not scenes:
        print("错误：storyboard 中没有 scenes", file=sys.stderr)
        sys.exit(1)

    # 逐 scene 更新
    changes = []
    current_start = 0

    for scene in scenes:
        scene_id = scene["id"]
        old_duration = scene["duration"]

        if scene_id in timing_map:
            new_duration = timing_map[scene_id]
        else:
            # timing 中没有的 scene 保持原值
            new_duration = old_duration

        if new_duration != old_duration:
            # 更新 segments
            segments = scene.get("segments", [])
            scene["segments"] = rescale_segments(segments, old_duration, new_duration)

            changes.append({
                "scene_id": scene_id,
                "old_duration": old_duration,
                "new_duration": new_duration,
                "diff_ms": new_duration - old_duration,
                "diff_pct": round((new_duration - old_duration) / old_duration * 100, 1),
            })

        # 更新 duration 和 startTime
        scene["duration"] = new_duration
        scene["startTime"] = current_start
        current_start += new_duration

    # 更新顶层字段
    old_total = sb_data.get("totalDuration", 0)
    sb_data["totalDuration"] = current_start

    # 输出摘要
    print(f"Storyboards: {len(scenes)} scenes")
    print(f"总时长: {old_total}ms → {current_start}ms ({current_start - old_total:+d}ms)")
    print()

    if not changes:
        print("无变更：所有 scene 的 TTS 时长与 storyboard 一致。")
        return

    print(f"变更 {len(changes)} 个 scene：")
    print(f"{'scene_id':<12} {'旧时长':>8} {'新时长':>8} {'差值':>8} {'偏差%':>7}")
    print("-" * 50)
    for c in changes:
        print(f"{c['scene_id']:<12} {c['old_duration']:>7}ms {c['new_duration']:>7}ms {c['diff_ms']:>+7}ms {c['diff_pct']:>+6.1f}%")

    if args.dry_run:
        print("\n[Dry Run] 未写入文件。")
        return

    # 备份原始文件
    backup_path = sb_path.parent / "storyboard.before_tts_sync.json"
    shutil.copy2(str(sb_path), str(backup_path))
    print(f"\n已备份原始文件: {backup_path}")

    # 写入更新后的 storyboard
    save_json(sb_path, sb_data)
    print(f"已更新: {sb_path}")

    # 输出变更记录
    record = {
        "updated_at": datetime.now().isoformat(),
        "timing_source": str(timing_path.resolve()),
        "old_total_duration_ms": old_total,
        "new_total_duration_ms": current_start,
        "changes": changes,
    }
    record_path = sb_path.parent / "storyboard.duration_update_record.json"
    save_json(record_path, record)
    print(f"变更记录: {record_path}")


if __name__ == "__main__":
    main()
