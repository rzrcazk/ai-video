# MiMo TTS API 参考文档

## 概述

小米 MiMo TTS（Text-to-Speech）API 提供高质量的语音合成服务，支持三种模式：

| 模式 | Model ID | 特点 |
|------|----------|------|
| 预置音色 | `mimo-v2.5-tts` | 内置精品音色，支持唱歌模式 |
| 音色描述 | `mimo-v2.5-tts-voicedesign` | 通过文本描述生成定制音色 |
| 音色克隆 | `mimo-v2.5-tts-voiceclone` | 从音频样本复刻音色 |

## API 端点

```
POST https://api.xiaomimimo.com/v1/chat/completions
```

## 认证

```bash
Authorization: Bearer <MIMO_API_KEY>
```

## ⚠️ 核心调用规则

1. **目标文本**必须放在 `role: assistant` 的消息中，不可放在 `role: user` 消息内。
2. `role: user` 消息为可选参数，用于传入风格指令或对话历史（内容不会出现在合成语音中）。
3. 使用 `mimo-v2.5-tts-voicedesign` 时，`role: user` 消息为**必填**。
4. 流式调用时，音频格式请指定 `pcm16`，采样率 24kHz。

## 请求参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `model` | string | 是 | 模型名称 |
| `messages` | array | 是 | 消息数组 |
| `messages[].role` | string | 是 | `"user"` 或 `"assistant"` |
| `messages[].content` | string | 是* | user: 风格指令（design 模型必填）；assistant: 合成文本（最大 4096 字符） |
| `audio` | object | 否 | 音频配置 |
| `audio.format` | string | 否 | `"wav"`（非流式）或 `"pcm16"`（流式） |
| `audio.voice` | string | 否 | 预置音色 ID（preset）或 base64 音频（clone） |
| `audio.optimize_text_preview` | boolean | 否 | 仅 design 模型，智能润色文本 |
| `stream` | boolean | 否 | 是否流式输出（默认 `false`） |

## 模型详解

### mimo-v2.5-tts（预置音色）

使用内置精品音色，支持通过自然语言和音频标签控制风格。

```json
{
  "model": "mimo-v2.5-tts",
  "messages": [
    {"role": "user", "content": "用温暖亲切的语气"},
    {"role": "assistant", "content": "生日悖论是一个有趣的概率问题。"}
  ],
  "audio": {
    "format": "wav",
    "voice": "冰糖"
  }
}
```

**预置音色 ID**：`mimo_default`、`冰糖`、`茉莉`、`苏打`、`白桦`、`Mia`、`Chloe`、`Milo`、`Dean`

### mimo-v2.5-tts-voicedesign（音色描述）

通过文字描述生成定制音色，`user` 消息必填。

```json
{
  "model": "mimo-v2.5-tts-voicedesign",
  "messages": [
    {"role": "user", "content": "沉稳磁性的男声，语速适中"},
    {"role": "assistant", "content": "薛定谔的猫是一个思想实验。"}
  ],
  "audio": {
    "format": "wav",
    "optimize_text_preview": true
  }
}
```

**音色描述维度**：

| 维度 | 示例 |
|------|------|
| 性别与年龄 | `"young woman in her mid-20s"`、`"五十多岁的中年男性"` |
| 音色/质感 | `"deep and gravelly"`、`"丝滑醇厚、带着磁性"` |
| 情绪/语气 | `"warm and confident"`、`"温柔但带着一丝疲惫"` |
| 语速/节奏 | `"slow and deliberate"`、`"语速极快，像连珠炮"` |
| 角色/人设 | `narrator`、`podcast host`、`评书先生` |
| 场景描写 | `narrating a nature documentary`、`在给投资人路演` |

**写法建议**：
- 1-4 句即可，核心特征比堆砌维度更重要
- 避免矛盾特征（如"稚嫩童声 + CEO 气场"）
- 避免音质效果词（混响、回声、EQ、压缩）
- 中英文均可

### mimo-v2.5-tts-voiceclone（音色克隆）

从参考音频复刻音色，需提供 base64 编码的参考音频。

```json
{
  "model": "mimo-v2.5-tts-voiceclone",
  "messages": [
    {"role": "user", "content": ""},
    {"role": "assistant", "content": "AI Skill 是一种扩展 AI 能力的机制。"}
  ],
  "audio": {
    "format": "wav",
    "voice": "data:audio/mpeg;base64,<BASE64_AUDIO>"
  }
}
```

