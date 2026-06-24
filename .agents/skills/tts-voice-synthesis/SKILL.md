---
name: tts-voice-synthesis
description: 为视频生成 TTS 配音的决策层。Codex Agent 读取 storyboard 和 SRT，分析内容叙事结构，为每个场景设计配音方案（音色、风格标签、音频标签），输出 tts_config.yaml；脚本调用 mimo-tts 生成音频并合并。当用户要求生成配音、语音合成、TTS 配音时触发。
---

# TTS Voice Synthesis — 配音决策层

本 skill 是白板视频工作流的配音决策层。职责边界：

- ✅ **Agent 职责**：读取 storyboard + SRT → 分析内容叙事结构 → 为每个 scene 设计配音方案 → 输出 `tts_config.yaml`
- ✅ **脚本职责**：读取 `tts_config.yaml` → 逐 scene 调用 `mimo-tts` 生成音频 → 拼接合并 → 更新 `episode.yaml`
- ❌ 不做内容理解（那是 Agent 的事，不需要关键词匹配脚本）
- ❌ 不直接调用 MiMo TTS API（那是 `mimo-tts` skill 的事）

## 工作流程

```
storyboard.json + rewrite.srt + episode.yaml
        │
        ▼
  ┌─────────────────────────────┐
  │  Agent：分析内容，设计配音方案  │  ← references/directing-guide.md
  │  输出 tts_config.yaml        │
  └─────────────┬───────────────┘
                │
                ▼
  ┌─────────────────────────────┐
  │  脚本：generate_tts.py       │
  │  读 config → 调 mimo-tts     │
  │  → 合并 → 写 episode.yaml    │
  └─────────────────────────────┘
                │
                ▼
        audio/narration.wav
```

### Step 1：Agent 读取输入

Agent 需要读取以下文件：

| 文件 | 路径 | 用途 |
|------|------|------|
| storyboard.json | `<episodeDir>/routes/whiteboard/storyboard/storyboard.json` | 分镜结构（scene 数量、segments、时间线） |
| rewrite.srt | `<episodeDir>/rewrite/rewrite.srt` | 原创口播字幕（完整文本） |
| script.md / rewrite.md | `<episodeDir>/rewrite/script.md` 或 `rewrite.md` | 原创口播稿（理解内容主题） |
| episode.yaml | `<episodeDir>/episode.yaml` | 选题元数据（标题、路线等） |

### Step 2：Agent 分析内容并设计配音方案

Agent 根据 `references/directing-guide.md` 的指南，完成以下分析：

1. **确定整体人设**：这期视频的讲述者是谁？（好奇探索者 / 严谨学者 / 故事大王 / 轻松朋友）
2. **绘制情感弧线**：从开场到结尾，情感如何变化？
3. **标注每个 scene 的叙事功能**：开场钩子 / 问题提出 / 反直觉对比 / 公式推导 / 举例 / 揭晓 / 总结……
4. **为每个 scene 设计配音指令**：style_tag（整体风格）、audio_tags（细粒度标签）、是否需要覆盖全局 voice_style

### Step 3：Agent 输出 tts_config.yaml

Agent 将配音决策写入 `<episodeDir>/tts_config.yaml`。完整 schema 见 `references/tts-config-schema.md`。

### Step 4：脚本执行生成

```bash
python3 <skill-dir>/scripts/generate_tts.py \
  --config <episodeDir>/tts_config.yaml \
  --storyboard <storyboard.json 路径> \
  --srt <rewrite.srt 路径>
```

### Step 5：脚本输出

- `<episodeDir>/audio/narration.wav` — 完整配音
- `<episodeDir>/audio/segments/scene_001.wav` ... — 分 scene 音频
- 更新 `episode.yaml` 的 `tts` 字段

## 快速模式

如果不需要逐场景精细设计（例如快速测试、简单内容），Agent 可以只填 `tts_config.yaml` 的 `global` 部分，不填 `scenes`。脚本会用全局配置对所有 scene 统一生成。

更简单的快速模式：不写 tts_config.yaml，直接用命令行参数：

```bash
python3 <skill-dir>/scripts/generate_tts.py \
  --srt <rewrite.srt 路径> \
  --voice-style "清晰明亮的青年男声，吐字清楚，语速适中"
```

