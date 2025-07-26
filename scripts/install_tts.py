#!/usr/bin/env python3
"""
ChatTTS 安装脚本

此脚本用于安装ChatTTS及其依赖项
"""

import subprocess
import sys
import logging
import os

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def check_uv_available():
    """检查uv是否可用"""
    try:
        result = subprocess.run(['uv', '--version'], capture_output=True, text=True)
        return result.returncode == 0
    except FileNotFoundError:
        return False

def install_with_uv(package):
    """使用uv安装包"""
    try:
        logger.info(f"使用uv安装: {package}")
        result = subprocess.run(['uv', 'add', package], check=True, capture_output=True, text=True)
        logger.info(f"✓ {package} 安装成功")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"✗ {package} 安装失败: {e}")
        if e.stderr:
            logger.error(f"错误详情: {e.stderr}")
        return False

def install_with_pip(package):
    """使用pip安装包"""
    try:
        logger.info(f"使用pip安装: {package}")
        result = subprocess.run(['uv', 'run', 'pip', 'install', package], check=True, capture_output=True, text=True)
        logger.info(f"✓ {package} 安装成功")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"✗ {package} 安装失败: {e}")
        if e.stderr:
            logger.error(f"错误详情: {e.stderr}")
        return False

def install_chattts_dependencies():
    """安装ChatTTS依赖项"""
    logger.info("开始安装ChatTTS依赖项...")
    
    # 检查uv是否可用
    use_uv = check_uv_available()
    if not use_uv:
        logger.error("uv 不可用，请先安装 uv")
        return False
    
    # 核心依赖
    core_dependencies = [
        'chattts',
        'torch',
        'torchaudio',
        'numpy',
        'scipy',
    ]
    
    # 音频处理依赖
    audio_dependencies = [
        'librosa',
        'soundfile',
    ]
    
    # 可选依赖
    optional_dependencies = [
        'transformers',
        'accelerate',
    ]
    
    failed_packages = []
    
    # 安装核心依赖
    logger.info("=== 安装核心依赖 ===")
    for package in core_dependencies:
        if not install_with_uv(package):
            failed_packages.append(package)
    
    # 安装音频处理依赖
    logger.info("=== 安装音频处理依赖 ===")
    for package in audio_dependencies:
        if not install_with_uv(package):
            failed_packages.append(package)
    
    # 安装可选依赖
    logger.info("=== 安装可选依赖 ===")
    for package in optional_dependencies:
        if not install_with_uv(package):
            logger.warning(f"可选依赖 {package} 安装失败，但不影响基本功能")
    
    # 检查安装结果
    if failed_packages:
        logger.error(f"以下包安装失败: {', '.join(failed_packages)}")
        return False
    else:
        logger.info("✓ 所有ChatTTS依赖项安装成功！")
        return True

def test_chattts_installation():
    """测试ChatTTS安装"""
    logger.info("测试ChatTTS安装...")
    
    try:
        # 测试导入
        test_script = '''
import ChatTTS
import torch
print("ChatTTS导入成功")
print(f"PyTorch版本: {torch.__version__}")

# 尝试创建ChatTTS实例
try:
    chat = ChatTTS.Chat()
    print("ChatTTS实例创建成功")
except Exception as e:
    print(f"创建ChatTTS实例失败: {e}")
'''
        
        result = subprocess.run(
            ['uv', 'run', 'python', '-c', test_script],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            logger.info("✓ ChatTTS安装测试通过")
            logger.info("输出:")
            for line in result.stdout.split('\n'):
                if line.strip():
                    logger.info(f"  {line}")
            return True
        else:
            logger.error("✗ ChatTTS安装测试失败")
            logger.error("错误输出:")
            for line in result.stderr.split('\n'):
                if line.strip():
                    logger.error(f"  {line}")
            return False
            
    except subprocess.TimeoutExpired:
        logger.error("ChatTTS测试超时")
        return False
    except Exception as e:
        logger.error(f"ChatTTS测试出错: {e}")
        return False

def main():
    """主函数"""
    logger.info("开始ChatTTS安装流程...")
    
    # 安装依赖
    if not install_chattts_dependencies():
        logger.error("ChatTTS依赖安装失败")
        return False
    
    # 测试安装
    if not test_chattts_installation():
        logger.error("ChatTTS安装测试失败")
        return False
    
    logger.info("🎉 ChatTTS安装完成！")
    print("\n" + "="*50)
    print("🎉 ChatTTS 安装成功！")
    print("="*50)
    print("现在您可以使用以下命令启动应用：")
    print("  uv run python start.py")
    print("或者运行测试：")
    print("  uv run python tts_processor.py")
    print("="*50)
    
    return True

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        logger.info("安装被用户中断")
        sys.exit(1)
    except Exception as e:
        logger.error(f"安装过程中发生错误: {e}")
        sys.exit(1) 