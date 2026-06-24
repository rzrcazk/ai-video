# SRT Rules

Use these rules when creating `rewrite.srt` for the whiteboard workflow.

## Timing

- Target total duration: 4:00-5:30 for teaching/tutorial videos unless the user requests otherwise.
- Use 3:00-4:30 only for lightweight `illustration` explainers with low information density.
- Each cue should usually last 1.8-3.4 seconds.
- Maximum cue duration: 3.8 seconds.
- Minimum cue duration: 1.2 seconds; avoid very short flashes except for emphatic one-word transitions.
- Keep reading density at or below 8 meaningful Chinese/English characters per second. For difficult concepts, aim for 5-7 characters per second.
- Avoid timestamp overlap.
- Keep cues continuous; small gaps under 300ms are acceptable.

## Text

- One cue should contain one short spoken unit.
- Prefer 6-18 Chinese characters per cue for teaching-board videos.
- Maximum cue length: 48 characters.
- Add punctuation for natural reading.
- Do not include stage directions, image prompts, or bracketed production notes in the SRT.
- Add short breathing cues when moving between major concepts, such as "先看第一步。", instead of packing the next concept into the same cue.

## Structure

- The SRT should be good enough to drive semantic storyboard grouping.
- Put topic shifts at natural subtitle boundaries.
- Keep the first 15 seconds especially clear: hook, topic, promise.
- Put numbered workflows in separate short cues.

## Validation

Run:

```bash
python3 <reference-to-whiteboard-skill-dir>/scripts/validate_srt.py "<rewrite.srt>" --json
```

Fix every overlap, non-positive duration, overlong cue, and overlong text warning before starting whiteboard generation.
Also fix every reading-density warning. If too many cues fail density checks, lengthen the video rather than deleting important teaching content.
