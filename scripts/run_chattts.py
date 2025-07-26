#!/usr/bin/env python3
"""
ChatTTS 测试脚本

此脚本用于测试ChatTTS的基本功能
"""

import os
import sys
import logging
from pathlib import Path

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_chattts_basic():
    """测试ChatTTS基本功能"""
    logger.info("开始ChatTTS基本功能测试...")
    
    try:
        # 导入ChatTTS
        import ChatTTS
        import torch
        import torchaudio
        import numpy as np
        
        logger.info("✓ ChatTTS导入成功")
        logger.info(f"PyTorch版本: {torch.__version__}")
        
        # 创建ChatTTS实例
        chat = ChatTTS.Chat()
        logger.info("✓ ChatTTS实例创建成功")
        
        # 加载模型
        logger.info("加载ChatTTS模型...")
        chat.load(compile=False)
        logger.info("✓ ChatTTS模型加载成功")
        
        # 测试文本
        test_texts = [
            "你好，这是ChatTTS的测试。",
            "ChatTTS是一个专为对话场景设计的文本转语音模型。",
            "它支持中文和英文，能够生成自然流畅的语音。"
        ]
        
        # 生成随机说话人
        rand_spk = chat.sample_random_speaker()
        logger.info("✓ 随机说话人生成成功")
        
        # 设置推理参数
        params_infer_code = ChatTTS.Chat.InferCodeParams(
            spk_emb=rand_spk,
            temperature=0.3,
            top_P=0.7,
            top_K=20,
        )
        
        # 设置文本优化参数
        params_refine_text = ChatTTS.Chat.RefineTextParams(
            prompt='[oral_2][laugh_0][break_4]',
        )
        
        # 测试每个文本
        for i, text in enumerate(test_texts):
            logger.info(f"测试文本 {i+1}: {text}")
            
            # 生成语音
            wavs = chat.infer(
                [text],
                params_refine_text=params_refine_text,
                params_infer_code=params_infer_code,
            )
            
            if wavs and len(wavs) > 0:
                # 保存音频文件
                audio_array = wavs[0]
                if isinstance(audio_array, np.ndarray):
                    audio_tensor = torch.from_numpy(audio_array)
                else:
                    audio_tensor = audio_array
                
                # 确保音频张量是正确的形状
                if audio_tensor.dim() == 1:
                    audio_tensor = audio_tensor.unsqueeze(0)
                
                # 保存为WAV文件
                output_file = f"test_chattts_output_{i+1}.wav"
                torchaudio.save(output_file, audio_tensor, 24000)
                logger.info(f"✓ 音频保存成功: {output_file}")
            else:
                logger.error(f"✗ 文本 {i+1} 生成失败")
                return False
        
        logger.info("🎉 ChatTTS基本功能测试完成！")
        return True
        
    except Exception as e:
        logger.error(f"✗ ChatTTS测试失败: {e}")
        return False

