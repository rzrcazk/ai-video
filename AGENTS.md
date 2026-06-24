# AI Video 工作台规则

使用中文思考和回复，保留必要的专有名称英文。

## 项目定位

本项目是统一视频生产工作台，主流程是：

`参考视频 + 原字幕 → 拉片/笔记 → 原创改写稿 + 原创 SRT → 默认 Whiteboard 生成 → 三平台交付`

默认不吞并、不复制、不重构外部工作流，只通过文档和路径引用它们。

## Codex 主体性原则

除非用户明确指定，或存在当前 Codex 会话无法完成且必须外包的工程理由，否则项目脚本、自动化任务和工作流不得调用 OpenAI 或其它外部 Chat LLM 来处理本项目的文本理解、原创改写、分镜设计、提示词规划、发布文案、总结分析等内容智能工作。

这些工作默认由当前 Codex 智能体完成，并把结果写入项目文件，例如 `rewrite/`、`routes/whiteboard/`、`episode.yaml` 或其它明确产物。自动化脚本的职责是工程流转：扫描、校验、提帧、文件整理、状态写回、生图 provider 调度、审核门禁、视频合成和交付归集。

如确需临时调用外部 Chat LLM，必须在任务说明或代码注释中写明原因、输入输出边界、不可由 Codex 直接完成的限制，以及这是否为一次性例外。不能因为脚本运行方便，就把 Codex 自己能处理的内容交给另一个大模型。

## 生产与状态流转（当前模式）

当前版本已移除自动化常驻任务与周期任务（含 `launchd` / `http://127.0.0.1:8765` 的审核服务），改为由 Codex 会话按需人工驱动。项目内不再依赖 `scripts/review_app.py` 与 `scripts/scan_and_produce.py`，也不恢复项目根静态审核页或文件队列机制。

默认协作方式：

- 新素材仍以 `raw_inputs/` + `raw_inputs_manifest.yaml` 作为来源入口。
- 每条视频仍使用 `episodes/<episode-name>/episode.yaml` 作为主状态文件。
- 当需要审核或改稿时，优先在 Codex 会话内直接读取 `episode.yaml`、`rewrite/`、`routes/whiteboard/` 等产物并继续人工迭代，而不是依赖自动审核服务。
- 若确实需要网页审核体验，应在任务说明中明确新建临时方案，不得假设 `127.0.0.1:8765` 仍可用。

状态建议仍保留如下写法，但不再绑定自动化任务名：

- 新素材：扫描 `raw_inputs/YYYY-MM-DD/视频+字幕`、`raw_inputs/YYYY-MM-DD/主题目录/视频+字幕`，也兼容 `raw_inputs/YYYY-MM/主题目录/视频+字幕`；月目录进入流程时按该月 1 日归一化计划日期。
- 待审核：生成或改稿完成后，如需人工确认，可在 `episode.yaml` 中记录 `status=master_review_pending`、`production.review.status=pending`。
- 审核失败：可在 `episode.yaml` 中记录 `production.review.status=revision_requested`、`rejected_scene_ids`、`notes`，随后继续人工改稿。
- 审核通过：可在 `episode.yaml` 中记录 `production.review.status=approved` 和 `approved_platforms`。
- 成片完成：可在 `episode.yaml` 中把对应 `outputs.platforms.<platform>.status` 写为 `generated`，并记录视频、字幕、封面、发布文案路径；失败则写 `failed` 和原因。

本节不设自动任务名（如 `com.ai-video.*`），避免与当前实际运行方式冲突。

## 禁止批量删除

不要使用：

- `rm -rf`
- `find ... -delete`
- 任何循环脚本批量删除

需要删除文件时，只能一次删除一个明确路径的文件。优先归档，不要删除。

## Episode 结构

每条视频使用一个独立目录：

