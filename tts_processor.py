"""
TTS处理器模块

使用ChatTTS进行文本转语音合成
"""

import asyncio
import logging
import numpy as np
import torch
import torchaudio
from io import BytesIO
from typing import Union, Optional, Dict, Any, List
import base64
import pickle
from pathlib import Path

logger = logging.getLogger(__name__)

class TTSProcessor:
    """TTS处理器类，使用ChatTTS模型"""
    
    def __init__(
        self,
        speaker_idx: Optional[int] = None,
        speaker_file: Optional[str] = None,
        use_fixed_speaker: bool = False,
        temperature: float = 0.3,
        top_p: float = 0.7,
        top_k: int = 20,
        device: str = "auto",
        sample_rate: int = 24000,
        compile: bool = False,
        voice_style: str = "gentle"
    ):
        """
        初始化TTS处理器
        
        Args:
            speaker_idx: 说话人索引
            speaker_file: 固定说话人嵌入文件路径
            use_fixed_speaker: 是否使用固定说话人
            temperature: 温度参数
            top_p: Top P采样
            top_k: Top K采样
            device: 设备
            sample_rate: 采样率
            compile: 是否编译模型以提高性能
            voice_style: 语音风格
        """
        self.speaker_idx = speaker_idx
        self.speaker_file = speaker_file
        self.use_fixed_speaker = use_fixed_speaker
        self.temperature = temperature
        self.top_p = top_p
        self.top_k = top_k
        self.sample_rate = sample_rate
        self.compile = compile
        self.voice_style = voice_style
        self.chat = None
        self.device = self._get_device(device)
        self.rand_spk = None
        self.fixed_spk = None
        
        # 根据语音风格调整参数
        self._adjust_style_parameters()
        
        # 初始化模型
        self._initialize_model()
    
    def _adjust_style_parameters(self):
        """根据语音风格调整参数"""
        style_configs = {
            "gentle": {
                "temperature": 0.3,
                "top_p": 0.7,
                "top_k": 20,
                "refine_prompt": "[oral_2][laugh_0][break_2]"
            },
            "sweet": {
                "temperature": 0.2,
                "top_p": 0.8,
                "top_k": 15,
                "refine_prompt": "[oral_3][laugh_1][break_1]"
            },
            "mature": {
                "temperature": 0.4,
                "top_p": 0.6,
                "top_k": 25,
                "refine_prompt": "[oral_1][laugh_0][break_3]"
            },
            "energetic": {
                "temperature": 0.5,
                "top_p": 0.9,
                "top_k": 30,
                "refine_prompt": "[oral_4][laugh_2][break_1]"
            }
        }
        
        if self.voice_style in style_configs:
            config = style_configs[self.voice_style]
            self.style_temperature = config["temperature"]
            self.style_top_p = config["top_p"]
            self.style_top_k = config["top_k"]
            self.refine_prompt = config["refine_prompt"]
        else:
            # 默认温柔风格
            self.style_temperature = 0.3
            self.style_top_p = 0.7
            self.style_top_k = 20
            self.refine_prompt = "[oral_2][laugh_0][break_2]"
    
    def _get_device(self, device: str) -> str:
        """获取设备"""
        if device == "auto":
            if torch.cuda.is_available():
                return "cuda"
            elif torch.backends.mps.is_available():
                return "mps"
            else:
                return "cpu"
        return device
    
    def _initialize_model(self):
        """初始化ChatTTS模型"""
        try:
            logger.info("正在初始化ChatTTS模型...")
            
            import ChatTTS
            
            self.chat = ChatTTS.Chat()
            self.chat.load(compile=self.compile)
            
            # 加载固定说话人
            if self.use_fixed_speaker and self.speaker_file:
                self.fixed_spk = self._load_fixed_speaker(self.speaker_file)
                if self.fixed_spk is not None:
                    logger.info(f"已加载固定说话人: {self.speaker_file}")
                else:
                    logger.warning("加载固定说话人失败，将使用随机说话人")
            
            # 如果没有固定说话人，生成随机说话人
            if self.fixed_spk is None and self.speaker_idx is None:
                self.rand_spk = self.chat.sample_random_speaker()
                logger.info("生成随机说话人")
            
            logger.info(f"ChatTTS模型初始化成功，设备: {self.device}")
            logger.info(f"语音风格: {self.voice_style}")
            
        except Exception as e:
            logger.error(f"ChatTTS模型初始化失败: {e}")
            raise
    
    def _load_fixed_speaker(self, speaker_file: str) -> Optional[Any]:
        """加载固定说话人嵌入"""
        try:
            speaker_path = Path(speaker_file)
            
            # 如果是相对路径，在speakers目录中查找
            if not speaker_path.is_absolute():
                speaker_path = Path("speakers") / speaker_file
            
            if not speaker_path.exists():
                logger.error(f"说话人文件不存在: {speaker_path}")
                return None
            
            with open(speaker_path, 'rb') as f:
                speaker_emb = pickle.load(f)
            
            logger.info(f"成功加载固定说话人: {speaker_path}")
            return speaker_emb
            
        except Exception as e:
            logger.error(f"加载固定说话人失败: {e}")
            return None
    
    async def synthesize(
        self,
        text: str,
        speaker_idx: Optional[int] = None,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        top_k: Optional[int] = None,
        use_refinement: bool = True
    ) -> bytes:
        """
        异步合成语音
        
        Args:
            text: 要合成的文本
            speaker_idx: 说话人索引（可选）
            temperature: 温度参数（可选）
            top_p: Top P采样（可选）
            top_k: Top K采样（可选）
            use_refinement: 是否使用文本优化
            
        Returns:
            音频数据（bytes）
        """
        if not self.chat:
            raise RuntimeError("ChatTTS模型未初始化")
        
        try:
            # 使用参数或默认值
            _temperature = temperature or self.temperature
            _top_p = top_p or self.top_p
            _top_k = top_k or self.top_k
            
            logger.info(f"正在合成语音: {text[:50]}...")
            
            # 在线程池中执行合成
            loop = asyncio.get_event_loop()
            audio_array = await loop.run_in_executor(
                None, self._synthesize_sync, text, speaker_idx, _temperature, _top_p, _top_k, use_refinement
            )
            
            # 转换为WAV格式
            audio_bytes = self._array_to_wav(audio_array)
            
            logger.info(f"语音合成完成，音频长度: {len(audio_bytes)} bytes")
            return audio_bytes
            
        except Exception as e:
            logger.error(f"语音合成失败: {e}")
            raise
    
    def _synthesize_sync(
        self,
        text: str,
        speaker_idx: Optional[int],
        temperature: float,
        top_p: float,
        top_k: int,
        use_refinement: bool
    ) -> np.ndarray:
        """同步合成语音"""
        try:
            import ChatTTS
            
            # 确定使用哪个说话人
            speaker_emb = None
            if self.fixed_spk is not None:
                speaker_emb = self.fixed_spk
                logger.info("使用固定说话人")
            elif self.rand_spk is not None:
                speaker_emb = self.rand_spk
                logger.info("使用随机说话人")
            else:
                logger.info("使用默认说话人")
            
            # 使用风格参数或传入的参数
            final_temperature = temperature if temperature != self.temperature else self.style_temperature
            final_top_p = top_p if top_p != self.top_p else self.style_top_p
            final_top_k = top_k if top_k != self.top_k else self.style_top_k
            
            # 设置推理参数
            params_infer_code = ChatTTS.Chat.InferCodeParams(
                spk_emb=speaker_emb,
                temperature=final_temperature,
                top_P=final_top_p,
                top_K=final_top_k,
            )
            
            # 设置文本优化参数
            params_refine_text = None
            if use_refinement:
                params_refine_text = ChatTTS.Chat.RefineTextParams(
                    prompt=self.refine_prompt,
                )
            
            logger.info(f"推理参数: T={final_temperature}, P={final_top_p}, K={final_top_k}")
            logger.info(f"文本优化: {self.refine_prompt}")
            
            # 执行推理
            wavs = self.chat.infer(
                [text],
                params_refine_text=params_refine_text,
                params_infer_code=params_infer_code,
            )
            
            if wavs and len(wavs) > 0:
                return wavs[0]
            else:
                raise RuntimeError("ChatTTS推理失败，未生成音频")
                
        except Exception as e:
            logger.error(f"ChatTTS推理出错: {e}")
            raise
    
    def _array_to_wav(self, audio_array: np.ndarray) -> bytes:
        """将音频数组转换为WAV格式的bytes"""
        try:
            buffer = BytesIO()
            
            # ChatTTS输出的音频数据需要转换为torch tensor
            if isinstance(audio_array, np.ndarray):
                audio_tensor = torch.from_numpy(audio_array)
            else:
                audio_tensor = audio_array
            
            # 确保音频张量是正确的形状
            if audio_tensor.dim() == 1:
                audio_tensor = audio_tensor.unsqueeze(0)
            
            # 保存为WAV格式
            torchaudio.save(buffer, audio_tensor, self.sample_rate, format='wav')
            buffer.seek(0)
            return buffer.read()
            
        except Exception as e:
            logger.error(f"音频格式转换失败: {e}")
            raise
    
    def synthesize_sync(
        self,
        text: str,
        speaker_idx: Optional[int] = None,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        top_k: Optional[int] = None,
        use_refinement: bool = True
    ) -> bytes:
        """
        同步合成语音
        
        Args:
            text: 要合成的文本
            speaker_idx: 说话人索引（可选）
            temperature: 温度参数（可选）
            top_p: Top P采样（可选）
            top_k: Top K采样（可选）
            use_refinement: 是否使用文本优化
            
        Returns:
            音频数据（bytes）
        """
        if not self.chat:
            raise RuntimeError("ChatTTS模型未初始化")
        
        try:
            # 使用参数或默认值
            _temperature = temperature or self.temperature
            _top_p = top_p or self.top_p
            _top_k = top_k or self.top_k
            
            logger.info(f"正在合成语音: {text[:50]}...")
            
            # 执行合成
            audio_array = self._synthesize_sync(text, speaker_idx, _temperature, _top_p, _top_k, use_refinement)
            
            # 转换为WAV格式
            audio_bytes = self._array_to_wav(audio_array)
            
            logger.info(f"语音合成完成，音频长度: {len(audio_bytes)} bytes")
            return audio_bytes
            
        except Exception as e:
            logger.error(f"语音合成失败: {e}")
            raise
    
    def sample_random_speaker(self) -> Any:
        """采样一个随机说话人"""
        if not self.chat:
            raise RuntimeError("ChatTTS模型未初始化")
        
        try:
            return self.chat.sample_random_speaker()
        except Exception as e:
            logger.error(f"采样随机说话人失败: {e}")
            raise
    
    def set_speaker(self, speaker_emb: Any):
        """设置说话人嵌入"""
        self.rand_spk = speaker_emb
        logger.info("说话人设置成功")
    
    def set_temperature(self, temperature: float):
        """设置温度参数"""
        if 0.0 <= temperature <= 1.0:
            self.temperature = temperature
            logger.info(f"温度参数设置为: {temperature}")
        else:
            logger.warning(f"无效温度参数: {temperature}, 应在0.0-1.0之间")
    
    def set_top_p(self, top_p: float):
        """设置Top P参数"""
        if 0.0 <= top_p <= 1.0:
            self.top_p = top_p
            logger.info(f"Top P参数设置为: {top_p}")
        else:
            logger.warning(f"无效Top P参数: {top_p}, 应在0.0-1.0之间")
    
    def set_top_k(self, top_k: int):
        """设置Top K参数"""
        if top_k > 0:
            self.top_k = top_k
            logger.info(f"Top K参数设置为: {top_k}")
        else:
            logger.warning(f"无效Top K参数: {top_k}, 应大于0")
    
    def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息"""
        return {
            "model_type": "ChatTTS",
            "speaker_idx": self.speaker_idx,
            "temperature": self.temperature,
            "top_p": self.top_p,
            "top_k": self.top_k,
            "device": self.device,
            "sample_rate": self.sample_rate,
            "compile": self.compile,
            "has_random_speaker": self.rand_spk is not None
        }

    async def text_to_speech(self, text: str, **kwargs) -> bytes:
        """
        文本转语音（synthesize方法的别名）
        
        Args:
            text: 要合成的文本
            **kwargs: 其他参数
            
        Returns:
            音频数据（bytes）
        """
        return await self.synthesize(text, **kwargs)

    def audio_to_base64(self, audio_bytes: bytes) -> str:
        """
        将音频数据转换为Base64编码
        
        Args:
            audio_bytes: 音频数据
            
        Returns:
            Base64编码的字符串
        """
        return base64.b64encode(audio_bytes).decode('utf-8')

# 用于测试的函数
def test_tts_processor():
    """测试ChatTTS处理器"""
    try:
        logger.info("开始测试ChatTTS处理器...")
        
        # 创建TTS处理器
        tts = TTSProcessor()
        
        # 测试合成
        test_text = "你好，这是一个语音合成测试。ChatTTS为对话场景优化，能够生成自然流畅的语音。"
        audio_bytes = tts.synthesize_sync(test_text)
        
        # 保存测试音频文件
        with open("test_chattts.wav", "wb") as f:
            f.write(audio_bytes)
        
        logger.info("ChatTTS测试成功！音频已保存为 test_chattts.wav")
        print("ChatTTS测试成功！音频已保存为 test_chattts.wav")
        return True
        
    except Exception as e:
        logger.error(f"ChatTTS测试失败: {e}")
        print(f"ChatTTS测试失败: {e}")
        return False

if __name__ == "__main__":
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    test_tts_processor() 