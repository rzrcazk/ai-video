# 批量生图任务

## 输入文件
- 提示词文件：/Volumes/juanshen/github/ai-video/episodes/ep_20260624_组合数学的体验/routes/whiteboard/storyboard/prompts.json
- 输出目录：/Volumes/juanshen/github/ai-video/episodes/ep_20260624_组合数学的体验/routes/whiteboard/image
- Skill 目录：/Volumes/juanshen/github/ai-video/.agents/skills/whiteboard-video-workflow
- Scene IDs：["scene_001", "scene_002", "scene_003", "scene_004", "scene_005", "scene_006", "scene_007", "scene_008", "scene_009", "scene_010", "scene_011", "scene_012", "scene_013", "scene_014", "scene_015", "scene_016", "scene_017"]

## 任务步骤

1. 读取 prompts.json 文件
2. 调用 generate-image.py 脚本批量生成图片
3. 生成 image-results.json 和 image-review.json
4. 返回生成结果

## 调用命令

```bash
python3 /Volumes/juanshen/github/ai-video/.agents/skills/whiteboard-video-workflow/scripts/generate-image.py \
  '<prompts-json>' '9:16' '/Volumes/juanshen/github/ai-video/episodes/ep_20260624_组合数学的体验/routes/whiteboard/image' \
  --provider jimeng \
  --scene-ids '["scene_001", "scene_002", "scene_003", "scene_004", "scene_005", "scene_006", "scene_007", "scene_008", "scene_009", "scene_010", "scene_011", "scene_012", "scene_013", "scene_014", "scene_015", "scene_016", "scene_017"]' \
  --review-mode manual-on-uncertain \
  --semantic-review note \
  --exclude-content "真实人物照片,品牌商标"
```

## 输出要求

- image-results.json：详细生成结果
- image-review.json：自动审核结果
- 返回生成状态和图片路径

## 注意事项

- 所有路径使用绝对路径
- 使用 jimeng provider
- 平台比例：9:16（小红书）
- Scene IDs 数量必须与 prompt 数组一致
