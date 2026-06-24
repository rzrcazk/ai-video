#!/usr/bin/env python3
"""
Whiteboard Video Workflow Helper

Provides three commands:
  1. init-dirs     - Create storyboard/image/video output directories
  2. gen-prompts   - Parse storyboard.json and generate image prompts with whiteboard style prefix
  3. merge-videos  - Merge video segments into one final video using PyAV

Usage:
    python workflow_helper.py init-dirs <output-dir>
    python workflow_helper.py gen-prompts <storyboard-json-path>
    python workflow_helper.py merge-videos <output-dir> <video1> <video2> ...
"""

import json
import shutil
import subprocess
import sys
import unicodedata
from datetime import datetime
from pathlib import Path


PLATFORM_RATIO_HINTS = {
    "douyin": {
        "ratio": "3:4",
        "label": "抖音 3:4",
        "composition": "竖向 3:4 白板构图，主体内容铺满画面高度的 75% 到 90%，不要做横屏画面居中留白。",
        "safe_area": "关键公式、数字、人物和箭头放在中心 80% 安全区内，上下可有呼吸空间但不能形成大面积空白。",
    },
    "bilibili": {
        "ratio": "16:9",
        "label": "Bilibili 16:9",
        "composition": "横向 16:9 白板构图，主体内容按宽屏展开，左右分区清晰。",
        "safe_area": "关键公式、数字、人物和箭头放在中心 90% 安全区内。",
    },
    "xiaohongshu": {
        "ratio": "9:16",
        "label": "小红书 9:16",
        "composition": "竖屏 9:16 白板构图，内容自上而下分层排布，主体内容铺满画面高度的 75% 到 90%。",
        "safe_area": "关键公式、数字、人物和箭头放在中心 80% 安全区内，避免底部和顶部贴边。",
    },
}


RATIO_HINTS = {
    "3:4": PLATFORM_RATIO_HINTS["douyin"],
    "16:9": PLATFORM_RATIO_HINTS["bilibili"],
    "9:16": PLATFORM_RATIO_HINTS["xiaohongshu"],
}


def ends_with_symbol(text: str) -> bool:
    """Return True when the stripped text already ends with punctuation or a symbol."""
    stripped = text.rstrip()
    if not stripped:
        return False
    return unicodedata.category(stripped[-1])[0] in {"P", "S"}


def ensure_ending(text: str, ending: str) -> str:
    """Append ending only when the stripped text does not already end with a symbol."""
    stripped = text.strip()
    if not stripped:
        return ""
    if ends_with_symbol(stripped):
        return stripped
    return f"{stripped}{ending}"


def join_scene_text(text_parts: list[str]) -> str:
    """Join scene segment texts while preserving existing ending symbols."""
    parts = [text.strip() for text in text_parts if text.strip()]
    if not parts:
        return ""

    pieces = [ensure_ending(text, "，") for text in parts[:-1]]
    pieces.append(ensure_ending(parts[-1], "。"))
    return "".join(pieces)


def init_dirs(output_dir: str):
    """Create storyboard, image, video subdirectories under output_dir."""
    base = Path(output_dir).resolve()
    for name in ("storyboard", "image", "video"):
        (base / name).mkdir(parents=True, exist_ok=True)
    print(json.dumps({
        "status": "ok",
        "storyboardDir": str(base / "storyboard"),
        "imageDir": str(base / "image"),
        "videoDir": str(base / "video"),
    }))


def infer_platform_from_path(storyboard_path: Path) -> str:
    parts = [part.lower() for part in storyboard_path.resolve().parts]
    for platform in PLATFORM_RATIO_HINTS:
        if platform in parts:
            return platform
    return ""


def platform_hint(platform: str = "", ratio: str = "") -> dict:
    if platform in PLATFORM_RATIO_HINTS:
        return PLATFORM_RATIO_HINTS[platform]
    if ratio in RATIO_HINTS:
        return RATIO_HINTS[ratio]
    return {
        "ratio": ratio or "16:9",
        "label": ratio or "默认比例",
        "composition": "按目标画幅原生构图，主体内容正常铺满画布。",
        "safe_area": "关键公式、数字、人物和箭头放在画面安全区内。",
    }


