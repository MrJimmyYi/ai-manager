"""
音频处理器

使用Whisper模型进行语音转文字(STT)
"""

import base64
import io
import logging
import tempfile
import asyncio
from typing import Optional
import numpy as np
from faster_whisper import WhisperModel
import torch
import torchaudio
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)

class AudioProcessor:
    """音频处理器"""
    
    def __init__(self, model_name: str = "base"):
        """
        初始化音频处理器
        
        Args:
            model_name: Whisper模型名称 (tiny, base, small, medium, large)
        """
        self.model_name = model_name
        self.model = None
        self.executor = ThreadPoolExecutor(max_workers=2)
        self._load_model()
    
    def _load_model(self):
        """加载Whisper模型"""
        try:
            logger.info(f"正在加载Whisper模型: {self.model_name}")
            self.model = WhisperModel(self.model_name, device="auto")
            logger.info(f"Whisper模型加载成功: {self.model_name}")
        except Exception as e:
            logger.error(f"加载Whisper模型失败: {e}")
            raise
    
    async def process_audio(self, audio_data: str, mime_type: str = "audio/webm") -> Optional[str]:
        """
        处理音频数据，转换为文本
        
        Args:
            audio_data: Base64编码的音频数据
            mime_type: 音频MIME类型
            
        Returns:
            转录的文本内容
        """
        try:
            # 在线程池中运行音频处理
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                self.executor, 
                self._process_audio_sync, 
                audio_data,
                mime_type
            )
            return result
        except Exception as e:
            logger.error(f"处理音频时出错: {e}")
            return None
    
    def _process_audio_sync(self, audio_data: str, mime_type: str = "audio/webm") -> Optional[str]:
        """
        同步处理音频数据
        
        Args:
            audio_data: Base64编码的音频数据
            mime_type: 音频MIME类型
            
        Returns:
            转录的文本内容
        """
        try:
            # 解码Base64音频数据
            audio_bytes = base64.b64decode(audio_data)
            
            # 根据MIME类型确定文件扩展名
            if "webm" in mime_type:
                suffix = '.webm'
            elif "mp4" in mime_type:
                suffix = '.mp4'
            elif "wav" in mime_type:
                suffix = '.wav'
            else:
                suffix = '.webm'  # 默认
            
            # 创建临时文件
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp_file:
                tmp_file.write(audio_bytes)
                tmp_file_path = tmp_file.name
            
            # 使用Whisper进行转录
            logger.info(f"开始使用Whisper转录音频 (格式: {mime_type})")
            segments, info = self.model.transcribe(
                tmp_file_path,
                language="zh",  # 指定中文
                beam_size=5,
                condition_on_previous_text=False,  # 不依赖之前的文本
                no_speech_threshold=0.6,  # 静音检测阈值
                temperature=0.0  # 确定性输出
            )
            
            # 提取转录文本
            transcription = " ".join([segment.text for segment in segments]).strip()
            logger.info(f"转录完成: {transcription}")
            
            # 清理临时文件
            try:
                import os
                os.unlink(tmp_file_path)
            except:
                pass
            
            return transcription if transcription else None
            
        except Exception as e:
            logger.error(f"同步处理音频时出错: {e}")
            return None
    
    def _preprocess_audio(self, audio_data: bytes) -> np.ndarray:
        """
        预处理音频数据
        
        Args:
            audio_data: 原始音频字节数据
            
        Returns:
            预处理后的音频数组
        """
        try:
            # 使用torchaudio加载音频
            audio_buffer = io.BytesIO(audio_data)
            waveform, sample_rate = torchaudio.load(audio_buffer)
            
            # 转换为单声道
            if waveform.shape[0] > 1:
                waveform = torch.mean(waveform, dim=0, keepdim=True)
            
            # 重采样到16kHz (Whisper的标准采样率)
            if sample_rate != 16000:
                resampler = torchaudio.transforms.Resample(
                    orig_freq=sample_rate, 
                    new_freq=16000
                )
                waveform = resampler(waveform)
            
            # 转换为numpy数组
            audio_array = waveform.squeeze().numpy()
            
            # 归一化
            audio_array = audio_array.astype(np.float32)
            
            return audio_array
            
        except Exception as e:
            logger.error(f"预处理音频时出错: {e}")
            raise
    
    def get_model_info(self) -> dict:
        """
        获取模型信息
        
        Returns:
            模型信息字典
        """
        return {
            "model_name": self.model_name,
            "model_loaded": self.model is not None,
            "device": self.model.device if self.model else "unknown"
        }
    
    def __del__(self):
        """析构函数，清理资源"""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=True) 