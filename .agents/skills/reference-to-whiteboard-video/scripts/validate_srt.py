#!/usr/bin/env python3
import argparse
import json
import re
import sys
from pathlib import Path


TIMECODE_RE = re.compile(
    r"(?P<h>\d{2}):(?P<m>\d{2}):(?P<s>\d{2}),(?P<ms>\d{3})"
)


def parse_timecode(value):
    match = TIMECODE_RE.search(value)
    if not match:
        raise ValueError(f"invalid timecode: {value}")
    return (
        int(match.group("h")) * 3600000
        + int(match.group("m")) * 60000
        + int(match.group("s")) * 1000
        + int(match.group("ms"))
    )


def parse_srt(path):
    content = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    blocks = re.split(r"\n\s*\n", content.strip())
    cues = []
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        time_index = next((i for i, line in enumerate(lines) if "-->" in line), None)
        if time_index is None:
            continue
        start_raw, end_raw = [part.strip() for part in lines[time_index].split("-->", 1)]
        text = " ".join(lines[time_index + 1 :]).strip()
        cues.append(
            {
                "index": len(cues) + 1,
                "startMs": parse_timecode(start_raw),
                "endMs": parse_timecode(end_raw),
                "text": text,
            }
        )
    return cues


def count_reading_chars(text):
    return len(re.sub(r"[\s，。！？、,.!?：:；;“”\"'（）()《》<>-]", "", text))


def validate(cues, max_cue_ms, max_chars, max_cps, min_cue_ms):
    issues = []
    if not cues:
        issues.append("empty-srt: no cues found")
        return issues

    previous_end = None
    for cue in cues:
        if cue["endMs"] <= cue["startMs"]:
            issues.append(f"cue-{cue['index']}: non-positive duration")
        duration_ms = cue["endMs"] - cue["startMs"]
        if previous_end is not None and cue["startMs"] < previous_end:
            issues.append(f"cue-{cue['index']}: overlap with previous cue")
        if 0 < duration_ms < min_cue_ms:
            issues.append(f"cue-{cue['index']}: duration below {min_cue_ms}ms")
        if duration_ms > max_cue_ms:
            issues.append(f"cue-{cue['index']}: duration exceeds {max_cue_ms}ms")
        if len(cue["text"]) > max_chars:
            issues.append(f"cue-{cue['index']}: text exceeds {max_chars} chars")
        if duration_ms > 0:
            cps = count_reading_chars(cue["text"]) / (duration_ms / 1000)
            if cps > max_cps:
                issues.append(
                    f"cue-{cue['index']}: reading density {cps:.1f} chars/s exceeds {max_cps:g}"
                )
        previous_end = cue["endMs"]
    return issues


def main():
    parser = argparse.ArgumentParser(description="Validate rewritten SRT timing for whiteboard video.")
    parser.add_argument("srt", help="Path to SRT file.")
    parser.add_argument("--max-cue-ms", type=int, default=3500)
    parser.add_argument("--min-cue-ms", type=int, default=1200)
    parser.add_argument("--max-chars", type=int, default=48)
    parser.add_argument("--max-cps", type=float, default=8.0)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    try:
        cues = parse_srt(args.srt)
        issues = validate(cues, args.max_cue_ms, args.max_chars, args.max_cps, args.min_cue_ms)
        duration = cues[-1]["endMs"] if cues else 0
        result = {
            "valid": not issues,
            "cueCount": len(cues),
            "durationMs": duration,
            "issues": issues,
        }
    except Exception as exc:
        result = {
            "valid": False,
            "cueCount": 0,
            "durationMs": 0,
            "issues": [str(exc)],
        }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        status = "OK" if result["valid"] else "INVALID"
        print(f"{status}: {result['cueCount']} cues, {result['durationMs']}ms")
        for issue in result["issues"]:
            print(f"- {issue}")

    return 0 if result["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