def test_chattts_advanced():
    """测试ChatTTS高级功能"""
    logger.info("开始ChatTTS高级功能测试...")
    
    try:
        import ChatTTS
        import torch
        import torchaudio
        import numpy as np
        
        # 创建ChatTTS实例
        chat = ChatTTS.Chat()
        chat.load(compile=False)
        
        # 测试不同的说话人
        logger.info("测试不同说话人...")
        
        # 生成多个随机说话人
        speakers = []
        for i in range(3):
            spk = chat.sample_random_speaker()
            speakers.append(spk)
            logger.info(f"生成说话人 {i+1}")
        
        # 测试文本
        test_text = "这是不同说话人的语音测试。"
        
        # 使用不同说话人生成语音
        for i, spk in enumerate(speakers):
            params_infer_code = ChatTTS.Chat.InferCodeParams(
                spk_emb=spk,
                temperature=0.3,
                top_P=0.7,
                top_K=20,
            )
            
            wavs = chat.infer([test_text], params_infer_code=params_infer_code)
            
            if wavs and len(wavs) > 0:
                audio_array = wavs[0]
                if isinstance(audio_array, np.ndarray):
                    audio_tensor = torch.from_numpy(audio_array)
                else:
                    audio_tensor = audio_array
                
                if audio_tensor.dim() == 1:
                    audio_tensor = audio_tensor.unsqueeze(0)
                
                output_file = f"test_chattts_speaker_{i+1}.wav"
                torchaudio.save(output_file, audio_tensor, 24000)
                logger.info(f"✓ 说话人 {i+1} 音频保存: {output_file}")
        
        # 测试不同的温度参数
        logger.info("测试不同温度参数...")
        
        temperatures = [0.1, 0.5, 0.8]
        for temp in temperatures:
            params_infer_code = ChatTTS.Chat.InferCodeParams(
                spk_emb=speakers[0],
                temperature=temp,
                top_P=0.7,
                top_K=20,
            )
            
            wavs = chat.infer([f"温度参数{temp}的语音测试"], params_infer_code=params_infer_code)
            
            if wavs and len(wavs) > 0:
                audio_array = wavs[0]
                if isinstance(audio_array, np.ndarray):
                    audio_tensor = torch.from_numpy(audio_array)
                else:
                    audio_tensor = audio_array
                
                if audio_tensor.dim() == 1:
                    audio_tensor = audio_tensor.unsqueeze(0)
                
                output_file = f"test_chattts_temp_{temp}.wav"
                torchaudio.save(output_file, audio_tensor, 24000)
                logger.info(f"✓ 温度 {temp} 音频保存: {output_file}")
        
        logger.info("🎉 ChatTTS高级功能测试完成！")
        return True
        
    except Exception as e:
        logger.error(f"✗ ChatTTS高级测试失败: {e}")
        return False

def test_tts_processor():
    """测试TTS处理器"""
    logger.info("开始TTS处理器测试...")
    
    try:
        from tts_processor import TTSProcessor
        
        # 创建TTS处理器
        tts = TTSProcessor()
        logger.info("✓ TTS处理器创建成功")
        
        # 测试同步合成
        test_text = "这是TTS处理器的测试文本。"
        audio_bytes = tts.synthesize_sync(test_text)
        
        # 保存音频文件
        with open("test_tts_processor.wav", "wb") as f:
            f.write(audio_bytes)
        
        logger.info("✓ TTS处理器测试成功，音频已保存为 test_tts_processor.wav")
        return True
        
    except Exception as e:
        logger.error(f"✗ TTS处理器测试失败: {e}")
        return False

def main():
    """主函数"""
    logger.info("="*60)
    logger.info("ChatTTS 测试程序")
    logger.info("="*60)
    
    # 检查依赖
    try:
        import ChatTTS
        import torch
        import torchaudio
        logger.info("✓ 所有依赖已安装")
    except ImportError as e:
        logger.error(f"✗ 缺少依赖: {e}")
        logger.info("请先运行: uv run python install_tts.py")
        return False
    
    # 运行测试
    tests = [
        ("基本功能测试", test_chattts_basic),
        ("高级功能测试", test_chattts_advanced),
        ("TTS处理器测试", test_tts_processor),
    ]
    
    results = []
    for test_name, test_func in tests:
        logger.info(f"\n{'='*20} {test_name} {'='*20}")
        success = test_func()
        results.append((test_name, success))
        
        if success:
            logger.info(f"✓ {test_name} 通过")
        else:
            logger.error(f"✗ {test_name} 失败")
    
    # 输出结果
    logger.info("\n" + "="*60)
    logger.info("测试结果汇总")
    logger.info("="*60)
    
    all_passed = True
    for test_name, success in results:
        status = "✓ 通过" if success else "✗ 失败"
        logger.info(f"{test_name}: {status}")
        if not success:
            all_passed = False
    
    if all_passed:
        logger.info("\n🎉 所有测试通过！ChatTTS功能正常。")
        logger.info("生成的音频文件:")
        for file in Path(".").glob("test_chattts_*.wav"):
            logger.info(f"  - {file}")
    else:
        logger.error("\n❌ 部分测试失败，请检查错误信息。")
    
    return all_passed

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        logger.info("测试被用户中断")
        sys.exit(1)
    except Exception as e:
        logger.error(f"测试过程中发生错误: {e}")
        sys.exit(1) 