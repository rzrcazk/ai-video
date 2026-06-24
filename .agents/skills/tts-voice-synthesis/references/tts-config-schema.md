# tts_config.yaml Schema 文档

## 概述

`tts_config.yaml` 是 Codex Agent 的配音决策产物，由 `generate_tts.py` 脚本读取执行。

## 完整 Schema

```yaml
# 全局配置（所有 scene 的默认值，可被 scene 级配置覆盖）
global:
  # 模型选择
  model: "mimo-v2.5-tts-voicedesign"  # 音色描述模式（推荐）
  # model: "mimo-v2.5-tts"           # 预置音色模式

  # 音色描述（design 模型必填）
  voice_style: "温暖磁性的男声，语速平稳，带点轻松幽默"

  # 预置音色（preset 模型使用）
  # preset_voice: "苏打"

# 逐场景配置（可选，不填则全部用 global）
scenes:
  - scene_id: "scene_001"           # 必须与 storyboard.json 中的 id 一致
    narrative_function: "开场设悬念"  # Agent 对场景叙事功能的判断（仅记录）
    voice_style: null                # null = 继承 global；填值 = 覆盖
    style_tag: "好奇"                # 整体风格标签，放在文本开头：(好奇)文本
    audio_tags: []                   # 细粒度标签列表，放在文本中：[标签]

  - scene_id: "scene_002"
    narrative_function: "反直觉对比"
    style_tag: "惊讶"
    audio_tags: []

  - scene_id: "scene_005"
    narrative_function: "公式推导"
    style_tag: "严肃"
    voice_style: "清晰严谨的男声，语速稍慢，逻辑重音突出"  # 覆盖 global
    audio_tags: []

  - scene_id: "scene_011"
    narrative_function: "总结收束"
    style_tag: "欣慰"
    audio_tags: ["笑"]

# 元信息（Agent 填写，供参考和 episode.yaml 写回）
meta:
  content_summary: "数学科普：生日悖论，24人超50%概率"
  overall_persona: "好奇探索者"
  emotional_arc: "悬念 → 惊讶 → 严谨推导 → 恍然大悟 → 总结"
  analyzed_at: "2026-06-23T12:00:00"
```

## 字段说明

### global（必填）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `model` | string | 是 | MiMo TTS 模型。`mimo-v2.5-tts-voicedesign`（音色描述）、`mimo-v2.5-tts`（预置音色）、`mimo-v2.5-tts-voiceclone`（音色克隆） |
| `voice_style` | string | design 模型必填 | 音色描述，传给 mimo-tts 的 `--voice-style`。可使用简单描述或导演模式三段式 |
| `clone_audio` | string | clone 模型必填 | 音色克隆参考音频路径（mp3/wav，≤10MB）。传入后自动使用 voiceclone 模型 |
| `preset_voice` | string | preset 模型必填 | 预置音色名称，如 `苏打`、`冰糖`、`白桦` |

### scenes（可选）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `scene_id` | string | 是 | 场景 ID，必须与 `storyboard.json` 中的 `scenes[].id` 一致 |
| `narrative_function` | string | 否 | Agent 对场景叙事功能的判断（仅记录，不影响生成） |
| `voice_style` | string \| null | 否 | null = 继承 global；填值 = 覆盖该 scene 的音色 |
| `style_tag` | string \| null | 否 | 整体风格标签，如 `好奇`、`惊讶`、`严肃`。放在文本开头 `(标签)文本` |
| `audio_tags` | list[string] | 否 | 细粒度音频标签，如 `["笑"]`、`["深呼吸"]`。放在文本中 `[标签]` |

### meta（可选）

| 字段 | 类型 | 说明 |
|------|------|------|
| `content_summary` | string | 内容摘要 |
| `overall_persona` | string | 整体讲述者人设（如 `好奇探索者`、`严谨学者`） |
| `emotional_arc` | string | 情感弧线描述 |
| `analyzed_at` | string | Agent 分析时间（ISO 8601） |

## 快速模式示例

只需要全局配置，不需要逐场景设计时，省略 `scenes`：

```yaml
global:
  model: "mimo-v2.5-tts-voicedesign"
  voice_style: "清晰明亮的青年男声，吐字清楚，语速适中"

meta:
  content_summary: "数学科普：生日悖论"
  overall_persona: "好奇探索者"
  emotional_arc: "统一风格"
  analyzed_at: "2026-06-23T12:00:00"
```

### 音色克隆模式示例

使用参考音频克隆音色（推荐，效果更稳定）：

```yaml
global:
  model: "mimo-v2.5-tts-voiceclone"
  clone_audio: "assets/voices/base.mp3"
  voice_style: "用清晰自然的语调讲解科普内容"

meta:
  content_summary: "数学科普：生日悖论"
  overall_persona: "好奇探索者"
  emotional_arc: "好奇 → 惊讶 → 严肃推导 → 恍然大悟"
  analyzed_at: "2026-06-24T08:00:00"
```

## 标签注入规则

脚本在调用 mimo-tts 前，会将标签注入到合成文本中：

### style_tag 注入

```yaml
scenes:
  - scene_id: "scene_001"
    style_tag: "好奇"
```

原始文本：`一间教室里有24个人，至少两个人同一天生日，这个概率有多大？`

注入后：`(好奇)一间教室里有24个人，至少两个人同一天生日，这个概率有多大？`

### audio_tags 注入

```yaml
scenes:
  - scene_id: "scene_011"
    style_tag: "欣慰"
    audio_tags: ["笑"]
```

原始文本：`所以，24人中出现同天生日的概率确实超过50%。`

注入后：`(欣慰)所以，24人中出现同天生日的概率确实超过50%。[笑]`

audio_tags 默认追加在文本末尾。如果需要精确控制位置，Agent 可以直接在 tts_config 的 voice_style 中使用导演模式，或在生成后手动调整。

## 导演模式 voice_style 示例

当需要精细控制时，voice_style 可以使用导演模式三段式：

```yaml
scenes:
  - scene_id: "scene_001"
    narrative_function: "开场设悬念"
    voice_style: |
      【角色】一位年轻的好奇科普博主，喜欢用反直觉的例子带观众思考。
      【场景】正在向观众抛出一个概率谜题，语气中带着"你绝对猜不到"的悬念。
      【指导】语速中等偏快，语调上扬，重音放在数字上，尾音微微拖长制造悬念感。
    style_tag: null  # 导演模式下通常不需要额外的 style_tag
```

## 约束

1. `scenes` 中的 `scene_id` 必须与 `storyboard.json` 中的 `scenes[].id` 完全一致
2. 如果 `scenes` 中缺少某个 scene_id，该 scene 将使用 `global` 配置
3. 如果 `scenes` 中有多余的 scene_id（不在 storyboard 中），脚本会忽略并警告
4. `style_tag` 和 `audio_tags` 的标签值必须是 MiMo TTS 支持的标签（见 directing-guide.md 速查表）
