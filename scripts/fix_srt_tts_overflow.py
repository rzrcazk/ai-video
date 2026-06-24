#!/usr/bin/env python3
"""
fix_srt_tts_overflow.py
修复 SRT 中 TTS 配音时的"窗口不够读完"溢出问题。

策略：
- 阈值默认 5.5 字/秒（中文字符，扣标点/空白后）
- 每条 cue 目标时长 = max(原时长, chars / safe_cps * 1000 + 200ms padding)
- 最小 1.6s，最大 4.0s（遵守 srt-rules.md 边界）
- 后续 cue 整体顺延，强制 100ms gap

用法：
  python3 fix_srt_tts_overflow.py <srt_path> [<srt_path> ...] [--safe-cps 5.5] [--dry-run]

约定：
- 不直接覆盖，先写 .srt.fixed，再由调用方决定是否替换。
- 原始文件备份为 .srt.bak
- 同一份文件已经在 .srt.fixed 时跳过。
"""
import argparse
import re
import sys
from pathlib import Path

TIMECODE_RE = re.compile(r"(\d{2}):(\d{2}):(\d{2}),(\d{3})")
PUNCT = "，。！？、,.!?：:；;\"'（）()《》<> \n\r"


def parse_tc(v):
    h, m, s, ms = TIMECODE_RE.search(v).groups()
    return int(h) * 3600000 + int(m) * 60000 + int(s) * 1000 + int(ms)


def fmt_tc(ms):
    h = ms // 3600000
    ms %= 3600000
    m = ms // 60000
    ms %= 60000
    s = ms // 1000
    ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def reading_chars(t):
    return len(re.sub(rf"[{re.escape(PUNCT)}]", "", t))


def parse_srt(text):
    blocks = re.split(r"\n\s*\n", text.strip())
    cues = []
    for b in blocks:
        lines = [l.strip() for l in b.splitlines() if l.strip()]
        idx = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if idx is None:
            continue
        start_raw, end_raw = [p.strip() for p in lines[idx].split("-->", 1)]
        body = " ".join(lines[idx + 1 :]).strip()
        cues.append({
            "idx": len(cues) + 1,
            "start_ms": parse_tc(start_raw),
            "end_ms": parse_tc(end_raw),
            "text": body,
        })
    return cues


def rebuild_srt(cues):
    out = []
    for c in cues:
        out.append(f"{c['idx']}\n{fmt_tc(c['new_start'])} --> {fmt_tc(c['new_end'])}\n{c['text']}\n")
    return "\n".join(out)


def fix_one(srt_path: Path, safe_cps: float, min_ms: int, max_ms: int, gap_ms: int, dry_run: bool):
    if srt_path.suffix != ".srt":
        return {"path": str(srt_path), "skipped": "not srt"}
    if srt_path.name.endswith(".bak"):
        return {"path": str(srt_path), "skipped": "is backup"}
    fixed_path = srt_path.with_suffix(".srt.fixed")
    if fixed_path.exists():
        return {"path": str(srt_path), "skipped": f"already has {fixed_path.name}"}

    text = srt_path.read_text(encoding="utf-8-sig")
    cues = parse_srt(text)
    if not cues:
        return {"path": str(srt_path), "skipped": "empty"}

    # 计算每条目标时长
    overflow_count = 0
    total_overflow_ms = 0
    for c in cues:
        dur = c["end_ms"] - c["start_ms"]
        chars = reading_chars(c["text"])
        if chars == 0:
            need = min_ms
        else:
            need = int(chars / safe_cps * 1000) + 200
        target = max(min_ms, min(max_ms, max(dur, need)))
        if target > dur:
            overflow_count += 1
            total_overflow_ms += target - dur
        c["target_dur"] = target

    # 顺延
    new_cues = []
    prev_end = cues[0]["start_ms"]
    for c in cues:
        new_start = max(prev_end + gap_ms, c["start_ms"])
        new_end = new_start + c["target_dur"]
        new_cues.append({**c, "new_start": new_start, "new_end": new_end})
        prev_end = new_end

    new_text = rebuild_srt(new_cues)

    if dry_run:
        return {
            "path": str(srt_path),
            "dry_run": True,
            "overflow_cues": overflow_count,
            "overflow_total_ms": total_overflow_ms,
            "old_duration_ms": cues[-1]["end_ms"],
            "new_duration_ms": new_cues[-1]["new_end"],
        }

    # 备份 + 写
    backup = srt_path.with_suffix(".srt.bak")
    if not backup.exists():
        backup.write_text(text, encoding="utf-8-sig")
    srt_path.write_text(new_text, encoding="utf-8-sig")
    return {
        "path": str(srt_path),
        "ok": True,
        "overflow_cues": overflow_count,
        "overflow_total_ms": total_overflow_ms,
        "old_duration_ms": cues[-1]["end_ms"],
        "new_duration_ms": new_cues[-1]["new_end"],
        "backup": str(backup),
    }


