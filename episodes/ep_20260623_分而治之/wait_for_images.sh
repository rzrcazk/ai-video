#!/bin/bash
# 等待图片生成完成的脚本

IMAGE_DIR="/Volumes/juanshen/github/ai-video/episodes/ep_20260623_分而治之/routes/whiteboard/image"
TOTAL_SCENES=18
CHECK_INTERVAL=30  # 每30秒检查一次
MAX_WAIT=600  # 最大等待10分钟

echo "=== 等待图片生成完成 ==="
echo "检查时间: $(date)"
echo "检查间隔: ${CHECK_INTERVAL}秒"
echo "最大等待: ${MAX_WAIT}秒"
echo ""

START_TIME=$(date +%s)

while true; do
    GENERATED=$(ls $IMAGE_DIR/scene_*_jimeng.png 2>/dev/null | wc -l)
    CURRENT_TIME=$(date +%s)
    ELAPSED=$((CURRENT_TIME - START_TIME))
    
    echo "[$(date +%H:%M:%S)] 已生成图片: $GENERATED/$TOTAL_SCENES (已等待: ${ELAPSED}秒)"
    
    if [ "$GENERATED" -ge "$TOTAL_SCENES" ]; then
        echo ""
        echo "✅ 所有图片已生成完成！"
        echo "总耗时: ${ELAPSED}秒"
        echo ""
        echo "生成的图片:"
        ls $IMAGE_DIR/scene_*_jimeng.png | xargs -I {} basename {} | sort
        exit 0
    fi
    
    if [ "$ELAPSED" -ge "$MAX_WAIT" ]; then
        echo ""
        echo "❌ 等待超时！已等待 ${MAX_WAIT}秒"
        echo "当前已生成: $GENERATED/$TOTAL_SCENES"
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
        exit 1
    fi
    
    sleep $CHECK_INTERVAL
done
