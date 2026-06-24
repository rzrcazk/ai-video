# Orchestration Workflow

Use this workflow to connect `video-lapian-recreator` with downstream video routes.

## Stage 1: Analyze Reference

Use `video-lapian-recreator` with the reference video and subtitle. Extract:

- hook pattern
- concept explanation order
- analogy/example role
- workflow steps
- segment timing
- visual/production style
- what should not be copied
- topic type and the role the ending plays, such as concrete question, philosophical takeaway, reversal, practical reminder, or emotional aftertaste

Do not generate downstream video from the original SRT.

## Stage 2: Create Rewrite

Read `rewrite-rules.md` and `srt-rules.md`. Write a new narration, then convert it to `rewrite.srt`.

The original subtitle is only source material. Do not copy it into `rewrite.srt`, do not paraphrase cue-by-cue, and do not preserve distinctive demonstrations or tool walkthroughs from the reference creator.

When writing the narration, choose the hook and ending as content strategy, not as route-specific production notes:

- Put only spoken narration into `rewrite.md` and `rewrite.srt`.
- Do not put hook labels, ending labels, image prompts, scene directions, or route names into `rewrite.srt`.
- Use `structure-comparison.md` to record the topic type, hook type, ending type, and why that ending fits the topic.
- If a strong hook or strong ending is intentionally weakened because the topic does not fit it, record that reason in `structure-comparison.md`.
- Create `originality_checklist.md` before downstream handoff. It must list what can be reused, what is banned, the new title/thesis, the new example source, target scene count, and any similarity-check notes.

Recommended output locations inside an episode:

```text
episodes/<episode-name>/rewrite/rewrite.md
episodes/<episode-name>/rewrite/rewrite.srt
episodes/<episode-name>/rewrite/structure-comparison.md
episodes/<episode-name>/rewrite/originality_checklist.md
```

For standalone inputs, use:

```text
<referenceSubtitle parent>/original-srt-output/
```

## Stage 3: Validate Rewrite SRT

Run:

```bash
python3 <reference-to-original-srt-skill-dir>/scripts/validate_srt.py "<rewrite.srt>" --json
```

Proceed only if `"valid": true`.

## Stage 4: Route Handoff

Default:

```text
rewrite.srt -> srt-remotion-video
```

Whiteboard only when the user explicitly requests whiteboard/hand-drawn/board-style output:

```text
rewrite.srt -> whiteboard-video-workflow
```

Do not duplicate rewrite logic in route-specific skills. Route skills should consume the validated `rewrite.srt`.

## Stage 5: Completion Report

Final response must include:

- completed artifacts with absolute paths
- validation summary for `rewrite.srt`
- recommended next route
- any partial-completion reason
- note that reference content was structurally adapted, not copied
