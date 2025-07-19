#!/usr/bin/env python3
"""
超时和重试机制测试脚本

测试 GPT-SoVITS 的超时处理和重试机制
"""

import asyncio
import time
from tts_processor import TTSProcessor

async def test_timeout_retry():
    """测试超时和重试机制"""
    
    print("🧪 开始测试超时和重试机制...")
    
    # 创建 TTS 处理器，设置较短的超时时间用于测试
    tts = TTSProcessor(
        api_url="http://127.0.0.1:9880",
        ref_audio_path="/Volumes/WD_DISK/data/code/github/GPT-SoVITS/output/slicer_opt/jarvis.wav_0000018560_0000302400.wav",
        text_lang="zh",
        timeout=30.0,  # 30秒超时
        max_retries=2,  # 2次重试
        retry_delay=1.0  # 1秒延迟
    )
    
    # 测试短文本（应该成功）
    print("\n📝 测试1: 短文本合成")
    short_text = "你好。"
    try:
        start_time = time.time()
        audio_data = await tts.synthesize(short_text)
        end_time = time.time()
        
        print(f"✅ 短文本合成成功")
        print(f"   耗时: {end_time - start_time:.2f}秒")
        print(f"   音频大小: {len(audio_data)} bytes")
        
        # 保存音频
        with open("test_short_text.wav", "wb") as f:
            f.write(audio_data)
        print(f"💾 音频已保存为: test_short_text.wav")
        
    except Exception as e:
        print(f"❌ 短文本合成失败: {e}")
    
    # 测试中等长度文本
    print("\n📝 测试2: 中等长度文本合成")
    medium_text = "你好，我是Jarvis，很高兴为您服务。今天天气怎么样？"
    try:
        start_time = time.time()
        audio_data = await tts.synthesize(medium_text)
        end_time = time.time()
        
        print(f"✅ 中等长度文本合成成功")
        print(f"   耗时: {end_time - start_time:.2f}秒")
        print(f"   音频大小: {len(audio_data)} bytes")
        
        # 保存音频
        with open("test_medium_text.wav", "wb") as f:
            f.write(audio_data)
        print(f"💾 音频已保存为: test_medium_text.wav")
        
    except Exception as e:
        print(f"❌ 中等长度文本合成失败: {e}")
    
    # 测试长文本（可能触发超时）
    print("\n📝 测试3: 长文本合成（可能触发超时）")
    long_text = "你好，我是Jarvis，一个虚拟人工智能助手。我能够帮助您处理各种任务，包括回答问题、提供信息、设置提醒、管理日程等。我使用了先进的自然语言处理技术，能够理解您的需求并提供相应的帮助。如果您有任何问题或需要帮助，请随时告诉我。"
    try:
        start_time = time.time()
        audio_data = await tts.synthesize(long_text)
        end_time = time.time()
        
        print(f"✅ 长文本合成成功")
        print(f"   耗时: {end_time - start_time:.2f}秒")
        print(f"   音频大小: {len(audio_data)} bytes")
        
        # 保存音频
        with open("test_long_text.wav", "wb") as f:
            f.write(audio_data)
        print(f"💾 音频已保存为: test_long_text.wav")
        
    except Exception as e:
        print(f"❌ 长文本合成失败: {e}")
        print(f"   这是预期的，因为设置了较短的超时时间用于测试")
    
    # 测试错误处理
    print("\n📝 测试4: 错误处理测试")
    try:
        # 使用不存在的参考音频文件
        tts_error = TTSProcessor(
            api_url="http://127.0.0.1:9880",
            ref_audio_path="/path/to/nonexistent/file.wav",
            text_lang="zh",
            timeout=10.0,
            max_retries=2,
            retry_delay=1.0
        )
        
        audio_data = await tts_error.synthesize("测试文本")
        print(f"❌ 错误处理测试失败：应该抛出异常但没有")
        
    except Exception as e:
        print(f"✅ 错误处理测试成功：正确捕获了异常")
        print(f"   异常信息: {e}")

def main():
    """主函数"""
    print("=" * 60)
    print("⏱️  GPT-SoVITS 超时和重试机制测试")
    print("=" * 60)
    
    # 运行测试
    asyncio.run(test_timeout_retry())
    
    print("\n" + "=" * 60)
    print("🏁 测试完成")
    print("=" * 60)
    print("\n💡 说明:")
    print("- 短文本和中等长度文本应该成功合成")
    print("- 长文本可能因为超时设置而失败（这是正常的测试行为）")
    print("- 错误处理测试应该正确捕获异常")
    print("- 在实际使用中，可以调整超时时间和重试次数")

if __name__ == "__main__":
    main() 