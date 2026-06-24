#!/bin/bash
# 批量生成白板动画脚本
# 等待所有图片生成完成后执行

echo "=== 白板动画生成脚本 ==="
echo "等待图片生成完成..."

# 检查图片数量
IMAGE_COUNT=$(ls /Volumes/juanshen/github/ai-video/episodes/ep_20260623_分而治之/routes/whiteboard/image/scene_*_jimeng.png 2>/dev/null | wc -l)
echo "当前已生成图片: $IMAGE_COUNT/18"

if [ "$IMAGE_COUNT" -lt 18 ]; then
    echo "错误: 图片数量不足，需要18张，当前只有$IMAGE_COUNT张"
    exit 1
fi

echo "所有图片已生成，开始生成动画..."

# 读取 durations
DURATIONS=$(python3 -c "
import json
with open('/Volumes/juanshen/github/ai-video/episodes/ep_20260623_分而治之/routes/whiteboard/storyboard/prompt-manifest.json') as f:
    data = json.load(f)
    print(','.join(map(str, data['durations'])))
")

echo "Durations: $DURATIONS"

# 生成动画
PYTHON_PATH=/Volumes/juanshen/github/ai-video/.agents/skills/whiteboard-animation/.venv/bin/python
$PYTHON_PATH /Volumes/juanshen/github/ai-video/.agents/skills/whiteboard-animation/scripts/batch_generate.py \
    --images /Volumes/juanshen/github/ai-video/episodes/ep_20260623_分而治之/routes/whiteboard/image/scene_*_jimeng.png \
    --durations "$DURATIONS" \
    --output-dir /Volumes/juanshen/github/ai-video/episodes/ep_20260623_分而治之/routes/whiteboard/video \
    --target-width 1080 \
    --target-height 1920 \
    --concurrency 3

echo "动画生成完成！"
