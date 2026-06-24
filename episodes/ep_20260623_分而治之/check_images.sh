#!/bin/bash
# 检查图片生成进度

IMAGE_DIR="/Volumes/juanshen/github/ai-video/episodes/ep_20260623_分而治之/routes/whiteboard/image"
TOTAL_SCENES=18

echo "=== 图片生成进度检查 ==="
echo "检查时间: $(date)"
echo ""

# 检查已生成的图片
GENERATED=$(ls $IMAGE_DIR/scene_*_jimeng.png 2>/dev/null | wc -l)
echo "已生成图片: $GENERATED/$TOTAL_SCENES"

if [ "$GENERATED" -lt "$TOTAL_SCENES" ]; then
    echo "状态: 生成中..."
    echo ""
    echo "已生成的场景:"
    ls $IMAGE_DIR/scene_*_jimeng.png 2>/dev/null | xargs -I {} basename {} | sort
    echo ""
    echo "待生成的场景:"
    for i in $(seq -f "%03g" 1 $TOTAL_SCENES); do
        if [ ! -f "$IMAGE_DIR/scene_${i}_jimeng.png" ]; then
            echo "  scene_${i}"
        fi
    done
else
    echo "状态: 全部完成！"
    echo ""
    echo "所有场景:"
    ls $IMAGE_DIR/scene_*_jimeng.png 2>/dev/null | xargs -I {} basename {} | sort
fi

echo ""
echo "=== 检查完成 ==="
