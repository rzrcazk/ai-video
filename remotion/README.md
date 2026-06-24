# Remotion 路线

本目录用于记录 Remotion 路线说明、历史/临时入口和跨 episode 共享说明。当前项目默认主路线是 Whiteboard；Remotion 用于快出信息图、字幕节拍驱动视频，或需要稳定三平台批量生成的场景。单条视频的路线项目优先放在：

`episodes/<episode-name>/routes/remotion/`

单条视频的正式三平台成片优先放在：

`episodes/<episode-name>/dist/platforms/<platform>/<YYYY-MM-DD>/`

不要把新的正式成片散放到根目录 `remotion/抖音/`、`remotion/bilibili/` 等位置；这些目录只作为历史或临时入口保留。

## 适用场景

- 已有原创 SRT。
- 希望快速自动分镜。
- 输出信息图式、结构图式、字幕节拍驱动的视频。
- 需要尽量一次生成抖音 `3:4`、Bilibili `16:9`、小红书 `9:16` 三个平台版本。

## 外部引用

- Skill：`/Volumes/juanshen/github/remotion视频工作流/skills/srt-remotion-video`
- Best practices：`/Volumes/juanshen/github/remotion视频工作流/skills/remotion-best-practices`
