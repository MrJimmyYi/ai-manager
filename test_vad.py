#!/usr/bin/env python3
"""
VAD 功能测试脚本

测试 Silero-VAD 的语音活动检测功能
"""

import asyncio
import logging
import time
from vad_processor import VADProcessor

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_vad_initialization():
    """测试VAD初始化"""
    print("🧪 测试VAD初始化...")
    
    try:
        vad = VADProcessor(
            threshold=0.5,
            min_speech_duration_ms=250,
            max_speech_duration_s=30.0,
            min_silence_duration_ms=100,
            window_size_ms=30,
            speech_pad_ms=30,
            sample_rate=16000
        )
        
        status = vad.get_status()
        print(f"✅ VAD初始化成功")
        print(f"   模型加载: {status['model_loaded']}")
        print(f"   采样率: {status['sample_rate']}")
        print(f"   阈值: {status['threshold']}")
        
        return vad
        
    except Exception as e:
        print(f"❌ VAD初始化失败: {e}")
        return None

def test_vad_callbacks():
    """测试VAD回调函数"""
    print("\n🧪 测试VAD回调函数...")
    
    vad = test_vad_initialization()
    if not vad:
        return
    
    # 设置回调函数
    speech_start_called = False
    speech_end_called = False
    audio_chunk_called = False
    
    def on_speech_start():
        nonlocal speech_start_called
        speech_start_called = True
        print("🎤 语音开始回调被调用")
    
    def on_speech_end():
        nonlocal speech_end_called
        speech_end_called = True
        print("🔇 语音结束回调被调用")
    
    def on_audio_chunk(audio_data):
        nonlocal audio_chunk_called
        audio_chunk_called = True
        print(f"📦 音频块回调被调用，数据大小: {len(audio_data)} 字节")
    
    vad.set_callbacks(
        on_speech_start=on_speech_start,
        on_speech_end=on_speech_end,
        on_audio_chunk=on_audio_chunk
    )
    
    print("✅ VAD回调函数设置成功")
    
    # 测试开始和停止监听
    print("\n🧪 测试监听控制...")
    
    vad.start_listening()
    status = vad.get_status()
    print(f"✅ 开始监听: {status['is_listening']}")
    
    vad.stop_listening()
    status = vad.get_status()
    print(f"✅ 停止监听: {not status['is_listening']}")
    
    vad.cleanup()
    print("✅ VAD资源清理完成")

def test_vad_config():
    """测试VAD配置更新"""
    print("\n🧪 测试VAD配置更新...")
    
    vad = test_vad_initialization()
    if not vad:
        return
    
    # 测试配置更新
    original_threshold = vad.threshold
    vad.update_config(threshold=0.7)
    
    if vad.threshold == 0.7:
        print("✅ 配置更新成功")
    else:
        print("❌ 配置更新失败")
    
    # 恢复原始配置
    vad.update_config(threshold=original_threshold)
    vad.cleanup()

def test_vad_audio_processing():
    """测试VAD音频处理"""
    print("\n🧪 测试VAD音频处理...")
    
    vad = test_vad_initialization()
    if not vad:
        return
    
    # 创建测试音频数据（静音）
    import wave
    import io
    
    # 创建1秒的静音音频
    sample_rate = 16000
    duration = 1  # 秒
    samples = int(sample_rate * duration)
    
    # 创建WAV文件
    wav_io = io.BytesIO()
    with wave.open(wav_io, 'wb') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)  # 16位
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(b'\x00\x00' * samples)  # 静音数据
    
    test_audio = wav_io.getvalue()
    
    # 测试音频处理
    vad.start_listening()
    
    # 处理多个音频块
    for i in range(5):
        result = vad.process_audio_chunk(test_audio)
        print(f"   音频块 {i+1}: {result['status']}")
        time.sleep(0.1)
    
    vad.stop_listening()
    vad.cleanup()
    
    print("✅ VAD音频处理测试完成")

def main():
    """主函数"""
    print("=" * 60)
    print("🎤 VAD 功能测试")
    print("=" * 60)
    
    # 运行测试
    test_vad_initialization()
    test_vad_callbacks()
    test_vad_config()
    test_vad_audio_processing()
    
    print("\n" + "=" * 60)
    print("🏁 测试完成")
    print("=" * 60)
    print("\n💡 说明:")
    print("- 如果所有测试都通过，说明VAD功能正常")
    print("- 如果初始化失败，请检查PyTorch和Silero-VAD依赖")
    print("- 可以在应用中启用VAD功能进行实际测试")

if __name__ == "__main__":
    main() 