```text
episodes/<episode-name>/
├── reference/          # 参考视频、原字幕、拉片分析、参考笔记
├── rewrite/            # 原创口播稿、原创 SRT、改写说明
├── routes/
│   ├── remotion/       # Remotion 路线项目或输出链接
│   ├── hyperframes/    # HyperFrames 备用路线源码、预览、渲染配置
│   └── whiteboard/     # 白板 storyboard、图片、片段、合成视频
├── dist/               # episode 内部临时/历史输出；正式交付物以项目根 dist/ 日期索引为准
└── episode.yaml        # 选题元数据、路线选择、输出状态
```

## 三平台输出结构

正式成片优先放在项目根目录的发布排期索引下，先按发布日期，再按平台，再按论题查找。不要散放到根目录 `remotion/抖音/`、`remotion/bilibili/`，也不要把正式交付物长期放在 `episodes/<episode>/dist/platforms/`：

```text
dist/
└── YYYY-MM-DD/
    ├── douyin/
    │   └── <中文论题名>/
    │       ├── <中文论题名>-抖音-3x4-vNN.mp4
    │       ├── <中文论题名>-抖音-3x4-vNN.srt
    │       └── <中文论题名>-封面.jpg
    ├── bilibili/
    │   └── <中文论题名>/
    │       ├── <中文论题名>-B站-16x9-vNN.mp4
    │       ├── <中文论题名>-B站-16x9-vNN.srt
    │       └── <中文论题名>-封面.jpg
    └── xiaohongshu/
        └── <中文论题名>/
            ├── <中文论题名>-小红书-9x16-vNN.mp4
            ├── <中文论题名>-小红书-9x16-vNN.srt
            └── <中文论题名>-封面.jpg
```

示例：

```text
dist/
└── 2026-06-17/
    ├── xiaohongshu/
    │   └── 大模型如何调用Skill/
    │       ├── 大模型如何调用Skill-小红书-9x16-v03-remotion.mp4
    │       ├── 大模型如何调用Skill-小红书-9x16-v03-remotion.srt
    │       └── 发布文案.md
    └── douyin/
        └── 生日悖论/
            ├── 生日悖论-抖音-3x4-v01.mp4
            ├── 生日悖论-抖音-3x4-v01.srt
            └── 生日悖论-封面.jpg
```

平台规格固定为：

- 抖音：`3:4`
- Bilibili：`16:9`
- 小红书：`9:16`

排期规则：

- `YYYY-MM-DD` 是计划发布日期，不一定是生成日期。
- 同一日期、同一平台原则上只能有一个论题目录。
- 生成新视频前必须先检查 `dist/<YYYY-MM-DD>/<platform>/` 是否已有论题目录；如果已有，则顺延到该平台下一个空日期，例如小红书 `2026-06-17` 已有内容，新小红书视频应放到 `dist/2026-06-18/xiaohongshu/<中文论题名>/`。
- 不同平台互不占用。同一天可以有一个抖音论题、一个 B 站论题、一个小红书论题。
- 已提前做好的视频，也按未来计划发布日期放入对应日期目录，不按制作日期放。

命名规则：

- 第一层目录是计划发布日期：`YYYY-MM-DD`。
- 第二层目录使用稳定英文平台名：`douyin`、`bilibili`、`xiaohongshu`。
- 第三层目录使用中文论题名。
- 正式交付文件名使用中文论题名，格式为：`<中文论题名>-<平台中文名>-<比例>-vNN.<ext>`。
- 同一论题同一平台重出时递增版本号：`v01`、`v02`、`v03`；不要覆盖旧版。
- 中间产物仍放在 `episodes/<episode>/routes/<route>/`，不要混入项目根 `dist/`。

每次生成视频时默认尽量同时生成三平台版本。如果只生成了部分平台，必须在 `episode.yaml` 的 `outputs.platforms` 中记录未生成原因。

## 路线选择

每次处理新参考视频时，默认优先使用 Whiteboard 路线。项目大多数视频偏科普、教学、讲解和概念拆解，白板手绘表达更匹配。只有用户明确要求快出信息图、必须稳定三平台全量生成，或素材明显更适合其他路线时，才选择 Remotion 或 HyperFrames：

