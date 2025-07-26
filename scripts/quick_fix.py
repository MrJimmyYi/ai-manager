#!/usr/bin/env python3
"""
MyVoice 快速修复脚本

专门解决常见的依赖问题和版本冲突
"""

import subprocess
import sys
import logging
from pathlib import Path

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def fix_dependencies():
    """修复依赖问题"""
    logger.info("🔧 开始修复依赖问题...")
    
    try:
        # 清理缓存
        logger.info("清理uv缓存...")
        subprocess.run(["uv", "cache", "clean"], check=False)
        
        # 重新同步依赖
        logger.info("重新安装核心依赖...")
        subprocess.run(["uv", "sync", "--reinstall"], check=True)
        
        logger.info("✅ 核心依赖修复完成")
        return True
        
    except subprocess.CalledProcessError as e:
        logger.error(f"❌ 核心依赖修复失败: {e}")
        return False
    except FileNotFoundError:
        logger.error("❌ 未找到uv命令，请先安装uv")
        return False

def install_cosyvoice_manually():
    """手动安装CosyVoice"""
    logger.info("🔧 手动安装CosyVoice...")
    
    try:
        # 尝试从GitHub安装
        logger.info("从GitHub安装CosyVoice...")
        github_url = "git+https://github.com/FunAudioLLM/CosyVoice.git"
        subprocess.run([sys.executable, "-m", "pip", "install", github_url], check=True)
        
        logger.info("✅ CosyVoice安装成功")
        return True
        
    except subprocess.CalledProcessError:
        logger.warning("从GitHub安装失败，尝试PyPI...")
        
        try:
            # 从PyPI安装
            subprocess.run([sys.executable, "-m", "pip", "install", "cosyvoice"], check=True)
            logger.info("✅ CosyVoice从PyPI安装成功")
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ CosyVoice安装失败: {e}")
            return False

def install_tts_deps():
    """安装TTS相关依赖"""
    logger.info("🔧 安装TTS依赖...")
    
    deps = [
        "torch>=2.0.0",
        "torchaudio>=2.0.0", 
        "soundfile>=0.12.0",
        "librosa>=0.10.0",
        "transformers>=4.30.0"
    ]
    
    for dep in deps:
        try:
            logger.info(f"安装 {dep}...")
            subprocess.run([sys.executable, "-m", "pip", "install", dep], check=True)
            logger.info(f"✅ {dep} 安装成功")
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ {dep} 安装失败: {e}")
            return False
    
    return True

def create_simple_env():
    """创建简化的环境配置"""
    logger.info("🔧 创建环境配置...")
    
    env_content = """# MyVoice 简化配置
MYVOICE_APP_NAME=MyVoice
MYVOICE_PORT=8000

# Ollama配置
MYVOICE_OLLAMA_URL=http://localhost:11434
MYVOICE_OLLAMA_MODEL=qwen3:14b

# SenseVoice配置
MYVOICE_SENSEVOICE_MODEL=iic/SenseVoiceSmall
MYVOICE_SENSEVOICE_LANGUAGE=auto

# TTS配置（ChatTTS）
MYVOICE_TTS_ENABLED=true
MYVOICE_CHATTTS_SPEAKER_IDX=1
MYVOICE_CHATTTS_TEMPERATURE=0.3
MYVOICE_CHATTTS_TOP_P=0.7
MYVOICE_CHATTTS_TOP_K=20
MYVOICE_CHATTTS_DEVICE=auto
MYVOICE_CHATTTS_SAMPLE_RATE=24000
MYVOICE_CHATTTS_COMPILE=false

# 日志配置
MYVOICE_LOG_LEVEL=INFO
"""
    
    env_file = Path(".env")
    env_file.write_text(env_content)
    logger.info("✅ 环境配置创建完成")

def test_imports():
    """测试关键模块导入"""
    logger.info("🔧 测试模块导入...")
    
    modules = [
        ("torch", "PyTorch"),
        ("fastapi", "FastAPI"),
        ("langchain", "LangChain"),
        ("funasr", "FunASR")
    ]
    
    failed_modules = []
    
    for module, name in modules:
        try:
            __import__(module)
            logger.info(f"✅ {name}")
        except ImportError:
            logger.error(f"❌ {name} 导入失败")
            failed_modules.append(module)
    
    # 测试CosyVoice（可选）
    try:
        from cosyvoice.cli.cosyvoice import CosyVoice
        logger.info("✅ CosyVoice")
    except ImportError:
        logger.warning("⚠️  CosyVoice 不可用（TTS功能将被禁用）")
    
    return len(failed_modules) == 0

def main():
    """主函数"""
    print("🚀 MyVoice 快速修复工具")
    print("=" * 50)
    
    # 步骤1：修复核心依赖
    if not fix_dependencies():
        logger.error("核心依赖修复失败，请手动运行: uv sync")
        return
    
    # 步骤2：创建环境配置
    create_simple_env()
    
    # 步骤3：测试导入
    if not test_imports():
        logger.error("模块导入测试失败")
        return
    
    # 步骤4：询问是否安装TTS
    answer = input("\n是否要安装TTS功能？(y/N): ").strip().lower()
    if answer == 'y':
        if install_tts_deps():
            if install_cosyvoice_manually():
                logger.info("✅ TTS功能安装完成")
                # 更新配置启用TTS
                env_file = Path(".env")
                content = env_file.read_text()
                content = content.replace("MYVOICE_TTS_ENABLED=false", "MYVOICE_TTS_ENABLED=true")
                env_file.write_text(content)
            else:
                logger.warning("CosyVoice安装失败，TTS功能将被禁用")
        else:
            logger.warning("TTS依赖安装失败")
    else:
        logger.info("跳过TTS功能安装")
    
    print("\n" + "=" * 50)
    print("✅ 修复完成！")
    print("=" * 50)
    print("接下来可以运行:")
    print("1. python start.py  # 启动应用")
    print("2. python diagnose.py  # 诊断检查")
    print("3. python main.py  # 直接运行")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("修复被用户中断")
    except Exception as e:
        logger.error(f"修复过程中出现错误: {e}")
        sys.exit(1) 