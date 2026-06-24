#!/usr/bin/env python3
"""
白板手绘动画 - 批量生成脚本
直接通过命令行参数传入图片路径数组和时长数组，按配置并发调用 generate_whiteboard.py 生成视频。

用法：
  <PYTHON_PATH> batch_generate.py --images img1.png img2.png img3.png --durations 10 15 8 [--output-dir ./output]
"""
import argparse
import concurrent.futures
import json
import subprocess
import sys
import os
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
GENERATE_SCRIPT = SCRIPT_DIR / "generate_whiteboard.py"


def main():
    parser = argparse.ArgumentParser(
        description="批量白板手绘动画生成器 - 支持并发生成多个视频"
    )
    parser.add_argument(
        "--images",
        nargs="+",
        required=True,
        help="图片路径列表（多张图片用空格分隔）"
    )
    parser.add_argument(
        "--durations",
        nargs="+",
        type=int,
        required=True,
        help="时长列表（与图片一一对应，单位毫秒）"
    )
    parser.add_argument(
        "--output-dir",
        default="./output",
        help="输出目录 (默认: ./output)"
    )
    parser.add_argument(
        "--target-width",
        type=int,
        default=None,
        help="目标视频宽度；与 --target-height 同时传入时按该尺寸输出"
    )
    parser.add_argument(
        "--target-height",
        type=int,
        default=None,
        help="目标视频高度；与 --target-width 同时传入时按该尺寸输出"
    )
    parser.add_argument(
        "--no-hand",
        action="store_true",
        help="禁用手部覆盖效果（对所有任务生效）"
    )
    parser.add_argument(
        "--concurrency",
        type=int,
        default=int(os.environ.get("WHITEBOARD_ANIMATION_CONCURRENCY", "1")),
        help="并发生成数量；默认 1，也可用 WHITEBOARD_ANIMATION_CONCURRENCY 设置"
    )
    parser.add_argument(
        "--frame-rate",
        type=int,
        default=None,
        help="传给 generate_whiteboard.py 的输出帧率"
    )
    parser.add_argument(
        "--split-len",
        type=int,
        default=None,
        help="传给 generate_whiteboard.py 的网格切分边长"
    )
    parser.add_argument(
        "--skip-rate",
        type=int,
        default=None,
        help="传给 generate_whiteboard.py 的每帧推进步数"
    )
    parser.add_argument(
        "--hold-ms",
        type=int,
        default=None,
        help="传给 generate_whiteboard.py 的结尾停留时长上限"
    )
    args = parser.parse_args()

    images = args.images
    durations = args.durations

    # 校验长度一致
    if len(images) != len(durations):
        print(
            f"错误: 图片数量 ({len(images)}) 与时长数量 ({len(durations)}) 不一致"
        )
        sys.exit(1)

    if args.target_width is not None or args.target_height is not None:
        if args.target_width is None or args.target_height is None:
            print("错误: --target-width 和 --target-height 必须同时传入")
            sys.exit(1)
        if args.target_width <= 0 or args.target_height <= 0:
            print("错误: --target-width 和 --target-height 必须为正整数")
            sys.exit(1)

    for i, duration in enumerate(durations):
        if duration <= 0:
            print(f"错误: 第 {i + 1} 个时长必须为正整数毫秒，实际为 {duration}")
            sys.exit(1)

    for flag_name, value in (
        ("--frame-rate", args.frame_rate),
        ("--split-len", args.split_len),
        ("--skip-rate", args.skip_rate),
        ("--hold-ms", args.hold_ms),
    ):
        if value is not None and value <= 0:
            print(f"错误: {flag_name} 必须为正整数，实际为 {value}")
            sys.exit(1)

    # 校验图片存在
    for i, image_path in enumerate(images):
        if not os.path.exists(image_path):
            print(f"错误: 第 {i + 1} 张图片不存在: {image_path}")
            sys.exit(1)

    total = len(images)
    results = [None] * total
    concurrency = max(1, args.concurrency)
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    log_dir = output_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print(f"批量白板手绘动画生成器 - 共 {total} 个任务，并发 {concurrency}")
    print("=" * 60)

    def run_one(i, image, duration):
        cmd = [
            sys.executable,
            str(GENERATE_SCRIPT),
            image,
            "--output-dir", args.output_dir,
            "--duration", str(duration),
        ]
        if args.target_width is not None and args.target_height is not None:
            cmd.extend([
                "--target-width", str(args.target_width),
                "--target-height", str(args.target_height),
            ])
        if args.no_hand:
            cmd.append("--no-hand")
        for flag, value in (
            ("--frame-rate", args.frame_rate),
            ("--split-len", args.split_len),
            ("--skip-rate", args.skip_rate),
            ("--hold-ms", args.hold_ms),
        ):
            if value is not None:
                cmd.extend([flag, str(value)])

        log_path = log_dir / f"segment_{i + 1:03d}.log"
        with log_path.open("w", encoding="utf-8") as log_file:
            result = subprocess.run(
                cmd,
                text=True,
                stdout=log_file,
                stderr=subprocess.STDOUT,
            )
        success = result.returncode == 0
        video_path = None
        marker = "__RESULT_JSON__"
        previous_was_marker = False
        with log_path.open("r", encoding="utf-8", errors="replace") as log_file:
            for line in log_file:
                stripped = line.strip()
                if previous_was_marker:
                    try:
                        video_path = json.loads(stripped).get("videoPath")
                    except json.JSONDecodeError:
                        video_path = None
                    break
                if stripped == marker:
                    previous_was_marker = True
                elif stripped.startswith(marker):
                    try:
                        video_path = json.loads(stripped[len(marker):]).get("videoPath")
                    except json.JSONDecodeError:
                        video_path = None
                    break
        return {
            "index": i,
            "image": image,
            "duration": duration,
            "success": success,
            "videoPath": video_path,
            "returncode": result.returncode,
            "logPath": str(log_path),
        }

    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = {
            executor.submit(run_one, i, image, duration): i
            for i, (image, duration) in enumerate(zip(images, durations))
        }
        for future in concurrent.futures.as_completed(futures):
            i = futures[future]
            image = images[i]
            try:
                result = future.result()
            except Exception as exc:
                result = {
                    "index": i,
                    "image": image,
                    "duration": durations[i],
                    "success": False,
                    "videoPath": None,
                    "returncode": None,
                    "logPath": None,
                    "error": str(exc),
                }
            results[i] = result
            if result["success"]:
                print(f"完成: 第 {i + 1}/{total} 个任务 -> {result.get('videoPath') or '未解析到路径'}")
            else:
                print(f"警告: 第 {i + 1} 个任务失败: {image}")

    # 汇总
    print(f"\n{'=' * 60}")
    print("批量生成完成 - 汇总")
    print(f"{'=' * 60}")
    succeeded = sum(1 for r in results if r["success"])
    failed = sum(1 for r in results if not r["success"])
    print(f"  成功: {succeeded}/{total}")
    if failed > 0:
        print(f"  失败: {failed}/{total}")
        for r in results:
            if not r["success"]:
                print(f"    - {r['image']}")
    manifest_path = Path(args.output_dir).resolve() / "video_segments.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_payload = {
        "total": total,
        "succeeded": succeeded,
        "failed": failed,
        "concurrency": concurrency,
        "segments": [
            {
                "index": r["index"],
                "image": r["image"],
                "duration": r["duration"],
                "success": r["success"],
                "videoPath": r.get("videoPath"),
                "returncode": r.get("returncode"),
                "logPath": r.get("logPath"),
                "error": r.get("error"),
            }
            for r in results
        ],
    }
    manifest_path.write_text(json.dumps(manifest_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n输出目录: {os.path.abspath(args.output_dir)}")
    print(f"Manifest: {manifest_path}")
    print(f"__RESULT_JSON__{json.dumps(manifest_payload, ensure_ascii=False)}")
    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