此模式下没有 storyboard 分 scene，按 SRT cue 逐条生成。默认自动使用 `assets/voices/base.mp3` 克隆音色。

### 指定其他参考音频

如果项目中有满意的参考音频，可以使用 MiMo 的 voiceclone 模型复刻音色：

```bash
python3 <skill-dir>/scripts/generate_tts.py \
  --srt <rewrite.srt 路径> \
  --clone-audio assets/voices/base.mp3
```

或在 tts_config.yaml 的 global 中设置：

```yaml
global:
  model: "mimo-v2.5-tts-voiceclone"
  clone_audio: "assets/voices/base.mp3"
  voice_style: "用清晰自然的语调讲解科普内容"
```

clone 模型下，voice_style 作为风格指令（放在 user content），clone_audio 作为音色来源。

## 与白板工作流的集成

在 `whiteboard-video-workflow` 的步骤 7.5 中使用本 skill，流程分为四步：

### 7.5a Agent 配音决策（由 Codex agent 完成，不调用外部 LLM）

1. Agent 读取 `<storyboardDir>/storyboard.json`（步骤 3 产物）和 `<episodeDir>/rewrite/rewrite.srt`
2. Agent 参考 `references/directing-guide.md`，分析每个 scene 的叙事功能，设计配音方案
3. Agent 输出配音决策文件：`<episodeDir>/tts_config.yaml`（schema 见 `references/tts-config-schema.md`）

### 7.5b 生成分段音频（subagent 并行，任务队列模式）

- 启动 4 个 subagent，以任务队列模式消费场景列表
- 每个 subagent 从队列取下一个未处理的 scene，生成音频后取下一个（快的多干，慢的少干）
- 每个 subagent 运行：`python3 <tts-skill-dir>/scripts/generate_tts.py --config <tts_config.yaml> --storyboard <storyboard.json> --srt <rewrite.srt> --record-timing <timing片段路径> --output-dir <该subagent的输出目录>`
- 主 Agent 合并各 subagent 的 timing 片段为统一的 `<episodeDir>/audio/tts_timing.json`
- 模型：默认继承主 agent（不传 model 参数）。本步骤为脚本调用任务，无需多模态。
- 如需快速模式（无逐场景设计），可用：`python3 <tts-skill-dir>/scripts/generate_tts.py --srt <rewrite.srt> --voice-style "<音色描述>" --record-timing <timing路径>`

### 7.5c 校准时长

- 运行：`python3 <tts-skill-dir>/scripts/calibrate_tts.py --timing <episodeDir>/audio/tts_timing.json --output-dir <episodeDir>/audio/`
- 脚本对每个 scene 计算偏差：
  - 偏差 ≤10%：不调整
  - 偏差 >10%：用 ffmpeg atempo 调速（0.9x-1.1x）
- 输出：
  - `<episodeDir>/audio/narration_calibrated.wav`：校准后的完整配音
  - `<episodeDir>/audio/tts_timing_calibrated.json`：校准时长明细
  - `<episodeDir>/audio/calibration_report.json`：需要回写 SRT 的场景清单（如有）

### 7.5d 自动回写（仅在 calibration_report.json 中 needs_srt_rewrite=true 时）

- Agent 读取 `calibration_report.json` 中的 `scenes_to_rewrite`
- 根据 `suggestion` 修改 `storyboard.json` 中对应 scene 的文本（拆分/精简/合并字幕）
- 重走 7.5b-7.5c（最多 1 轮重试）
- 如果重试后仍有场景超阈值，记录到 `episode.yaml` 中人工处理

### 输出

- `<episodeDir>/audio/narration_calibrated.wav`：校准后的完整配音（供步骤 8 合并）
- 如果跳过此步骤，最终视频将无声
- `<tts-skill-dir>` 为 `.agents/skills/tts-voice-synthesis`

## 与 Remotion 工作流的集成

Remotion 工作流也可使用本 skill 生成配音，流程相同。区别是 storyboard 路径可能不同。

## Agent 分析维度

Agent 在设计配音方案时，应考虑以下维度：

### 整体人设（overall_persona）

