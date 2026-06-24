# Orchestration Workflow

Use this file to connect route-neutral SRT rewriting and `whiteboard-video-workflow`.

## Stage 1: Get Validated rewrite.srt

If the user provided a reference video plus original subtitles, use `reference-to-original-srt` first. Required files before whiteboard generation:

- `rewrite.srt`
- `rewrite.md`
- optionally `structure-comparison.md`

If the user already provided a validated `rewrite.srt`, use it directly.

Do not generate the final whiteboard video from the original SRT.

Validate `rewrite.srt` before video generation. Prefer:

```bash
python3 <reference-to-original-srt-skill-dir>/scripts/validate_srt.py "<rewrite.srt>" --json
```

Proceed only if `"valid": true`.

## Stage 2: Run Whiteboard Workflow

Use `whiteboard-video-workflow` with `rewrite.srt`.

Before generating images or video, run:

```bash
python3 <whiteboard-workflow-skill-dir>/scripts/check_env.py
```

If it fails because API key or dependencies are missing, stop video generation and report partial completion with the rewritten SRT path.

For image generation, force:

```text
aspect-ratio = "9:16"
```

Choose and pass image mode:

```text
imageMode = "teaching-board" | "illustration"
```

Mode selection:

- Use `teaching-board` for teaching, tutorial, course, concept explanation, formula, workflow, coding, product/AI education, or anything where sparse board text improves comprehension.
- Use `illustration` for story narration, emotional metaphor, lifestyle, brand atmosphere, or abstract concept videos where text would distract.
- If the reference is a tutorial/explainer and the user does not specify, default to `teaching-board`.
- If `teaching-board` is selected, each image prompt may request short handwritten Chinese keywords, step numbers, arrows, formula-like symbols, and compact board annotations. Keep text sparse and large.
- If `illustration` is selected, images must not contain text, letters, formulas, or typography.

The stock whiteboard workflow documentation may show `16:9`; override it for this skill unless the user explicitly asks for horizontal output.

## Stage 3: Completion Report

Final response must include:

- completed artifacts with absolute paths
- whether final MP4 exists
- any partial-completion reason
- validation summary for SRT
- selected image mode and why
- note that reference content was structurally adapted, not copied
