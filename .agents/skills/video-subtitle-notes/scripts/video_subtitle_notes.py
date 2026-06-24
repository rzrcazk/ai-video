#!/usr/bin/env python3
"""Helpers for the video-subtitle-notes skill."""

from __future__ import annotations

import argparse
import html
import re
import shutil
import subprocess
import sys
from pathlib import Path

TIMESTAMP_RE = re.compile(
    r"(?P<h>\d{1,2}:)?(?P<m>\d{1,2}):(?P<s>\d{2})(?P<ms>[,.]\d{1,3})?"
)
PLACEHOLDER_RE = re.compile(r"Screenshot-\[(?P<m>\d+):(?P<s>[0-5]\d)\]")
TAG_RE = re.compile(r"<[^>]+>")
ASS_PREFIX_RE = re.compile(r"^Dialogue:\s*[^,]*,(?P<start>[^,]+),(?P<end>[^,]+),(?:[^,]*,){6}(?P<text>.*)$")


def timestamp_to_seconds(value: str) -> float:
    match = TIMESTAMP_RE.search(value.strip())
    if not match:
        raise ValueError(f"Invalid timestamp: {value}")
    hours_part = match.group("h")
    hours = int(hours_part[:-1]) if hours_part else 0
    minutes = int(match.group("m"))
    seconds = int(match.group("s"))
    ms_part = match.group("ms") or ""
    millis = int(ms_part[1:].ljust(3, "0")) if ms_part else 0
    return hours * 3600 + minutes * 60 + seconds + millis / 1000


def seconds_to_mmss(seconds: float) -> str:
    whole = max(0, int(round(seconds)))
    return f"{whole // 60:02d}:{whole % 60:02d}"


def clean_text(text: str) -> str:
    text = text.replace("\\N", " ").replace("\\n", " ")
    text = TAG_RE.sub("", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def parse_srt_vtt(content: str) -> list[tuple[float, str]]:
    cues: list[tuple[float, str]] = []
    blocks = re.split(r"\n\s*\n", content.replace("\ufeff", "").strip())
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines or lines[0].upper().startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
            continue
        time_index = next((i for i, line in enumerate(lines) if "-->" in line), None)
        if time_index is None:
            continue
        end_raw = lines[time_index].split("-->", 1)[1].strip().split()[0]
        text = clean_text(" ".join(lines[time_index + 1 :]))
        if text:
            cues.append((timestamp_to_seconds(end_raw), text))
    return cues


def parse_ass(content: str) -> list[tuple[float, str]]:
    cues: list[tuple[float, str]] = []
    for line in content.splitlines():
        match = ASS_PREFIX_RE.match(line.strip())
        if not match:
            continue
        text = clean_text(match.group("text"))
        if text:
            cues.append((timestamp_to_seconds(match.group("end")), text))
    return cues


def parse_subtitle(path: Path) -> list[tuple[float, str]]:
    content = path.read_text(encoding="utf-8-sig", errors="replace")
    suffix = path.suffix.lower()
    if suffix == ".ass" or "[Events]" in content and "Dialogue:" in content:
        cues = parse_ass(content)
    else:
        cues = parse_srt_vtt(content)
    if not cues:
        raise SystemExit(f"No subtitle cues found in {path}")
    return cues


def command_transcript(args: argparse.Namespace) -> None:
    cues = parse_subtitle(Path(args.subtitle))
    output = "\n".join(f"[{seconds_to_mmss(end)}] {text}" for end, text in cues) + "\n"
    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
    else:
        sys.stdout.write(output)


def run_ffmpeg(video: Path, second: int, image_path: Path) -> None:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg not found in PATH")
    image_path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-ss",
        str(second),
        "-i",
        str(video),
        "-frames:v",
        "1",
        "-q:v",
        "2",
        str(image_path),
    ]
    subprocess.run(command, check=True)


def replace_placeholders(markdown: str, video: Path, output: Path, image_dir: Path) -> str:
    cache: dict[str, Path] = {}

    def replace(match: re.Match[str]) -> str:
        label = f"{match.group('m')}:{match.group('s')}"
        total_seconds = int(match.group("m")) * 60 + int(match.group("s"))
        if label not in cache:
            safe_label = label.replace(":", "-")
            image_path = image_dir / f"screenshot-{safe_label}.png"
            run_ffmpeg(video, total_seconds, image_path)
            cache[label] = image_path
        link_path = cache[label]
        try:
            link = link_path.relative_to(output.parent)
        except ValueError:
            link = link_path
        return f"![Screenshot {label}]({link.as_posix()})"

    return PLACEHOLDER_RE.sub(replace, markdown)


def command_screenshots(args: argparse.Namespace) -> None:
    video = Path(args.video).expanduser().resolve()
    markdown_path = Path(args.markdown).expanduser().resolve()
    output = Path(args.output).expanduser().resolve() if args.output else markdown_path
    image_dir = (
        Path(args.image_dir).expanduser().resolve()
        if args.image_dir
        else output.parent / f"{output.stem}_images"
    )
    markdown = markdown_path.read_text(encoding="utf-8")
    final = replace_placeholders(markdown, video, output, image_dir)
    output.write_text(final, encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Prepare transcripts and ffmpeg screenshots for Markdown notes.")
    subparsers = parser.add_subparsers(required=True)

    transcript = subparsers.add_parser("transcript", help="Convert subtitles to timestamped transcript lines.")
    transcript.add_argument("subtitle")
    transcript.add_argument("--output", "-o")
    transcript.set_defaults(func=command_transcript)

    screenshots = subparsers.add_parser("screenshots", help="Replace Screenshot-[mm:ss] placeholders with local images.")
    screenshots.add_argument("--video", required=True)
    screenshots.add_argument("--markdown", required=True)
    screenshots.add_argument("--output", "-o")
    screenshots.add_argument("--image-dir")
    screenshots.set_defaults(func=command_screenshots)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
