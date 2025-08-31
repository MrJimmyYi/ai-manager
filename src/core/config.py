"""
MyVoice应用配置

统一管理应用的各种配置参数
"""

import os
from typing import Optional, List
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings

class AppConfig(BaseSettings):
    """应用配置"""
    
    # 应用基础配置
    app_name: str = Field(default="MyVoice", description="应用名称")
    app_version: str = Field(default="0.1.0", description="应用版本")
    debug: bool = Field(default=False, description="调试模式")
    
    # 服务器配置
    host: str = Field(default="0.0.0.0", description="服务器地址")
    port: int = Field(default=8000, description="服务器端口")
    reload: bool = Field(default=True, description="热重载")
    
    # Ollama模型配置
    ollama_url: str = Field(default="http://localhost:11434", description="Ollama服务地址")
    ollama_model: str = Field(default="qwen3:14b", description="Ollama模型名称")
    ollama_temperature: float = Field(default=0.7, description="温度参数")
    ollama_max_tokens: int = Field(default=2048, description="最大token数")
    ollama_timeout: int = Field(default=60, description="请求超时时间(秒)")
    ollama_enable_thinking: bool = Field(default=False, description="是否启用thinking功能")
    
    # SenseVoice模型配置
    sensevoice_model: str = Field(default="iic/SenseVoiceSmall", description="SenseVoice模型名称")
    sensevoice_language: str = Field(default="auto", description="识别语言: auto, zh, en, yue, ja, ko")
    sensevoice_device: str = Field(default="auto", description="设备类型")
    sensevoice_use_vad: bool = Field(default=True, description="是否使用语音活动检测")
    sensevoice_max_segment_time: int = Field(default=30000, description="VAD最大分段时间(毫秒)")
    sensevoice_use_itn: bool = Field(default=True, description="是否使用逆文本标准化")
    
    # GPT-SoVITS配置
    gptsovits_api_url: str = Field(default="http://127.0.0.1:9880", description="GPT-SoVITS API服务地址")
    gptsovits_ref_audio_path: str = Field(default="/Volumes/WD_DISK/data/code/github/GPT-SoVITS/output/slicer_opt/jarvis.wav_0000018560_0000302400.wav", description="参考音频路径")
    gptsovits_prompt_text: str = Field(default="Allow me to introduce myself. I am Jarvis, a virtual artificial intelligence, and I'm here to assist you with a variety of tasks as best I can.", description="提示文本")
    gptsovits_prompt_lang: str = Field(default="en", description="提示文本语言")
    gptsovits_text_lang: str = Field(default="zh", description="合成文本语言")
    gptsovits_temperature: float = Field(default=1.0, description="温度参数")
    gptsovits_top_p: float = Field(default=1.0, description="Top P采样")
    gptsovits_top_k: int = Field(default=5, description="Top K采样")
    gptsovits_text_split_method: str = Field(default="cut5", description="文本分割方法")
    gptsovits_batch_size: int = Field(default=1, description="批处理大小")
    gptsovits_batch_threshold: float = Field(default=0.75, description="批处理阈值")
    gptsovits_split_bucket: bool = Field(default=True, description="是否分割桶")
    gptsovits_speed_factor: float = Field(default=1.0, description="速度因子")
    gptsovits_fragment_interval: float = Field(default=0.3, description="片段间隔")
    gptsovits_seed: int = Field(default=-1, description="随机种子")
    gptsovits_media_type: str = Field(default="wav", description="媒体类型")
    gptsovits_streaming_mode: bool = Field(default=False, description="流式模式")
    gptsovits_parallel_infer: bool = Field(default=True, description="并行推理")
    gptsovits_repetition_penalty: float = Field(default=1.35, description="重复惩罚")
    gptsovits_sample_steps: int = Field(default=32, description="采样步数")
    gptsovits_super_sampling: bool = Field(default=False, description="超采样")
    gptsovits_timeout: float = Field(default=120.0, description="TTS请求超时时间(秒)")
    gptsovits_max_retries: int = Field(default=3, description="TTS请求最大重试次数")
    gptsovits_retry_delay: float = Field(default=2.0, description="TTS重试延迟时间(秒)")
    tts_enabled: bool = Field(default=True, description="是否启用TTS功能")
    
    # 对话记忆配置
    memory_window: int = Field(default=10, description="对话记忆窗口大小")
    
    # 音频处理配置
    audio_sample_rate: int = Field(default=16000, description="音频采样率")
    audio_channels: int = Field(default=1, description="音频声道数")
    audio_max_duration: int = Field(default=30, description="最大录音时长(秒)")
    
    # VAD配置
    vad_enabled: bool = Field(default=False, description="是否启用VAD功能")
    vad_threshold: float = Field(default=0.5, description="VAD阈值(0-1)")
    vad_min_speech_duration_ms: int = Field(default=250, description="最小语音持续时间(毫秒)")
    vad_max_speech_duration_s: float = Field(default=30.0, description="最大语音持续时间(秒)")
    vad_min_silence_duration_ms: int = Field(default=100, description="最小静音持续时间(毫秒)")
    vad_window_size_ms: int = Field(default=30, description="VAD窗口大小(毫秒)")
    vad_speech_pad_ms: int = Field(default=30, description="语音填充时间(毫秒)")
    
    # 日志配置
    log_level: str = Field(default="INFO", description="日志级别")
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="日志格式"
    )
    
    # 安全配置
    cors_origins: List[str] = Field(default=["*"], description="允许的跨域来源")
    max_connections: int = Field(default=100, description="最大并发连接数")
    
    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
        "env_prefix": "MYVOICE_"
    }

