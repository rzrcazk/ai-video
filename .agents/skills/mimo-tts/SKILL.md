---
name: mimo-tts
description: MiMo TTS 底层 API 调用工具。纯 API wrapper，封装小米 MiMo-V2.5-TTS 系列三种模型（预置音色 / 音色描述 / 音色克隆）的调用接口，支持流式和非流式合成。当需要调用 TTS API、生成语音、测试 TTS 接口、查询预置音色时触发。不包含业务逻辑，其他 skill 应调用本 skill 获取音频能力。
---

# MiMo TTS — 底层 API 调用 Skill

本 skill 是 MiMo TTS 的**底层 API wrapper**，只负责「给文本 + 参数 → 返回音频」。

**职责边界**：
- ✅ 封装 MiMo TTS API 调用（三种模型、流式/非流式）
- ✅ 预置音色查询、风格标签参考
- ✅ API 连通性测试
- ❌ 不读 SRT、不写 episode.yaml、不做分段合并
- ❌ 不包含业务逻辑（业务层由 `tts-voice-synthesis` 等 skill 处理）

## 环境配置

在项目 `.env` 或 skill 目录 `.env` 中配置：

```bash
MIMO_API_KEY=your_api_key_here           # 必需
MIMO_BASE_URL=https://api.xiaomimimo.com/v1  # 可选，有默认值
```

配置优先级：环境变量 > `.env` 文件 > 默认值。

## 三种模型

| 模型类型 | Model ID | 用途 | 需要的参数 |
|----------|----------|------|-----------|
| 预置音色 | `mimo-v2.5-tts` | 使用内置精品音色 | `--preset-voice`（可选） |
| 音色描述 | `mimo-v2.5-tts-voicedesign` | 通过文本描述定制音色 | `--voice-style`（必填） |
| 音色克隆 | `mimo-v2.5-tts-voiceclone` | 基于音频样本复刻音色 | `--clone-audio`（必填） |

模型选择由参数自动推断，也可用 `--model` 显式指定：
- 传了 `--clone-audio` → clone 模型
- 传了 `--voice-style`（无 `--preset-voice`）→ design 模型
- 其他情况 → preset 模型

## 命令一览

```bash
SKILL_DIR="<skill-dir>/scripts"
```

### 1. 语音合成 (`synthesize`)

```bash
# 基础：音色描述模式
python3 $SKILL_DIR/mimo_tts.py synthesize \
  --text "生日悖论是一个有趣的概率问题" \
  --voice-style "清晰严谨的男声，语速适中" \
  --output output.wav

# 预置音色模式
python3 $SKILL_DIR/mimo_tts.py synthesize \
  --text "Hello world" \
  --preset-voice Chloe \
  --output output.wav

# 音色克隆模式
python3 $SKILL_DIR/mimo_tts.py synthesize \
  --text "要合成的文本" \
  --clone-audio reference_voice.mp3 \
  --output output.wav

# 流式模式（低延迟）
python3 $SKILL_DIR/mimo_tts.py synthesize \
  --text "长文本..." \
  --voice-style "温柔女声" \
  --stream \
  --output output.wav

# 从文件读取文本
python3 $SKILL_DIR/mimo_tts.py synthesize \
  --text-file script.txt \
  --voice-style "活力青年男声" \
  --output output.wav

# 音频标签控制（标签嵌在文本中）
python3 $SKILL_DIR/mimo_tts.py synthesize \
  --text "(磁性)夜已经深了，城市还在呼吸。" \
  --output output.wav

# 智能润色（design 模型专属）
python3 $SKILL_DIR/mimo_tts.py synthesize \
  --text "简短文本" \
  --voice-style "年轻男声" \
  --optimize-text \
  --output output.wav

# 仅预览请求，不调用 API
python3 $SKILL_DIR/mimo_tts.py synthesize \
  --text "测试" \
  --voice-style "磁性男声" \
  --dry-run
```

### 2. 列出预置音色 (`list-voices`)

```bash
# 表格形式
python3 $SKILL_DIR/mimo_tts.py list-voices

# JSON 格式
python3 $SKILL_DIR/mimo_tts.py list-voices --json

# 同时显示风格标签速查表
python3 $SKILL_DIR/mimo_tts.py list-voices --show-styles
```

### 3. 测试连通性 (`ping`)

```bash
# 基础测试
python3 $SKILL_DIR/mimo_tts.py ping

# 自定义测试文本并保存
python3 $SKILL_DIR/mimo_tts.py ping --text "测试语音" --save-test test/ping.wav
```