- `whiteboard`：默认主路线。目标是参考视频改写成原创白板讲解，适合科普、教学、流程、公式、概念图和笔记感表达。
- `remotion`：快速信息图路线。已有 SRT，目标是快速字幕驱动的信息图视频，并尽量生成三平台版本。
- `hyperframes`：备用路线。目标是精品教学/科普，强调设计、转场、音频和字幕同步。

不要默认并行生成多个路线版本，除非用户明确要求。

### 决策树

```mermaid
graph TD
    A[新参考视频 + 原字幕] --> B{用户明确指定路线?}
    B -- 是 --> C[按用户指定走]
    B -- 否 --> D{内容是否更适合其他路线?}
    D -- 否 --> E[Whiteboard 默认主路线]
    D -- 是 --> F{是什么类型的内容?}
    F -- 教学/推导/公式/板书/知识科普 --> E
    F -- 精品教学/强设计/转场 --> H[HyperFrames 备用路线]
    F -- 快出/三平台/资讯卡片/信息图 --> G[Remotion 信息图路线]
```

### 按"用户/内容/场景"三层判定

🧑 **用户层**（权重最高）

- "白板风格/手绘讲解" → Whiteboard
- "精品/设计感强/高级转场" → HyperFrames
- "快出/三平台/信息图" → Remotion
- 没说 → Whiteboard（默认）

📝 **内容层**

- 大量公式/推导/步骤编号 → Whiteboard
- 科普/教学/概念拆解/流程讲解 → Whiteboard
- 资讯速递/知识卡片/列表 → Remotion
- 复杂图表动效/多元素转场 → HyperFrames
- 故事/人物/情感 → Remotion 或 Whiteboard（看表达是否适合板书化）

🎯 **场景层**

- 必须三平台全出（抖音 + B 站 + 小红书）→ Remotion（最易适配）
- 只出小红书/抖音竖屏 → Whiteboard（默认，除非用户指定其它风格）
- B 站长视频 → Whiteboard、Remotion 或 HyperFrames（看表达和制作投入）

## 项目 Skill 体系

项目内 `.agents/skills/` 共 8 个 skill，分三组。

### 工作流 A：白板手绘视频工作流（默认主路线）

由 3 个 skill 组成：

- `reference-to-whiteboard-video`：编排入口。参考视频 + 字幕 → 复用原创 SRT 前置 → 调用白板工作流出片
- `whiteboard-video-workflow`：端到端编排（10 步）。SRT → 分镜 → 图片提示词 → 批量出图 → 批量出动画 → 合并
- `whiteboard-animation`：单图子工具（被步骤 7 调用）。单图 → 线稿绘制 → 上色 → 手部覆盖 → H.264 MP4

**一句话**：分镜 → 出图 → 单图变手绘动画 → 拼接。OpenCV + PyAV 处理。

默认完整链路必须先使用通用前置生成原创 SRT：

`reference-to-original-srt → reference-to-whiteboard-video → whiteboard-video-workflow → 三平台交付`

### 工作流 B：Remotion 视频工作流（快速信息图路线）

由 2 个 skill 组成：

- `srt-remotion-video`：主入口。SRT → 解析字幕 → Remotion 组件 → 渲染视频
- `remotion-best-practices`：辅助。Remotion 框架最佳实践（性能、主题、模板、4K/60 帧、调试模式、环境）

**一句话**：React 写视频，按时间轴驱动组件渲染，主题控制风格。

Remotion 链路也必须先使用通用前置生成原创 SRT：

`reference-to-original-srt → srt-remotion-video → 三平台交付`

### 通用前置工具（不归属任一路线）

- `reference-to-original-srt`：参考视频 + 原字幕 → 拉片分析 → 原创口播稿 + 原创 SRT。默认给白板使用，也可给 Remotion 复用
- `video-lapian-recreator`：拉片拆解对标视频，产出拉片报告 + 复现 SOP
- `video-subtitle-notes`：视频字幕 → 中文 Markdown 笔记（带截图）

