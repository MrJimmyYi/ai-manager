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
    
    # SenseVoice模型配置
    sensevoice_model: str = Field(default="iic/SenseVoiceSmall", description="SenseVoice模型名称")
    sensevoice_language: str = Field(default="auto", description="识别语言: auto, zh, en, yue, ja, ko")
    sensevoice_device: str = Field(default="auto", description="设备类型")
    sensevoice_use_vad: bool = Field(default=True, description="是否使用语音活动检测")
    sensevoice_max_segment_time: int = Field(default=30000, description="VAD最大分段时间(毫秒)")
    sensevoice_use_itn: bool = Field(default=True, description="是否使用逆文本标准化")
    
    # ChatTTS配置
    chattts_speaker_idx: Optional[int] = Field(default=None, description="说话人索引")
    chattts_speaker_file: Optional[str] = Field(default=None, description="固定说话人嵌入文件路径")
    chattts_use_fixed_speaker: bool = Field(default=False, description="是否使用固定说话人")
    chattts_temperature: float = Field(default=0.3, description="温度参数")
    chattts_top_p: float = Field(default=0.7, description="Top P采样")
    chattts_top_k: int = Field(default=20, description="Top K采样")
    chattts_device: str = Field(default="auto", description="设备类型")
    chattts_sample_rate: int = Field(default=24000, description="音频采样率")
    chattts_compile: bool = Field(default=False, description="是否编译模型以提高性能")
    chattts_voice_style: str = Field(default="gentle", description="语音风格: gentle, sweet, mature, energetic")
    tts_enabled: bool = Field(default=True, description="是否启用TTS功能")
    
    # 对话记忆配置
    memory_window: int = Field(default=10, description="对话记忆窗口大小")
    
    # 音频处理配置
    audio_sample_rate: int = Field(default=16000, description="音频采样率")
    audio_channels: int = Field(default=1, description="音频声道数")
    audio_max_duration: int = Field(default=30, description="最大录音时长(秒)")
    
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

def get_chattts_config() -> dict:
    """获取ChatTTS配置"""
    return {
        "speaker_idx": config.chattts_speaker_idx,
        "speaker_file": config.chattts_speaker_file,
        "use_fixed_speaker": config.chattts_use_fixed_speaker,
        "temperature": config.chattts_temperature,
        "top_p": config.chattts_top_p,
        "top_k": config.chattts_top_k,
        "device": config.chattts_device,
        "sample_rate": config.chattts_sample_rate,
        "compile": config.chattts_compile,
        "voice_style": config.chattts_voice_style,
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
    print(f"ChatTTS温度: {config.chattts_temperature}")
    print(f"TTS启用: {config.tts_enabled}")
    print(f"记忆窗口: {config.memory_window}")
    print(f"日志级别: {config.log_level}")
    print("=========================") 