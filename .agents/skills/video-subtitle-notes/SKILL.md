---
name: video-subtitle-notes
description: Convert a provided video file plus subtitle file into Chinese Markdown notes that preserve every subtitle word, add punctuation and one-level section structure, insert timestamped screenshot placeholders where visuals help, then replace those placeholders with local ffmpeg screenshots. Use when the user provides or references video/subtitle files such as .mp4/.mov/.mkv with .srt/.vtt/.ass and asks for Markdown notes, course notes, transcript notes, or screenshots from the video.
---

# Video Subtitle Notes

## Workflow

1. Identify the video path, subtitle path, and desired Markdown output path. If the user does not specify an output path, create it beside the subtitle file with a clear name.
2. Normalize the subtitle into timestamped text for drafting:
   `python scripts/video_subtitle_notes.py transcript <subtitle-file> --output <transcript.txt>`
3. Convert the transcript into Markdown notes using the rules below. The model performs this editorial step; do not summarize or delete content.
4. Save the Markdown draft, then replace screenshot placeholders:
   `python scripts/video_subtitle_notes.py screenshots --video <video-file> --markdown <draft.md> --output <final.md> --image-dir <image-dir>`
5. Verify the final Markdown contains local image links and no remaining `Screenshot-[mm:ss]` placeholders unless ffmpeg failed.

## Episode Structure Integration

When working inside an episode directory, save outputs to:

```text
episodes/<episode-name>/reference/
└── notes.md              # Markdown notes with screenshots
```

This places the notes alongside the reference video and subtitle for easy access during rewrite.

## Markdown Rules

- Use Chinese; preserve necessary proper nouns and technical terms in English.
- Return only the Markdown body when responding to the user; do not wrap it in a code block.
- Use only one heading level: `##` for section titles.
- Make the first short logical unit an introduction with no heading.
- Add punctuation and paragraph formatting for readability.
- Important: do not shorten, summarize, omit, reorder, or paraphrase away any subtitle words. Preserve all original text content while adding punctuation and paragraph boundaries.
- Keep section titles concise and faithful to the nearby content.

## Screenshot Placeholders

Insert a screenshot placeholder at the end of a sentence only when the visual frame is genuinely useful. Use this exact form:

`Screenshot-[mm:ss]`

Use the sentence end timestamp from the transcript. Insert placeholders especially when a sentence:

- Explains code, UI interaction, diagrams, charts, or visible layout.
- Says words such as "这么", "这里", or "这儿".
- Mentions opening, visiting, or bringing up a URL/address/site/page.
- Compares key technical concepts where visual context helps understanding.
- Refers to visual material that would reduce ambiguity for the reader.

Do not add screenshots mechanically. Prefer fewer, useful screenshots over dense noise.

## Script Notes

- `scripts/video_subtitle_notes.py transcript` supports common `.srt`, `.vtt`, and simple `.ass` dialogue subtitles and emits one cue per line as `[mm:ss] text`, using each cue's end time.
- `scripts/video_subtitle_notes.py screenshots` scans Markdown for `Screenshot-[mm:ss]`, captures each unique timestamp with `ffmpeg`, and replaces the placeholder with a local Markdown image link.
- If `ffmpeg` is unavailable or a capture fails, report the failure and leave the Markdown draft unchanged for that placeholder.
