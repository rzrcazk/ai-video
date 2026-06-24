#!/usr/bin/env python3
"""
任务0：选题编辑闸门。

默认行为：扫描今天及未来 raw_inputs，写 topic_selection/state.yaml 和报告，但不移动文件。
--dry-run：只打印和生成内存结果，不写任何文件。
--apply-archive：对明确 C 级且命中硬淘汰条件的素材执行归档移动。
"""

import argparse
import json
import re
import shutil
import subprocess
from datetime import date, datetime
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_INPUTS_DIR = PROJECT_ROOT / "raw_inputs"
TOPIC_SELECTION_DIR = PROJECT_ROOT / "topic_selection"
RULES_FILE = TOPIC_SELECTION_DIR / "rules.yaml"
STATE_FILE = TOPIC_SELECTION_DIR / "state.yaml"
REPORTS_DIR = PROJECT_ROOT / "reports" / "topic-selection"
VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv"}
SUBTITLE_SUFFIXES = {".srt", ".vtt", ".ass"}
DATE_DIR_RE = re.compile(r"^\d{4}-\d{2}(-\d{2})?$")


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def run_id():
    return datetime.now().strftime("%Y-%m-%d-%H%M%S")


def read_yaml(path):
    if not Path(path).exists():
        return {}
    try:
        import yaml
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except ImportError:
        res = subprocess.run([
            "ruby",
            "-e",
            "require 'yaml'; require 'json'; puts JSON.generate(YAML.load_file(ARGV[0]) || {})",
            str(path),
        ], check=True, capture_output=True, text=True)
        return json.loads(res.stdout or "{}")


def write_yaml(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    try:
        import yaml
        with open(path, "w", encoding="utf-8") as f:
            yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False)
    except ImportError:
        res = subprocess.run([
            "ruby",
            "-e",
            "require 'yaml'; require 'json'; puts JSON.parse(STDIN.read).to_yaml",
        ], input=json.dumps(data, ensure_ascii=False), check=True, capture_output=True, text=True)
        Path(path).write_text(res.stdout, encoding="utf-8")


def planned_date_for_dir(date_dir):
    return date_dir.name if len(date_dir.name) == 10 else f"{date_dir.name}-01"


def is_future_or_today(date_dir, start_date):
    planned = planned_date_for_dir(date_dir)
    return planned >= start_date


def date_dirs(start_date):
    if not RAW_INPUTS_DIR.exists():
        return []
    return [
        p for p in sorted(RAW_INPUTS_DIR.iterdir())
        if p.is_dir()
        and DATE_DIR_RE.match(p.name)
        and not p.name.startswith("_")
        and is_future_or_today(p, start_date)
    ]


def candidate_videos(date_dir):
    for item in sorted(date_dir.iterdir()):
        if item.name.startswith(".") or item.name.startswith("_"):
            continue
        if item.is_file() and item.suffix.lower() in VIDEO_SUFFIXES:
            yield item
            continue
        if not item.is_dir():
            continue
        for child in sorted(item.rglob("*")):
            if child.name.startswith(".") or any(part.startswith("_") for part in child.relative_to(item).parts):
                continue
            if child.is_file() and child.suffix.lower() in VIDEO_SUFFIXES:
                yield child


def subtitle_for(video_path):
    same_stem = video_path.with_suffix(".srt")
    if same_stem.exists():
        return same_stem
    stem_matches = [
        p for p in sorted(video_path.parent.iterdir())
        if p.is_file()
        and p.suffix.lower() in SUBTITLE_SUFFIXES
        and p.name.startswith(f"{video_path.stem}.")
    ]
    zh_matches = [
        p for p in stem_matches
        if any(token in p.name.lower() for token in (".字幕.ai-zh.", ".ai-zh.", ".zh."))
    ]
    if zh_matches:
        return sorted(zh_matches)[0]
    if len(stem_matches) == 1:
        return stem_matches[0]
    all_subtitles = [
        p for p in sorted(video_path.parent.iterdir())
        if p.is_file() and p.suffix.lower() in SUBTITLE_SUFFIXES
    ]
    return all_subtitles[0] if len(all_subtitles) == 1 else None


def topic_title(video_path):
    return video_path.stem


