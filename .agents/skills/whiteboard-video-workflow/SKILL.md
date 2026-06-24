---
name: whiteboard-video-workflow
description: 从 SRT 字幕文件自动生成完整白板动画视频的端到端工作流。依次完成分镜解析、图片生成、视频生成三个阶段。当用户提供 SRT 文件并要求生成白板动画视频，或说"从字幕生成白板视频"、"白板视频工作流"时触发。
---

# Whiteboard Video Workflow

把 `rewrite.srt` 生成白板动画视频。默认用于教学、数学、物理、科普类白板讲解。

在 ai-video 项目内，Whiteboard 必须按两阶段执行：

1. `master_review_gate`：只生成 16:9 母板分镜、图片、contact sheet 和审核素材，刷新总审核页；禁止写正式 `dist/` 平台成片。
2. `platform_delivery`：仅在人工审核通过后，为 `review.approved_platforms` 中的平台生成正式交付物。

审核入口只有一个总页面：`/Volumes/juanshen/github/ai-video/review/index.html`。每条视频只是总页面里的一个主题区块，定位方式为 `review/index.html#<episode-name>`，不要为每条视频创建独立审核页。

## Inputs

| 参数 | 必填 | 说明 |
|------|------|------|
| `srtPath` | 是 | SRT 绝对路径 |
| `outputDir` | 否 | 输出根目录；默认用 SRT 所在目录 |
| `platform` | 否 | `douyin` / `bilibili` / `xiaohongshu` |
| `aspectRatio` | 否 | `3:4` / `16:9` / `9:16` |
| `enableTts` | 否 | 是否启用 TTS 配音（默认 `true`）。设为 `false` 可跳过步骤 7，生成无声视频 |

平台规格固定：`douyin=1080x1440(3:4)`，`bilibili=1920x1080(16:9)`，`xiaohongshu=1080x1920(9:16)`。

## Pipeline

必须按顺序执行。步骤 3、5、7 使用 subagent，其余由主 agent 执行。

1. 环境预检
   - 运行：`python3 <skill-dir>/scripts/check_env.py`
   - 成功：记录输出中的 `PYTHON_PATH=...`，后续动画和合并都使用它。
   - 失败：解析 `ENV_RESULT=...`，向用户说明缺失项。常见项：`JIMENG_SESSION_ID` / `OPENAI_API_KEY` / Python 依赖。

2. 初始化目录
   - `outputDir = abs(outputDir or dirname(srtPath))`
   - 运行：`python3 <skill-dir>/scripts/workflow_helper.py init-dirs "<outputDir>"`
   - 保存返回的 `storyboardDir`、`imageDir`、`videoDir`。

3. 生成 storyboard
   - 启动 subagent，要求它读取 `<skill-dir>/references/storyboard-parser.md`。
   - 传入实际绝对路径：`srtPath`、`projectRoot=<storyboardDir>`、`skill-dir=<skill-dir>`。
   - 等待返回 `storyboardPath` 和 `sceneCount`。
   - 模型：默认继承主 agent（不传 model 参数）。本步骤为纯文本任务，无需多模态。

4. 生成图片提示词
   - 运行：`python3 <skill-dir>/scripts/workflow_helper.py gen-prompts "<storyboardPath>" "<platform>" "<aspectRatio>"`
   - 得到 `prompts.json` 和 `prompt-manifest.json`。
   - 优先从 `prompt-manifest.json` 读取 `sceneIds`、`durations` 和 prompts，避免手动从 storyboard 重新拼装。

5. 批量生图
   - 启动 subagent，要求它读取 `<skill-dir>/references/image-generator.md`。
   - 传入实际提示词 JSON 数组、`imageDir`、目标比例、Provider、review mode。
   - 必须传入 `--scene-ids`，值来自 `prompt-manifest.json` 的 `sceneIds`。
   - 默认 Provider 为 `jimeng`；可用 `IMAGE_PROVIDER` 或 `--provider jimeng|openai`。
   - 可用 `WHITEBOARD_EXCLUDE_CONTENT` 或 `--exclude-content` 添加额外禁止项。
   - 默认语义审核只记录未验证项；如需所有语义匹配都人工确认，设置 `WHITEBOARD_SEMANTIC_REVIEW=uncertain` 或传 `--semantic-review uncertain`。
   - 生图后必须读取 `image-review.json`。
   - 模型：默认继承主 agent（不传 model 参数）。本步骤为脚本调用任务，无需多模态。

