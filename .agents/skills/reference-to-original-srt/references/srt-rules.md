# Route-Neutral SRT Rules

Use these rules when creating `rewrite.srt` for downstream video generation.

## Timing

- If the user gives a target duration, honor it.
- If no target duration is given, keep the rewritten SRT within roughly 80%-120% of the useful reference duration unless the content clearly benefits from compression.
- Each cue should usually last 1.6-3.5 seconds.
- Maximum cue duration: 4.0 seconds.
- Minimum cue duration: 1.0 second; avoid very short flashes except for deliberate emphasis.
- Keep reading density at or below 8 meaningful Chinese/English characters per second. For difficult concepts, aim for 5-7 characters per second.
- Avoid timestamp overlap.
- Keep cues continuous; small gaps under 300ms are acceptable.

## TTS 配音溢出防护（硬规则）

`validate_srt.py` 会自动检查每条 cue 是否能在窗口内读完，**防止 TTS 配音时音频溢出到下一条 cue**（典型症状：用户反馈"两个声音同时响"、"声音覆盖"）。

每条 cue 必须满足：

```
duration_ms >= int(chars / safe_cps * 1000) + 200
```

默认 `safe_cps = 5.5 字/秒`，覆盖剪映/主流中文 TTS 引擎的合成速度，加 200ms 作为气口余量。

出现 `tts-overflow` 时的处理：

- 单条 cue 不超过 22 个中文字时，运行 `python3 scripts/fix_srt_tts_overflow.py <srt_path>` 自动拉长窗口并顺延后续 cue。
- 单条 cue 超过 22 个中文字时，必须人工拆句。脚本无法在 4000ms 上限内塞下。
- 发布前必须用 `validate_srt.py` 校验 `0 issues`。

参考案例：2026-06-22 `ep_20260621_概率的本质_频率派vs贝叶斯派`，修复前 42/111 cue 溢出，最严重处为 cue 109 "我们的选择也许正处在决定与随机之间"，单条 cue 短 890ms 导致剪映 TTS 配音时音频与下一条重叠。详见 `archive/srt-audio-overlap-fix-20260622/README.md`。

## Text

- One cue should contain one short spoken unit.
- Prefer 6-22 Chinese characters per cue for short-form narration.
- Maximum cue length: 52 characters.
- Add punctuation for natural reading.
- Do not include stage directions, image prompts, route names, or bracketed production notes in the SRT.
- Put numbered workflows in separate short cues.

## Structure

- The SRT should be good enough to drive semantic storyboard grouping.
- Put topic shifts at natural subtitle boundaries.
- Keep the first 15 seconds especially clear: hook, topic, promise.
- Use short transition cues when moving between major concepts if it improves comprehension.

## Validation

Run:

```bash
python3 <reference-to-original-srt-skill-dir>/scripts/validate_srt.py "<rewrite.srt>" --json
```

Fix all issues before starting Remotion or whiteboard generation. If too many cues fail density checks, lengthen the video or split dense cues rather than deleting important content.