def gen_prompts(storyboard_path: str, platform: str = "", ratio: str = ""):
    """Parse storyboard.json and output a JSON array of image prompts."""
    storyboard = Path(storyboard_path)
    sb = json.loads(storyboard.read_text(encoding="utf-8"))
    platform = platform.strip()
    ratio = ratio.strip()
    if platform and platform not in PLATFORM_RATIO_HINTS:
        print(json.dumps({"status": "error", "error": f"未知平台: {platform}"}))
        sys.exit(1)
    if ratio and ratio not in RATIO_HINTS:
        print(json.dumps({"status": "error", "error": f"不支持的画幅比例: {ratio}"}))
        sys.exit(1)
    if platform and ratio and PLATFORM_RATIO_HINTS[platform]["ratio"] != ratio:
        print(json.dumps({
            "status": "error",
            "error": f"平台 {platform} 固定比例为 {PLATFORM_RATIO_HINTS[platform]['ratio']}，不能使用 {ratio}",
        }, ensure_ascii=False))
        sys.exit(1)
    inferred_platform = platform or infer_platform_from_path(storyboard)
    hint = platform_hint(inferred_platform, ratio)
    prompts = []
    scene_ids = []
    durations = []
    scenes = sb.get("scenes", [])
    for index, scene in enumerate(scenes):
        scene_id = scene.get("id") or f"scene_{index + 1:03d}"
        duration = scene.get("duration")
        if not isinstance(duration, int) or duration <= 0:
            print(json.dumps({"status": "error", "error": f"{scene_id} 缺少正整数 duration"}))
            sys.exit(1)
        scene_ids.append(scene_id)
        durations.append(duration)
        visual_hint = ensure_ending(scene.get("visualHint", ""), "。")
        platform_text = (
            f"目标平台与画幅：{hint['label']}，比例 {hint['ratio']}。\n"
            f"构图要求：{hint['composition']}\n"
            f"安全区要求：{hint['safe_area']}\n"
            "严禁生成横屏白板后放进竖向画布，严禁上下大面积空白，严禁 letterbox/pillarbox 构图。"
        )
        if visual_hint:
            content = f'{platform_text}\n视觉元素建议：\n"{visual_hint}"'
        else:
            content = platform_text
        prompts.append(content)

    prompts_path = storyboard.parent / "prompts.json"
    manifest_path = storyboard.parent / "prompt-manifest.json"
    prompts_path.write_text(json.dumps(prompts, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest = {
        "storyboardPath": str(storyboard.resolve()),
        "promptsPath": str(prompts_path.resolve()),
        "platform": inferred_platform,
        "ratio": hint["ratio"],
        "count": len(prompts),
        "sceneIds": scene_ids,
        "durations": durations,
        "items": [
            {
                "index": index,
                "sceneId": scene_ids[index],
                "duration": durations[index],
                "prompt": prompts[index],
            }
            for index in range(len(prompts))
        ],
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "status": "ok",
        "promptsPath": str(prompts_path),
        "manifestPath": str(manifest_path),
        "platform": inferred_platform,
        "ratio": hint["ratio"],
        "count": len(prompts),
        "sceneIds": scene_ids,
        "durations": durations,
    }, ensure_ascii=False))


