---
name: video-lapian-recreator
description: Use when Antigravity needs to 拉片, 拆解对标视频, 复刻大佬视频, analyze Bilibili/AI/tutorial videos, infer content and production workflow, or produce a 拉片报告 plus 复现 SOP from local video/subtitle files such as .mp4, .mov, .srt, .vtt, or .ass.
---

# Video Lapian Recreator

## Overview

Use this skill to turn an AI/Bilibili tutorial-style video into two practical outputs: a structured 拉片报告 explaining how the video works, and a 复现 SOP explaining how to make a similar video. Focus on structural analysis and style recreation, not copying copyrighted material verbatim.

## Inputs

- Required: local video path.
- Recommended: subtitle path (`.srt`, `.vtt`, or simple `.ass`) so narration structure can align with frames.
- Optional: user's target, such as `复刻口播节奏`, `复刻动效`, `复刻剪辑结构`, or `拆这个博主的工作流`.

If no subtitle is provided, say that only visual 拉片 is possible and oral content/节奏 conclusions are lower confidence.

## Episode Structure Integration

When working inside an episode directory, save outputs to:

```text
episodes/<episode-name>/reference/
├── lapian-report.md      # 拉片报告
├── recreation-sop.md     # 复现 SOP
├── transcript.txt        # 规范化字幕
├── video_info.json       # 视频元数据
├── frames/               # 截图帧
└── frame_index.md        # 帧索引
```

This keeps reference analysis alongside the original video and subtitle for easy access.

## Prepare Assets

Run the helper when the user provides local files:

```bash
python3 <skill-dir>/scripts/extract_lapian_assets.py \
  --video "<video.mp4>" \
  --subtitle "<subtitle.srt>" \
  --output "<analysis-dir>" \
  --interval 5
```

Outputs:

- `transcript.txt`: normalized timestamped subtitles.
- `video_info.json`: duration, resolution, frame rate.
- `frames/`: coarse representative frames.
- `frame_index.md`: timestamp-to-frame index.

Use `--no-frames` only for script testing or when visual analysis is not needed. For complex transitions or dense motion, manually extract extra fine frames around the relevant timestamp with `ffmpeg -ss`.

## Analysis Workflow

1. **定维度**: state the dimensions before analyzing. Always include content dimensions (选题, opening hook, section structure, punchlines, narration timing) and technical dimensions (shot layout, screen recording/facecam, typography, graphics, motion, edits, inferred tools).
2. **拆素材**: inspect `video_info.json`, `transcript.txt`, and representative frames. Use subtitles to segment narration and frames to verify visual changes.
3. **判类型**: classify the video as one of: 录屏+露脸教程, 纯口播, 教程演示, AI动效讲解, or mixed. Note if it falls outside the first-version focus.
4. **逐帧细看**: identify moments where coarse frames are insufficient: transitions, animated overlays, screen changes, cursor actions, chart/card motion, or key punchlines. Extract finer frames for those spans.
5. **出拉片表**: create a time-ordered table with segment time, narration/content, visual layer, graphics/motion, editing rhythm, purpose, and representative frame.
6. **出报告与复现 SOP**: produce both outputs unless the user asks for only one.

## Output Rules

- Read `references/report-template.md` before writing a 拉片报告.
- Read `references/sop-template.md` before writing a 复现 SOP.
- Keep claims grounded in the transcript and frames. Mark tool guesses as 推断, not fact.
- Include a 可复刻度 score and explain what makes recreation easy or hard.
- Describe how to make a similar video; do not promise exact copying or unauthorized reuse of another creator's assets, voice, face, or script.
- For AI/B站教程 videos, prefer practical production steps: topic/script, recording/facecam, screen capture, cleanup edit, Remotion/HyperFrames or equivalent motion assets, final assembly, export.

## Platform Awareness

When analyzing for a specific episode, note the target platform requirements:

- **抖音**: 3:4 aspect ratio, mobile-first, short hooks critical
- **Bilibili**: 16:9 aspect ratio, longer content acceptable, detailed explanations valued
- **小红书**: 9:16 aspect ratio, visual-first, lifestyle/learning mix

Mention platform-specific observations in the 拉片报告 if the reference video clearly targets one platform.

## Common Mistakes

- Do not summarize the whole video without a time-segmented table; that is not 拉片.
- Do not infer production tools only from visual vibes; distinguish `observed` from `likely`.
- Do not use only subtitles for technical analysis; screenshots/frames are required for visual workflow.
- Do not overfit to one frame. Confirm repeated layout patterns across multiple timestamps.
