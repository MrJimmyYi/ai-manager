#!/usr/bin/env python3
"""
更新依赖脚本

将项目从Whisper模型升级到SenseVoice模型
"""

import subprocess
import sys
import os

def run_command(cmd, description):
    """运行命令并显示进度"""
    print(f"\n🔄 {description}...")
    try:
        result = subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description}完成")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description}失败: {e}")
        print(f"错误输出: {e.stderr}")
        return False

def main():
    """主函数"""
    print("🚀 MyVoice 升级到 SenseVoice 模型")
    print("=" * 50)
    
    # 检查是否在正确的目录
    if not os.path.exists("pyproject.toml"):
        print("❌ 请在项目根目录运行此脚本")
        sys.exit(1)
    
    # 更新依赖
    print("\n📦 正在更新项目依赖...")
    
    # 同步依赖
    if not run_command("uv sync", "同步依赖"):
        print("❌ 依赖同步失败，请检查网络连接")
        sys.exit(1)
    
    # 安装额外的依赖（如果需要）
    extra_packages = [
        "modelscope>=1.9.0",
        "funasr>=1.0.0"
    ]
    
    for package in extra_packages:
        if not run_command(f"uv add {package}", f"安装 {package}"):
            print(f"⚠️ {package} 安装失败，但可能不影响基本功能")
    
    print("\n✅ 依赖更新完成！")
    print("\n📋 SenseVoice 模型特性：")
    print("   • 支持多种语言：中文、英文、日文、韩文、粤语")
    print("   • 更低的推理延迟（比Whisper快15倍）")
    print("   • 内置情感识别和音频事件检测")
    print("   • 自动语言检测")
    print("   • 更好的中文识别效果")
    
    print("\n🎯 下一步：")
    print("   1. 运行 'uv run python3 main.py' 启动应用")
    print("   2. 访问 http://localhost:8000 使用Web界面")
    print("   3. 首次运行会自动下载SenseVoice模型")
    
    print("\n💡 配置说明：")
    print("   • 默认使用 SenseVoiceSmall 模型")
    print("   • 如需更高精度，可在config.py中改为 iic/SenseVoiceLarge")
    print("   • 支持自动语言检测，也可指定特定语言")

if __name__ == "__main__":
    main() 