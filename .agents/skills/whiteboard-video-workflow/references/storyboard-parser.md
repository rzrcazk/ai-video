# Storyboard Parser

把 SRT 按语义分组，生成 `{projectRoot}/groups.json`，再调用脚本生成 `{projectRoot}/storyboard.json`。

## Inputs

- `srtPath`：必填，SRT 绝对路径。缺失则停止。
- `projectRoot`：输出目录绝对路径。未给时使用 `srtPath` 父目录。
- `skill-dir`：`whiteboard-video-workflow` skill 绝对路径，用于调用脚本。

所有读写都使用绝对路径，不要猜路径，不要在工具调用里使用相对路径。

## 职责边界

白板 storyboard 只做视觉承接，不负责改写口播内容。

- 不要新增、删除或改写 SRT 中的开头钩子、结尾、哲理、互动问题或观点。
- 不要把 hook 类型、结尾类型、创作策略、制作说明或 prompt 写进字幕文本。
- 如果 SRT 已经包含开场钩子或结尾收束，可以在对应 scene 的 `visualHint` 中体现画面重心。
- 内容策略、题材选择、hook 类型和结尾类型应由 `reference-to-original-srt` 阶段决定，并记录在 `structure-comparison.md`。
- storyboard parser 的职责是按语义分组、补充白板画面元素和构图，并保持字幕原文顺序。

## 分组规则

读取 SRT，记录字幕总条数。将连续字幕分成 scene：

1. 语义完整优先，不在句子中间硬切。
2. 同一概念、同一步推导、同一个例子尽量放在同一 scene。
3. 单 scene 目标时长 10-15 秒；为了语义完整可略短或略长。
4. 明显超过 15 秒时，优先在转折、举例、步骤切换、总结句处拆分。
5. 明显短于 10 秒且与前后主题连续时，优先合并。

强切分信号：`但是`、`然而`、`接下来`、`首先`、`其次`、`比如`、`例如`、`所以`、`因此`、话题明显切换。

弱合并信号：连续列举、同一句话被拆成多条字幕、问答对、同一公式/推导的连续步骤。

## visualHint

每个 group 必须有 `visualHint`。只写画面元素和构图，不写解释语气。

教学/数学/物理内容优先描述：公式、变量、坐标轴、箭头、步骤编号、简单图形、对比结构、概率树、力学示意图、板书布局。允许少量短文字标签和公式，避免长段文字。

开场钩子 scene 的 `visualHint` 可以强调题目、冲突、反直觉对比、生活场景或悬念画面。结尾 scene 的 `visualHint` 可以强调最终结论、具体变体题、现实提醒、情绪余味或主题收束，但只能承接 SRT 已有内容，不能补写新的结尾。

## groups.json Schema

写入 `{projectRoot}/groups.json`：

```json
{
  "groups": [
    {
      "sceneId": "scene_001",
      "fromIndex": 1,
      "toIndex": 3,
      "visualHint": "画面包含..."
    }
  ]
}
```

校验必须通过：

- 第一组 `fromIndex` 必须为 `1`。
- 每组 `fromIndex` 必须等于上一组 `toIndex + 1`。
- 最后一组 `toIndex` 必须等于 SRT 总条数。
- `sceneId` 必须从 `scene_001` 连续递增。

校验失败时，修正 `groups.json` 并重新校验，直到通过。

## 生成 storyboard

校验通过后运行：

```bash
python3 <skill-dir>/scripts/generate-storyboard.py \
  "<srtPath>" \
  "<projectRoot>/groups.json" \
  "<projectRoot>/storyboard.json"
```

脚本负责精确解析时间码、再次验证 groups、计算 `startTime`、`duration`、`relativeStart`、`relativeDuration`。

`totalDuration` 是最终白板视频片段时长总和；`timelineStart` / `timelineEnd` 保留原 SRT 时间线位置。

成功输出包含：

```text
__RESULT_JSON__
{"success":true,"storyboardPath":"/abs/storyboard.json","sceneCount":17,"totalDuration":136466}
```

返回给主 agent：

```json
{
  "storyboardPath": "/abs/storyboard.json",
  "sceneCount": 17
}
```
