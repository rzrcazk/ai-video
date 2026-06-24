# Storyboard 生成任务

## 输入文件
- SRT 文件：/Volumes/juanshen/github/ai-video/episodes/ep_20260624_组合数学的体验/rewrite/rewrite.srt
- 输出目录：/Volumes/juanshen/github/ai-video/episodes/ep_20260624_组合数学的体验/routes/whiteboard/storyboard
- Skill 目录：/Volumes/juanshen/github/ai-video/.agents/skills/whiteboard-video-workflow

## 任务步骤

1. 读取 SRT 文件，了解字幕内容
2. 按语义分组规则将字幕分组
3. 生成 groups.json
4. 调用脚本生成 storyboard.json

## 分组规则

- 语义完整优先，不在句子中间硬切
- 同一概念、同一步推导、同一个例子放在同一 scene
- 单 scene 目标时长 10-15 秒
- 超过 15 秒时，在转折、举例、步骤切换、总结句处拆分
- 短于 10 秒且与前后主题连续时，优先合并

## visualHint 要求

- 只写画面元素和构图，不写解释语气
- 教学/数学内容优先描述：公式、变量、坐标轴、箭头、步骤编号、简单图形
- 允许少量短文字标签和公式，避免长段文字

## 输出要求

- groups.json：分组配置
- storyboard.json：完整的 storyboard 配置
- 返回 sceneCount 和 storyboardPath

## 注意事项

- 所有路径使用绝对路径
- 不要新增、删除或改写 SRT 中的内容
- 保持字幕原文顺序
