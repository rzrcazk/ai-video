---
name: whiteboard-animation
description: 从图片生成白板手绘动画视频。将任意彩色图片转换为包含线稿绘制和上色两个阶段的动画，带手部覆盖效果，输出 H.264 MP4 视频。支持单张和批量两种模式。当用户说"把图片做成白板动画"、"白板动画"、"批量白板动画"时触发。
---

# 白板手绘动画生成器

把一张或多张白板图片转成“线稿绘制 → 上色 → 停留”的 H.264 MP4。白色或浅色背景图片效果最佳。

## 先做环境检查

```bash
python <skill-dir>/scripts/setup_env.py --check
```

成功时记录最后一行 `PYTHON_PATH=...`。失败时运行 `python <skill-dir>/scripts/setup_env.py` 自动创建 `.venv` 并安装 `opencv-python`、`numpy`、`av`。

## 单张模式

输入单张图片时调用：

```bash
<PYTHON_PATH> <skill-dir>/scripts/generate_whiteboard.py <image> \
  --output-dir <dir> --duration <ms> \
  --target-width <w> --target-height <h>
```

输出 stdout 里包含 `__RESULT_JSON__`，其中 `videoPath` 是最终 H.264 MP4。

## 批量模式

输入多张图片和对应时长时调用：

```bash
<PYTHON_PATH> <skill-dir>/scripts/batch_generate.py \
  --images <img1> <img2> ... \
  --durations <ms1> <ms2> ... \
  --output-dir <dir> \
  --target-width <w> --target-height <h> \
  --concurrency <n>
```

批量脚本会校验图片数量、时长数量、文件存在性和目标比例。完成后写出 `<output-dir>/video_segments.json`；后续合并必须按 `segments[].index` 顺序读取 `videoPath`。

## 参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--duration` | `10000` | 单张总时长，毫秒 |
| `--target-width` / `--target-height` | 自动长边 1080 | 正式平台交付必须传，避免横屏母版硬套竖屏 |
| `--no-hand` | false | 禁用手部覆盖 |
| `--frame-rate` | `60` | 预览可设 `30`，正式默认 |
| `--split-len` | `10` | 网格边长；越大越快但线稿更粗 |
| `--skip-rate` | `4` | 每帧推进步数；越大越快但更跳 |
| `--hold-ms` | `3000` | 结尾停留上限，实际不超过总时长 25% |
| `--concurrency` | `1` | 批量并发数，也可用 `WHITEBOARD_ANIMATION_CONCURRENCY` |

预览建议：`--frame-rate 30 --split-len 12 --skip-rate 6 --hold-ms 1500`。正式出片不传这些加速参数。

## 硬约束

- 图片路径必须存在，支持 PNG/JPG/JPEG/BMP/TIFF。
- `--images` 和 `--durations` 数量必须一致，duration 为正整数毫秒。
- 传目标尺寸时，宽高必须同时传；输入图片比例必须接近目标比例，否则停止。
- 批量单个任务失败会继续跑其它任务，但最终脚本以非 0 退出并在 manifest 标记失败项。
