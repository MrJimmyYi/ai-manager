#!/usr/bin/env python3
"""
GPT-SoVITS 集成测试脚本

用于测试 GPT-SoVITS API 服务的连接和语音合成功能
"""

import asyncio
import logging
import os
from pathlib import Path

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def test_gptsovits_integration():
    """测试 GPT-SoVITS 集成"""
    
    try:
        # 导入 TTS 处理器
        from tts_processor import TTSProcessor
        
        logger.info("开始测试 GPT-SoVITS 集成...")
        
        # 创建 TTS 处理器实例
        tts = TTSProcessor(
            api_url="http://127.0.0.1:9880",
            ref_audio_path="/Volumes/WD_DISK/data/code/github/GPT-SoVITS/output/slicer_opt/jarvis.wav_0000018560_0000302400.wav",
            prompt_text="Allow me to introduce myself. I am Jarvis, a virtual artificial intelligence, and I'm here to assist you with a variety of tasks as best I can.",
            prompt_lang="en",
            text_lang="zh",
            temperature=1.0,
            top_p=1.0,
            top_k=5
        )
        
        # 检查 API 可用性
        logger.info("检查 GPT-SoVITS API 可用性...")
        is_available = await tts.check_api_availability()
        
        if not is_available:
            logger.error("GPT-SoVITS API 不可用！")
            logger.error("请确保 GPT-SoVITS 服务已启动并运行在 http://127.0.0.1:9880")
            return False
        
        logger.info("✓ GPT-SoVITS API 可用")
        
        # 检查参考音频文件
        ref_audio_path = Path(tts.ref_audio_path)
        if not ref_audio_path.exists():
            logger.warning(f"参考音频文件不存在: {tts.ref_audio_path}")
            logger.info("请确保参考音频文件路径正确")
        else:
            logger.info(f"✓ 参考音频文件存在: {tts.ref_audio_path}")
        
        # 测试语音合成
        test_texts = [
            "你好，我是Jarvis，很高兴为您服务。",
            "今天天气怎么样？",
            "请帮我设置一个提醒。"
        ]
        
        for i, text in enumerate(test_texts, 1):
            logger.info(f"测试 {i}: 合成文本 '{text}'")
            
            try:
                audio_data = await tts.synthesize(text)
                
                if audio_data and len(audio_data) > 0:
                    # 保存测试音频
                    output_file = f"test_gptsovits_{i}.wav"
                    with open(output_file, "wb") as f:
                        f.write(audio_data)
                    
                    logger.info(f"✓ 测试 {i} 成功，音频已保存为 {output_file}")
                    logger.info(f"  音频大小: {len(audio_data)} bytes")
                else:
                    logger.error(f"✗ 测试 {i} 失败：未生成音频数据")
                    return False
                    
            except Exception as e:
                logger.error(f"✗ 测试 {i} 失败: {e}")
                return False
        
        # 测试配置信息
        logger.info("获取模型信息...")
        model_info = tts.get_model_info()
        logger.info(f"✓ 模型信息: {model_info}")
        
        logger.info("🎉 所有测试通过！GPT-SoVITS 集成成功！")
        return True
        
    except ImportError as e:
        logger.error(f"导入 TTS 处理器失败: {e}")
        logger.error("请确保已安装所有依赖")
        return False
    except Exception as e:
        logger.error(f"测试过程中发生错误: {e}")
        return False

async def test_api_connection():
    """测试 API 连接"""
    import aiohttp
    
    logger.info("测试 GPT-SoVITS API 连接...")
    
    try:
        async with aiohttp.ClientSession() as session:
            # 尝试连接根端点
            async with session.get("http://127.0.0.1:9880/", timeout=5.0) as response:
                if response.status in [200, 404]:  # 404 也是正常的，说明服务在运行
                    logger.info("✓ API 连接成功")
                    return True
                else:
                    logger.warning(f"API 连接返回状态码: {response.status}")
                    return False
    except Exception as e:
        logger.error(f"API 连接失败: {e}")
        return False

def main():
    """主函数"""
    print("=" * 60)
    print("GPT-SoVITS 集成测试")
    print("=" * 60)
    
    # 运行测试
    async def run_tests():
        # 首先测试 API 连接
        if not await test_api_connection():
            print("\n❌ API 连接测试失败")
            print("请确保 GPT-SoVITS 服务已启动：")
            print("1. 启动 GPT-SoVITS 服务")
            print("2. 确保服务运行在 http://127.0.0.1:9880")
            print("3. 重新运行测试")
            return
        
        # 然后测试完整集成
        if await test_gptsovits_integration():
            print("\n✅ 所有测试通过！")
            print("GPT-SoVITS 集成成功，可以正常使用语音合成功能。")
        else:
            print("\n❌ 集成测试失败")
            print("请检查配置和依赖。")
    
    asyncio.run(run_tests())

if __name__ == "__main__":
    main() 