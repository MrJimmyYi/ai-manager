"""
VAD (Voice Activity Detection) 处理器

使用 Silero-VAD 进行语音活动检测
"""

import logging
import asyncio
import numpy as np
import torch
import torchaudio
from typing import Optional, Callable, Dict, Any
import io
import wave
import threading
import time

logger = logging.getLogger(__name__)

class VADProcessor:
    """VAD处理器"""
    
    def __init__(self, 
                 model_path: Optional[str] = None,
                 threshold: float = 0.5,
                 min_speech_duration_ms: int = 250,
                 max_speech_duration_s: float = float('inf'),
                 min_silence_duration_ms: int = 100,
                 window_size_ms: int = 30,
                 speech_pad_ms: int = 30,
                 sample_rate: int = 16000):
        """
        初始化VAD处理器
        
        Args:
            model_path: Silero-VAD模型路径，None则自动下载
            threshold: VAD阈值，0-1之间
            min_speech_duration_ms: 最小语音持续时间(毫秒)
            max_speech_duration_s: 最大语音持续时间(秒)
            min_silence_duration_ms: 最小静音持续时间(毫秒)
            window_size_ms: 窗口大小(毫秒)
            speech_pad_ms: 语音填充时间(毫秒)
            sample_rate: 采样率
        """
        self.threshold = threshold
        self.min_speech_duration_ms = min_speech_duration_ms
        self.max_speech_duration_s = max_speech_duration_s
        self.min_silence_duration_ms = min_silence_duration_ms
        self.window_size_ms = window_size_ms
        self.speech_pad_ms = speech_pad_ms
        self.sample_rate = sample_rate
        
        # 状态变量
        self.is_listening = False
        self.is_speech_detected = False
        self.speech_start_time = None
        self.last_speech_time = None
        self.audio_buffer = []
        self.vad_model = None
        
        # 回调函数
        self.on_speech_start: Optional[Callable] = None
        self.on_speech_end: Optional[Callable] = None
        self.on_audio_chunk: Optional[Callable] = None
        
        # 初始化模型
        self._initialize_model(model_path)
    
    def _initialize_model(self, model_path: Optional[str] = None):
        """初始化Silero-VAD模型"""
        try:
            logger.info("正在初始化Silero-VAD模型...")
            
            # 加载模型
            if model_path:
                self.vad_model, utils = torch.hub.load(repo_or_dir=model_path, 
                                                     model='silero_vad',
                                                     force_reload=True)
            else:
                self.vad_model, utils = torch.hub.load(repo_or_dir='snakers4/silero-vad',
                                                     model='silero_vad',
                                                     force_reload=True)
            
            # 获取工具函数
            (self.get_speech_timestamps, 
             self.save_audio, 
             self.read_audio, 
             self.VADIterator, 
             self.collect_chunks) = utils
            
            logger.info("Silero-VAD模型初始化成功")
            
        except Exception as e:
            logger.error(f"初始化Silero-VAD模型失败: {e}")
            raise
    
    def set_callbacks(self, 
                     on_speech_start: Optional[Callable] = None,
                     on_speech_end: Optional[Callable] = None,
                     on_audio_chunk: Optional[Callable] = None):
        """
        设置回调函数
        
        Args:
            on_speech_start: 检测到语音开始时的回调
            on_speech_end: 检测到语音结束时的回调
            on_audio_chunk: 接收到音频块时的回调
        """
        self.on_speech_start = on_speech_start
        self.on_speech_end = on_speech_end
        self.on_audio_chunk = on_audio_chunk
    
    def start_listening(self):
        """开始监听"""
        if self.is_listening:
            logger.warning("VAD已经在监听中")
            return
        
        self.is_listening = True
        self.is_speech_detected = False
        self.speech_start_time = None
        self.last_speech_time = None
        self.audio_buffer = []
        
        logger.info("VAD开始监听")
    
    def stop_listening(self):
        """停止监听"""
        if not self.is_listening:
            logger.warning("VAD未在监听")
            return
        
        self.is_listening = False
        
        # 如果正在检测语音，触发结束回调
        if self.is_speech_detected:
            self._handle_speech_end()
        
        logger.info("VAD停止监听")
    
    def process_audio_chunk(self, audio_data: bytes) -> Dict[str, Any]:
        """
        处理音频块
        
        Args:
            audio_data: 音频数据
            
        Returns:
            处理结果字典
        """
        if not self.is_listening:
            return {"status": "not_listening"}
        
        try:
            # 将音频数据添加到缓冲区
            self.audio_buffer.append(audio_data)
            
            # 调用音频块回调
            if self.on_audio_chunk:
                self.on_audio_chunk(audio_data)
            
            # 检查缓冲区大小，如果足够大则进行VAD检测
            if len(self.audio_buffer) >= 10:  # 约300ms的音频
                return self._process_vad()
            
            return {"status": "buffering"}
            
        except Exception as e:
            logger.error(f"处理音频块时出错: {e}")
            return {"status": "error", "error": str(e)}
    
    def _process_vad(self) -> Dict[str, Any]:
        """执行VAD检测"""
        try:
            # 合并音频数据
            combined_audio = b''.join(self.audio_buffer)
            
            # 将音频数据转换为numpy数组
            audio_array = self._bytes_to_numpy(combined_audio)
            
            if audio_array is None:
                return {"status": "invalid_audio"}
            
            # 确保音频长度足够
            if len(audio_array) < self.sample_rate * 0.1:  # 至少100ms
                return {"status": "audio_too_short"}
            
            # 转换为torch tensor
            audio_tensor = torch.from_numpy(audio_array).float()
            
            # 执行VAD检测
            speech_timestamps = self.get_speech_timestamps(
                audio_tensor,
                self.vad_model,
                threshold=self.threshold,
                min_speech_duration_ms=self.min_speech_duration_ms,
                max_speech_duration_s=self.max_speech_duration_s,
                min_silence_duration_ms=self.min_silence_duration_ms,
                window_size_ms=self.window_size_ms,
                speech_pad_ms=self.speech_pad_ms,
                return_seconds=True
            )
            
            # 分析检测结果
            has_speech = len(speech_timestamps) > 0
            current_time = time.time()
            
            if has_speech:
                if not self.is_speech_detected:
                    # 检测到语音开始
                    self.is_speech_detected = True
                    self.speech_start_time = current_time
                    self._handle_speech_start()
                
                self.last_speech_time = current_time
                result = {"status": "speech_detected", "timestamps": speech_timestamps}
            else:
                # 检查是否应该结束语音检测
                if (self.is_speech_detected and 
                    self.last_speech_time and 
                    current_time - self.last_speech_time > self.min_silence_duration_ms / 1000.0):
                    
                    self._handle_speech_end()
                    result = {"status": "speech_ended"}
                else:
                    result = {"status": "silence"}
            
            # 清空缓冲区，保留最后一部分用于连续检测
            self.audio_buffer = self.audio_buffer[-3:]  # 保留最后约90ms
            
            return result
            
        except Exception as e:
            logger.error(f"VAD检测时出错: {e}")
            return {"status": "error", "error": str(e)}
    
    def _bytes_to_numpy(self, audio_bytes: bytes) -> Optional[np.ndarray]:
        """将音频字节转换为numpy数组"""
        try:
            # 创建内存文件对象
            audio_io = io.BytesIO(audio_bytes)
            
            # 读取WAV文件
            with wave.open(audio_io, 'rb') as wav_file:
                # 检查参数
                if wav_file.getnchannels() != 1:
                    logger.warning("只支持单声道音频")
                    return None
                
                if wav_file.getframerate() != self.sample_rate:
                    logger.warning(f"采样率不匹配: 期望{self.sample_rate}, 实际{wav_file.getframerate()}")
                    return None
                
                # 读取音频数据
                audio_data = wav_file.readframes(wav_file.getnframes())
                
                # 转换为numpy数组
                audio_array = np.frombuffer(audio_data, dtype=np.int16)
                
                # 转换为float32并归一化
                audio_array = audio_array.astype(np.float32) / 32768.0
                
                return audio_array
                
        except Exception as e:
            logger.error(f"转换音频数据时出错: {e}")
            return None
    
    def _handle_speech_start(self):
        """处理语音开始事件"""
        logger.info("检测到语音开始")
        if self.on_speech_start:
            try:
                self.on_speech_start()
            except Exception as e:
                logger.error(f"执行语音开始回调时出错: {e}")
    
    def _handle_speech_end(self):
        """处理语音结束事件"""
        logger.info("检测到语音结束")
        self.is_speech_detected = False
        self.speech_start_time = None
        self.last_speech_time = None
        
        if self.on_speech_end:
            try:
                self.on_speech_end()
            except Exception as e:
                logger.error(f"执行语音结束回调时出错: {e}")
    
    def get_status(self) -> Dict[str, Any]:
        """获取VAD状态"""
        return {
            "is_listening": self.is_listening,
            "is_speech_detected": self.is_speech_detected,
            "speech_start_time": self.speech_start_time,
            "last_speech_time": self.last_speech_time,
            "audio_buffer_size": len(self.audio_buffer),
            "threshold": self.threshold,
            "sample_rate": self.sample_rate,
            "model_loaded": self.vad_model is not None
        }
    
    def update_config(self, **kwargs):
        """更新配置参数"""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
                logger.info(f"更新VAD配置: {key} = {value}")
    
    def cleanup(self):
        """清理资源"""
        self.stop_listening()
        self.audio_buffer.clear()
        logger.info("VAD资源已清理") 