"""
TTS处理器模块

使用GPT-SoVITS API服务进行文本转语音合成
"""

import asyncio
import logging
import json
import base64
import time
from typing import Optional, Dict, Any
import aiohttp
import httpx
from pathlib import Path

logger = logging.getLogger(__name__)

class TTSProcessor:
    """TTS处理器类，使用GPT-SoVITS API服务"""
    
    def __init__(
        self,
        api_url: str = "http://127.0.0.1:9880",
        ref_audio_path: str = "is.wav_0000018560_0000302400.wav",
        aux_ref_audio_paths: Optional[list] = None,
        prompt_text: str = "Allow me to introduce myself. I am Jarvis, a virtual artificial intelligence, and I'm here to assist you with a variety of tasks as best I can.",
        prompt_lang: str = "en",
        text_lang: str = "zh",
        temperature: float = 1.0,
        top_p: float = 1.0,
        top_k: int = 5,
        text_split_method: str = "cut5",
        batch_size: int = 1,
        batch_threshold: float = 0.75,
        split_bucket: bool = True,
        speed_factor: float = 1.0,
        fragment_interval: float = 0.3,
        seed: int = -1,
        media_type: str = "wav",
        streaming_mode: bool = False,
        parallel_infer: bool = True,
        repetition_penalty: float = 1.35,
        sample_steps: int = 32,
        super_sampling: bool = False,
        timeout: float = 120.0,
        max_retries: int = 3,
        retry_delay: float = 2.0
    ):
        """
        初始化TTS处理器
        
        Args:
            api_url: GPT-SoVITS API服务地址
            ref_audio_path: 参考音频路径
            aux_ref_audio_paths: 辅助参考音频路径列表
            prompt_text: 提示文本
            prompt_lang: 提示文本语言
            text_lang: 合成文本语言
            temperature: 温度参数
            top_p: Top P采样
            top_k: Top K采样
            text_split_method: 文本分割方法
            batch_size: 批处理大小
            batch_threshold: 批处理阈值
            split_bucket: 是否分割桶
            speed_factor: 速度因子
            fragment_interval: 片段间隔
            seed: 随机种子
            media_type: 媒体类型
            streaming_mode: 流式模式
            parallel_infer: 并行推理
            repetition_penalty: 重复惩罚
            sample_steps: 采样步数
            super_sampling: 超采样
        """
        self.api_url = api_url.rstrip('/')
        self.ref_audio_path = ref_audio_path
        self.aux_ref_audio_paths = aux_ref_audio_paths or [ref_audio_path]
        self.prompt_text = prompt_text
        self.prompt_lang = prompt_lang
        self.text_lang = text_lang
        self.temperature = temperature
        self.top_p = top_p
        self.top_k = top_k
        self.text_split_method = text_split_method
        self.batch_size = batch_size
        self.batch_threshold = batch_threshold
        self.split_bucket = split_bucket
        self.speed_factor = speed_factor
        self.fragment_interval = fragment_interval
        self.seed = seed
        self.media_type = media_type
        self.streaming_mode = streaming_mode
        self.parallel_infer = parallel_infer
        self.repetition_penalty = repetition_penalty
        self.sample_steps = sample_steps
        self.super_sampling = super_sampling
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        
        # 验证参考音频文件是否存在
        self._validate_ref_audio()
        
        logger.info(f"GPT-SoVITS TTS处理器初始化成功")
        logger.info(f"API地址: {self.api_url}")
        logger.info(f"参考音频: {self.ref_audio_path}")
        logger.info(f"文本语言: {self.text_lang}")
    
    def _validate_ref_audio(self):
        """验证参考音频文件是否存在"""
        ref_path = Path(self.ref_audio_path)
        if not ref_path.exists():
            logger.warning(f"参考音频文件不存在: {self.ref_audio_path}")
            logger.info("请确保参考音频文件路径正确")
        
        for aux_path in self.aux_ref_audio_paths:
            aux_ref_path = Path(aux_path)
            if not aux_ref_path.exists():
                logger.warning(f"辅助参考音频文件不存在: {aux_path}")
    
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
            speaker_idx: 说话人索引（GPT-SoVITS中不使用）
            temperature: 温度参数（可选）
            top_p: Top P采样（可选）
            top_k: Top K采样（可选）
            use_refinement: 是否使用文本优化（GPT-SoVITS中不使用）
            
        Returns:
            音频数据（bytes）
        """
        try:
            # 使用参数或默认值
            _temperature = temperature or self.temperature
            _top_p = top_p or self.top_p
            _top_k = top_k or self.top_k
            
            logger.info(f"正在使用GPT-SoVITS合成语音: {text[:50]}...")
            
            # 在线程池中执行合成
            loop = asyncio.get_event_loop()
            audio_bytes = await loop.run_in_executor(
                None, self._synthesize_sync, text, _temperature, _top_p, _top_k
            )
            
            logger.info(f"GPT-SoVITS语音合成完成，音频长度: {len(audio_bytes)} bytes")
            return audio_bytes
            
        except Exception as e:
            logger.error(f"GPT-SoVITS语音合成失败: {e}")
            raise
    
    def _synthesize_sync(
        self,
        text: str,
        temperature: float,
        top_p: float,
        top_k: int
    ) -> bytes:
        """同步合成语音"""
        last_exception = None
        
        for attempt in range(self.max_retries):
            try:
                logger.info(f"GPT-SoVITS 合成尝试 {attempt + 1}/{self.max_retries}")
                
                # 构建请求数据
                request_data = {
                    "text": text,
                    "text_lang": self.text_lang,
                    "ref_audio_path": self.ref_audio_path,
                    "aux_ref_audio_paths": self.aux_ref_audio_paths,
                    "prompt_lang": self.prompt_lang,
                    "prompt_text": self.prompt_text,
                    "top_k": top_k,
                    "top_p": top_p,
                    "temperature": temperature,
                    "text_split_method": self.text_split_method,
                    "batch_size": self.batch_size,
                    "batch_threshold": self.batch_threshold,
                    "split_bucket": self.split_bucket,
                    "speed_factor": self.speed_factor,
                    "fragment_interval": self.fragment_interval,
                    "seed": self.seed,
                    "media_type": self.media_type,
                    "streaming_mode": self.streaming_mode,
                    "parallel_infer": self.parallel_infer,
                    "repetition_penalty": self.repetition_penalty,
                    "sample_steps": self.sample_steps,
                    "super_sampling": self.super_sampling
                }
                
                # 根据文本长度动态调整超时时间
                text_length = len(text)
                dynamic_timeout = min(self.timeout, max(60.0, text_length * 2.0))  # 至少60秒，每字符2秒
                
                logger.info(f"发送请求到 GPT-SoVITS API，超时时间: {dynamic_timeout}秒")
                
                # 发送HTTP请求到GPT-SoVITS API
                response = httpx.post(
                    f"{self.api_url}/tts",
                    json=request_data,
                    headers={
                        "accept": "application/json",
                        "Content-Type": "application/json"
                    },
                    timeout=dynamic_timeout
                )
                
                if response.status_code == 200:
                    # 返回音频数据
                    logger.info(f"GPT-SoVITS 合成成功，音频大小: {len(response.content)} bytes")
                    return response.content
                else:
                    error_msg = f"GPT-SoVITS API请求失败: {response.status_code} - {response.text}"
                    logger.error(error_msg)
                    raise RuntimeError(error_msg)
                    
            except httpx.TimeoutException as e:
                last_exception = e
                logger.warning(f"GPT-SoVITS 请求超时 (尝试 {attempt + 1}/{self.max_retries}): {e}")
                if attempt < self.max_retries - 1:
                    logger.info(f"等待 {self.retry_delay} 秒后重试...")
                    time.sleep(self.retry_delay)
                    # 增加重试延迟
                    self.retry_delay = min(self.retry_delay * 1.5, 10.0)
                else:
                    logger.error(f"GPT-SoVITS 合成失败，已重试 {self.max_retries} 次")
                    raise RuntimeError(f"TTS转换超时，已重试 {self.max_retries} 次: {e}")
                    
            except Exception as e:
                last_exception = e
                logger.error(f"GPT-SoVITS 合成失败 (尝试 {attempt + 1}/{self.max_retries}): {e}")
                if attempt < self.max_retries - 1:
                    logger.info(f"等待 {self.retry_delay} 秒后重试...")
                    time.sleep(self.retry_delay)
                else:
                    logger.error(f"GPT-SoVITS 合成最终失败，已重试 {self.max_retries} 次")
                    raise RuntimeError(f"TTS转换失败，已重试 {self.max_retries} 次: {e}")
        
        # 如果所有重试都失败了
        if last_exception:
            raise RuntimeError(f"TTS转换失败: {last_exception}")
        else:
            raise RuntimeError("TTS转换失败: 未知错误")
    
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
        同步合成语音（兼容接口）
        
        Args:
            text: 要合成的文本
            speaker_idx: 说话人索引（GPT-SoVITS中不使用）
            temperature: 温度参数（可选）
            top_p: Top P采样（可选）
            top_k: Top K采样（可选）
            use_refinement: 是否使用文本优化（GPT-SoVITS中不使用）
            
        Returns:
            音频数据（bytes）
        """
        _temperature = temperature or self.temperature
        _top_p = top_p or self.top_p
        _top_k = top_k or self.top_k
        
        return self._synthesize_sync(text, _temperature, _top_p, _top_k)
    
    async def check_api_availability(self) -> bool:
        """
        检查GPT-SoVITS API是否可用
        
        Returns:
            API是否可用
        """
        try:
            async with aiohttp.ClientSession() as session:
                # 尝试连接根端点，404 也是正常的
                async with session.get(f"{self.api_url}/", timeout=5.0) as response:
                    return response.status in [200, 404]
        except Exception as e:
            logger.error(f"检查GPT-SoVITS API可用性失败: {e}")
            return False
    
    def set_ref_audio(self, ref_audio_path: str):
        """
        设置参考音频路径
        
        Args:
            ref_audio_path: 参考音频路径
        """
        self.ref_audio_path = ref_audio_path
        self.aux_ref_audio_paths = [ref_audio_path]
        self._validate_ref_audio()
        logger.info(f"已设置参考音频: {ref_audio_path}")
    
    def set_prompt(self, prompt_text: str, prompt_lang: str = "en"):
        """
        设置提示文本
        
        Args:
            prompt_text: 提示文本
            prompt_lang: 提示文本语言
        """
        self.prompt_text = prompt_text
        self.prompt_lang = prompt_lang
        logger.info(f"已设置提示文本: {prompt_text[:50]}...")
    
    def set_text_lang(self, text_lang: str):
        """
        设置合成文本语言
        
        Args:
            text_lang: 文本语言
        """
        self.text_lang = text_lang
        logger.info(f"已设置文本语言: {text_lang}")
    
    def set_temperature(self, temperature: float):
        """
        设置温度参数
        
        Args:
            temperature: 温度参数
        """
        self.temperature = temperature
        logger.info(f"已设置温度参数: {temperature}")
    
    def set_top_p(self, top_p: float):
        """
        设置Top P参数
        
        Args:
            top_p: Top P参数
        """
        self.top_p = top_p
        logger.info(f"已设置Top P参数: {top_p}")
    
    def set_top_k(self, top_k: int):
        """
        设置Top K参数
        
        Args:
            top_k: Top K参数
        """
        self.top_k = top_k
        logger.info(f"已设置Top K参数: {top_k}")
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        获取模型信息
        
        Returns:
            模型信息字典
        """
        return {
            "model_type": "GPT-SoVITS",
            "api_url": self.api_url,
            "ref_audio_path": self.ref_audio_path,
            "prompt_text": self.prompt_text,
            "prompt_lang": self.prompt_lang,
            "text_lang": self.text_lang,
            "temperature": self.temperature,
            "top_p": self.top_p,
            "top_k": self.top_k,
            "supported_languages": ["zh", "en", "ja", "ko"],
            "features": ["TTS", "声音克隆", "多语言支持"]
        }
    
    async def text_to_speech(self, text: str, **kwargs) -> bytes:
        """
        文本转语音（兼容接口）
        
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
            Base64编码的音频数据
        """
        return base64.b64encode(audio_bytes).decode('utf-8')


def test_tts_processor():
    """测试TTS处理器"""
    import asyncio
    
    async def test():
        # 创建TTS处理器实例
        tts = TTSProcessor(
            api_url="http://127.0.0.1:9880",
            ref_audio_path="is.wav_0000018560_0000302400.wav",
            text_lang="zh"
        )
        
        # 检查API可用性
        is_available = await tts.check_api_availability()
        print(f"API可用性: {is_available}")
        
        if is_available:
            # 测试语音合成
            text = "你好，我是Jarvis，很高兴为您服务。"
            try:
                audio_data = await tts.synthesize(text)
                print(f"合成成功，音频长度: {len(audio_data)} bytes")
                
                # 保存测试音频
                with open("test_output.wav", "wb") as f:
                    f.write(audio_data)
                print("测试音频已保存为 test_output.wav")
                
            except Exception as e:
                print(f"合成失败: {e}")
        else:
            print("GPT-SoVITS API不可用，请检查服务是否启动")
    
    asyncio.run(test())


if __name__ == "__main__":
    test_tts_processor() 