6. 图片审核门禁
   - 图片数量必须等于 scene 数量，顺序必须一致。
   - `overallStatus=pass`：继续。
   - `overallStatus=fail`：停止并报告原因。
   - `overallStatus=uncertain`：默认停止，要求人工审核 `review/index.html`；只有 `REVIEW_MODE=auto-pass` 才允许继续。

7. 生成 TTS 配音（音频驱动，可选，推荐）
   - **核心原则：先出音频，再按音频实际时长生成动画。** 音频时长是最终时长的唯一锚点。
   - 前置条件：`mimo-tts` skill 的 `.env` 已配置（`MIMO_API_KEY` 和 `MIMO_BASE_URL`）
   - 7a Agent 配音决策（由 Codex agent 完成，不调用外部 LLM）：
     - Agent 读取 `<storyboardDir>/storyboard.json`（步骤 3 产物）和 `<episodeDir>/rewrite/rewrite.srt`
     - Agent 参考 `tts-voice-synthesis/references/directing-guide.md`，分析每个 scene 的叙事功能，设计配音方案
     - Agent 输出配音决策文件：`<episodeDir>/tts_config.yaml`（schema 见 `tts-voice-synthesis/references/tts-config-schema.md`）
   - 7b 生成分段音频（subagent 并行，任务队列模式）：
     - 启动 4 个 subagent，以任务队列模式消费场景列表（快的多干，慢的少干）
     - 每个 subagent 运行：`python3 <tts-skill-dir>/scripts/generate_tts.py --config <episodeDir>/tts_config.yaml --storyboard <storyboardDir>/storyboard.json --srt <episodeDir>/rewrite/rewrite.srt --record-timing <timing片段路径> --output-dir <该subagent输出目录>`
     - 主 Agent 合并各 subagent 的 timing 片段为 `<episodeDir>/audio/tts_timing.json`
     - 如需快速模式（无逐场景设计）：`python3 <tts-skill-dir>/scripts/generate_tts.py --srt <episodeDir>/rewrite/rewrite.srt --voice-style "<音色描述>" --record-timing <episodeDir>/audio/tts_timing.json`
   - 7c 用 TTS 实际时长更新 storyboard：
     - 运行：`python3 <tts-skill-dir>/scripts/update_storyboard_durations.py --timing <episodeDir>/audio/tts_timing.json --storyboard <storyboardDir>/storyboard.json`
     - storyboard.json 中每个 scene 的 duration 已被 TTS actual_duration_ms 替换
     - 原始 storyboard 备份为 `storyboard.before_tts_sync.json`
   - 7d 重新生成 prompt-manifest（durations 已更新）：
     - 运行：`python3 <skill-dir>/scripts/workflow_helper.py gen-prompts "<storyboardPath>" "<platform>" "<aspectRatio>"`
     - prompt-manifest.json 中的 durations 已刷新为 TTS 实际时长
   - 7e 合并完整配音（可选，用于审核试听）：
     - 运行：`python3 <tts-skill-dir>/scripts/calibrate_tts.py --timing <episodeDir>/audio/tts_timing.json --output-dir <episodeDir>/audio/`
     - 此步骤不再做时长调速，仅合并分段音频为 `narration_calibrated.wav`
   - 输出：`<episodeDir>/audio/narration_calibrated.wav` + 更新后的 `storyboard.json`
   - 如果跳过此步骤，最终视频将无声，且步骤 8 使用 storyboard 原始 duration
   - `<tts-skill-dir>` 为 `.agents/skills/tts-voice-synthesis`

8. 批量生成动画片段（使用 TTS 实际时长）
   - 启动 subagent，直接调用 `whiteboard-animation/scripts/batch_generate.py`，不要重复环境预检。
   - 必传：`--images ... --durations ... --output-dir <videoDir> --target-width <w> --target-height <h>`。
   - **durations 来自步骤 7c 更新后的 storyboard.json**（或 prompt-manifest.json），而非原始 SRT 时间线。
   - 可选：`--concurrency <n>`，或环境变量 `WHITEBOARD_ANIMATION_CONCURRENCY`。
   - 预览可加速：`--frame-rate 30 --split-len 12 --skip-rate 6 --hold-ms 1500`；正式片不传这些参数保持默认质量。
   - 完成后优先读取 `<videoDir>/video_segments.json`，按 `segments[].index` 顺序取 `videoPath`。不要按文件时间排序。
   - 模型：默认继承主 agent（不传 model 参数）。本步骤为脚本调用任务，无需多模态。