## 风格控制速查

### 自然语言控制

放在 `--voice-style` 参数中（对应 `role: user` content）：

```
--voice-style "用轻快上扬的语调，语速稍快，带着压抑不住的激动"
```

### 音频标签控制

直接嵌入 `--text` 的文本中（对应 `role: assistant` content）：

**整体风格标签**（文本开头）：
```text
(风格1 风格2)待合成内容
```

支持括号格式：`()`、`（）`、`[]`

**风格类型**：

| 类型 | 示例 |
|------|------|
| 基础情绪 | 开心 / 悲伤 / 愤怒 / 恐惧 / 惊讶 / 兴奋 / 委屈 / 平静 / 冷漠 |
| 复合情绪 | 怅然 / 欣慰 / 无奈 / 愧疚 / 释然 / 嫉妒 / 厌倦 / 忐忑 / 动情 |
| 整体语调 | 温柔 / 高冷 / 活泼 / 严肃 / 慵懒 / 俏皮 / 深沉 / 干练 / 凌厉 |
| 音色定位 | 磁性 / 醇厚 / 清亮 / 空灵 / 稚嫩 / 苍老 / 甜美 / 沙哑 / 醇雅 |
| 人设腔调 | 夹子音 / 御姐音 / 正太音 / 大叔音 / 台湾腔 |
| 方言 | 东北话 / 四川话 / 河南话 / 粤语 |
| 唱歌 | 唱歌 / sing / singing |

**细粒度音频标签**（文本任意位置）：

| 类型 | 示例 |
|------|------|
| 语速与节奏 | 吸气 / 深呼吸 / 叹气 / 长叹一口气 / 喘息 / 屏息 |
| 情绪状态 | 紧张 / 害怕 / 激动 / 疲惫 / 委屈 / 撒娇 / 心虚 / 震惊 / 不耐烦 |
| 语音特征 | 颤抖 / 声音颤抖 / 变调 / 破音 / 鼻音 / 气声 / 沙哑 |
| 哭笑表达 | 笑 / 轻笑 / 大笑 / 冷笑 / 抽泣 / 呜咽 / 哽咽 / 嚎啕大哭 |

### 导演模式

对表演要求高时，用自然语言从三个维度描述（放在 `--voice-style` 中）：

```
--voice-style "【角色】百年门阀大当家，性格冷峻疏离。【场景】在祠堂阴影里拒绝私奔。【指导】冰冷慵懒的低音御姐，语速极慢，实音重且硬。"
```

## 预置音色列表

| 音色名 | Voice ID | 语言 | 性别 |
|--------|----------|------|------|
| MiMo-默认 | `mimo_default` | 自适应 | — |
| 冰糖 | `冰糖` | 中文 | 女性 |
| 茉莉 | `茉莉` | 中文 | 女性 |
| 苏打 | `苏打` | 中文 | 男性 |
| 白桦 | `白桦` | 中文 | 男性 |
| Mia | `Mia` | 英文 | 女性 |
| Chloe | `Chloe` | 英文 | 女性 |
| Milo | `Milo` | 英文 | 男性 |
| Dean | `Dean` | 英文 | 男性 |

## API 限制

- 单次请求文本最大 **4096 字符**
- 音色克隆参考音频最大 **10 MB**（支持 mp3、wav）
- 流式输出音频格式为 `pcm16`，采样率 **24kHz**
- `mimo-v2.5-tts-voicedesign` 和 `mimo-v2.5-tts-voiceclone` 的低延迟流式**暂未上线**（降级为兼容模式）

## 输出格式

所有命令的元信息以 JSON 输出到 stdout，方便其他脚本解析：

```json
{
  "file": "/absolute/path/to/output.wav",
  "model": "mimo-v2.5-tts-voicedesign",
  "prompt_tokens": 100,
  "completion_tokens": 50,
  "total_tokens": 150
}
```

## 与其他 Skill 的关系

```
mimo-tts（本 skill）          ← 底层 API wrapper
  ↑ 被调用
tts-voice-synthesis           ← 配音决策层（Agent 分析内容 → tts_config.yaml → 调用本 skill）
  ↑ 被调用
whiteboard-video-workflow     ← 视频工作流（白板动画 + 配音合并）
srt-remotion-video            ← 视频工作流（Remotion + 配音）
```

## 参考文档

- [API 参考](references/api-reference.md) — 完整 API 参数、请求/响应格式、错误码
- [MiMo TTS 官方文档](https://platform.xiaomimimo.com/docs)
