#!/usr/bin/env python3
"""
Whiteboard image provider dispatcher.

Providers:
  - jimeng: local Jimeng API service, via the existing jimeng-api skill script.
  - openai: OpenAI Images API.

The final line always starts with "__RESULTS__" followed by JSON for callers that
need stable machine-readable output. Real generation failures fail fast; there is
no mock fallback in this script.
"""

import argparse
import asyncio
import base64
import importlib.util
import json
import os
import re
import shutil
import struct
import sys
import time
from html import escape
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prompt_template import build_whiteboard_prompt_prefix


SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
DEFAULT_JIMENG_SCRIPT = Path("/Users/yanjuan/.codex/skills/jimeng-api/scripts/generate_image.py")
DEFAULT_JIMENG_API_URL = "http://localhost:5100"
DEFAULT_OPENAI_MODEL = "gpt-image-2"
DEFAULT_REVIEW_MODE = "manual-on-uncertain"
DEFAULT_SEMANTIC_REVIEW = "note"
DEFAULT_CONCURRENCY = 3
ASPECT_RATIO_TOLERANCE = 0.05

RATIO_TO_OPENAI_SIZE = {
    "1:1": "1024x1024",
    "16:9": "1536x1024",
    "9:16": "1024x1536",
    "3:4": "1024x1536",
    "4:3": "1536x1024",
}

RATIO_VALUES = {
    "1:1": 1.0,
    "16:9": 16 / 9,
    "9:16": 9 / 16,
    "3:4": 3 / 4,
    "4:3": 4 / 3,
    "3:2": 3 / 2,
    "2:3": 2 / 3,
    "21:9": 21 / 9,
}


class ProviderError(Exception):
    pass


def load_dotenv():
    env_path = SKILL_DIR / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and value and key not in os.environ:
            os.environ[key] = value


def parse_prompts(prompt_arg):
    try:
        parsed = json.loads(prompt_arg)
        if isinstance(parsed, list) and parsed and all(isinstance(item, str) for item in parsed):
            return parsed
    except (json.JSONDecodeError, ValueError):
        pass
    return [prompt_arg]


def parse_scene_ids(scene_ids_arg, total):
    if not scene_ids_arg:
        return [f"scene_{i + 1:03d}" for i in range(total)]
    try:
        parsed = json.loads(scene_ids_arg)
        if isinstance(parsed, list) and len(parsed) == total:
            return [str(item) for item in parsed]
    except (json.JSONDecodeError, ValueError):
        pass
    raise ProviderError("--scene-ids must be a JSON array with the same length as prompts")


def parse_excludes(value):
    if not value:
        return []
    try:
        parsed = json.loads(value)
        if isinstance(parsed, list):
            return [str(item).strip() for item in parsed if str(item).strip()]
    except (json.JSONDecodeError, ValueError):
        pass
    return [item.strip() for item in value.split(",") if item.strip()]


def safe_slug(value):
    slug = re.sub(r"[^A-Za-z0-9_.-]+", "_", value.strip())
    return slug.strip("_") or "scene"


def final_path_for(output_dir, scene_id, provider):
    return Path(output_dir) / f"{safe_slug(scene_id)}_{provider}.png"