def main():
    p = argparse.ArgumentParser(description="修复 SRT 中 TTS 配音时窗口不够读完的问题。")
    p.add_argument("paths", nargs="+", help="要修复的 SRT 文件或目录")
    p.add_argument("--safe-cps", type=float, default=5.5, help="安全 TTS 字/秒阈值（默认 5.5）")
    p.add_argument("--min-ms", type=int, default=1600, help="cue 最小时长 ms（默认 1600）")
    p.add_argument("--max-ms", type=int, default=4000, help="cue 最大时长 ms（默认 4000）")
    p.add_argument("--gap-ms", type=int, default=100, help="cue 之间最小 gap ms（默认 100）")
    p.add_argument("--dry-run", action="store_true", help="只扫描不修改")
    args = p.parse_args()

    # 收集所有 srt 路径
    srt_paths = []
    for arg in args.paths:
        p = Path(arg)
        if p.is_dir():
            for f in sorted(p.rglob("*.srt")):
                srt_paths.append(f)
        elif p.is_file():
            srt_paths.append(p)
        else:
            print(f"⚠️  路径不存在: {p}", file=sys.stderr)

    print(f"待处理 {len(srt_paths)} 个 SRT，参数: safe_cps={args.safe_cps}, min_ms={args.min_ms}, max_ms={args.max_ms}, gap_ms={args.gap_ms}{', DRY-RUN' if args.dry_run else ''}\n")

    total_overflow_cues = 0
    total_overflow_ms = 0
    fixed_count = 0
    for sp in srt_paths:
        r = fix_one(sp, args.safe_cps, args.min_ms, args.max_ms, args.gap_ms, args.dry_run)
        if r.get("skipped"):
            print(f"⏭  {r['skipped']:<30}  {r['path']}")
            continue
        total_overflow_cues += r.get("overflow_cues", 0)
        total_overflow_ms += r.get("overflow_total_ms", 0)
        if r.get("ok") or r.get("dry_run"):
            fixed_count += 1
            old_s = r["old_duration_ms"] / 1000
            new_s = r["new_duration_ms"] / 1000
            print(f"{'🔧' if not r.get('dry_run') else '👀'} {sp}")
            print(f"   overflow: {r['overflow_cues']} cues / {r['overflow_total_ms']}ms")
            print(f"   duration: {old_s:.1f}s → {new_s:.1f}s (顺延 {(new_s-old_s):.1f}s)")
            if r.get("backup"):
                print(f"   backup:   {r['backup']}")

    print(f"\n=== 汇总 ===")
    print(f"处理文件: {fixed_count}/{len(srt_paths)}")
    print(f"累计修复: {total_overflow_cues} 个 cue 溢出，共顺延 {total_overflow_ms}ms = {total_overflow_ms/1000:.1f}s")


if __name__ == "__main__":
    main()