### 关系图

```text
参考视频
  ↓
[前置：reference-to-original-srt 生成原创 SRT；可选 video-subtitle-notes 做笔记]
  ↓
[路线选择：默认 Whiteboard]
  ├─ Whiteboard 路线：reference-to-whiteboard-video → whiteboard-video-workflow → whiteboard-animation
  └─ Remotion 路线：srt-remotion-video（+ remotion-best-practices 辅助）
  ↓
三平台成片
```

### 关键认知

- **Remotion 和白板是并列可选，不是协同**——同一份 SRT 一次只走一条
- **白板 3 个 skill 是 1 组**——编排入口 + 端到端 + 单图子工具
- **Remotion 2 个 skill 是 1 组**——主入口 + 最佳实践
- **原创 SRT 是路线无关的**——默认由 `reference-to-original-srt` 生成，Remotion 和白板都复用同一份 `rewrite.srt`
- **拉片/笔记是路线无关的**——给原创改写和两条路线共用做前置分析
- **怎么选路线**——默认 Whiteboard；用户明确说啥就照做；需要快出信息图或稳定三平台全量生成时用 Remotion

### TTS 配音与音画同步策略

白板视频工作流的 TTS 配音采用**音频驱动视频**策略：先生成 TTS 音频，再按音频实际时长生成白板动画，确保音画天然对齐。

**流程架构**：
```
Agent 决策层（tts-voice-synthesis）→ 内容分析 + 配音方案设计 → tts_config.yaml
  ↓
脚本执行层（generate_tts.py）→ 逐 scene 调用 mimo-tts + 记录时长 → tts_timing.json
  ↓
时长同步层（update_storyboard_durations.py）→ 用 TTS 实际时长更新 storyboard.json
  ↓
动画生成层（batch_generate.py）→ 按更新后的 duration 生成白板动画 → 音画天然对齐
```

**核心规则**：
- **音频时长是唯一锚点**：TTS 音频一旦生成，其时长就是该 scene 的最终时长，动画按此生成。
- **先音频后动画**：必须先完成 TTS 音频生成，再用 `update_storyboard_durations.py` 更新 storyboard duration，最后才生成白板动画。
- **TTS 语速有随机性**：同一文本每次生成的时长可能略有不同（±10%），因此不要重新生成已确定的音频。
- **参考音频用短样本**：音色克隆时，10-15 秒的参考音频比长音频效果更好。
- **Subagent 并行**：4 个 subagent 以任务队列模式并行处理场景，快的 subagent 自动多干，慢的少干，整体效率最高。

**产物清单**（均在 `<episodeDir>/audio/` 下）：
- `tts_timing.json`：每个 scene 的目标时长 vs 实际时长
- `narration_calibrated.wav`：合并后的完整配音（不再做时长调速）
- `tts_timing_calibrated.json`：合并后时长明细
- `storyboard.before_tts_sync.json`：storyboard 更新前的备份

### Subagent 模型选择策略

默认行为：subagent 不指定 `model` 参数，自动继承主 agent 的模型。绝大多数场景无需显式传 `model`。

**唯一例外**：当主 agent 为 `mimo-v2.5-pro` 时，需要按任务类型区分：

- 纯文本 / 代码 / 脚本任务 → 继续使用 `mimo-v2.5-pro`（不传 model，自动继承）
- 多模态任务（看图片、看视频、图片审核）→ 显式指定 `model="mimo-v2.5"`

除 `mimo-v2.5-pro` 外，其它所有模型（`gpt-5.5`、`kimi-k2.6`、`minimax3` 等）均不需要分拆，主 agent 用什么 subagent 就用什么。

**模型定位简表**：

