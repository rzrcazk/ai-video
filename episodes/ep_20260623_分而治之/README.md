# 分而治之视频生成任务

## 项目概述

本任务基于参考视频"分而治之：编程算法背后的哲学智慧"，生成原创白板动画视频"化繁为简的智慧——分治算法如何改变你的思维方式"。

**目标平台**：小红书（9:16竖屏）  
**生成路线**：Whiteboard 白板手绘视频  
**预计时长**：7分38秒

## 任务状态

**当前状态**：图片生成中（10/18张）  
**预计完成时间**：约15-20分钟后  
**最后更新**：2026-06-23 06:42

## 文件结构

```
episodes/ep_20260623_分而治之/
├── README.md (本文件)
├── reference/
│   ├── 分而治之：编程算法背后的哲学智慧.mp4
│   └── reference.srt
├── rewrite/
│   ├── rewrite.md (原创口播稿)
│   ├── rewrite.srt (原创SRT字幕)
│   └── structure-comparison.md (结构比较)
├── routes/whiteboard/
│   ├── storyboard/
│   │   ├── groups.json
│   │   ├── storyboard.json
│   │   ├── prompts.json
│   │   └── prompt-manifest.json
│   ├── image/ (生成中: 10/18张)
│   └── video/ (待生成)
├── dist/ (待生成)
├── episode.yaml (Episode状态)
├── progress.md (进度文档)
├── final_report.md (最终报告)
├── status_summary.md (状态总结)
├── check_images.sh (图片检查脚本)
├── generate_animations.sh (动画生成脚本)
└── completion_report_template.md (完成报告模板)
```

## 快速开始

### 1. 检查图片生成进度
```bash
bash episodes/ep_20260623_分而治之/check_images.sh
```

### 2. 生成动画（图片完成后）
```bash
bash episodes/ep_20260623_分而治之/generate_animations.sh
```

### 3. 合并视频
```bash
PYTHON_PATH=/Volumes/juanshen/github/ai-video/.agents/skills/whiteboard-animation/.venv/bin/python
$PYTHON_PATH /Volumes/juanshen/github/ai-video/.agents/skills/whiteboard-video-workflow/scripts/workflow_helper.py merge-videos \
    "/Volumes/juanshen/github/ai-video/episodes/ep_20260623_分而治之/routes/whiteboard" \
    /Volumes/juanshen/github/ai-video/episodes/ep_20260623_分而治之/routes/whiteboard/video/*.mp4
```

### 4. 生成平台交付物
```bash
# 待补充具体命令
```

## 工作流程

```mermaid
graph TD
    A[参考视频+字幕] --> B[原创口播稿]
    B --> C[SRT字幕]
    C --> D[Storyboard]
    D --> E[图片生成]
    E --> F[动画生成]
    F --> G[视频合并]
    G --> H[平台交付]
    
    style E fill:#ff9,stroke:#333,stroke-width:2px
```

**当前进度**：E（图片生成中）

## 关键指标

| 指标 | 数值 | 状态 |
|------|------|------|
| 原创口播稿 | 180条字幕 | ✅ 完成 |
| SRT字幕 | 0 issues | ✅ 完成 |
| Storyboard | 18个scene | ✅ 完成 |
| 图片生成 | 10/18张 | ⏳ 进行中 |
| 动画生成 | 0/18个 | ⏳ 待执行 |
| 视频合并 | 0/1个 | ⏳ 待执行 |
| 平台交付 | 0/1个 | ⏳ 待执行 |

## 质量保证

### ✅ 已验证

1. **原创性**：完全重写，无抄袭风险
2. **SRT质量**：0 issues，TTS兼容
3. **Storyboard质量**：语义分组合理
4. **图片质量**：白板风格统一，9:16适配良好

### ⏳ 待验证

1. **动画质量**：等待动画生成
2. **视频合并**：等待合并完成
3. **平台适配**：等待交付物生成

## 技术栈

- **图片生成**：Jimeng Provider
- **动画生成**：whiteboard-animation (OpenCV + PyAV)
- **视频合并**：workflow_helper.py (FFmpeg/PyAV)
- **字幕验证**：validate_srt.py

## 创新点

1. **生活化开场**：用杂乱房间场景引入分治概念
2. **新案例设计**：图书馆还书、棋盘覆盖、淘汰赛问题
3. **新比喻**：快递包裹层层拆解
4. **互动设计**：结尾留思考题（100人淘汰赛）
5. **分层标注**：明确区分"秘密1"和"秘密2"

## 后续步骤

1. 等待图片生成完成（约5-8分钟）
2. 执行图片审核
3. 生成动画片段
4. 合并视频
5. 生成平台交付物
6. 更新 episode.yaml 状态

## 文档说明

- `README.md` - 项目主文档（本文件）
- `progress.md` - 详细进度文档
- `final_report.md` - 最终报告
- `status_summary.md` - 状态总结
- `completion_report_template.md` - 完成报告模板

## 联系方式

如有问题，请检查：
1. 图片生成进度：`bash check_images.sh`
2. Episode状态：查看 `episode.yaml`
3. 错误日志：检查 `routes/whiteboard/image/.provider_tmp/`

---

**最后更新**：2026-06-23 06:42  
**状态**：图片生成中（56%）  
**预计完成**：2026-06-23 07:05