**参考音频要求**：
- 格式：mp3、wav
- 大小：base64 编码后不超过 10 MB
- 时长：建议 10-30 秒
- 质量：清晰无噪音，自然说话，避免背景音乐

**Base64 前缀格式**：`data:{MIME_TYPE};base64,$BASE64_AUDIO`
- `audio/mpeg`（mp3）或 `audio/wav`（wav）

## 风格控制

### 自然语言控制

放在 `role: user` content 中：

```
用轻快上扬的语调向领导报喜，语速稍快，带着查到成绩后压抑不住的激动与小骄傲。
```

支持导演模式（角色 + 场景 + 指导）：

```
【角色】百年门阀大当家。【场景】在祠堂拒绝私奔。【指导】冰冷慵懒低音御姐，语速极慢。
```

### 音频标签控制

放在 `role: assistant` content 中。

**整体风格标签**（文本开头）：`(风格1 风格2)文本内容`

括号格式：`()`、`（）`、`[]`

**风格类型**：

| 类型 | 值 |
|------|-----|
| 基础情绪 | 开心 / 悲伤 / 愤怒 / 恐惧 / 惊讶 / 兴奋 / 委屈 / 平静 / 冷漠 |
| 复合情绪 | 怅然 / 欣慰 / 无奈 / 愧疚 / 释然 / 嫉妒 / 厌倦 / 忐忑 / 动情 |
| 整体语调 | 温柔 / 高冷 / 活泼 / 严肃 / 慵懒 / 俏皮 / 深沉 / 干练 / 凌厉 |
| 音色定位 | 磁性 / 醇厚 / 清亮 / 空灵 / 稚嫩 / 苍老 / 甜美 / 沙哑 / 醇雅 |
| 人设腔调 | 夹子音 / 御姐音 / 正太音 / 大叔音 / 台湾腔 |
| 方言 | 东北话 / 四川话 / 河南话 / 粤语 |
| 唱歌 | 唱歌 / sing / singing |

> ⚠️ 唱歌模式必须在文本最开头添加 `(唱歌)` 标签。

**细粒度音频标签**（文本任意位置插入 `[标签]`）：

| 类型 | 值 |
|------|-----|
| 语速与节奏 | 吸气 / 深呼吸 / 叹气 / 长叹一口气 / 喘息 / 屏息 |
| 情绪状态 | 紧张 / 害怕 / 激动 / 疲惫 / 委屈 / 撒娇 / 心虚 / 震惊 / 不耐烦 |
| 语音特征 | 颤抖 / 声音颤抖 / 变调 / 破音 / 鼻音 / 气声 / 沙哑 |
| 哭笑表达 | 笑 / 轻笑 / 大笑 / 冷笑 / 抽泣 / 呜咽 / 哽咽 / 嚎啕大哭 |

## 响应格式

### 非流式

```json
{
  "id": "chatcmpl-xxx",
  "model": "mimo-v2.5-tts-voicedesign",
  "choices": [{
    "index": 0,
    "message": {
      "role": "assistant",
      "audio": {
        "data": "<base64_encoded_wav>",
        "format": "wav"
      }
    },
    "finish_reason": "stop"
  }],
  "usage": {
    "prompt_tokens": 100,
    "completion_tokens": 50,
    "total_tokens": 150
  }
}
```

### 流式

```
data: {"choices":[{"delta":{"audio":{"data":"<base64_pcm_chunk>"}}}]}
data: {"choices":[{"delta":{"audio":{"data":"<base64_pcm_chunk>"}}}]}
data: [DONE]
```

流式输出为 PCM16LE 格式，采样率 24kHz，单声道。

## 错误码

| 状态码 | 类型 | 原因 | 解决方案 |
|--------|------|------|----------|
| 400 | `invalid_request_error` | 文本超过 4096 字符 / 参数错误 | 分段处理 / 检查参数 |
| 401 | `authentication_error` | API Key 无效 | 检查 `MIMO_API_KEY` |
| 429 | `rate_limit_error` | 请求频率超限 | 增加请求间隔 |

## 流式支持状态

| 模型 | 低延迟流式 | 备注 |
|------|-----------|------|
| `mimo-v2.5-tts` | ✅ 已支持 | 实时返回流式响应 |
| `mimo-v2.5-tts-voicedesign` | ⏳ 暂未上线 | 降级为兼容模式（推理完成后一次性返回） |
| `mimo-v2.5-tts-voiceclone` | ⏳ 暂未上线 | 降级为兼容模式（推理完成后一次性返回） |
