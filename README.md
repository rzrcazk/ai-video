# ai-video

`ai-video` 是一个统一的 AI 视频生产工作台，用来管理“参考视频 + 字幕 → 原创改写 → 默认 Whiteboard 生成 → 三平台交付”的完整流程。

本项目采用引用模式：不复制 Remotion、HyperFrames、白板视频等已有工作流，只在这里组织选题、素材、改写稿、中间产物和最终交付物。

## 核心流程

1. 将参考视频、原字幕放入某个 `episodes/<episode-name>/reference/`。
2. 基于参考内容生成拉片分析、图文笔记或结构笔记。
3. 在 `rewrite/` 中产出原创口播稿和原创 SRT。
4. 默认选择 `whiteboard` 路线生成视频；只有明确需要快出信息图、稳定三平台批量生成或精品转场时，才选择 `remotion` 或 `hyperframes`。
5. 将对应路线的项目、配置或输出放入 `routes/<route>/`。
6. 当前正式交付物放入项目根 `dist/<YYYY-MM-DD>/<platform>/<论题>/`。
7. 旧版本先归档到 `archive/`，不要直接覆盖到无法追溯。

## 顶层结构

```text
ai-video/
├── episodes/       # 每个选题一个目录，集中保存参考、改写和各路线产物
├── remotion/       # Remotion 路线说明、历史/临时跨 episode 入口
├── whiteboard/     # 白板视频路线说明与产物入口
├── docs/           # 路线选择、外部工作流路径和操作说明
├── templates/      # 新 episode 模板
├── dist/           # 日期优先的正式交付物主存储
└── archive/        # 历史版本归档
```

说明：顶层 `hyperframes/` 曾用于保存 HyperFrames 备用路线说明，目前已归档到
`archive/project-notes/20260617-103820/hyperframes/`。HyperFrames 仍作为备用路线保留在文档规则中，实际使用时优先参考 `docs/external-workflows.md` 和外部项目路径。

## 路线选择

- `remotion`：默认主路线。已有原创 SRT 后，优先用它批量生成三平台视频。
- `hyperframes`：备用路线。只有精品教学/科普视频需要更强设计、转场、音频、字幕同步时再启用。
- `whiteboard`：想把参考视频改写为原创白板讲解，适合教学板书、流程推导、笔记感视频。

详细选择规则见 `docs/route-selection.md`。

## Episode 目录

新选题从 `templates/episode/` 复制一份到 `episodes/<episode-name>/`，然后填写 `episode.yaml`。

```text
episodes/<episode-name>/
├── reference/
├── rewrite/
├── routes/
│   ├── remotion/
│   ├── hyperframes/
│   └── whiteboard/
├── dist/
│   └── platforms/
│       ├── douyin/
│       ├── bilibili/
│       └── xiaohongshu/
└── episode.yaml
```

## 三平台输出

正式成片优先保存在 episode 内部：

```text
dist/
└── <YYYY-MM-DD>/
    ├── douyin/<中文论题名>/<中文论题名>-抖音-3x4-vNN.mp4
    ├── bilibili/<中文论题名>/<中文论题名>-B站-16x9-vNN.mp4
    └── xiaohongshu/<中文论题名>/<中文论题名>-小红书-9x16-vNN.mp4
```

平台规格固定为：

- 抖音：`3:4`
- Bilibili：`16:9`
- 小红书：`9:16`

目录先按计划发布日期，再按稳定英文平台名，最后按中文论题名。生成新视频前先检查该日期的平台目录是否已有论题；已有则顺延到该平台下一个空日期。

每次生成视频时，默认尽量同时生成三平台版本。如果某个平台没有生成，需要在 `episode.yaml` 的 `outputs.platforms.<platform>.status` 和 `notes` 里记录原因。