9. 合并片段并添加音频
   - 如果有音频（步骤 7 生成了 `audio/narration_calibrated.wav`）：
     - 运行：`<PYTHON_PATH> <skill-dir>/scripts/workflow_helper.py merge-videos-with-audio "<outputDir>" <videoPath1> <videoPath2> ... --audio "<episodeDir>/audio/narration_calibrated.wav"`
   - 如果没有音频：
     - 运行：`<PYTHON_PATH> <skill-dir>/scripts/workflow_helper.py merge-videos "<outputDir>" <videoPath1> <videoPath2> ...`
   - 脚本优先 `ffmpeg concat -c copy`，失败自动回退 PyAV H.264 重编码。
   - 读取 JSON 输出中的 `mergedVideo`、`totalSegments`、`sizeMB`、`mergeMode`、`hasAudio`。

10. 返回结果
   - 返回最终视频路径、片段列表、输出目录、审核文件路径。
   - 若任何平台未生成，调用方必须在 `episode.yaml` 的 `outputs.platforms` 写明原因。

## AI Video 两阶段交付约束

### 母板审核阶段（`master_review_gate`）

- 只允许写入 `episodes/<episode-name>/rewrite/`、`episodes/<episode-name>/routes/whiteboard/` 和 `episode.yaml`。
- 必须运行 `python3 scripts/build_review_site.py` 刷新总审核页。
- `production.master.review_url` 和 `raw_inputs_manifest.yaml.review_url` 必须指向 `review/index.html#<episode-name>`。
- 不得生成或复制任何正式平台成片到项目根 `dist/`。

### 平台交付阶段（`platform_delivery`）

正式平台目录固定为：

```text
dist/YYYY-MM-DD/<platform>/<中文论题名>/
```

每个平台交付目录必须包含：

- `<中文论题名>-<平台中文名>-<比例>-vNN-whiteboard.mp4`
- 同名 `.srt`
- `<中文论题名>-封面-vNN.jpg`
- `发布文案.md`

`发布文案.md` 必须包含平台化爆款标题候选、推荐描述、标签建议和封面钩子。封面图是独立交付资产，应表达视频主题与好奇心钩子，不要用普通视频截图临时代替。缺少任一关键交付物时，`episode.yaml.outputs.platforms.<platform>.status` 不得标记为 `generated`。

## Hard Rules

- 全链路路径必须使用绝对路径，subagent 指令里不能传变量名。
- `PYTHON_PATH` 来自步骤 1，必须传给步骤 7 和步骤 8。
- 图片、duration、视频片段都必须保持 storyboard scene 顺序。
- duration 单位始终是毫秒。
- 正式平台交付必须传 `--target-width` 和 `--target-height`，禁止横屏母版补边套竖屏。
- 生图必须使用真实 Provider，不允许 mock fallback。
- 总审核页是 `review/index.html`，主题锚点是 `review/index.html#<episode-name>`；不要创建每视频独立审核页。
- 平台交付必须同时写回 `video/subtitle/cover/post_info/date/status/aspect_ratio/route`。
- TTS 配音使用 `tts-voice-synthesis` skill，音频文件为 `audio/narration.wav`。
- `enableTts` 参数控制是否启用 TTS；默认启用，设为 `false` 可生成无声视频。

## Files

- `references/storyboard-parser.md`：SRT 语义分组并生成 `storyboard.json`。
- `references/image-generator.md`：真实生图、审核清单、内容约束。
- `scripts/check_env.py`：环境预检。
- `scripts/workflow_helper.py`：`init-dirs`、`gen-prompts`、`merge-videos`、`merge-videos-with-audio`。
- `scripts/generate-storyboard.py`：根据 SRT 和 `groups.json` 生成 storyboard。
- `scripts/generate-image.py`：Jimeng/OpenAI 生图 Provider dispatcher。
- `scripts/prompt_template.py`：教学白板提示词模板和禁止项。

### TTS 相关（`tts-voice-synthesis` skill）

- `tts-voice-synthesis/scripts/generate_tts.py`：读取 tts_config.yaml，逐 scene 调用 mimo-tts 生成音频并合并。
- `tts-voice-synthesis/scripts/test_tts.py`：TTS API 连通性测试（调用 mimo-tts ping）。
- `tts-voice-synthesis/references/directing-guide.md`：导演模式使用指南，Agent 设计配音方案的参考。
- `tts-voice-synthesis/references/tts-config-schema.md`：tts_config.yaml 的完整 schema 文档。
     - 模型：默认继承主 agent（不传 model 参数）。本步骤为脚本调用任务，无需多模态。