def merge_videos(output_dir: str, video_paths: list[str]):
    """Merge multiple video segments into one final video using PyAV (re-encode via H.264)."""
    if not video_paths:
        print(json.dumps({"status": "error", "error": "没有视频片段可合并"}))
        sys.exit(1)

    # 检查所有视频文件是否存在
    for vp in video_paths:
        if not Path(vp).exists():
            print(json.dumps({"status": "error", "error": f"视频文件不存在: {vp}"}))
            sys.exit(1)

    # 生成输出文件名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_base = Path(output_dir).resolve()
    output_base.mkdir(parents=True, exist_ok=True)
    output_path = output_base / f"whiteboard_{timestamp}.mp4"
    merge_mode = "pyav-reencode"

    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path:
        concat_list_path = output_base / f"concat_{timestamp}.txt"
        concat_lines = []
        for vp in video_paths:
            escaped = str(Path(vp).resolve()).replace("'", "'\\''")
            concat_lines.append(f"file '{escaped}'")
        concat_list_path.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
        concat_cmd = [
            ffmpeg_path,
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_list_path),
            "-c",
            "copy",
            str(output_path),
        ]
        result = subprocess.run(concat_cmd, text=True, capture_output=True)
        if result.returncode == 0 and output_path.exists() and output_path.stat().st_size > 0:
            output_size_mb = output_path.stat().st_size / (1024 * 1024)
            print(json.dumps({
                "status": "ok",
                "mergedVideo": str(output_path),
                "totalSegments": len(video_paths),
                "sizeMB": round(output_size_mb, 1),
                "mergeMode": "ffmpeg-concat-copy",
                "concatList": str(concat_list_path),
            }, ensure_ascii=False))
            return
        if output_path.exists():
            output_path.unlink()

    import av
    from fractions import Fraction

    try:
        # 从第一个片段获取编码参数
        first_input = av.open(video_paths[0], mode="r")
        in_stream = first_input.streams.video[0]
        width = in_stream.codec_context.width
        height = in_stream.codec_context.height
        fps = in_stream.average_rate
        first_input.close()

        # 创建输出容器
        time_base = Fraction(1, int(fps))

        output_container = av.open(str(output_path), mode="w")
        out_stream = output_container.add_stream("h264", rate=fps)
        out_stream.width = width
        out_stream.height = height
        out_stream.pix_fmt = "yuv420p"
        out_stream.time_base = time_base
        out_stream.options = {"crf": "18"}

        # 逐个读取输入片段，解码后重新编码写入输出
        # 使用帧计数器生成单调递增的 PTS，避免多段拼接时时间戳倒退
        frame_count = 0
        for vp in video_paths:
            input_container = av.open(vp, mode="r")
            for frame in input_container.decode(video=0):
                frame.pts = frame_count
                frame.time_base = time_base
                frame_count += 1
                packet = out_stream.encode(frame)
                if packet:
                    for p in packet:
                        output_container.mux(p)
            input_container.close()

        # flush
        packet = out_stream.encode(None)
        if packet:
            for p in packet:
                output_container.mux(p)
        output_container.close()
    except Exception as e:
        # 清理可能残留的输出文件
        if output_path.exists():
            output_path.unlink()
        print(json.dumps({"status": "error", "error": f"视频合并失败: {e}"}))
        sys.exit(1)

    output_size_mb = output_path.stat().st_size / (1024 * 1024)
    print(json.dumps({
        "status": "ok",
        "mergedVideo": str(output_path),
        "totalSegments": len(video_paths),
        "sizeMB": round(output_size_mb, 1),
        "mergeMode": merge_mode,
    }, ensure_ascii=False))




def add_audio_to_video(video_path: str, audio_path: str, output_dir: str) -> str:
    """
    使用 FFmpeg 将音频添加到视频
    
    Args:
        video_path: 视频文件路径
        audio_path: 音频文件路径（WAV）
        output_dir: 输出目录
    
    Returns:
        str: 最终视频路径
    """
    ffmpeg_path = shutil.which("ffmpeg")
    if not ffmpeg_path:
        raise Exception("ffmpeg not found")
    
    video_path = Path(video_path)
    audio_path = Path(audio_path)
    output_dir = Path(output_dir)
    
    if not video_path.exists():
        raise Exception(f"Video file not found: {video_path}")
    if not audio_path.exists():
        raise Exception(f"Audio file not found: {audio_path}")
    
    # 生成输出文件名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = output_dir / f"whiteboard_with_audio_{timestamp}.mp4"
    
    cmd = [
        ffmpeg_path,
        "-y",  # 覆盖输出文件
        "-hide_banner",
        "-loglevel", "error",
        "-i", str(video_path),
        "-i", str(audio_path),
        "-c:v", "copy",  # 视频流直接复制
        "-c:a", "aac",   # 音频编码为 AAC
        "-b:a", "128k",  # 音频比特率
        "-shortest",      # 以最短的流为准
        str(output_path)
    ]
    
    result = subprocess.run(cmd, text=True, capture_output=True)
    
    if result.returncode != 0:
        raise Exception(f"FFmpeg error: {result.stderr}")
    
    if not output_path.exists() or output_path.stat().st_size == 0:
        raise Exception("Output file is empty or not created")
    
    return str(output_path)