def read_png_size(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", data[16:24])


def read_jpeg_size(data):
    if data[:2] != b"\xff\xd8":
        return None
    i = 2
    while i < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        i += 2
        if marker in (0xD8, 0xD9):
            continue
        if i + 2 > len(data):
            return None
        length = struct.unpack(">H", data[i:i + 2])[0]
        if marker in range(0xC0, 0xC4):
            if i + 7 > len(data):
                return None
            height, width = struct.unpack(">HH", data[i + 3:i + 7])
            return width, height
        i += length
    return None


def image_size(path):
    data = Path(path).read_bytes()
    return read_png_size(data) or read_jpeg_size(data)


def try_pillow_review(path):
    try:
        from PIL import Image, ImageStat
    except Exception:
        return None

    try:
        with Image.open(path) as image:
            image = image.convert("RGB")
            stat = ImageStat.Stat(image.resize((64, 64)))
            extrema = image.getextrema()
            variance = sum(stat.var) / len(stat.var)
            color_span = sum((hi - lo) for lo, hi in extrema) / len(extrema)
            return {
                "width": image.width,
                "height": image.height,
                "variance": variance,
                "colorSpan": color_span,
            }
    except Exception:
        return None


def review_image(path, ratio, prompt, semantic_review=DEFAULT_SEMANTIC_REVIEW):
    checks = []
    status = "pass"
    reasons = []

    p = Path(path)
    if not p.exists():
        return {"status": "fail", "reasons": ["file_missing"], "checks": checks}
    if p.stat().st_size < 4096:
        return {"status": "fail", "reasons": ["file_too_small"], "checks": checks}

    size = image_size(p)
    pillow_info = try_pillow_review(p)
    if pillow_info:
        width = pillow_info["width"]
        height = pillow_info["height"]
        checks.append({k: pillow_info[k] for k in ("width", "height", "variance", "colorSpan")})
        if pillow_info["variance"] < 8 or pillow_info["colorSpan"] < 12:
            status = "fail"
            reasons.append("blank_or_nearly_flat_image")
    elif size:
        width, height = size
        checks.append({"width": width, "height": height})
        status = "uncertain"
        reasons.append("pillow_unavailable_for_blank_image_check")
    else:
        return {"status": "fail", "reasons": ["unknown_or_unsupported_image_format"], "checks": checks}

    expected = RATIO_VALUES.get(ratio)
    if expected:
        actual = width / height
        delta = abs(actual - expected) / expected
        checks.append({"expectedRatio": ratio, "actualRatio": round(actual, 4), "ratioDelta": round(delta, 4)})
        if delta > ASPECT_RATIO_TOLERANCE:
            status = "fail"
            reasons.append("wrong_aspect_ratio")

    if len(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", prompt)) < 8:
        if status != "fail":
            status = "uncertain"
        reasons.append("prompt_too_sparse_for_semantic_check")

    semantic_terms = re.findall(r"[\u4e00-\u9fff]{2,}|[A-Za-z][A-Za-z0-9_-]{2,}", prompt)
    if semantic_terms:
        checks.append({
            "semanticCheck": "not_vision_verified",
            "semanticReviewMode": semantic_review,
            "sampleTerms": semantic_terms[:12],
        })
        if semantic_review == "uncertain" and status == "pass":
            status = "uncertain"
            reasons.append("semantic_match_requires_human_or_vision_review")

    return {"status": status, "reasons": reasons, "checks": checks}


def write_review_artifacts(output_dir, review_items):
    review_dir = Path(output_dir) / "review"
    review_dir.mkdir(parents=True, exist_ok=True)

    review_json = Path(output_dir) / "image-review.json"
    summary = {
        "createdAt": time.strftime("%Y-%m-%d %H:%M:%S"),
        "overallStatus": "pass",
        "items": review_items,
    }
    statuses = {item["review"]["status"] for item in review_items}
    if "fail" in statuses:
        summary["overallStatus"] = "fail"
    elif "uncertain" in statuses:
        summary["overallStatus"] = "uncertain"
    review_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    review_ratio = (review_items[0].get("ratio") if review_items else "9:16") or "9:16"
    aspect_css = review_ratio.replace(":", " / ") if ":" in review_ratio else "9 / 16"
    cards = []
    for item in review_items:
        img = Path(item["path"]).resolve()
        scene_id = escape(str(item["sceneId"]))
        provider = escape(str(item["provider"]))
        model = escape(str(item.get("model") or ""))
        prompt = escape(str(item["prompt"]))
        reasons = escape(", ".join(item["review"].get("reasons") or ["ok"]))
        img_path = escape(str(img))
        cards.append(f"""
        <article>
          <img src="{img.as_uri()}" alt="{scene_id}">
          <h2>{scene_id} · {escape(str(item['review']['status']))}</h2>
          <p><b>provider</b>: {provider} · <b>model</b>: {model}</p>
          <p><b>path</b>: {img_path}</p>
          <pre>{prompt}</pre>
          <p>{reasons}</p>
        </article>
        """)

    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>Image Review</title>
  <style>
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: #f6f7f9; color: #111827; }}
    header {{ padding: 24px 32px; background: #ffffff; border-bottom: 1px solid #e5e7eb; }}
    main {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 16px; padding: 20px; }}
    article {{ background: #ffffff; border: 1px solid #e5e7eb; border-radius: 8px; padding: 12px; }}
    img {{ width: 100%; aspect-ratio: {aspect_css}; object-fit: contain; background: #ffffff; border: 1px solid #e5e7eb; }}
    h1 {{ margin: 0; font-size: 22px; }}
    h2 {{ margin: 10px 0 6px; font-size: 15px; }}
    p {{ margin: 6px 0; font-size: 12px; line-height: 1.45; overflow-wrap: anywhere; }}
    pre {{ white-space: pre-wrap; overflow-wrap: anywhere; font-size: 11px; background: #f3f4f6; padding: 8px; border-radius: 6px; }}
  </style>
</head>
<body>
  <header>
    <h1>Image Review · {summary['overallStatus']}</h1>
    <p>{review_json.resolve()}</p>
  </header>
  <main>
    {''.join(cards)}
  </main>
</body>
</html>
"""
    index_html = review_dir / "index.html"
    index_html.write_text(html, encoding="utf-8")
    summary["reviewJson"] = str(review_json.resolve())
    summary["reviewHtml"] = str(index_html.resolve())
    review_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def import_jimeng_script(script_path):
    spec = importlib.util.spec_from_file_location("jimeng_generate_image", script_path)
    if not spec or not spec.loader:
        raise ProviderError(f"Cannot import Jimeng script: {script_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def generate_with_jimeng(prompt, ratio, output_dir, scene_id, model, resolution):
    session_id = os.environ.get("JIMENG_SESSION_ID")
    if not session_id:
        raise ProviderError("JIMENG_SESSION_ID is required for provider=jimeng")
    api_url = os.environ.get("JIMENG_API_URL", DEFAULT_JIMENG_API_URL)
    script_path = Path(os.environ.get("JIMENG_SCRIPT", str(DEFAULT_JIMENG_SCRIPT)))
    if not script_path.exists():
        raise ProviderError(f"Jimeng script not found: {script_path}")

    temp_dir = Path(output_dir) / ".provider_tmp" / safe_slug(scene_id)
    temp_dir.mkdir(parents=True, exist_ok=True)

    def _run():
        module = import_jimeng_script(script_path)
        return module.generate_text_to_image(
            prompt=prompt,
            session_id=session_id,
            model=model or os.environ.get("JIMENG_IMAGE_MODEL", "jimeng-5.0"),
            ratio=ratio,
            resolution=resolution or os.environ.get("JIMENG_RESOLUTION", "2k"),
            api_url=api_url,
            output_dir=str(temp_dir),
        )

    files = await asyncio.to_thread(_run)
    if not files:
        raise ProviderError("Jimeng returned no image files")
    src = Path(files[0])
    if not src.exists():
        raise ProviderError(f"Jimeng returned missing image path: {src}")
    dst = final_path_for(output_dir, scene_id, "jimeng")
    shutil.copy2(src, dst)
    return str(dst)


def openai_size_for_ratio(ratio):
    return RATIO_TO_OPENAI_SIZE.get(ratio, "1024x1536")


def openai_images_url():
    explicit_url = os.environ.get("OPENAI_IMAGES_API_URL")
    if explicit_url:
        return explicit_url
    base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    return f"{base_url}/images/generations"


async def generate_with_openai(prompt, ratio, output_dir, scene_id, model):
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ProviderError("OPENAI_API_KEY is required for provider=openai")
    model_name = model or os.environ.get("OPENAI_IMAGE_MODEL", DEFAULT_OPENAI_MODEL)
    payload = {
        "model": model_name,
        "prompt": prompt,
        "size": openai_size_for_ratio(ratio),
        "n": 1,
    }
    url = openai_images_url()

    def _run():
        request = Request(url, data=json.dumps(payload).encode("utf-8"), method="POST")
        request.add_header("Content-Type", "application/json")
        request.add_header("Authorization", f"Bearer {api_key}")
        try:
            with urlopen(request, timeout=300) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            raise ProviderError(f"OpenAI Images API failed HTTP {e.code}: {body}") from e
        except URLError as e:
            raise ProviderError(f"OpenAI Images API connection failed: {e}") from e

    response = await asyncio.to_thread(_run)
    data = response.get("data") or []
    if not data:
        raise ProviderError(f"OpenAI returned no image data: {json.dumps(response)[:500]}")

    image_item = data[0]
    dst = final_path_for(output_dir, scene_id, "openai")
    if image_item.get("b64_json"):
        dst.write_bytes(base64.b64decode(image_item["b64_json"]))
        return str(dst)
    if image_item.get("url"):
        def _download():
            with urlopen(image_item["url"], timeout=120) as response:
                dst.write_bytes(response.read())
        await asyncio.to_thread(_download)
        return str(dst)
    raise ProviderError(f"OpenAI image item has neither b64_json nor url: {json.dumps(image_item)[:500]}")


async def generate_one(task, provider, ratio, output_dir, model, jimeng_resolution, prompt_prefix, semantic_review):
    prompt = task["prompt"]
    scene_id = task["sceneId"]
    full_prompt = prompt_prefix + prompt
    try:
        if provider == "jimeng":
            path = await generate_with_jimeng(full_prompt, ratio, output_dir, scene_id, model, jimeng_resolution)
            provider_model = model or os.environ.get("JIMENG_IMAGE_MODEL", "jimeng-5.0")
        elif provider == "openai":
            path = await generate_with_openai(full_prompt, ratio, output_dir, scene_id, model)
            provider_model = model or os.environ.get("OPENAI_IMAGE_MODEL", DEFAULT_OPENAI_MODEL)
        else:
            raise ProviderError(f"Unknown provider: {provider}")

        review = review_image(path, ratio, full_prompt, semantic_review=semantic_review)
        return {
            "status": "success",
            "path": path,
            "provider": provider,
            "model": provider_model,
            "prompt": full_prompt,
            "sceneId": scene_id,
            "ratio": ratio,
            "review": review,
        }
    except Exception as e:
        return {
            "status": "error",
            "path": None,
            "provider": provider,
            "model": model,
            "prompt": full_prompt,
            "sceneId": scene_id,
            "ratio": ratio,
            "error": str(e),
        }


async def run_batch(tasks, provider, ratio, output_dir, model, jimeng_resolution, concurrency, prompt_prefix, semantic_review):
    semaphore = asyncio.Semaphore(concurrency)
    results = [None] * len(tasks)

    async def worker(index, task):
        async with semaphore:
            tag = f"[{index + 1}/{len(tasks)}]"
            print(f"{tag} Generating image with provider={provider}, sceneId={task['sceneId']}...")
            results[index] = await generate_one(
                task, provider, ratio, output_dir, model, jimeng_resolution, prompt_prefix, semantic_review
            )
            status = results[index]["status"]
            if status == "success":
                print(f"{tag} Image saved: {results[index]['path']}")
            else:
                print(f"{tag} Error: {results[index]['error']}")

    await asyncio.gather(*(worker(i, task) for i, task in enumerate(tasks)))
    return results


def compact_results_for_legacy(results):
    compact = []
    for result in results:
        if result.get("status") == "success":
            compact.append(result["path"])
        else:
            compact.append({"error": result.get("error", "unknown error"), "sceneId": result.get("sceneId")})
    return compact


async def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description="Generate whiteboard images through a real provider")
    parser.add_argument("prompt", help="Prompt string or JSON array of prompt strings")
    parser.add_argument("aspect_ratio", nargs="?", default="16:9")
    parser.add_argument("output_dir", nargs="?", default=os.getcwd())
    parser.add_argument("legacy_style", nargs="?", help="Ignored legacy positional style argument")
    parser.add_argument("--provider", choices=["jimeng", "openai"], default=os.environ.get("IMAGE_PROVIDER", "jimeng"))
    parser.add_argument("--model", default=None)
    parser.add_argument("--scene-ids", default=None, help="JSON array of scene IDs")
    parser.add_argument("--review-mode", choices=["auto", "manual-on-uncertain", "auto-pass"], default=os.environ.get("REVIEW_MODE", DEFAULT_REVIEW_MODE))
    parser.add_argument("--semantic-review", choices=["note", "uncertain"], default=os.environ.get("WHITEBOARD_SEMANTIC_REVIEW", DEFAULT_SEMANTIC_REVIEW))
    parser.add_argument("--jimeng-resolution", default=None)
    parser.add_argument("--concurrency", type=int, default=int(os.environ.get("IMAGE_PROVIDER_CONCURRENCY", DEFAULT_CONCURRENCY)))
    parser.add_argument(
        "--exclude-content",
        default=os.environ.get("WHITEBOARD_EXCLUDE_CONTENT", ""),
        help="额外禁止生成的内容，支持逗号分隔或 JSON 字符串数组",
    )
    args = parser.parse_args()

    if not args.prompt.strip():
        print("Error: prompt is required and cannot be empty.")
        sys.exit(1)

    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    prompts = parse_prompts(args.prompt)
    scene_ids = parse_scene_ids(args.scene_ids, len(prompts))
    tasks = [{"prompt": prompt, "sceneId": scene_ids[i]} for i, prompt in enumerate(prompts)]
    extra_excludes = parse_excludes(args.exclude_content)
    prompt_prefix = build_whiteboard_prompt_prefix(extra_excludes)

    print(f"Batch mode: generating {len(tasks)} images with provider={args.provider}, ratio={args.aspect_ratio}")
    if extra_excludes:
        print(f"Extra excluded image content: {json.dumps(extra_excludes, ensure_ascii=False)}")
    results = await run_batch(
        tasks=tasks,
        provider=args.provider,
        ratio=args.aspect_ratio,
        output_dir=output_dir,
        model=args.model,
        jimeng_resolution=args.jimeng_resolution,
        concurrency=max(1, args.concurrency),
        prompt_prefix=prompt_prefix,
        semantic_review=args.semantic_review,
    )

    failed = [result for result in results if result.get("status") != "success"]
    review_items = [result for result in results if result.get("status") == "success"]
    review_summary = write_review_artifacts(output_dir, review_items) if review_items else None

    detailed_path = output_dir / "image-results.json"
    detailed_payload = {
        "provider": args.provider,
        "ratio": args.aspect_ratio,
        "reviewMode": args.review_mode,
        "semanticReview": args.semantic_review,
        "extraExcludedContent": extra_excludes,
        "results": results,
        "review": review_summary,
    }
    detailed_path.write_text(json.dumps(detailed_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\nDetailed results: {detailed_path}")
    if review_summary:
        print(f"Review JSON: {review_summary['reviewJson']}")
        print(f"Review HTML: {review_summary['reviewHtml']}")

    print(f"\n__RESULTS__{json.dumps(compact_results_for_legacy(results), ensure_ascii=False)}")

    if failed:
        print(f"\nGeneration failed for {len(failed)} scene(s). Stop before video synthesis.")
        sys.exit(1)

    overall = review_summary["overallStatus"] if review_summary else "fail"
    if args.review_mode == "auto-pass":
        print("\nReview mode auto-pass: continuing despite automated review status.")
        sys.exit(0)
    if overall == "fail":
        print("\nImage review failed. Stop before video synthesis.")
        sys.exit(1)
    if overall == "uncertain":
        print("\nImage review is uncertain. Human review is required before video synthesis.")
        sys.exit(2)

    sys.exit(0)


if __name__ == "__main__":
    asyncio.run(main())
