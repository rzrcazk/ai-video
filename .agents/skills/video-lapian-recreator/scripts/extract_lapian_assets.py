#!/usr/bin/env python3
import argparse
import json
import re
import subprocess
from pathlib import Path


TIMECODE_RE = re.compile(
    r"(?P<h>\d{1,2}):(?P<m>\d{2}):(?P<s>\d{2})(?P<ms>[,.]\d{1,3})?"
)


def parse_timecode(value):
    match = TIMECODE_RE.search(value)
    if not match:
        return None
    hours = int(match.group("h"))
    minutes = int(match.group("m"))
    seconds = int(match.group("s"))
    millis = match.group("ms") or ".0"
    millis = int(millis[1:].ljust(3, "0")[:3])
    return hours * 3600 + minutes * 60 + seconds + millis / 1000


def format_mmss(seconds):
    if seconds is None:
        return "??:??"
    rounded = int(round(seconds))
    return f"{rounded // 60:02d}:{rounded % 60:02d}"


def clean_subtitle_text(lines):
    text = " ".join(line.strip() for line in lines if line.strip())
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\{[^}]+\}", "", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_srt_or_vtt(content):
    blocks = re.split(r"\n\s*\n", content.strip())
    entries = []
    for block in blocks:
        lines = [line.strip("\ufeff ") for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        time_line_index = next((i for i, line in enumerate(lines) if "-->" in line), None)
        if time_line_index is None:
            continue
        time_line = lines[time_line_index]
        end = parse_timecode(time_line.split("-->", 1)[1])
        text = clean_subtitle_text(lines[time_line_index + 1 :])
        if text:
            entries.append((end, text))
    return entries


def parse_ass(content):
    entries = []
    for line in content.splitlines():
        if not line.startswith("Dialogue:"):
            continue
        parts = line.split(",", 9)
        if len(parts) < 10:
            continue
        end = parse_timecode(parts[2])
        text = clean_subtitle_text([parts[9].replace("\\N", " ")])
        if text:
            entries.append((end, text))
    return entries


def read_transcript(subtitle_path):
    if not subtitle_path:
        return []
    path = Path(subtitle_path)
    content = path.read_text(encoding="utf-8-sig", errors="replace")
    if path.suffix.lower() == ".ass":
        return parse_ass(content)
    return parse_srt_or_vtt(content)


def run_json(command):
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


def probe_video(video_path):
    if not video_path:
        return {
            "video": None,
            "duration_seconds": None,
            "width": None,
            "height": None,
            "frame_rate": None,
            "ffprobe_available": None,
        }
    path = Path(video_path)
    data = run_json(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration:stream=codec_type,width,height,r_frame_rate",
            "-of",
            "json",
            str(path),
        ]
    )
    video_stream = next(
        (stream for stream in data.get("streams", []) if stream.get("codec_type") == "video"),
        {},
    )
    duration = data.get("format", {}).get("duration")
    return {
        "video": str(path),
        "duration_seconds": float(duration) if duration else None,
        "width": video_stream.get("width"),
        "height": video_stream.get("height"),
        "frame_rate": video_stream.get("r_frame_rate"),
        "ffprobe_available": True,
    }


def write_transcript(entries, output_dir):
    transcript_path = output_dir / "transcript.txt"
    if entries:
        lines = [f"[{format_mmss(end)}] {text}" for end, text in entries]
        transcript_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    else:
        transcript_path.write_text("No subtitle transcript provided.\n", encoding="utf-8")


def extract_frames(video_path, output_dir, interval, duration):
    frames_dir = output_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    if not video_path or not duration:
        return []

    last_timestamp = max(0, duration - 0.25)
    timestamps = []
    current = 0
    while current <= last_timestamp:
        timestamps.append(current)
        current += interval
    if timestamps and last_timestamp - timestamps[-1] > 1:
        timestamps.append(last_timestamp)

    frames = []
    for seconds in timestamps:
        name = f"frame_{int(round(seconds)):06d}.png"
        target = frames_dir / name
        subprocess.run(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-ss",
                str(max(0, seconds)),
                "-i",
                str(video_path),
                "-frames:v",
                "1",
                str(target),
            ],
            check=True,
        )
        frames.append((seconds, target.relative_to(output_dir)))
    return frames


def write_frame_index(frames, output_dir):
    index_path = output_dir / "frame_index.md"
    if not frames:
        index_path.write_text("# Frame Index\n\nNo frames extracted.\n", encoding="utf-8")
        return
    lines = ["# Frame Index", ""]
    for seconds, relative_path in frames:
        lines.append(f"- [{format_mmss(seconds)}] `{relative_path}`")
    index_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(
        description="Prepare subtitle, video info, and representative frames for video lapian analysis."
    )
    parser.add_argument("--video", help="Path to the video file.")
    parser.add_argument("--subtitle", help="Path to .srt, .vtt, or simple .ass subtitle file.")
    parser.add_argument("--output", required=True, help="Directory for extracted lapian assets.")
    parser.add_argument("--interval", type=float, default=5, help="Seconds between coarse frames.")
    parser.add_argument("--no-frames", action="store_true", help="Skip ffmpeg frame extraction.")
    args = parser.parse_args()

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    entries = read_transcript(args.subtitle)
    write_transcript(entries, output_dir)

    info = probe_video(args.video)
    info["subtitle"] = str(Path(args.subtitle)) if args.subtitle else None
    (output_dir / "video_info.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    frames = []
    if not args.no_frames:
        frames = extract_frames(args.video, output_dir, args.interval, info["duration_seconds"])
    write_frame_index(frames, output_dir)


if __name__ == "__main__":
    main()
