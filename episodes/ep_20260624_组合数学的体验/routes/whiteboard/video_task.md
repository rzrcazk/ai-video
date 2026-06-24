# 批量生成动画任务

## 输入
- 图片目录：/Volumes/juanshen/github/ai-video/episodes/ep_20260624_组合数学的体验/routes/whiteboard/image
- 输出目录：/Volumes/juanshen/github/ai-video/episodes/ep_20260624_组合数学的体验/routes/whiteboard/video
- Python 路径：/Volumes/juanshen/github/ai-video/.agents/skills/whiteboard-animation/.venv/bin/python
- 场景 ID 与持续时间：
  scene_001: 17200ms
  scene_002: 30000ms
  scene_003: 31200ms
  scene_004: 31200ms
  scene_005: 32000ms
  scene_006: 20000ms
  scene_007: 44000ms
  scene_008: 36000ms
  scene_009: 28000ms
  scene_010: 32000ms
  scene_011: 40000ms
  scene_012: 40000ms
  scene_013: 20000ms
  scene_014: 24000ms
  scene_015: 32000ms
  scene_016: 20000ms
  scene_017: 24000ms

## 任务步骤
1. 进入图片目录
2. 执行 `batch_generate.py` 脚本
3. 传入 `--images` 参数，包含所有场景图片的绝对路径
4. 传入 `--durations` 参数，包含所有场景的持续时间
5. 传入 `--output-dir` 参数
6. 传入 `--target-width 1080 --target-height 1920` 参数（竖屏 9:16）
7. 返回结果 JSON 路径或错误信息

## 注意事项
- 所有路径使用绝对路径
- 保持场景顺序
- 持续时间单位是毫秒
- 视频分辨率：1080x1920
