#!/usr/bin/env python3
"""
SenseVoice 测试脚本

验证SenseVoice模型是否正常工作
"""

import asyncio
import logging
from audio_processor import AudioProcessor
from config import get_sensevoice_config

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_sensevoice():
    """测试SenseVoice模型"""
    print("🧪 开始测试SenseVoice模型...")
    print("=" * 50)
    
    try:
        # 获取配置
        config = get_sensevoice_config()
        print(f"📋 当前配置: {config}")
        
        # 初始化音频处理器
        print("\n🔄 正在初始化SenseVoice模型...")
        processor = AudioProcessor(model_name=config['model'])
        
        # 获取模型信息
        model_info = processor.get_model_info()
        print(f"\n✅ 模型加载成功！")
        print(f"📊 模型信息:")
        for key, value in model_info.items():
            print(f"   {key}: {value}")
        
        print(f"\n🎯 SenseVoice模型已就绪！")
        print(f"💡 支持的语言: {model_info.get('supported_languages', [])}")
        print(f"🎭 特殊功能: {model_info.get('features', [])}")
        
        return True
        
    except Exception as e:
        print(f"❌ 模型测试失败: {e}")
        print(f"\n🔧 可能的解决方案:")
        print(f"   1. 检查网络连接（首次运行需要下载模型）")
        print(f"   2. 运行 'python update_dependencies.py' 更新依赖")
        print(f"   3. 确保有足够的磁盘空间（约1GB）")
        return False

def main():
    """主函数"""
    print("🚀 MyVoice SenseVoice 测试工具")
    print("测试 SenseVoice 模型是否正确安装和配置\n")
    
    # 运行异步测试
    success = asyncio.run(test_sensevoice())
    
    if success:
        print("\n🎉 测试完成！SenseVoice模型工作正常")
        print("📱 现在可以运行 'uv run python3 main.py' 启动完整应用")
    else:
        print("\n💥 测试失败！请检查错误信息并按提示解决")

if __name__ == "__main__":
    main() 