def planned_date_for_path(video_path):
    for parent in video_path.parents:
        if parent.parent == RAW_INPUTS_DIR and DATE_DIR_RE.match(parent.name):
            return planned_date_for_dir(parent)
    return ""


def category_hint(video_path):
    parts = video_path.relative_to(RAW_INPUTS_DIR).parts
    if len(parts) >= 3:
        raw = parts[1]
        if any(token in raw.lower() for token in ("ai", "人工智能", "大模型", "编程", "codex", "claude")):
            return "AI相关"
        if raw in ("科普类", "AI相关"):
            return raw
    text = " ".join(parts).lower()
    if any(token.lower() in text for token in ("ai", "claude", "codex", "大模型", "编程", "agent")):
        return "AI相关"
    return "科普类"


def read_subtitle_excerpt(path, limit_chars=5000):
    if not path or not Path(path).exists():
        return ""
    text_lines = []
    for line in Path(path).read_text(encoding="utf-8", errors="ignore").splitlines():
        stripped = line.strip()
        if not stripped or stripped.isdigit() or "-->" in stripped:
            continue
        text_lines.append(stripped)
        if sum(len(x) for x in text_lines) >= limit_chars:
            break
    return " ".join(text_lines)[:limit_chars]


def contains_any(text, keywords):
    lower = text.lower()
    return [kw for kw in keywords if kw.lower() in lower]


