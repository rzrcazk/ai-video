# 外部工作流索引

本项目采用引用模式，不复制已有 skill 或外部项目。使用前先确认路径存在。

## Remotion

- 主 skill：`/Volumes/juanshen/github/remotion视频工作流/skills/srt-remotion-video`
- 最佳实践：`/Volumes/juanshen/github/remotion视频工作流/skills/remotion-best-practices`
- 典型输入：原创 `.srt`
- 典型输出：`remotion-video-projects/<timestamp>/out/output.mp4`
- 本项目默认路线：优先用 Remotion 生成抖音 `3:4`、Bilibili `16:9`、小红书 `9:16` 三个平台版本。
- 正式交付位置：`episodes/<episode-name>/dist/platforms/<platform>/<YYYY-MM-DD>/`

常用命令：

```bash
node /Volumes/juanshen/github/remotion视频工作流/skills/srt-remotion-video/scripts/ensure-template-deps.js \
  /Volumes/juanshen/github/remotion视频工作流/skills/srt-remotion-video/template
```

## HyperFrames

- 参考项目：`/Volumes/juanshen/github/ai-video-hyperframes`
- 典型输入：口播稿、音频、字幕、素材、设计说明
- 典型输出：`dist/<series>/<episode>/视频/*.mp4`
- 当前定位：备用路线。只有 Remotion 无法满足精品转场、复杂音画同步或特殊设计诉求时再启用。

常用命令参考：

```bash
npx hyperframes@0.6.2 preview <episode-dir>
npx hyperframes@0.6.2 lint <episode-dir>
npx hyperframes@0.6.2 render <episode-dir> -o <output.mp4>
```

## Whiteboard

- 参考改写入口：`/Users/yanjuan/.codex/skills/reference-to-whiteboard-video`
- 白板视频工作流：`/Users/yanjuan/.codex/skills/whiteboard-video-workflow`
- 视频字幕笔记：`/Users/yanjuan/.codex/skills/video-subtitle-notes`
- 典型输入：参考视频 + 原字幕
- 典型输出：`rewrite.srt`、`storyboard.json`、白板图片、视频片段、合成 MP4

## 使用约束

- 不要把外部 skill 复制进本项目，除非用户明确要求。
- 不要修改外部项目规则来适配单个 episode。
- episode 内只保存本选题相关输入、改写、路线产物和交付物。
- 三平台正式成片优先保存到 episode 内的 `dist/platforms/`。
- 正式交付物更新前必须归档旧版。
