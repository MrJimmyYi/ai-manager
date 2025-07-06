#!/usr/bin/env python3
"""
MyVoice 启动脚本

用于验证应用部署和启动服务
"""

import sys
import subprocess
import time
import requests
import asyncio
import aiohttp
from pathlib import Path

def check_python_version():
    """检查Python版本"""
    if sys.version_info < (3, 10):
        print("❌ 错误：需要Python 3.10或更高版本")
        print(f"当前版本：{sys.version}")
        return False
    print(f"✅ Python版本检查通过：{sys.version}")
    return True

def check_ollama_service():
    """检查Ollama服务状态"""
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            print("✅ Ollama服务正在运行")
            models = response.json().get("models", [])
            model_names = [model.get("name", "") for model in models]
            if "qwen3:14b" in model_names:
                print("✅ qwen3:14b模型已安装")
            else:
                print("⚠️  警告：qwen3:14b模型未安装")
                print("请运行：ollama pull qwen3:14b")
            return True
        else:
            print("❌ Ollama服务响应异常")
            return False
    except requests.RequestException:
        print("❌ Ollama服务未运行")
        print("请运行：ollama serve")
        return False

def check_dependencies():
    """检查依赖是否安装"""
    try:
        import langchain
        from funasr import AutoModel
        import torch
        import fastapi
        import uvicorn
        print("✅ 核心依赖检查通过")
        return True
    except ImportError as e:
        print(f"❌ 缺少依赖：{e}")
        print("请运行：uv sync")
        return False

def install_dependencies():
    """安装依赖"""
    print("正在安装依赖...")
    try:
        subprocess.run(["uv", "sync"], check=True)
        print("✅ 依赖安装成功")
        return True
    except subprocess.CalledProcessError:
        print("❌ 依赖安装失败")
        return False
    except FileNotFoundError:
        print("❌ 未找到uv命令")
        print("请先安装uv：curl -LsSf https://astral.sh/uv/install.sh | sh")
        return False

def create_env_file():
    """创建环境变量文件"""
    env_file = Path(".env")
    env_example = Path(".env.example")
    
    if not env_file.exists():
        if env_example.exists():
            env_content = env_example.read_text()
            env_file.write_text(env_content)
            print("✅ 已创建.env文件")
        else:
            # 创建基础的.env文件
            env_content = """# MyVoice 环境变量配置
MYVOICE_APP_NAME=MyVoice
MYVOICE_PORT=8000
MYVOICE_OLLAMA_URL=http://localhost:11434
MYVOICE_OLLAMA_MODEL=qwen3:14b
MYVOICE_SENSEVOICE_MODEL=iic/SenseVoiceSmall
MYVOICE_SENSEVOICE_LANGUAGE=auto
MYVOICE_SENSEVOICE_USE_VAD=true
MYVOICE_LOG_LEVEL=INFO
"""
            env_file.write_text(env_content)
            print("✅ 已创建基础.env文件")
    else:
        print("✅ .env文件已存在")

def start_application():
    """启动应用"""
    print("正在启动MyVoice应用...")
    try:
        # 直接运行主模块
        from main import main
        main()
    except ImportError:
        print("❌ 无法导入main模块")
        print("请确保已正确安装依赖")
        return False
    except Exception as e:
        print(f"❌ 启动应用失败：{e}")
        return False

def main():
    """主函数"""
    print("=" * 50)
    print("🎤 MyVoice 语音助手启动检查")
    print("=" * 50)
    
    # 检查Python版本
    if not check_python_version():
        sys.exit(1)
    
    # 检查依赖
    if not check_dependencies():
        print("\n正在尝试安装依赖...")
        if not install_dependencies():
            sys.exit(1)
    
    # 创建环境变量文件
    create_env_file()
    
    # 检查Ollama服务
    if not check_ollama_service():
        print("\n⚠️  警告：Ollama服务未运行或配置不正确")
        print("请按照README.md中的说明配置Ollama")
        
        answer = input("\n是否继续启动应用？(y/N): ").strip().lower()
        if answer != 'y':
            print("已取消启动")
            sys.exit(1)
    
    print("\n" + "=" * 50)
    print("✅ 预检查完成，正在启动应用...")
    print("=" * 50)
    
    # 启动应用
    start_application()

if __name__ == "__main__":
    main() 