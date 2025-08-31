#!/usr/bin/env python3
"""
MyVoice语音生成器
支持甜美女生和成熟女生两种风格的语音生成
"""

import os
import sys
import argparse
import asyncio
import numpy as np
import torch
import soundfile as sf
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any
import time
from datetime import datetime

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import AppConfig, get_chattts_config
from tts_processor import TTSProcessor


class VoiceGenerator:
    """语音生成器类"""
    
    def __init__(self):
        self.config = AppConfig()
        self.tts_processor = None
        self.voices_dir = Path("voices")
        self.voices_dir.mkdir(exist_ok=True)
        
        # 语音风格配置
        self.voice_styles = {
            "甜美女生": {
                "name": "sweet_girl",
                "temperature": 0.3,
                "top_p": 0.7,
                "top_k": 20,
                "description": "声音甜美可爱，温柔亲切，适合日常对话",
                "test_text": "你好呀，我是你的语音助手，很高兴为你服务哦",
                "use_oral": True,
                "use_laugh": True,
                "use_break": True
            },
            "成熟女生": {
                "name": "mature_woman",
                "temperature": 0.4,
                "top_p": 0.8,
                "top_k": 30,
                "description": "声音成熟稳重，优雅大方，适合正式场合",
                "test_text": "您好，我是您的智能语音助手，很荣幸为您提供专业服务。",
                "use_oral": False,
                "use_laugh": False,
                "use_break": True
            },
            "御姐音": {
                "name": "royal_lady",
                "temperature": 0.28,
                "top_p": 0.65,
                "top_k": 28,
                "description": "声音成熟魅惑，自信优雅，带有御姐气质",
                "test_text": "呵呵，小家伙，有什么需要姐姐帮忙的吗？",
                "use_oral": False,
                "use_laugh": False,
                "use_break": True
            }
        }
    
    async def initialize_tts(self) -> bool:
        """初始化TTS处理器"""
        try:
            print("正在初始化ChatTTS模型...")
            # 从配置中获取ChatTTS参数
            chattts_config = get_chattts_config()
            self.tts_processor = TTSProcessor(
                speaker_idx=chattts_config.get("speaker_idx"),
                speaker_file=chattts_config.get("speaker_file"),
                use_fixed_speaker=chattts_config.get("use_fixed_speaker"),
                temperature=chattts_config.get("temperature"),
                top_p=chattts_config.get("top_p"),
                top_k=chattts_config.get("top_k"),
                device=chattts_config.get("device"),
                sample_rate=chattts_config.get("sample_rate"),
                compile=chattts_config.get("compile"),
                voice_style=chattts_config.get("voice_style")
            )
            print("✅ ChatTTS模型初始化成功")
            return True
        except Exception as e:
            print(f"❌ ChatTTS模型初始化失败: {e}")
            return False
    
    def generate_speaker_embedding(self, style_config: Dict) -> Any:
        """生成说话人嵌入"""
        try:
            # 使用ChatTTS生成随机说话人嵌入
            if hasattr(self.tts_processor.chat, 'sample_random_speaker'):
                speaker_embedding = self.tts_processor.chat.sample_random_speaker()
                return speaker_embedding
            else:
                # 如果没有这个方法，返回None让TTS处理器自己处理
                return None
        except Exception as e:
            print(f"生成说话人嵌入失败: {e}")
            return None
    
    async def generate_voice_sample(self, style_name: str, sample_id: int) -> Optional[Tuple[str, Any]]:
        """生成语音样本"""
        try:
            if style_name not in self.voice_styles:
                print(f"❌ 不支持的风格: {style_name}")
                return None
            
            style_config = self.voice_styles[style_name]
            
            # 生成说话人嵌入
            speaker_embedding = self.generate_speaker_embedding(style_config)
            
            # 准备测试文本
            test_text = style_config["test_text"]
            
            # 生成语音 - 使用style_config中的参数
            audio_bytes = await self.tts_processor.synthesize(
                test_text,
                temperature=style_config["temperature"],
                top_p=style_config["top_p"],
                top_k=style_config["top_k"]
            )
            
            # 保存音频文件
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{style_config['name']}_{sample_id}_{timestamp}.wav"
            filepath = self.voices_dir / filename
            
            # 将bytes写入文件
            with open(filepath, 'wb') as f:
                f.write(audio_bytes)
            
            # 同时保存对应的说话人嵌入文件
            speaker_filename = f"{style_config['name']}_{sample_id}_{timestamp}.pkl"
            speaker_filepath = self.voices_dir / speaker_filename
            import pickle
            with open(speaker_filepath, 'wb') as f:
                pickle.dump(speaker_embedding, f)
            
            print(f"✅ 生成语音样本: {filename}")
            print(f"✅ 生成说话人文件: {speaker_filename}")
            return str(filepath), speaker_embedding
            
        except Exception as e:
            print(f"❌ 生成语音样本失败: {e}")
            return None
    
    async def generate_voices(self, style: str, count: int) -> List[Tuple[str, Any]]:
        """生成指定风格和数量的语音样本"""
        print(f"\n🎵 开始生成{style}风格的语音样本（共{count}个）...")
        
        if style not in self.voice_styles:
            print(f"❌ 不支持的风格: {style}")
            print(f"支持的风格: {list(self.voice_styles.keys())}")
            return []
        
        style_config = self.voice_styles[style]
        print(f"风格描述: {style_config['description']}")
        print(f"测试文本: {style_config['test_text']}")
        
        voices = []
        for i in range(count):
            print(f"\n正在生成第{i+1}个样本...")
            result = await self.generate_voice_sample(style, i+1)
            if result:
                voices.append(result)
                print(f"进度: {i+1}/{count}")
            else:
                print(f"❌ 第{i+1}个样本生成失败")
        
        return voices
    
    def show_voice_info(self, voices: List[Tuple[str, Any]], style: str):
        """显示生成的语音信息"""
        if not voices:
            print("❌ 没有生成任何语音样本")
            return
        
        print(f"\n🎉 成功生成{len(voices)}个{style}风格的语音样本！")
        print("=" * 50)
        
        for i, (filepath, embedding) in enumerate(voices, 1):
            file_size = os.path.getsize(filepath) / 1024  # KB
            print(f"样本{i}: {os.path.basename(filepath)} ({file_size:.1f}KB)")
        
        print(f"\n📁 所有音频文件保存在: {self.voices_dir}")
        print(f"🎧 请试听这些音频文件，选择您最喜欢的一个")
        
        # 生成使用说明
        print(f"\n📖 使用说明:")
        print(f"1. 试听 {self.voices_dir} 目录中的音频文件")
        print(f"2. 选择您最喜欢的音频文件")
        print(f"3. 记住对应的文件名（例如：{style}_1_20241221_143000.wav）")
        print(f"4. 将对应的说话人嵌入保存为固定说话人")
        print(f"5. 在配置中启用固定说话人功能")
    
    def save_selected_voice(self, voices: List[Tuple[str, Any]], selection: int, style: str):
        """保存选中的语音"""
        if not voices or selection < 1 or selection > len(voices):
            print(f"❌ 无效的选择: {selection}")
            return
        
        selected_voice = voices[selection - 1]
        filepath, embedding = selected_voice
        
        # 保存说话人嵌入
        speaker_file = self.voices_dir / f"selected_{style}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pkl"
        import pickle
        with open(speaker_file, 'wb') as f:
            pickle.dump(embedding, f)
        
        print(f"✅ 已保存选中的语音:")
        print(f"   音频文件: {filepath}")
        print(f"   说话人文件: {speaker_file}")
        
        # 生成配置建议
        print(f"\n📋 配置建议:")
        print(f"在您的 .env 文件中添加或修改以下配置:")
        print(f"MYVOICE_CHATTTS_USE_FIXED_SPEAKER=true")
        print(f"MYVOICE_CHATTTS_SPEAKER_FILE={speaker_file}")
        print(f"MYVOICE_CHATTTS_VOICE_STYLE={style}")


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="MyVoice语音生成器")
    parser.add_argument("--style", type=str, required=True, 
                       choices=["甜美女生", "成熟女生", "御姐音"],
                       help="语音风格")
    parser.add_argument("--generate", type=int, default=5,
                       help="生成样本数量 (默认: 5)")
    parser.add_argument("--select", type=int, default=0,
                       help="选择并保存指定的样本编号")
    
    args = parser.parse_args()
    
    print("🎵 MyVoice语音生成器")
    print("=" * 50)
    print(f"风格: {args.style}")
    print(f"生成数量: {args.generate}")
    
    # 创建语音生成器
    generator = VoiceGenerator()
    
    # 初始化TTS
    if not await generator.initialize_tts():
        print("❌ TTS初始化失败，程序退出")
        return
    
    # 生成语音样本
    voices = await generator.generate_voices(args.style, args.generate)
    
    # 显示生成结果
    generator.show_voice_info(voices, args.style)
    
    # 如果指定了选择，保存选中的语音
    if args.select > 0:
        generator.save_selected_voice(voices, args.select, args.style)


if __name__ == "__main__":
    asyncio.run(main()) 