def score_material(material, rules, previous_topics):
    title = material["title"]
    category = material["category"]
    excerpt = material.get("subtitle_excerpt", "")
    text = f"{title}\n{excerpt}"

    popular_hits = contains_any(text, rules.get("popular_concepts", []))
    title_popular_hits = contains_any(title, rules.get("popular_concepts", []))
    hook_hits = contains_any(text, rules.get("boost_keywords", {}).get("hook", []))
    whiteboard_hits = contains_any(text, rules.get("boost_keywords", {}).get("whiteboard", []))
    ai_hits = contains_any(text, rules.get("boost_keywords", {}).get("ai", []))
    hard_groups = rules.get("hard_reject_keywords", {})
    hard_hits = {
        group: contains_any(text, words)
        for group, words in hard_groups.items()
    }
    all_hard_hits = [kw for words in hard_hits.values() for kw in words]

    hook = min(25, 8 + 4 * len(hook_hits) + (6 if popular_hits else 0) + (4 if "？" in title or "?" in title else 0))
    familiarity = min(20, 6 + (12 if popular_hits else 0) + (4 if any(x in title for x in ("为什么", "本质", "真相", "悖论")) else 0))
    whiteboard_fit = min(20, 8 + 3 * len(whiteboard_hits) + (5 if popular_hits else 0))
    if category == "AI相关":
        hook = min(25, hook + 5)
        familiarity = min(20, familiarity + 4)
        platform_fit = 15 if ai_hits else 12
    else:
        platform_fit = 15
    production_cost = 10

    deep_penalty = 0
    if hard_hits.get("exam"):
        deep_penalty += 22
    if hard_hits.get("deep_math"):
        deep_penalty += 18
    if hard_hits.get("weak_whiteboard"):
        deep_penalty += 6
    if popular_hits:
        deep_penalty = max(0, deep_penalty - 8)
    production_cost = max(0, production_cost - min(8, deep_penalty // 3))

    duplicate_hits = []
    normalized_title = normalize_topic(title)
    for old in previous_topics:
        if not old or old == normalized_title:
            continue
        if normalized_title and (normalized_title in old or old in normalized_title):
            duplicate_hits.append(old)
    freshness = 4 if duplicate_hits else 10

    score = hook + familiarity + whiteboard_fit + platform_fit + freshness + production_cost - deep_penalty
    score = max(0, min(100, score))
    if hard_hits.get("exam"):
        score = min(score, 45 if not title_popular_hits else 72)
    elif hard_hits.get("deep_math") and not title_popular_hits:
        score = min(score, 64)

    if not material.get("subtitle_path"):
        level = "D"
        status = "needs_review"
        reasons = ["缺少字幕，无法判断内容是否浅显易懂"]
    elif score >= 80:
        level = "A"
        status = "approved_for_production"
        reasons = ["传播潜力强，适合进入任务1生产"]
    elif score >= 65:
        level = "B"
        status = "candidate"
        reasons = ["可做但不自动生产，建议作为候补或人工复核"]
    else:
        level = "C"
        status = "rejected"
        reasons = ["综合评分偏低，不适合第一批自动生产"]

    hard_reject = False
    if level == "C" and all_hard_hits and not popular_hits:
        hard_reject = True
        reasons.append("命中硬淘汰词且不属于大众熟悉概念")
    if hard_hits.get("exam"):
        reasons.append(f"考试/解题倾向: {', '.join(hard_hits['exam'])}")
    if hard_hits.get("deep_math"):
        reasons.append(f"深数学/推导倾向: {', '.join(hard_hits['deep_math'])}")
    if popular_hits:
        reasons.append(f"大众熟悉概念加分: {', '.join(popular_hits)}")
    if hook_hits:
        reasons.append(f"传播钩子: {', '.join(hook_hits[:5])}")
    if duplicate_hits:
        reasons.append("可能与历史选题重复")

    return {
        "score": score,
        "level": level,
        "status": status,
        "hard_reject": hard_reject,
        "score_breakdown": {
            "hook": hook,
            "familiarity": familiarity,
            "whiteboard_fit": whiteboard_fit,
            "platform_fit": platform_fit,
            "freshness": freshness,
            "production_cost": production_cost,
            "penalty": deep_penalty,
        },
        "signals": {
            "popular_concepts": popular_hits,
            "hook_keywords": hook_hits[:8],
            "whiteboard_keywords": whiteboard_hits[:8],
            "hard_keywords": hard_hits,
        },
        "reasons": reasons,
    }


def normalize_topic(title):
    text = re.sub(r"[【】\[\]（）()：:？！!？,.，。\s_-]+", "", title.lower())
    for token in ("漫士科普", "漫士", "揭秘", "科普"):
        text = text.replace(token.lower(), "")
    return text[:32]


def material_key(video_path):
    return str(video_path.resolve())


def target_platforms_for(category, rules):
    defaults = rules.get("platform_defaults", {})
    return list((defaults.get(category) or defaults.get("default") or {}).get("platforms") or ["douyin", "bilibili"])


def discover_materials(start_date):
    materials = []
    for date_dir in date_dirs(start_date):
        planned_date = planned_date_for_dir(date_dir)
        for video_path in candidate_videos(date_dir):
            srt = subtitle_for(video_path)
            materials.append({
                "key": material_key(video_path),
                "source_path": str(video_path.resolve()),
                "subtitle_path": str(srt.resolve()) if srt else "",
                "planned_date": planned_date,
                "title": topic_title(video_path),
                "category": category_hint(video_path),
                "subtitle_excerpt": read_subtitle_excerpt(srt),
            })
    return materials


def previous_approved_topics(state):
    topics = []
    for item in (state.get("materials") or {}).values():
        if item.get("status") == "approved_for_production":
            topics.append(normalize_topic(item.get("title", "")))
    return topics[-20:]


def archive_material(material, result):
    source = Path(material["source_path"])
    subtitle = Path(material["subtitle_path"]) if material.get("subtitle_path") else None
    reason = "hard-reject"
    if result["signals"]["hard_keywords"].get("exam"):
        reason = "exam-or-problem-solving"
    elif result["signals"]["hard_keywords"].get("deep_math"):
        reason = "too-deep"
    dest_dir = RAW_INPUTS_DIR / "_rejected" / material["planned_date"] / reason / material["title"]
    dest_dir.mkdir(parents=True, exist_ok=True)

    moved = []
    if source.parent.parent != RAW_INPUTS_DIR:
        src_dir = source.parent
        target_dir = dest_dir
        if target_dir.exists() and any(target_dir.iterdir()):
            target_dir = dest_dir.with_name(f"{dest_dir.name}-{datetime.now().strftime('%H%M%S')}")
        shutil.move(str(src_dir), str(target_dir))
        moved.append({"from": str(src_dir), "to": str(target_dir)})
        note_dir = target_dir
    else:
        target_video = dest_dir / source.name
        shutil.move(str(source), str(target_video))
        moved.append({"from": str(source), "to": str(target_video)})
        if subtitle and subtitle.exists():
            target_subtitle = dest_dir / subtitle.name
            shutil.move(str(subtitle), str(target_subtitle))
            moved.append({"from": str(subtitle), "to": str(target_subtitle)})
        note_dir = dest_dir

    note = note_dir / "选题淘汰说明.md"
    note.write_text(
        "# 选题淘汰说明\n\n"
        f"- 判断时间：{now_str()}\n"
        f"- 原计划日期：{material['planned_date']}\n"
        f"- 选题：{material['title']}\n"
        f"- 等级：{result['level']}\n"
        f"- 分数：{result['score']}\n"
        f"- 原因：{'；'.join(result['reasons'])}\n"
        f"- 移动记录：{json.dumps(moved, ensure_ascii=False)}\n",
        encoding="utf-8",
    )
    return moved


def build_report(results, report_path):
    counts = {}
    for item in results:
        counts[item["level"]] = counts.get(item["level"], 0) + 1
    lines = [
        "# 任务0选题编辑报告",
        "",
        f"- 生成时间：{now_str()}",
        f"- 素材数：{len(results)}",
        f"- 分级统计：{', '.join(f'{k}={counts[k]}' for k in sorted(counts)) or '无'}",
        "",
        "## 建议提前",
    ]
    for item in results:
        if item["level"] == "A":
            lines.append(f"- {item['planned_date']}｜{item['title']}｜{item['score']} 分｜{'; '.join(item['reasons'][:3])}")
    lines += ["", "## 候补/后移", ""]
    for item in results:
        if item["level"] == "B":
            lines.append(f"- {item['planned_date']}｜{item['title']}｜{item['score']} 分｜{'; '.join(item['reasons'][:3])}")
    lines += ["", "## 建议归档", ""]
    for item in results:
        if item["level"] == "C":
            marker = "可自动归档" if item.get("hard_reject") else "仅建议"
            lines.append(f"- {item['planned_date']}｜{item['title']}｜{item['score']} 分｜{marker}｜{'; '.join(item['reasons'][:4])}")
    lines += ["", "## 需要人工复核", ""]
    for item in results:
        if item["level"] == "D":
            lines.append(f"- {item['planned_date']}｜{item['title']}｜{'; '.join(item['reasons'])}")
    lines += ["", "## 全量明细", ""]
    for item in results:
        lines.append(
            f"- [{item['level']}] {item['planned_date']}｜{item['category']}｜{item['title']}｜"
            f"{item['score']} 分｜status={item['status']}｜{item['source_path']}"
        )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args():
    parser = argparse.ArgumentParser(description="任务0：选题编辑闸门")
    parser.add_argument("--dry-run", action="store_true", help="只打印结果，不写 state/report，不移动文件")
    parser.add_argument("--apply-archive", action="store_true", help="归档明确 C 级且命中硬淘汰条件的素材")
    parser.add_argument("--start-date", default=date.today().strftime("%Y-%m-%d"), help="扫描起始日期，默认今天")
    return parser.parse_args()


def main():
    args = parse_args()
    rules = read_yaml(RULES_FILE)
    old_state = read_yaml(STATE_FILE)
    previous_topics = previous_approved_topics(old_state)
    materials = discover_materials(args.start_date)
    results = []
    new_materials = {}

    for material in materials:
        result = score_material(material, rules, previous_topics)
        material.update(result)
        material["target_platforms"] = target_platforms_for(material["category"], rules)
        material["updated_at"] = now_str()
        material["archived"] = False
        material["archive_moves"] = []
        if args.apply_archive and result["hard_reject"] and result["level"] == "C":
            material["archive_moves"] = archive_material(material, result)
            material["archived"] = True
            material["status"] = "archived_rejected"
        results.append(material)
        new_materials[material["key"]] = {k: v for k, v in material.items() if k != "subtitle_excerpt"}

    state = {
        "version": 1,
        "updated_at": now_str(),
        "strategy": rules.get("strategy", "爆款优先"),
        "materials": new_materials,
    }
    report_path = REPORTS_DIR / f"{run_id()}.md"

    if args.dry_run:
        print(f"[Dry-run] 扫描素材: {len(results)}")
        for item in results:
            print(f"- [{item['level']}] {item['planned_date']} {item['title']} {item['score']} status={item['status']}")
        return

    write_yaml(STATE_FILE, state)
    build_report(results, report_path)
    print(f"选题扫描完成：{len(results)} 个素材")
    print(f"STATE={STATE_FILE}")
    print(f"REPORT={report_path}")


if __name__ == "__main__":
    main()
