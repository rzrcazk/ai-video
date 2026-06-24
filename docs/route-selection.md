# 路线选择指南

每次处理新参考视频时，默认优先选择 `remotion` 作为主路线。默认不并行生成多个路线版本，但同一条 Remotion 路线下应尽量同时生成三平台版本。

## 快速判断

| 路线 | 最适合 | 输入 | 输出特点 |
| --- | --- | --- | --- |
| Remotion | 默认主路线，快速 SRT 驱动的信息图视频 | 原创 SRT | 自动分镜、React 场景、适合批量生成三平台版本 |
| HyperFrames | 备用精品路线，教学/科普/产品讲解 | 文稿、音频、字幕、素材 | 设计感强、转场和音画同步可控 |
| Whiteboard | 参考视频改写成原创白板讲解 | 参考视频 + 原字幕 | 板书、手绘、流程推导、笔记感 |

## 选择 Remotion

选择条件：

- 已经有质量较好的原创 SRT。
- 目标是快速生成信息图式视频。
- 允许画面风格偏模板化、批量化。
- 更关心产能和自动分镜，而不是复杂转场。
- 希望默认覆盖抖音、Bilibili、小红书三平台规格。

主要引用：

`/Volumes/juanshen/github/remotion视频工作流/skills/srt-remotion-video`

### Remotion 三平台输出

同一条 episode 的正式成片放在：

```text
episodes/<episode-name>/dist/platforms/
├── douyin/<YYYY-MM-DD>/<episode-name>-douyin-3x4-vNN.mp4
├── bilibili/<YYYY-MM-DD>/<episode-name>-bilibili-16x9-vNN.mp4
└── xiaohongshu/<YYYY-MM-DD>/<episode-name>-xiaohongshu-9x16-vNN.mp4
```

平台规格固定为：

- 抖音：`3:4`
- Bilibili：`16:9`
- 小红书：`9:16`

如果某个平台没有生成，需要在 `episode.yaml` 的 `outputs.platforms.<platform>.status` 和 `notes` 里记录原因。

## 选择 HyperFrames

选择条件：

- Remotion 已经无法满足当前视频的表达需求。
- 希望做一条更精致的教学、科普、产品讲解或开源项目解说视频。
- 需要自然音频、字幕、章节节奏、转场和视觉风格统一。
- 愿意为单条视频投入更多设计和调试时间。

主要参考：

`/Volumes/juanshen/github/ai-video-hyperframes`

## 选择 Whiteboard

选择条件：

- 输入是参考视频和参考字幕。
- 目标是保留讲解结构，但改写成原创脚本。
- 画面适合白板、公式、流程图、概念图或教学板书。

主要引用：

`/Users/yanjuan/.codex/skills/reference-to-whiteboard-video`

## 默认决策

不确定时按以下顺序判断：

1. 如果用户已有原创 SRT 或目标是快速产出，选 `remotion`。
2. 如果用户明确要白板、手绘、板书，选 `whiteboard`。
3. 如果用户重视视频质感、音画同步和转场，且 Remotion 难以满足，选 `hyperframes`。
