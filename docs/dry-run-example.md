# Dry Run 示例

本文件仅记录一次不生成视频的流程验证，用来确认 `ai-video` 可以表达“参考视频 + 字幕 → 默认 Remotion → 三平台输出记录”的最小状态。

## 输入

- 参考视频：`/Volumes/juanshen/github/ai-video-hyperframes/series/open-source-review/demo/bilibili-test.mp4`
- 参考字幕：`/Volumes/juanshen/github/ai-video-hyperframes/series/open-source-review/demo/bilibili-test.srt`

## 默认路线选择

- 选择路线：`remotion`
- 选择原因：该 dry run 模拟“原创 SRT → Remotion → 三平台成片记录”的场景，只验证路径记录，不调用生成流程。

## 预期 Episode 记录

```yaml
title: "bilibili-test dry run"
slug: "bilibili-test-dry-run"
status: draft

source:
  reference_video: "/Volumes/juanshen/github/ai-video-hyperframes/series/open-source-review/demo/bilibili-test.mp4"
  reference_subtitle: "/Volumes/juanshen/github/ai-video-hyperframes/series/open-source-review/demo/bilibili-test.srt"
  notes: "reference/notes.md"

route:
  selected: "remotion"
  selected_at: ""
  reason: "Default route for SRT-driven multi-platform video generation."

outputs:
  current_dist: "dist/"
  version: 1
  primary_schema: "outputs.platforms"
  video: ""
  audio: ""
  subtitle: ""
  preview: ""
  platforms:
    douyin:
      platform: "douyin"
      aspect_ratio: "3:4"
      date: ""
      status: "pending"
      video: "dist/platforms/douyin/YYYY-MM-DD/bilibili-test-dry-run-douyin-3x4-v01.mp4"
      subtitle: "dist/platforms/douyin/YYYY-MM-DD/bilibili-test-dry-run-douyin-3x4-v01.srt"
      cover: "dist/platforms/douyin/YYYY-MM-DD/cover.jpg"
      notes: ""
    bilibili:
      platform: "bilibili"
      aspect_ratio: "16:9"
      date: ""
      status: "pending"
      video: "dist/platforms/bilibili/YYYY-MM-DD/bilibili-test-dry-run-bilibili-16x9-v01.mp4"
      subtitle: "dist/platforms/bilibili/YYYY-MM-DD/bilibili-test-dry-run-bilibili-16x9-v01.srt"
      cover: "dist/platforms/bilibili/YYYY-MM-DD/cover.jpg"
      notes: ""
    xiaohongshu:
      platform: "xiaohongshu"
      aspect_ratio: "9:16"
      date: ""
      status: "pending"
      video: "dist/platforms/xiaohongshu/YYYY-MM-DD/bilibili-test-dry-run-xiaohongshu-9x16-v01.mp4"
      subtitle: "dist/platforms/xiaohongshu/YYYY-MM-DD/bilibili-test-dry-run-xiaohongshu-9x16-v01.srt"
      cover: "dist/platforms/xiaohongshu/YYYY-MM-DD/cover.jpg"
      notes: ""
```

## 结果

未生成视频、未复制素材、未调用外部 skill。此记录只验证路径、默认路线和 `episode.yaml` 三平台输出表达能力。