def merge_videos_with_audio(output_dir: str, video_paths: list[str], audio_path: str = None):
    """
    合并视频片段，可选添加音频
    
    Args:
        output_dir: 输出目录
        video_paths: 视频片段路径列表
        audio_path: 音频文件路径（可选）
    """
    if not video_paths:
        print(json.dumps({"status": "error", "error": "没有视频片段可合并"}))
        sys.exit(1)
    
    # 1. 合并视频片段
    merge_videos(output_dir, video_paths)
    
    # 2. 如果有音频，添加到视频
    if audio_path and Path(audio_path).exists():
        try:
            # 读取 merge_videos 的输出（从 stdout 中提取 mergedVideo 路径）
            # 由于 merge_videos 直接 print JSON，我们需要重新执行合并逻辑
            # 这里简化处理：直接调用 add_audio_to_video
            
            # 找到最新的合并视频文件
            output_dir_path = Path(output_dir)
            video_files = sorted(output_dir_path.glob("whiteboard_*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
            
            if not video_files:
                print(json.dumps({"status": "error", "error": "未找到合并后的视频文件"}))
                sys.exit(1)
            
            merged_video = video_files[0]
            
            # 添加音频
            final_video = add_audio_to_video(str(merged_video), audio_path, output_dir)
            
            output_size_mb = Path(final_video).stat().st_size / (1024 * 1024)
            print(json.dumps({
                "status": "ok",
                "mergedVideo": final_video,
                "videoOnly": str(merged_video),
                "audioPath": audio_path,
                "sizeMB": round(output_size_mb, 1),
                "hasAudio": True
            }, ensure_ascii=False))
            
        except Exception as e:
            print(json.dumps({"status": "error", "error": f"添加音频失败: {e}"}))
            sys.exit(1)

def main():
    if len(sys.argv) < 3:
        print("Usage:")
        print("  workflow_helper.py init-dirs <output-dir>")
        print("  workflow_helper.py gen-prompts <storyboard-json-path> [platform] [ratio]")
        print("  workflow_helper.py merge-videos <output-dir> <video1> <video2> ...")
        print("  workflow_helper.py merge-videos-with-audio <output-dir> <video1> <video2> ... --audio <audio.wav>")
        sys.exit(1)

    cmd = sys.argv[1]
    if cmd == "init-dirs":
        init_dirs(sys.argv[2])
    elif cmd == "gen-prompts":
        gen_prompts(
            sys.argv[2],
            sys.argv[3] if len(sys.argv) > 3 else "",
            sys.argv[4] if len(sys.argv) > 4 else "",
        )
    elif cmd == "merge-videos":
        if len(sys.argv) < 4:
            print("Error: merge-videos requires output-dir and at least one video path")
            sys.exit(1)
        merge_videos(sys.argv[2], sys.argv[3:])
    elif cmd == "merge-videos-with-audio":
        if len(sys.argv) < 4:
            print("Error: merge-videos-with-audio requires output-dir and at least one video path")
            sys.exit(1)
        # 解析参数：output-dir video1 video2 ... --audio audio.wav
        output_dir = sys.argv[2]
        video_paths = []
        audio_path = None
        i = 3
        while i < len(sys.argv):
            if sys.argv[i] == "--audio":
                if i + 1 < len(sys.argv):
                    audio_path = sys.argv[i + 1]
                    i += 2
                else:
                    print("Error: --audio requires a path")
                    sys.exit(1)
            else:
                video_paths.append(sys.argv[i])
                i += 1
        merge_videos_with_audio(output_dir, video_paths, audio_path)
    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)


if __name__ == "__main__":
    main()
