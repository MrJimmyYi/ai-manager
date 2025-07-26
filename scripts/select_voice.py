#!/usr/bin/env python3
"""
ChatTTS音色选择工具

用于生成和测试不同的说话人音色，选择最适合的御姐风范声音
"""

import os
import json
import logging
import numpy as np
import torch
from pathlib import Path
from typing import Dict, Any, List, Optional
import pickle

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class VoiceSelector:
    """音色选择器"""
    
    def __init__(self):
        self.chat = None
        self.speakers_dir = Path("speakers")
        self.speakers_dir.mkdir(exist_ok=True)
        self.test_texts = [
            "你好，我是你的AI助手，很高兴为你服务。",
            "今天天气真不错，我们一起来聊天吧。",
            "作为一个优雅的助手，我会用最甜美的声音为你朗读。",
            "无论何时何地，我都会陪伴在你身边，为你解答问题。",
            "让我用温柔的声音，为你讲述一个美好的故事。"
        ]
        
    def initialize_model(self):
        """初始化ChatTTS模型"""
        try:
            logger.info("正在初始化ChatTTS模型...")
            import ChatTTS
            
            self.chat = ChatTTS.Chat()
            self.chat.load(compile=False)
            
            logger.info("ChatTTS模型初始化完成")
            return True
            
        except Exception as e:
            logger.error(f"ChatTTS模型初始化失败: {e}")
            return False
    
    def generate_speakers(self, num_speakers: int = 10) -> List[Dict[str, Any]]:
        """生成多个说话人样本"""
        if not self.chat:
            logger.error("ChatTTS模型未初始化")
            return []
        
        speakers = []
        logger.info(f"正在生成{num_speakers}个说话人样本...")
        
        for i in range(num_speakers):
            try:
                # 生成随机说话人
                speaker_emb = self.chat.sample_random_speaker()
                
                # 保存说话人嵌入
                speaker_file = self.speakers_dir / f"speaker_{i+1:02d}.pkl"
                with open(speaker_file, 'wb') as f:
                    pickle.dump(speaker_emb, f)
                
                speakers.append({
                    'id': i + 1,
                    'file': str(speaker_file),
                    'embedding': speaker_emb
                })
                
                logger.info(f"生成说话人 {i+1}/{num_speakers}")
                
            except Exception as e:
                logger.error(f"生成说话人{i+1}失败: {e}")
                continue
        
        return speakers
    
    def test_speaker(self, speaker_emb: Any, speaker_id: int, text: str = None) -> bool:
        """测试单个说话人"""
        if not self.chat:
            logger.error("ChatTTS模型未初始化")
            return False
        
        try:
            test_text = text or self.test_texts[0]
            
            # 设置推理参数
            import ChatTTS
            params_infer_code = ChatTTS.Chat.InferCodeParams(
                spk_emb=speaker_emb,
                temperature=0.3,
                top_P=0.7,
                top_K=20,
            )
            
            # 设置文本优化参数（御姐风范）
            params_refine_text = ChatTTS.Chat.RefineTextParams(
                prompt='[oral_2][laugh_0][break_2]',  # 口语化，偶尔笑声，适当停顿
            )
            
            # 执行推理
            logger.info(f"正在为说话人{speaker_id}生成语音...")
            wavs = self.chat.infer(
                [test_text],
                params_refine_text=params_refine_text,
                params_infer_code=params_infer_code,
            )
            
            if wavs and len(wavs) > 0:
                # 保存音频文件
                audio_file = self.speakers_dir / f"speaker_{speaker_id:02d}_test.wav"
                self._save_audio(wavs[0], audio_file)
                logger.info(f"说话人{speaker_id}测试音频已保存: {audio_file}")
                return True
            else:
                logger.error(f"说话人{speaker_id}语音生成失败")
                return False
                
        except Exception as e:
            logger.error(f"测试说话人{speaker_id}失败: {e}")
            return False
    
    def _save_audio(self, audio_array: np.ndarray, file_path: Path):
        """保存音频文件"""
        try:
            import torchaudio
            
            # 转换为tensor
            if isinstance(audio_array, np.ndarray):
                audio_tensor = torch.from_numpy(audio_array)
            else:
                audio_tensor = audio_array
            
            # 确保是正确的形状
            if audio_tensor.dim() == 1:
                audio_tensor = audio_tensor.unsqueeze(0)
            
            # 保存音频
            torchaudio.save(str(file_path), audio_tensor, 24000)
            
        except Exception as e:
            logger.error(f"保存音频失败: {e}")
            raise
    
    def test_all_speakers(self) -> Dict[int, bool]:
        """测试所有生成的说话人"""
        results = {}
        
        # 查找所有说话人文件
        speaker_files = list(self.speakers_dir.glob("speaker_*.pkl"))
        
        if not speaker_files:
            logger.warning("没有找到说话人文件")
            return results
        
        logger.info(f"找到{len(speaker_files)}个说话人文件")
        
        for speaker_file in sorted(speaker_files):
            try:
                # 从文件名提取ID
                speaker_id = int(speaker_file.stem.split('_')[1])
                
                # 加载说话人嵌入
                with open(speaker_file, 'rb') as f:
                    speaker_emb = pickle.load(f)
                
                # 测试说话人
                success = self.test_speaker(speaker_emb, speaker_id)
                results[speaker_id] = success
                
                if success:
                    logger.info(f"✅ 说话人{speaker_id}测试成功")
                else:
                    logger.error(f"❌ 说话人{speaker_id}测试失败")
                    
            except Exception as e:
                logger.error(f"处理说话人文件{speaker_file}失败: {e}")
                continue
        
        return results
    
    def create_voice_showcase(self):
        """创建音色展示"""
        logger.info("正在创建音色展示...")
        
        # 查找所有说话人文件
        speaker_files = list(self.speakers_dir.glob("speaker_*.pkl"))
        
        if not speaker_files:
            logger.warning("没有找到说话人文件")
            return
        
        # 为每个说话人生成多个测试文本
        for speaker_file in sorted(speaker_files):
            try:
                speaker_id = int(speaker_file.stem.split('_')[1])
                
                # 加载说话人嵌入
                with open(speaker_file, 'rb') as f:
                    speaker_emb = pickle.load(f)
                
                logger.info(f"为说话人{speaker_id}生成完整音色展示...")
                
                # 生成多个测试文本的音频
                for i, text in enumerate(self.test_texts):
                    success = self.test_speaker_with_text(speaker_emb, speaker_id, text, i+1)
                    if success:
                        logger.info(f"  ✅ 文本{i+1}生成成功")
                    else:
                        logger.error(f"  ❌ 文本{i+1}生成失败")
                        
            except Exception as e:
                logger.error(f"为说话人{speaker_id}创建展示失败: {e}")
                continue
    
    def test_speaker_with_text(self, speaker_emb: Any, speaker_id: int, text: str, text_id: int) -> bool:
        """使用特定文本测试说话人"""
        if not self.chat:
            return False
        
        try:
            import ChatTTS
            
            # 设置推理参数
            params_infer_code = ChatTTS.Chat.InferCodeParams(
                spk_emb=speaker_emb,
                temperature=0.3,
                top_P=0.7,
                top_K=20,
            )
            
            # 设置文本优化参数（御姐风范）
            params_refine_text = ChatTTS.Chat.RefineTextParams(
                prompt='[oral_2][laugh_0][break_2]',
            )
            
            # 执行推理
            wavs = self.chat.infer(
                [text],
                params_refine_text=params_refine_text,
                params_infer_code=params_infer_code,
            )
            
            if wavs and len(wavs) > 0:
                # 保存音频文件
                audio_file = self.speakers_dir / f"speaker_{speaker_id:02d}_text_{text_id}.wav"
                self._save_audio(wavs[0], audio_file)
                return True
            else:
                return False
                
        except Exception as e:
            logger.error(f"测试说话人{speaker_id}文本{text_id}失败: {e}")
            return False
    
    def save_selected_speaker(self, speaker_id: int, name: str = "selected_voice"):
        """保存选中的说话人"""
        try:
            speaker_file = self.speakers_dir / f"speaker_{speaker_id:02d}.pkl"
            
            if not speaker_file.exists():
                logger.error(f"说话人文件不存在: {speaker_file}")
                return False
            
            # 复制到选中的音色文件
            selected_file = self.speakers_dir / f"{name}.pkl"
            
            with open(speaker_file, 'rb') as src:
                speaker_emb = pickle.load(src)
            
            with open(selected_file, 'wb') as dst:
                pickle.dump(speaker_emb, dst)
            
            logger.info(f"已保存选中的说话人{speaker_id}为: {selected_file}")
            
            # 创建配置信息
            config_info = {
                'speaker_id': speaker_id,
                'name': name,
                'file': str(selected_file),
                'description': f'御姐风范音色 - 说话人{speaker_id}',
                'created_at': str(Path().cwd())
            }
            
            config_file = self.speakers_dir / f"{name}_config.json"
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config_info, f, ensure_ascii=False, indent=2)
            
            logger.info(f"配置信息已保存: {config_file}")
            return True
            
        except Exception as e:
            logger.error(f"保存选中说话人失败: {e}")
            return False
    
    def generate_report(self):
        """生成音色选择报告"""
        logger.info("正在生成音色选择报告...")
        
        report = []
        report.append("# ChatTTS 音色选择报告\n")
        report.append("## 测试文本\n")
        
        for i, text in enumerate(self.test_texts):
            report.append(f"{i+1}. {text}")
        
        report.append("\n## 生成的音色文件\n")
        
        # 查找所有说话人文件
        speaker_files = list(self.speakers_dir.glob("speaker_*.pkl"))
        
        for speaker_file in sorted(speaker_files):
            try:
                speaker_id = int(speaker_file.stem.split('_')[1])
                
                # 查找对应的音频文件
                audio_files = list(self.speakers_dir.glob(f"speaker_{speaker_id:02d}_*.wav"))
                
                report.append(f"### 说话人 {speaker_id}")
                report.append(f"- 嵌入文件: `{speaker_file.name}`")
                report.append(f"- 音频文件: {len(audio_files)} 个")
                
                for audio_file in sorted(audio_files):
                    report.append(f"  - `{audio_file.name}`")
                
                report.append("")
                
            except Exception as e:
                logger.error(f"处理说话人文件{speaker_file}失败: {e}")
                continue
        
        report.append("\n## 使用方法\n")
        report.append("1. 听取所有音频文件，选择最喜欢的音色")
        report.append("2. 记录说话人ID（如：说话人05）")
        report.append("3. 运行 `python select_voice.py --select 5` 来保存选中的音色")
        report.append("4. 选中的音色将保存为 `selected_voice.pkl`")
        report.append("5. 更新配置文件以使用固定音色")
        
        # 保存报告
        report_file = self.speakers_dir / "voice_selection_report.md"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(report))
        
        logger.info(f"音色选择报告已保存: {report_file}")

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='ChatTTS音色选择工具')
    parser.add_argument('--generate', type=int, default=10, help='生成说话人数量')
    parser.add_argument('--test', action='store_true', help='测试所有说话人')
    parser.add_argument('--showcase', action='store_true', help='创建完整音色展示')
    parser.add_argument('--select', type=int, help='选择指定的说话人ID')
    parser.add_argument('--report', action='store_true', help='生成选择报告')
    
    args = parser.parse_args()
    
    # 创建音色选择器
    selector = VoiceSelector()
    
    # 初始化模型
    if not selector.initialize_model():
        logger.error("模型初始化失败，退出程序")
        return
    
    try:
        if args.select:
            # 选择指定的说话人
            success = selector.save_selected_speaker(args.select, "selected_voice")
            if success:
                print(f"✅ 已选择说话人{args.select}作为默认音色")
            else:
                print(f"❌ 选择说话人{args.select}失败")
        
        elif args.test:
            # 测试所有说话人
            results = selector.test_all_speakers()
            success_count = sum(1 for success in results.values() if success)
            print(f"测试完成: {success_count}/{len(results)} 个说话人测试成功")
        
        elif args.showcase:
            # 创建完整音色展示
            selector.create_voice_showcase()
            print("✅ 音色展示创建完成")
        
        elif args.report:
            # 生成报告
            selector.generate_report()
            print("✅ 音色选择报告生成完成")
        
        else:
            # 默认生成说话人
            speakers = selector.generate_speakers(args.generate)
            print(f"✅ 已生成{len(speakers)}个说话人")
            
            # 自动测试
            if speakers:
                print("正在测试生成的说话人...")
                results = selector.test_all_speakers()
                success_count = sum(1 for success in results.values() if success)
                print(f"测试完成: {success_count}/{len(results)} 个说话人测试成功")
                
                # 生成报告
                selector.generate_report()
                print("✅ 音色选择报告生成完成")
                
                print("\n🎵 下一步操作:")
                print("1. 查看 speakers/ 目录中的音频文件")
                print("2. 选择最喜欢的音色，记录说话人ID")
                print("3. 运行: python select_voice.py --select <ID> 来保存选中的音色")
    
    except KeyboardInterrupt:
        logger.info("用户中断程序")
    except Exception as e:
        logger.error(f"程序执行出错: {e}")

if __name__ == "__main__":
    main() 