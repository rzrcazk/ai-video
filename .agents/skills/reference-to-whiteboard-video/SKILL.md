---
name: reference-to-whiteboard-video
description: Use when Antigravity needs to turn a reference video plus subtitles, or an existing validated rewrite.srt, into an original vertical whiteboard video. This is the whiteboard-specific route orchestrator: it should reuse reference-to-original-srt for route-neutral rewriting when starting from local .mp4/.mov plus .srt/.vtt/.ass inputs, then run whiteboard-video-workflow and whiteboard-animation.
---

# Reference To Whiteboard Video

## Overview

Use this skill to transform a reference explainer/tutorial video, or an existing validated `rewrite.srt`, into an original whiteboard-style short video. When starting from a reference video and original subtitle, use `reference-to-original-srt` for the route-neutral rewrite first, then use this skill for whiteboard-specific generation.

## Inputs

- Required: either a validated `rewrite.srt`, or a reference video absolute path plus reference subtitle absolute path.
- Optional: target topic angle, target duration, platform, output directory, image mode, and whether to include a structure comparison report.

Defaults:

- Platform: 小红书竖屏.
- Aspect ratio: `9:16`.
- Language: Chinese.
- Target duration: 4:00-5:30 for teaching/tutorial videos; 3:00-4:30 only for lightweight illustration-style explainers.
- Image mode: infer from content; teaching/tutorial content defaults to `teaching-board`, abstract/story content defaults to `illustration`.
- Output directory: `<referenceSrt parent>/reference-to-whiteboard-output/` unless the user specifies one.

## Episode Structure Integration

When working inside an episode directory, follow the project structure:

```text
episodes/<episode-name>/
├── reference/          # Place reference video and original subtitle here
├── rewrite/            # Save rewrite.srt and structure-comparison.md here
├── routes/
│   └── whiteboard/     # Save storyboard.json, images, and video segments here
├── dist/               # Episode-local temporary/history output only; formal delivery goes to project root dist/
└── episode.yaml        # Update output status after generation
```

Recommended workflow:
1. Reference video → `episodes/<episode-name>/reference/`
2. Original subtitle → `episodes/<episode-name>/reference/`
3. Route-neutral rewrite → `episodes/<episode-name>/rewrite/rewrite.srt` via `reference-to-original-srt`
4. Whiteboard assets → `episodes/<episode-name>/routes/whiteboard/`
5. Master review gate → refresh the single project review page: `review/index.html#<episode-name>`
6. Approved platform delivery → project root `dist/YYYY-MM-DD/<platform>/<中文论题名>/`

Update `episode.yaml` after completion to record:
- `route`: `whiteboard`
- `outputs.platforms`: which platforms were generated (`xiaohongshu`, `douyin`, `bilibili`)
- `outputs.status`: `completed` or `partial` with reasons

## Workflow

1. **Route-neutral rewrite**: if the user provided a reference video and original subtitle rather than an existing `rewrite.srt`, use `reference-to-original-srt` first. It must produce `rewrite.md`, `rewrite.srt`, and validation results. Do not generate the whiteboard video from the original SRT.
2. **SRT validation**: ensure `rewrite.srt` is valid. Prefer the validator from `reference-to-original-srt`; this skill's legacy validator remains compatible:

```bash
python3 <reference-to-whiteboard-skill-dir>/scripts/validate_srt.py "<rewrite.srt>" --json
```

3. **Whiteboard generation**: read `references/workflow.md`, select `imageMode`, then orchestrate `whiteboard-video-workflow` using the rewritten SRT. Pass the target platform's aspect ratio (e.g., `9:16` for Xiaohongshu, `3:4` for Douyin, or `16:9` for Bilibili) as the `aspectRatio` parameter to `whiteboard-video-workflow`.

Inside the ai-video workspace, prefer the two-stage automation contract:

- `master_review_gate`: generate only master storyboard/images/contact sheet and update the single review page `review/index.html`; do not write formal `dist/` deliverables.
- `platform_delivery`: after human approval, generate only selected platforms and write complete delivery bundles to project root `dist/YYYY-MM-DD/<platform>/<topic>/`.

## Output Contract

Default outputs:

- `rewrite.srt`: original narration subtitles.
- `storyboard.json`: whiteboard scenes generated from `rewrite.srt`.
- `mergedVideo.mp4`: route output when the environment supports generation.
- Formal platform delivery bundle: MP4, same-name SRT, dedicated cover image, and `发布文案.md`.
- Optional `structure-comparison.md`: concise mapping from reference structure to rewritten structure.

The review page is not per-video. It is the single page `review/index.html`, with each episode addressed by `review/index.html#<episode-name>`.

If image/video generation cannot run because of missing API keys or environment dependencies, report **部分完成** and deliver the completed `rewrite.srt` plus any generated storyboard assets. Never claim the video is complete unless a playable MP4 exists.

## Safety And Originality

- Do not copy the reference creator's exact script, voice, face, drawings, or identity.
- Treat the reference as a content architecture sample, not a source to duplicate.
- Choose the whiteboard image mode by video type: `teaching-board` may contain sparse, legible handwritten teaching words/formulas; `illustration` must remain text-free.
- Mark any tool or production inference as inferred unless visible in the source.