| 模型 | 能力 | 限制 | subagent 规则 |
|------|------|------|--------------|
| `gpt-5.5` | 全能（文本+代码+多模态） | 5 小时/周限制 | 全部跟主 agent 一致 |
| `mimo-v2.5-pro` | 文本+代码强 | 无多模态理解 | **特例**：多模态任务用 `mimo-v2.5` |
| `mimo-v2.5` | 多模态理解（图片+视频） | 文本/代码能力相对弱 | 仅作为 `mimo-v2.5-pro` 的多模态补充 |
| 未来模型（kimi-k2.6、minimax3 等） | 预期全能 | 按实际能力调整 | 全部跟主 agent 一致 |

**当前白板工作流 subagent 使用点位**（均为纯文本/脚本任务，无需多模态）：

| 步骤 | 任务 | 需要多模态？ | model 参数 |
|------|------|------------|-----------|
| 步骤 3 | SRT → storyboard.json | ❌ | 不传（继承主 agent） |
| 步骤 5 | 批量调用生图 API | ❌ | 不传（继承主 agent） |
| 步骤 7 | 批量运行动画 Python 脚本 | ❌ | 不传（继承主 agent） |
| 步骤 7.5b | 4 个 subagent 并行生成 TTS 音频 | ❌ | 不传（继承主 agent） |

**设计意图**：`mimo-v2.5-pro` 是目前已知唯一"强文本+代码但无多模态"的模型，需要特例处理。未来模型大多都带多模态能力，此规则会自然简化为"统一继承主 agent"。

## 外部工作流引用

“外部工作流”在这里的意思是：**不是当前 ai-video 仓库自己从零维护的工具，而是来自外部仓库、后来安装进项目、或作为参考源保留的 skill / 路径**。  
简单说就是：**外部 = 来自其它仓库或全局目录；内部 = 已落在当前项目 `.agents/skills/` 里。**

- **当前实际使用（项目内）**
  - `.agents/skills/srt-remotion-video`
  - `.agents/skills/remotion-best-practices`
  - `.agents/skills/reference-to-original-srt`
  - `.agents/skills/reference-to-whiteboard-video`
  - `.agents/skills/whiteboard-video-workflow`
  - `.agents/skills/whiteboard-animation`
  - `.agents/skills/video-subtitle-notes`

- **外部来源 / 参考源（不再作为默认运行入口）**
  - Remotion 源仓库参考：`/Volumes/juanshen/github/remotion视频工作流/skills/...`
  - 白板动画 skill 仓库来源：`YangAgent/whiteboard-animation-skill`
  - HyperFrames 参考项目：`/Volumes/juanshen/github/ai-video-hyperframes`
  - 跨项目通用 skill 示例：`/Users/yanjuan/.codex/skills/video-subtitle-notes`

如果你只想看“现在默认该走哪条链路”，优先看**项目内**那一组即可。

## 归档规则

重新生成正式交付物前，先将旧版移入：

`archive/<episode-name>/<YYYYMMDD-HHMMSS>/`

归档时保留目录结构，并添加 `归档说明.md`，记录原路径、归档时间、文件类型、路线、版本和已知时长。

## 完成报告

任务结束前必须说明：

1. 已完成的具体步骤/子任务
2. 未完成的部分及原因
3. 如果任务未全部完成，标题用“部分完成”，不要写“完成”

## 测试文件管理

测试过程中生成的临时文件（如 API 响应、测试音频、调试脚本等）必须放在项目目录内的 `test/` 目录下，不要放在系统 `/tmp` 目录中。

原因：
1. 用户需要找到测试文件进行验证
2. `/tmp` 目录在系统重启后会被清理
3. 测试文件可能需要保留作为调试记录

规范：
- 测试目录：`/Volumes/juanshen/github/ai-video/test/`
- 文件命名：`test_<功能>_<日期>.<扩展名>`，如 `test_tts_20260623.json`
- 任务完成后，清理不再需要的测试文件
- 如果测试文件有保留价值，移动到 `archive/test/` 目录