| 人设 | 适合内容 | voice_style 方向 |
|------|----------|-----------------|
| 好奇探索者 | 反直觉科普、概率、思维实验 | 清晰明亮，带点好奇和活力 |
| 严谨学者 | 数学推导、物理证明、公式讲解 | 清晰专业，逻辑重音突出 |
| 故事大王 | 历史、传记、叙事性强的内容 | 清晰有叙事感，节奏有起伏 |
| 轻松朋友 | 日常科普、生活常识、趣味知识 | 清晰自然，像在课堂上聊天 |

**音色原则**：科普视频需要清晰明亮的声音，避免低沉磁性。voice_style 统一用清晰基调，场景情绪变化通过 style_tag 控制。如有满意的参考音频，优先使用音色克隆模式（`clone_audio`）。

### 情感弧线（emotional_arc）

白板科普视频的典型弧线：

```
悬念开场 → 反直觉冲击 → 严谨推导 → 逐步揭晓 → 恍然大悟 → 总结收束
  好奇        惊讶         严肃       期待       欣慰       平静
```

### 场景叙事功能

每个 scene 在叙事中的角色决定了配音策略。详见 `references/directing-guide.md` 的"叙事功能 → 配音策略映射表"。

## episode.yaml tts 字段

脚本执行后会更新 `episode.yaml` 的 `tts` 字段：

```yaml
tts:
  provider: "mimo"
  model: "mimo-v2.5-tts-voicedesign"
  config_path: "tts_config.yaml"
  audio_path: "audio/narration.wav"
  generated_at: "2026-06-23T12:00:00"
  duration_ms: 169300
  scene_count: 11
  overall_persona: "好奇探索者"
  emotional_arc: "悬念 → 惊讶 → 推导 → 恍然大悟 → 总结"
```

## 脚本命令

### 主模式（推荐）

```bash
python3 <skill-dir>/scripts/generate_tts.py \
  --config <tts_config.yaml 路径> \
  --storyboard <storyboard.json 路径> \
  --srt <rewrite.srt 路径>
```

### 快速模式

```bash
python3 <skill-dir>/scripts/generate_tts.py \
  --srt <rewrite.srt 路径> \
  --voice-style "温暖磁性的男声"
```

### 可选参数

| 参数 | 说明 |
|------|------|
| `--output-dir` | 输出目录（默认：srt 同级的 `../audio`） |
| `--clone-audio` | 音色克隆参考音频路径（mp3/wav），使用 voiceclone 模型 |
| `--mimo-tts-dir` | mimo-tts skill 目录（默认自动推导） |
| `--skip-existing` | 跳过已有的 narration.wav |
| `--dry-run` | 预览模式，不实际调用 API |
| `--env-file` | .env 文件路径 |

### API 测试

```bash
python3 <skill-dir>/scripts/test_tts.py
```

## 环境配置

API 配置（`MIMO_API_KEY`、`MIMO_BASE_URL`）统一在 `mimo-tts` skill 的 `.env` 中维护，本 skill 不需要单独配置 `.env`。脚本会自动加载 `mimo-tts/.env`。

如需临时覆盖，可通过 `--env-file` 参数指定其他 .env 文件，或在项目根目录 `.env` 中设置。

## 注意事项

1. **API 限制**：单次请求文本最大 4096 字符。脚本会自动在标点处断句分段。
2. **音频格式**：输出 WAV（24kHz，来自 mimo-tts 流式输出）。
3. **调用方式**：脚本通过 `subprocess` 调用 `mimo-tts/scripts/mimo_tts.py synthesize`，不直接调用 API。
4. **音色描述写法**：voice_style 传给 mimo-tts 的 `--voice-style` 参数。科普视频默认用"清晰明亮"类描述，避免"磁性、低沉"。如有参考音频，优先使用 clone_audio 音色克隆模式。详见 `references/directing-guide.md`。
5. **音频标签注入**：style_tag 以 `(标签)` 格式放在文本开头；audio_tags 以 `[标签]` 格式放在文本中。这些都注入到 `role: assistant` content 中。

## 参考文档

- [directing-guide.md](references/directing-guide.md) — 导演模式使用指南、叙事功能映射、配音策略
- [tts-config-schema.md](references/tts-config-schema.md) — tts_config.yaml 完整 schema 和示例
