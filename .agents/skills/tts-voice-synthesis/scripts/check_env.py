#!/usr/bin/env python3
"""
TTS Voice Synthesis - 环境预检脚本

检查 TTS 功能所需的环境配置：
1. Python 依赖（requests, pyyaml）
2. MiMo API Key 配置
3. 网络连接

用法：
  python3 check_env.py                # 检测并自动安装缺失依赖
  python3 check_env.py --check-only   # 仅检测，不安装

退出码：
  0 - 全部就绪
  1 - 存在不可自动修复的问题
"""

import json
import os
import subprocess
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

# 配置
SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent

# 必需的 Python 包
REQUIRED_PACKAGES = [
    "requests",
    "pyyaml"
]

# MiMo API 端点（用于测试连接）
MIMO_API_TEST_URL = "https://api.xiaomimimo.com/v1/models"


def load_dotenv():
    """加载 .env 文件"""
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


def check_python_packages(check_only):
    """检查 Python 包"""
    missing = []
    
    for package in REQUIRED_PACKAGES:
        try:
            __import__(package.replace("-", "_"))
        except ImportError:
            missing.append(package)
    
    if not missing:
        return True
    
    if check_only:
        print(f"Missing Python packages: {', '.join(missing)}")
        print(f"Install with: pip3 install {' '.join(missing)}")
        return False
    
    # 尝试安装
    print(f"Installing missing packages: {', '.join(missing)}")
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "--quiet"
        ] + missing)
        print("✓ Packages installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to install packages: {e}")
        return False


def check_api_key():
    """检查 API Key 配置"""
    api_key = os.environ.get("MIMO_API_KEY")
    
    if not api_key:
        print("✗ MIMO_API_KEY not configured")
        print("  Configure in .env file:")
        print("    MIMO_API_KEY=your_api_key_here")
        print("  Get API key from: https://platform.xiaomimimo.com")
        return False
    
    if api_key == "your_api_key_here":
        print("✗ MIMO_API_KEY is still placeholder value")
        print("  Please replace with actual API key in .env file")
        return False
    
    print(f"✓ MIMO_API_KEY configured (length: {len(api_key)})")
    return True


def check_network_connection():
    """检查网络连接"""
    try:
        # 尝试连接到 MiMo API（不检查认证）
        import requests
        base_url = os.environ.get("MIMO_BASE_URL", "https://api.xiaomimimo.com/v1")
        response = requests.get(base_url, timeout=10)
        print("✓ Network connection to MiMo API OK")
        return True
    except Exception as e:
        print(f"✗ Network connection failed: {e}")
        print("  Check your internet connection")
        return False


def check_api_access():
    """检查 API 访问权限"""
    api_key = os.environ.get("MIMO_API_KEY")
    if not api_key:
        return False
    
    try:
        import requests
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        # 使用 TTS 请求测试 API 访问（因为 /models 端点可能不可用）
        test_payload = {
            "model": "mimo-v2.5-tts",
            "messages": [
                {"role": "user", "content": "请朗读以下文字"},
                {"role": "assistant", "content": "你好"}
            ],
            "stream": False
        }
        
        base_url = os.environ.get("MIMO_BASE_URL", "https://api.xiaomimimo.com/v1")
        response = requests.post(
            f"{base_url}/chat/completions",
            headers=headers,
            json=test_payload,
            timeout=10
        )
        
        if response.status_code == 200:
            print("✓ API access authorized")
            return True
        elif response.status_code == 401:
            print("✗ API key invalid or expired")
            return False
        else:
            print(f"⚠ API returned status code: {response.status_code}")
            return True  # 可能是其他问题，但不是认证问题
            
    except Exception as e:
        print(f"⚠ Could not verify API access: {e}")
        return True  # 网络问题，但不影响基本功能


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Check TTS Voice Synthesis environment"
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Only check, don't install anything"
    )
    
    args = parser.parse_args()
    
    print("="*60)
    print("TTS Voice Synthesis - Environment Check")
    print("="*60)
    print()
    
    # 加载 .env 文件
    load_dotenv()
    
    # 检查项目
    checks = [
        ("Python Packages", lambda: check_python_packages(args.check_only)),
        ("API Key", check_api_key),
        ("Network Connection", check_network_connection),
        ("API Access", check_api_access)
    ]
    
    results = []
    
    for name, check_func in checks:
        print(f"\n{name}:")
        print("-" * 40)
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print(f"✗ Check failed with error: {e}")
            results.append((name, False))
    
    # 打印总结
    print("\n" + "="*60)
    print("Environment Check Summary")
    print("="*60)
    
    all_passed = True
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status} - {name}")
        if not result:
            all_passed = False
    
    print("\n" + "="*60)
    
    if all_passed:
        print("✓ All checks passed! TTS is ready to use.")
        
        # 输出环境信息供脚本使用
        env_info = {
            "PYTHON_PATH": sys.executable,
            "MIMO_API_KEY": os.environ.get("MIMO_API_KEY", "")[:8] + "..." if os.environ.get("MIMO_API_KEY") else "",
            "MIMO_BASE_URL": os.environ.get("MIMO_BASE_URL", "https://api.xiaomimimo.com/v1"),
            "TTS_DEFAULT_VOICE_STYLE": os.environ.get("TTS_DEFAULT_VOICE_STYLE", "活力青年男声，语速适中，吐字清晰"),
            "TTS_DEFAULT_MODEL": os.environ.get("TTS_DEFAULT_MODEL", "mimo-v2.5-tts-voicedesign")
        }
        
        print("\nEnvironment Info:")
        print(json.dumps(env_info, indent=2, ensure_ascii=False))
        
        return 0
    else:
        print("✗ Some checks failed. Please fix the issues above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())

