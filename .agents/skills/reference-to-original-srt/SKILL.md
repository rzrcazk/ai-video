---
name: reference-to-original-srt
description: Convert a local reference video plus its original subtitle file into an original, route-neutral narration draft and rewrite.srt for downstream Remotion, whiteboard, or other video generation. Use when the user provides or references a source .mp4/.mov/.mkv and .srt/.vtt/.ass and wants original subtitles, rewritten narration, content adaptation, or the default ai-video workflow before running srt-remotion-video.
---

# Reference To Original SRT

## Overview

Use this skill as the route-neutral preproduction step for the AI Video workspace:

```text
reference video + original subtitles
  -> lapian / structure analysis
  -> original rewrite draft
  -> validated rewrite.srt
  -> downstream route: Remotion by default, Whiteboard only when requested
```

This skill does not render video. It produces an original SRT that can drive `srt-remotion-video`, `whiteboard-video-workflow`, or another route.

## Inputs

- Required: reference video absolute path (`.mp4`, `.mov`, `.mkv`, etc.).
- Required: reference subtitle absolute path (`.srt`, `.vtt`, or simple `.ass`; `.srt` preferred).
- Optional: target platform, target duration, content angle, output directory, and whether to include a structure comparison.

Defaults:

- Route after this skill: Remotion.
- Platform: infer from episode metadata when available; otherwise use `xiaohongshu` for vertical short-form planning, while keeping the SRT route-neutral.
- Target duration: preserve the reference's useful teaching density unless the user asks for a shorter or longer version.
- Output directory: if inside `episodes/<episode-name>/`, use that episode's `rewrite/`; otherwise use `<referenceSubtitle parent>/original-srt-output/`.

## Episode Structure Integration

When working inside an episode directory, save outputs to:

```text
episodes/<episode-name>/
├── reference/
│   ├── lapian-report.md
│   └── recreation-sop.md
└── rewrite/
    ├── rewrite.md
    ├── rewrite.srt
    └── structure-comparison.md
```

Do not place route-specific assets here. Remotion projects belong under `routes/remotion/` or the `srt-remotion-video` project directory; whiteboard assets belong under `routes/whiteboard/`.

## Workflow

### Step 1: Analyze Reference

Use `video-lapian-recreator` with the reference video and subtitle. Extract only reusable structure:

- hook pattern
- concept order
- analogy or example role
- major sections and pacing
- visual/production cues relevant to future route selection
- what must not be copied

Save or reuse the lapian report in `reference/lapian-report.md` when working inside an episode.

### Step 2: Write Original Narration

Read `references/rewrite-rules.md`, then create a fresh narration draft.

Requirements:

- Treat the reference subtitle as research material only. Never use it as the direct base for `rewrite.md` or `rewrite.srt`.
- Preserve the teaching skeleton, not the expression.
- Replace examples, metaphors, persona, and sentence rhythm.
- Add at least one new useful insight, warning, boundary, or decision rule.
- Keep route-specific image prompts, scene directions, and production notes out of the narration.
- For technical videos, replace the title angle, demo case, code/file names, tools, and proof path unless the user explicitly owns and requests those exact materials.
- If the user or reviewer flags plagiarism, high similarity, or "looks copied", archive the current draft/assets and restart from a new title, thesis, structure, and example set.

Save the draft as `rewrite.md`.

### Step 3: Create rewrite.srt

Read `references/srt-rules.md`, then convert the narration into `rewrite.srt`.

The SRT must be usable by semantic storyboard parsers:

- one short spoken unit per cue
- no timestamp overlap
- no production notes
- natural topic boundaries
- readable subtitle density

### Step 4: Validate rewrite.srt

Run:

```bash
python3 <skill-dir>/scripts/validate_srt.py "<rewrite.srt>" --json
```

Fix every hard issue before handing the file to a video route:

- empty SRT
- non-positive duration
- timestamp overlap
- overlong cue text
- excessive reading density
- stage directions or image/video prompt text inside subtitles

### Step 5: Handoff

Default handoff is Remotion:

```text
reference-to-original-srt -> srt-remotion-video -> platform delivery
```

If the user explicitly asks for whiteboard, hand the same `rewrite.srt` to:

```text
whiteboard-video-workflow -> whiteboard-animation
```

Report the absolute paths of `rewrite.md`, `rewrite.srt`, validation result, and the recommended next route. Do not claim video generation is complete unless a downstream route produced a playable MP4.

## Resources

### references/

- `rewrite-rules.md`: route-neutral originality and narration rules.
- `srt-rules.md`: timing, readability, and SRT formatting rules.
- `workflow.md`: orchestration details and downstream route handoff.

### scripts/

- `validate_srt.py`: validates rewritten SRT timing, reading density, and production-note leakage.
