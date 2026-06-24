#!/usr/bin/env python3
"""
Whiteboard Video Workflow - 环境预检脚本

一次性检查所有依赖：
  1. Python 虚拟环境 + opencv/numpy/av（调用 setup_env.py）
  2. 真实生图 Provider 配置（默认 Jimeng；可显式 OpenAI）

用法：
  python3 check_env.py                # 检测并自动安装缺失依赖
  python3 check_env.py --check-only   # 仅检测，不安装

退出码：
  0 - 全部就绪（最后一行输出 JSON 结果）
  1 - 存在不可自动修复的问题
"""
import json
import os
import subprocess
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

# 各 skill 目录的相对路径（相对于本脚本所在目录）
SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
SKILLS_ROOT = SKILL_DIR.parent

ANIMATION_SKILL = SKILLS_ROOT / "whiteboard-animation"
IMAGE_GEN_SKILL = SKILL_DIR  # .env 已迁入本 skill 根目录


def load_dotenv():
    env_file = SKILL_DIR / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and value and key not in os.environ:
            os.environ[key] = value


def check_python_venv(check_only):
    """检查 Python 虚拟环境，必要时安装依赖"""
    setup_script = ANIMATION_SKILL / "scripts" / "setup_env.py"
    if not setup_script.exists():
        return {"ok": False, "error": f"setup_env.py 不存在: {setup_script}"}

    # 先检查
    result = subprocess.run(
        [sys.executable, str(setup_script), "--check"],
        capture_output=True, text=True,
    )

    python_path = None
    # 从输出中提取 PYTHON_PATH
    for line in result.stdout.strip().splitlines():
        if line.startswith("PYTHON_PATH="):
            python_path = line.split("=", 1)[1]

    if result.returncode == 0 and python_path:
        return {"ok": True, "pythonPath": python_path}

    # 检查失败，如果不是 check-only 则尝试安装
    if not check_only:
        print("[..] Python 依赖缺失，正在安装...")
        result = subprocess.run(
            [sys.executable, str(setup_script)],
            capture_output=True, text=True,
        )
        if result.returncode == 0:
            # 安装成功，再次检查
            result2 = subprocess.run(
                [sys.executable, str(setup_script), "--check"],
                capture_output=True, text=True,
            )
            for line in result2.stdout.strip().splitlines():
                if line.startswith("PYTHON_PATH="):
                    python_path = line.split("=", 1)[1]
            if python_path:
                return {"ok": True, "pythonPath": python_path}

        return {"ok": False, "error": "Python 虚拟环境安装失败，请手动运行 setup_env.py"}

    return {"ok": False, "error": "Python 虚拟环境未就绪，缺少依赖"}


def check_image_provider():
    """检查真实生图 Provider 配置。"""
    provider = os.environ.get("IMAGE_PROVIDER", "jimeng").strip().lower()
    if provider not in {"jimeng", "openai"}:
        return {"ok": False, "provider": provider, "error": "IMAGE_PROVIDER 只能是 jimeng 或 openai"}

    if provider == "jimeng":
        session_id = os.environ.get("JIMENG_SESSION_ID")
        if not session_id:
            return {
                "ok": False,
                "provider": provider,
                "error": f"JIMENG_SESSION_ID 未设置，请在环境变量或 {SKILL_DIR / '.env'} 中设置",
            }
        api_url = os.environ.get("JIMENG_API_URL", "http://localhost:5100")
        try:
            with urlopen(api_url, timeout=3):
                pass
        except HTTPError:
            # 根路径返回 404/405 也说明本地服务已有响应，具体接口由生成阶段校验。
            pass
        except URLError:
            return {
                "ok": False,
                "provider": provider,
                "error": f"Jimeng API 服务不可访问: {api_url}，请先启动本地 Docker 服务",
            }
        except Exception:
            # 部分服务根路径可能返回非 2xx，但能建立连接即可交给生成接口进一步判断。
            pass
        return {"ok": True, "provider": provider, "apiUrl": api_url}

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return {
            "ok": False,
            "provider": provider,
            "error": f"OPENAI_API_KEY 未设置，请在环境变量或 {SKILL_DIR / '.env'} 中设置",
        }
    return {
        "ok": True,
        "provider": provider,
        "model": os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-2"),
        "baseUrl": os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
    }


def main():
    check_only = "--check-only" in sys.argv
    load_dotenv()

    results = {}
    all_ok = True

    # 1. Python 虚拟环境
    print("[检查] Python 虚拟环境...")
    results["python"] = check_python_venv(check_only)
    if not results["python"]["ok"]:
        all_ok = False

    # 2. Image Provider
    print("[检查] 图片生成 Provider...")
    results["imageProvider"] = check_image_provider()
    if not results["imageProvider"]["ok"]:
        all_ok = False

    # 输出结果
    output = {
        "allOk": all_ok,
        "checks": results,
    }

    if all_ok:
        print(f"\n[OK] 所有环境检查通过")
        print(f"PYTHON_PATH={results['python']['pythonPath']}")
    else:
        print(f"\n[失败] 部分检查未通过：")
        for name, r in results.items():
            status = "OK" if r["ok"] else f"失败 - {r.get('error', '未知错误')}"
            print(f"  {name}: {status}")

    # 最后一行输出 JSON（供大模型解析）
    print(f"\nENV_RESULT={json.dumps(output, ensure_ascii=False)}")

    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
