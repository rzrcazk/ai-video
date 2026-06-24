# 图片生成器

使用真实 Provider 生成白板图片，不允许 mock fallback。默认 Provider 为 `jimeng`，备用 `openai`。

## Provider 配置

- `IMAGE_PROVIDER=jimeng|openai`，默认 `jimeng`。
- Jimeng 必需：`JIMENG_SESSION_ID`。可选：`JIMENG_API_URL`、`JIMENG_IMAGE_MODEL`。
- OpenAI 必需：`OPENAI_API_KEY`。可选：`OPENAI_BASE_URL`、`OPENAI_IMAGE_MODEL`、`OPENAI_IMAGES_API_URL`。
- 并发：`IMAGE_PROVIDER_CONCURRENCY` 或 `--concurrency`，默认 3。
- 审核：`REVIEW_MODE=manual-on-uncertain|auto|auto-pass`，默认 `manual-on-uncertain`。
- 语义审核：`WHITEBOARD_SEMANTIC_REVIEW=note|uncertain` 或 `--semantic-review`，默认 `note`。`note` 只记录“未视觉验证”，不阻塞；`uncertain` 会要求人工审核语义匹配。
- 额外禁止项：`WHITEBOARD_EXCLUDE_CONTENT` 或 `--exclude-content`，支持逗号分隔或 JSON 字符串数组。

## 默认内容约束

面向教学、数学、物理、科普白板视频：

- 允许并鼓励：短中文标签、数字、变量、箭头、坐标轴、方程、公式、简单数学/物理记号。
- 禁止或避免：长段文字、细小不可读文字、乱码、随机字母、装饰字体、logo、水印、品牌名、照片感、3D、高饱和、复杂场景、血腥、武器、性内容、政治符号、宗教符号。

## 调用

单张或批量都调用同一脚本。`prompt` 可以是字符串，也可以是 JSON 字符串数组。

```bash
python3 <skill-dir>/scripts/generate-image.py \
  '<prompt-or-json-array>' '<aspect-ratio>' '<output-dir>' \
  --provider jimeng \
  --scene-ids '["scene_001","scene_002"]' \
  --review-mode manual-on-uncertain \
  --semantic-review note \
  --exclude-content "真实人物照片,品牌商标"
```

常用比例：`3:4`、`16:9`、`9:16`。`scene-ids` 数量必须与 prompt 数组一致；文件会稳定命名为 `<sceneId>_<provider>.png`。

优先使用支持目标比例的 Provider。若 Provider 返回比例偏差超过 5%，自动审核会标记 `wrong_aspect_ratio` 并停止，避免到动画阶段才失败。

## 输出和门禁

脚本会写出：

- `image-results.json`：详细生成结果。
- `image-review.json`：自动审核结果。
- `review/index.html`：人工审核清单。
- stdout 最后一段 `__RESULTS__[...]`：图片路径或错误摘要。

自动审核检查文件存在、尺寸/比例、非空白、格式错误。语义匹配无法脚本确认时默认只记录在 checks 中；设置 `--semantic-review uncertain` 时才会标记为 `uncertain`。

门禁规则：

- 任意生图失败：脚本非 0，停止视频合成。
- `overallStatus=fail`：停止并报告原因。
- `overallStatus=uncertain` 且默认 review mode：停止，要求人工审核 `review/index.html`。
- 只有 `overallStatus=pass` 或显式 `REVIEW_MODE=auto-pass` 才进入动画生成。
