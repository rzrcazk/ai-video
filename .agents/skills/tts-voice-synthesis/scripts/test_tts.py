#!/usr/bin/env python3
"""
test_tts.py — TTS API 连通性测试

通过调用 mimo-tts skill 的 ping 命令验证 API 可用性。

用法：
  python3 scripts/test_tts.py

  # 自定义测试文本
  python3 scripts/test_tts.py --text "测试语音合成"

  # 指定 mimo-tts 目录
  python3 scripts/test_tts.py --mimo-tts-dir /path/to/mimo-tts
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path


def find_mimo_tts_dir(override=None):
    """查找 mimo-tts skill 目录。"""
    if override:
        p = Path(override)
        if p.is_dir():
            return p
        print(f"错误：指定的 mimo-tts 目录不存在: {override}", file=sys.stderr)
        sys.exit(1)

    skill_dir = Path(__file__).resolve().parent.parent.parent / "mimo-tts"
    if skill_dir.is_dir():
        return skill_dir

    print("错误：找不到 mimo-tts skill 目录。请用 --mimo-tts-dir 指定。", file=sys.stderr)
    sys.exit(1)


def load_env():
    """加载 .env 文件。"""
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if env_path.is_file():
        with open(env_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                os.environ.setdefault(key, value)


def main():
    parser = argparse.ArgumentParser(description="TTS API 连通性测试")
    parser.add_argument("--text", help="测试文本")
    parser.add_argument("--mimo-tts-dir", help="mimo-tts skill 目录")
    parser.add_argument("--save-test", help="保存测试音频到指定路径")
    args = parser.parse_args()

    load_env()

    mimo_tts_dir = find_mimo_tts_dir(args.mimo_tts_dir)
    mimo_tts_script = mimo_tts_dir / "scripts" / "mimo_tts.py"

    if not mimo_tts_script.exists():
        print(f"错误：mimo-tts 脚本不存在: {mimo_tts_script}", file=sys.stderr)
        sys.exit(1)

    print("=" * 50)
    print("TTS API 连通性测试")
    print("=" * 50)
    print(f"mimo-tts 目录: {mimo_tts_dir}")
    print()

    # 构建 ping 命令
    cmd = [sys.executable, str(mimo_tts_script), "ping"]
    if args.text:
        cmd.extend(["--text", args.text])
    if args.save_test:
        cmd.extend(["--save-test", args.save_test])

    print("执行:", " ".join(cmd))
    print()

    result = subprocess.run(cmd, timeout=60)

    if result.returncode == 0:
        print()
        print("✅ TTS API 测试通过")
    else:
        print()
        print("❌ TTS API 测试失败")
        sys.exit(1)


if __name__ == "__main__":
    main()
