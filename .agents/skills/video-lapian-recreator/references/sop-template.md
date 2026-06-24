# 复现 SOP 模板

Use this template after the 拉片报告. The SOP must describe how to make a similar video, not how to copy protected assets, voice, face, or exact script.

## 目标定义

State the recreation goal in one sentence:

- 复刻口播节奏
- 复刻录屏+露脸教程结构
- 复刻图形动效风格
- 复刻剪辑密度
- 复刻完整工作流

## 素材准备

List the minimum assets needed:

- new topic and audience promise
- original script outline or rewritten script
- screen recording plan
- facecam or voiceover plan
- screenshots/product/demo materials
- graphic/motion assets to generate
- music/SFX requirements if relevant

## 制作步骤

Use numbered steps. For AI/Bilibili tutorial videos, default to:

1. Write a new outline that mirrors the analyzed structure but uses original content.
2. Draft a timestamped narration script with hook, sections, punchlines, and closing.
3. Record facecam/voiceover and screen demo according to the segment table.
4. Clean the base cut: remove mistakes, long pauses, and repeated words.
5. Generate motion/graphic overlays with Remotion, HyperFrames, or another suitable tool.
6. Place overlays according to the 拉片表 timing.
7. Add captions, zooms, cursor emphasis, and transition polish.
8. Export and compare against the target dimensions and rhythm.

## 动效生成提示词

Provide prompts only for observed or inferred motion needs. Mark each as:

- `Remotion`
- `HyperFrames`
- `image/video generation`
- `editor-native effect`

Each prompt should include:

- visual objective
- frame size/aspect ratio
- duration
- transparency requirement if it will be composited
- animation timing
- style constraints
- verification target

## 质检清单

Use this checklist:

- Opening hook lands within the same time window.
- Sections follow the same information density.
- Screen/facecam layout remains readable on mobile.
- Overlays support the narration instead of decorating randomly.
- Motion timing matches the narration beat.
- Tool guesses have been replaced by actual chosen tools.
- Final video is original enough to avoid direct copying.

## 风险与替代方案

Mention practical blockers:

- no subtitle: narration rhythm needs manual transcription
- missing project files: exact effects must be approximated
- copyrighted assets: replace with original/generated assets
- creator-specific performance: recreate structure, not persona
- high token/video length: analyze 3-5 representative clips first
