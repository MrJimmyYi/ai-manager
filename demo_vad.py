#!/usr/bin/env python3
"""
VAD 功能演示脚本

演示如何使用 VAD 功能进行智能语音检测
"""

import asyncio
import logging
import time
from vad_processor import VADProcessor

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VADDemo:
    """VAD 功能演示类"""
    
    def __init__(self):
        self.vad = None
        self.speech_count = 0
        self.total_speech_time = 0
        self.start_time = None
    
    def setup_vad(self):
        """设置 VAD 处理器"""
        print("🎤 初始化 VAD 处理器...")
        
        try:
            self.vad = VADProcessor(
                threshold=0.5,
                min_speech_duration_ms=250,
                max_speech_duration_s=30.0,
                min_silence_duration_ms=100,
                window_size_ms=30,
                speech_pad_ms=30,
                sample_rate=16000
            )
            
            # 设置回调函数
            self.vad.set_callbacks(
                on_speech_start=self.on_speech_start,
                on_speech_end=self.on_speech_end,
                on_audio_chunk=self.on_audio_chunk
            )
            
            print("✅ VAD 处理器初始化成功")
            return True
            
        except Exception as e:
            print(f"❌ VAD 处理器初始化失败: {e}")
            return False
    
    def on_speech_start(self):
        """语音开始回调"""
        self.speech_count += 1
        self.start_time = time.time()
        print(f"🎤 检测到语音 #{self.speech_count} 开始")
    
    def on_speech_end(self):
        """语音结束回调"""
        if self.start_time:
            duration = time.time() - self.start_time
            self.total_speech_time += duration
            print(f"🔇 语音 #{self.speech_count} 结束，持续时间: {duration:.2f}秒")
            self.start_time = None
    
    def on_audio_chunk(self, audio_data):
        """音频块回调"""
        # 这里可以添加音频处理逻辑
        pass
    
    def show_status(self):
        """显示状态信息"""
        if self.vad:
            status = self.vad.get_status()
            print(f"\n📊 VAD 状态:")
            print(f"   监听状态: {'✅ 监听中' if status['is_listening'] else '❌ 未监听'}")
            print(f"   语音检测: {'✅ 检测到语音' if status['is_speech_detected'] else '❌ 无语音'}")
            print(f"   音频缓冲区: {status['audio_buffer_size']} 块")
            print(f"   阈值: {status['threshold']}")
            print(f"   采样率: {status['sample_rate']}")
            print(f"   模型加载: {'✅ 已加载' if status['model_loaded'] else '❌ 未加载'}")
    
    def show_statistics(self):
        """显示统计信息"""
        print(f"\n📈 统计信息:")
        print(f"   检测到的语音次数: {self.speech_count}")
        print(f"   总语音时间: {self.total_speech_time:.2f}秒")
        if self.speech_count > 0:
            avg_duration = self.total_speech_time / self.speech_count
            print(f"   平均语音时长: {avg_duration:.2f}秒")
    
    def run_demo(self):
        """运行演示"""
        print("=" * 60)
        print("🎤 VAD 功能演示")
        print("=" * 60)
        
        # 初始化 VAD
        if not self.setup_vad():
            return
        
        # 显示初始状态
        self.show_status()
        
        print(f"\n🎯 演示说明:")
        print(f"   1. VAD 将开始监听音频输入")
        print(f"   2. 当检测到语音时，会显示语音开始提示")
        print(f"   3. 当检测到静音时，会显示语音结束提示")
        print(f"   4. 按 Ctrl+C 停止演示")
        
        try:
            # 开始监听
            print(f"\n🚀 开始 VAD 监听...")
            self.vad.start_listening()
            
            # 模拟音频处理
            self.simulate_audio_processing()
            
        except KeyboardInterrupt:
            print(f"\n⏹️ 演示被用户中断")
        except Exception as e:
            print(f"\n❌ 演示过程中出错: {e}")
        finally:
            # 停止监听
            if self.vad:
                self.vad.stop_listening()
                self.vad.cleanup()
            
            # 显示最终统计
            self.show_statistics()
            print(f"\n🏁 演示结束")
    
    def simulate_audio_processing(self):
        """模拟音频处理"""
        print(f"📦 模拟音频处理中...")
        
        # 创建模拟音频数据
        import wave
        import io
        import numpy as np
        
        # 模拟不同类型的音频
        audio_types = [
            ("静音", self.create_silence_audio),
            ("语音", self.create_speech_audio),
            ("噪声", self.create_noise_audio),
        ]
        
        for i in range(10):  # 处理10个音频块
            audio_type_name, audio_func = audio_types[i % len(audio_types)]
            audio_data = audio_func()
            
            print(f"   处理音频块 {i+1}: {audio_type_name}")
            result = self.vad.process_audio_chunk(audio_data)
            print(f"   结果: {result['status']}")
            
            # 显示当前状态
            self.show_status()
            
            # 等待一段时间
            time.sleep(2)
    
    def create_silence_audio(self):
        """创建静音音频"""
        sample_rate = 16000
        duration = 0.5  # 0.5秒
        samples = int(sample_rate * duration)
        
        wav_io = io.BytesIO()
        with wave.open(wav_io, 'wb') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(b'\x00\x00' * samples)
        
        return wav_io.getvalue()
    
    def create_speech_audio(self):
        """创建模拟语音音频"""
        sample_rate = 16000
        duration = 0.5  # 0.5秒
        samples = int(sample_rate * duration)
        
        # 创建简单的正弦波模拟语音
        t = np.linspace(0, duration, samples, False)
        # 使用多个频率模拟语音
        audio = (np.sin(2 * np.pi * 200 * t) + 
                np.sin(2 * np.pi * 400 * t) + 
                np.sin(2 * np.pi * 600 * t)) / 3
        
        # 转换为16位整数
        audio_int16 = (audio * 32767).astype(np.int16)
        
        wav_io = io.BytesIO()
        with wave.open(wav_io, 'wb') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_int16.tobytes())
        
        return wav_io.getvalue()
    
    def create_noise_audio(self):
        """创建噪声音频"""
        sample_rate = 16000
        duration = 0.5  # 0.5秒
        samples = int(sample_rate * duration)
        
        # 创建随机噪声
        noise = np.random.normal(0, 0.1, samples)
        audio_int16 = (noise * 32767).astype(np.int16)
        
        wav_io = io.BytesIO()
        with wave.open(wav_io, 'wb') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_int16.tobytes())
        
        return wav_io.getvalue()

def main():
    """主函数"""
    demo = VADDemo()
    demo.run_demo()

if __name__ == "__main__":
    main() 