"""
音频处理器

使用SenseVoice模型进行语音转文字(STT)
"""

import base64
import io
import logging
import tempfile
import asyncio
import os
from typing import Optional
import numpy as np
from funasr import AutoModel
from funasr.utils.postprocess_utils import rich_transcription_postprocess
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)

class AudioProcessor:
    """音频处理器 - 使用SenseVoice模型"""
    
    def __init__(self, model_name: str = "iic/SenseVoiceSmall"):
        """
        初始化音频处理器
        
        Args:
            model_name: SenseVoice模型名称 (iic/SenseVoiceSmall, iic/SenseVoiceLarge)
        """
        self.model_name = model_name
        self.model = None
        self.executor = ThreadPoolExecutor(max_workers=2)
        self.default_language = "auto"  # 默认自动检测语言
        self._load_model()
    
    def _load_model(self):
        """加载SenseVoice模型"""
        try:
            logger.info(f"正在加载SenseVoice模型: {self.model_name}")
            
            # 配置SenseVoice模型
            self.model = AutoModel(
                model=self.model_name,
                trust_remote_code=True,
                vad_model="fsmn-vad",  # 启用VAD进行音频分段
                vad_kwargs={"max_single_segment_time": 30000},  # 最大30秒分段
                device="auto",  # 自动选择设备
            )
            
            logger.info(f"SenseVoice模型加载成功: {self.model_name}")
        except Exception as e:
            logger.error(f"加载SenseVoice模型失败: {e}")
            logger.info("尝试不使用VAD加载模型...")
            try:
                # 备用方案：不使用VAD
                self.model = AutoModel(
                    model=self.model_name,
                    trust_remote_code=True,
                    device="auto",
                )
                logger.info(f"SenseVoice模型加载成功(无VAD): {self.model_name}")
            except Exception as e2:
                logger.error(f"备用加载方案也失败: {e2}")
                raise e2
    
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
            
            try:
                # 使用SenseVoice进行转录
                logger.info(f"开始使用SenseVoice转录音频 (格式: {mime_type})")
                
                # 生成转录结果
                res = self.model.generate(
                    input=tmp_file_path,
                    cache={},
                    language="auto",  # 自动检测语言: "zh", "en", "yue", "ja", "ko", "nospeech"
                    use_itn=True,  # 使用逆文本标准化，输出包含标点符号
                    batch_size_s=60,  # 批处理时长（秒）
                    merge_vad=True,  # 合并VAD分段
                    merge_length_s=15,  # 合并长度（秒）
                )
                
                # 处理转录结果
                if res and len(res) > 0:
                    # 提取文本内容
                    text_result = res[0].get("text", "")
                    
                    # 使用富文本后处理，去除特殊标记
                    transcription = rich_transcription_postprocess(text_result)
                    
                    logger.info(f"SenseVoice转录完成: {transcription}")
                    return transcription.strip() if transcription else None
                else:
                    logger.warning("SenseVoice返回空结果")
                    return None
                    
            finally:
                # 清理临时文件
                try:
                    os.unlink(tmp_file_path)
                except:
                    pass
            
        except Exception as e:
            logger.error(f"SenseVoice同步处理音频时出错: {e}")
            return None
    
    def get_model_info(self) -> dict:
        """
        获取模型信息
        
        Returns:
            模型信息字典
        """
        return {
            "model_name": self.model_name,
            "model_type": "SenseVoice",
            "model_loaded": self.model is not None,
            "supported_languages": ["zh", "en", "yue", "ja", "ko"],
            "features": ["ASR", "情感识别", "音频事件检测"]
        }
    
    def change_model(self, model_name: str):
        """
        切换模型
        
        Args:
            model_name: 新的模型名称
        """
        if model_name != self.model_name:
            logger.info(f"切换SenseVoice模型: {self.model_name} -> {model_name}")
            self.model_name = model_name
            self._load_model()
    
    def set_language(self, language: str):
        """
        设置识别语言
        
        Args:
            language: 语言代码 ("auto", "zh", "en", "yue", "ja", "ko")
        """
        if language not in ["auto", "zh", "en", "yue", "ja", "ko"]:
            logger.warning(f"不支持的语言: {language}，使用auto")
            language = "auto"
        
        self.default_language = language
        logger.info(f"设置SenseVoice识别语言: {language}")
    
    def __del__(self):
        """析构函数，清理资源"""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=True) 