# 全局配置实例
config = AppConfig()

def get_config() -> AppConfig:
    """获取配置实例"""
    return config

def update_config(**kwargs):
    """更新配置"""
    global config
    for key, value in kwargs.items():
        if hasattr(config, key):
            setattr(config, key, value)

def get_ollama_config() -> dict:
    """获取Ollama配置"""
    return {
        "url": config.ollama_url,
        "model": config.ollama_model,
        "temperature": config.ollama_temperature,
        "max_tokens": config.ollama_max_tokens,
        "timeout": config.ollama_timeout,
        "enable_thinking": config.ollama_enable_thinking,
    }

def get_sensevoice_config() -> dict:
    """获取SenseVoice配置"""
    return {
        "model": config.sensevoice_model,
        "language": config.sensevoice_language,
        "device": config.sensevoice_device,
        "use_vad": config.sensevoice_use_vad,
        "max_segment_time": config.sensevoice_max_segment_time,
        "use_itn": config.sensevoice_use_itn,
    }

def get_server_config() -> dict:
    """获取服务器配置"""
    return {
        "host": config.host,
        "port": config.port,
        "reload": config.reload,
        "debug": config.debug,
    }

def get_audio_config() -> dict:
    """获取音频配置"""
    return {
        "sample_rate": config.audio_sample_rate,
        "channels": config.audio_channels,
        "max_duration": config.audio_max_duration,
    }

def get_vad_config() -> dict:
    """获取VAD配置"""
    return {
        "enabled": config.vad_enabled,
        "threshold": config.vad_threshold,
        "min_speech_duration_ms": config.vad_min_speech_duration_ms,
        "max_speech_duration_s": config.vad_max_speech_duration_s,
        "min_silence_duration_ms": config.vad_min_silence_duration_ms,
        "window_size_ms": config.vad_window_size_ms,
        "speech_pad_ms": config.vad_speech_pad_ms,
        "sample_rate": config.audio_sample_rate,
    }

def get_gptsovits_config() -> dict:
    """获取GPT-SoVITS配置"""
    return {
        "api_url": config.gptsovits_api_url,
        "ref_audio_path": config.gptsovits_ref_audio_path,
        "prompt_text": config.gptsovits_prompt_text,
        "prompt_lang": config.gptsovits_prompt_lang,
        "text_lang": config.gptsovits_text_lang,
        "temperature": config.gptsovits_temperature,
        "top_p": config.gptsovits_top_p,
        "top_k": config.gptsovits_top_k,
        "text_split_method": config.gptsovits_text_split_method,
        "batch_size": config.gptsovits_batch_size,
        "batch_threshold": config.gptsovits_batch_threshold,
        "split_bucket": config.gptsovits_split_bucket,
        "speed_factor": config.gptsovits_speed_factor,
        "fragment_interval": config.gptsovits_fragment_interval,
        "seed": config.gptsovits_seed,
        "media_type": config.gptsovits_media_type,
        "streaming_mode": config.gptsovits_streaming_mode,
        "parallel_infer": config.gptsovits_parallel_infer,
        "repetition_penalty": config.gptsovits_repetition_penalty,
        "sample_steps": config.gptsovits_sample_steps,
        "super_sampling": config.gptsovits_super_sampling,
        "timeout": config.gptsovits_timeout,
        "max_retries": config.gptsovits_max_retries,
        "retry_delay": config.gptsovits_retry_delay,
        "enabled": config.tts_enabled,
    }

def print_config():
    """打印当前配置"""
    print("=== MyVoice 配置信息 ===")
    print(f"应用名称: {config.app_name}")
    print(f"应用版本: {config.app_version}")
    print(f"调试模式: {config.debug}")
    print(f"服务器地址: {config.host}:{config.port}")
    print(f"Ollama地址: {config.ollama_url}")
    print(f"Ollama模型: {config.ollama_model}")
    print(f"SenseVoice模型: {config.sensevoice_model}")
    print(f"GPT-SoVITS API地址: {config.gptsovits_api_url}")
    print(f"GPT-SoVITS参考音频: {config.gptsovits_ref_audio_path}")
    print(f"GPT-SoVITS温度: {config.gptsovits_temperature}")
    print(f"TTS启用: {config.tts_enabled}")
    print(f"记忆窗口: {config.memory_window}")
    print(f"日志级别: {config.log_level}")
    print("=========================") 