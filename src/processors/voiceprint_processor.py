#!/usr/bin/env python3
"""
基于SpeechBrain的声纹识别处理器
提供高精度的声纹识别功能
"""

import speechbrain
from speechbrain.inference import EncoderClassifier
import torch
import numpy as np
import json
import os
import base64
import io
import soundfile as sf
import librosa
from typing import Dict, List, Optional, Tuple
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

class SpeechBrainVoiceprintProcessor:
    """基于SpeechBrain的声纹识别处理器"""
    
    def __init__(self, 
                 threshold: float = 0.6,
                 sample_rate: int = 16000,
                 db_path: str = "data/voiceprint_db.json",
                 model_name: str = "speechbrain/spkrec-ecapa-voxceleb"):
        """
        初始化SpeechBrain声纹处理器
        
        Args:
            threshold: 声纹验证阈值
            sample_rate: 音频采样率
            db_path: 声纹数据库文件路径
            model_name: SpeechBrain模型名称
        """
        self.threshold = threshold
        self.sample_rate = sample_rate
        self.db_path = db_path
        self.model_name = model_name
        self.voiceprint_db: Dict[str, Dict] = {}
        
        # 初始化SpeechBrain模型
        self._init_model()
        
        # 加载现有声纹数据库
        self._load_voiceprint_db()
        
        logger.info(f"SpeechBrain声纹处理器初始化完成，阈值: {threshold}, 模型: {model_name}")
    
    def _init_model(self):
        """初始化SpeechBrain模型"""
        try:
            logger.info("正在加载SpeechBrain声纹识别模型...")
            
            # 使用预训练的声纹识别模型
            self.model = EncoderClassifier.from_hparams(
                source=self.model_name,
                savedir="models/voiceprint/spkrec-ecapa-voxceleb"
            )
            
            # 设置为评估模式
            self.model.eval()
            
            logger.info("SpeechBrain模型加载成功")
            
        except Exception as e:
            logger.error(f"SpeechBrain模型加载失败: {e}")
            raise RuntimeError(f"无法加载SpeechBrain模型: {e}")
    
    def _load_voiceprint_db(self):
        """加载声纹数据库"""
        try:
            if os.path.exists(self.db_path):
                with open(self.db_path, 'r', encoding='utf-8') as f:
                    self.voiceprint_db = json.load(f)
                logger.info(f"加载声纹数据库，共 {len(self.voiceprint_db)} 个用户")
            else:
                logger.info("声纹数据库文件不存在，将创建新的数据库")
        except Exception as e:
            logger.error(f"加载声纹数据库失败: {e}")
            self.voiceprint_db = {}
    
    def _save_voiceprint_db(self):
        """保存声纹数据库"""
        try:
            with open(self.db_path, 'w', encoding='utf-8') as f:
                json.dump(self.voiceprint_db, f, ensure_ascii=False, indent=2)
            logger.info("声纹数据库保存成功")
        except Exception as e:
            logger.error(f"保存声纹数据库失败: {e}")
    
    def _decode_audio(self, audio_data: bytes) -> np.ndarray:
        """
        解码音频数据
        
        Args:
            audio_data: Base64编码的音频数据
            
        Returns:
            音频数组
        """
        try:
            # 解码Base64
            audio_bytes = base64.b64decode(audio_data)
            
            # 检查文件头，判断格式
            if len(audio_bytes) >= 4:
                header = audio_bytes[:4]
                if header.startswith(b'RIFF') and audio_bytes[8:12] == b'WAVE':
                    logger.info("检测到WAV格式音频")
                elif header.startswith(b'\x1a\x45\xdf\xa3'):
                    logger.info("检测到WebM格式音频")
                else:
                    logger.info(f"未知音频格式，文件头: {header.hex()}")
            
            # 尝试使用soundfile读取（优先支持WAV）
            try:
                audio_array, sr = sf.read(io.BytesIO(audio_bytes))
                logger.info(f"使用soundfile解码成功，原始采样率: {sr}Hz")
            except Exception as sf_error:
                logger.warning(f"soundfile解码失败: {sf_error}，尝试使用librosa")
                # 如果soundfile失败，使用librosa
                audio_array, sr = librosa.load(io.BytesIO(audio_bytes), sr=self.sample_rate, mono=True)
                logger.info(f"使用librosa解码成功，原始采样率: {sr}Hz")
            
            # 确保audio_array是numpy数组
            if not isinstance(audio_array, np.ndarray):
                audio_array = np.array(audio_array)
                logger.info("将音频数据转换为numpy数组")
            
            # 转换为单声道
            if len(audio_array.shape) > 1:
                audio_array = np.mean(audio_array, axis=1)
                logger.info("转换为单声道音频")
            
            # 重采样到目标采样率
            if sr != self.sample_rate:
                audio_array = librosa.resample(audio_array, orig_sr=sr, target_sr=self.sample_rate)
                logger.info(f"重采样从 {sr}Hz 到 {self.sample_rate}Hz")
            
            # 检查音频长度
            duration = len(audio_array) / self.sample_rate
            if duration < 1.0:
                raise ValueError(f"音频时长过短: {duration:.2f}秒，至少需要1秒")
            
            logger.info(f"音频解码成功，时长: {duration:.2f}秒，最终采样率: {self.sample_rate}Hz")
            return audio_array
            
        except Exception as e:
            logger.error(f"音频解码失败: {e}")
            raise ValueError(f"音频解码失败: {e}")
    
    def _save_temp_audio(self, audio_array: np.ndarray, temp_path: str = "temp_audio.wav"):
        """
        保存临时音频文件供SpeechBrain使用
        
        Args:
            audio_array: 音频数组
            temp_path: 临时文件路径
        """
        try:
            sf.write(temp_path, audio_array, self.sample_rate)
            return temp_path
        except Exception as e:
            logger.error(f"保存临时音频失败: {e}")
            raise ValueError(f"保存临时音频失败: {e}")
    
    def extract_voiceprint(self, audio_data: bytes) -> np.ndarray:
        """
        使用SpeechBrain提取声纹特征
        
        Args:
            audio_data: Base64编码的音频数据
            
        Returns:
            声纹特征向量
        """
        try:
            # 解码音频
            audio_array = self._decode_audio(audio_data)
            
            # 保存临时音频文件
            temp_path = "temp_voiceprint_audio.wav"
            self._save_temp_audio(audio_array, temp_path)
            
            try:
                # 使用SpeechBrain提取声纹特征
                with torch.no_grad():
                    # 直接使用音频数组提取特征
                    # 将numpy数组转换为tensor
                    audio_tensor = torch.FloatTensor(audio_array).unsqueeze(0)  # 添加batch维度
                    
                    # 提取特征
                    embeddings = self.model.encode_batch(audio_tensor)
                    
                    # 转换为numpy数组
                    voiceprint = embeddings.squeeze().cpu().numpy()
                    
                    # 归一化
                    voiceprint = voiceprint / (np.linalg.norm(voiceprint) + 1e-8)
                
                logger.info(f"SpeechBrain声纹特征提取成功，特征维度: {len(voiceprint)}")
                return voiceprint
                
            finally:
                # 清理临时文件
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            
        except Exception as e:
            logger.error(f"SpeechBrain声纹特征提取失败: {e}")
            raise ValueError(f"声纹特征提取失败: {e}")
    
    def _cosine_similarity(self, v1: np.ndarray, v2: np.ndarray) -> float:
        """
        计算余弦相似度
        
        Args:
            v1: 特征向量1
            v2: 特征向量2
            
        Returns:
            相似度分数 (0-1)
        """
        try:
            dot_product = np.dot(v1, v2)
            norm_v1 = np.linalg.norm(v1)
            norm_v2 = np.linalg.norm(v2)
            
            if norm_v1 == 0 or norm_v2 == 0:
                return 0.0
            
            similarity = dot_product / (norm_v1 * norm_v2)
            return max(0.0, min(1.0, similarity))  # 确保在0-1范围内
            
        except Exception as e:
            logger.error(f"相似度计算失败: {e}")
            return 0.0
    
    def register_voiceprint(self, user_id: str, audio_data: bytes, 
                          description: str = "") -> Dict[str, any]:
        """
        注册用户声纹
        
        Args:
            user_id: 用户ID
            audio_data: Base64编码的音频数据
            description: 用户描述
            
        Returns:
            注册结果
        """
        try:
            # 提取声纹特征
            voiceprint = self.extract_voiceprint(audio_data)
            
            # 检查是否已存在
            if user_id in self.voiceprint_db:
                logger.warning(f"用户 {user_id} 已存在，将更新声纹")
            
            # 存储声纹信息
            self.voiceprint_db[user_id] = {
                "voiceprint": voiceprint.tolist(),
                "description": description,
                "created_at": self._get_timestamp(),
                "feature_dim": len(voiceprint),
                "model": self.model_name
            }
            
            # 保存数据库
            self._save_voiceprint_db()
            
            logger.info(f"用户 {user_id} 声纹注册成功")
            return {
                "success": True,
                "user_id": user_id,
                "message": "声纹注册成功",
                "feature_dim": len(voiceprint),
                "model": self.model_name
            }
            
        except Exception as e:
            logger.error(f"声纹注册失败: {e}")
            return {
                "success": False,
                "user_id": user_id,
                "message": f"声纹注册失败: {str(e)}"
            }
    
    def verify_voiceprint(self, audio_data: bytes) -> Dict[str, any]:
        """
        验证声纹
        
        Args:
            audio_data: Base64编码的音频数据
            
        Returns:
            验证结果
        """
        try:
            # 检查是否有注册的声纹
            if not self.voiceprint_db:
                return {
                    "success": False,
                    "is_match": False,
                    "similarity": 0.0,
                    "message": "没有注册的声纹"
                }
            
            # 提取当前音频的声纹特征
            current_voiceprint = self.extract_voiceprint(audio_data)
            
            # 与所有注册声纹比较
            best_match = None
            max_similarity = 0.0
            
            for user_id, user_data in self.voiceprint_db.items():
                registered_voiceprint = np.array(user_data["voiceprint"])
                similarity = self._cosine_similarity(current_voiceprint, registered_voiceprint)
                
                if similarity > max_similarity:
                    max_similarity = similarity
                    best_match = user_id
            
            # 判断是否匹配
            is_match = max_similarity >= self.threshold
            
            result = {
                "success": True,
                "is_match": bool(is_match),  # 转换为Python bool类型
                "similarity": float(max_similarity),  # 转换为Python float类型
                "best_match": best_match,
                "threshold": float(self.threshold),  # 转换为Python float类型
                "message": f"声纹验证{'通过' if is_match else '失败'} (相似度: {max_similarity:.3f})"
            }
            
            logger.info(f"SpeechBrain声纹验证结果: {result['message']}")
            return result
            
        except Exception as e:
            logger.error(f"声纹验证失败: {e}")
            return {
                "success": False,
                "is_match": False,
                "similarity": 0.0,
                "message": f"声纹验证失败: {str(e)}"
            }
    
    def list_users(self) -> List[Dict[str, any]]:
        """
        列出所有注册用户
        
        Returns:
            用户列表
        """
        users = []
        for user_id, user_data in self.voiceprint_db.items():
            users.append({
                "user_id": user_id,
                "description": user_data.get("description", ""),
                "created_at": user_data.get("created_at", ""),
                "feature_dim": user_data.get("feature_dim", 0),
                "model": user_data.get("model", "unknown")
            })
        return users
    
    def delete_user(self, user_id: str) -> Dict[str, any]:
        """
        删除用户声纹
        
        Args:
            user_id: 用户ID
            
        Returns:
            删除结果
        """
        try:
            if user_id in self.voiceprint_db:
                del self.voiceprint_db[user_id]
                self._save_voiceprint_db()
                logger.info(f"用户 {user_id} 声纹删除成功")
                return {
                    "success": True,
                    "message": f"用户 {user_id} 声纹删除成功"
                }
            else:
                return {
                    "success": False,
                    "message": f"用户 {user_id} 不存在"
                }
        except Exception as e:
            logger.error(f"删除用户声纹失败: {e}")
            return {
                "success": False,
                "message": f"删除用户声纹失败: {str(e)}"
            }
    
    def set_threshold(self, threshold: float) -> Dict[str, any]:
        """
        设置验证阈值
        
        Args:
            threshold: 新的阈值 (0-1)
            
        Returns:
            设置结果
        """
        try:
            if 0 <= threshold <= 1:
                self.threshold = threshold
                logger.info(f"声纹验证阈值设置为: {threshold}")
                return {
                    "success": True,
                    "threshold": threshold,
                    "message": f"阈值设置成功: {threshold}"
                }
            else:
                return {
                    "success": False,
                    "message": "阈值必须在0-1之间"
                }
        except Exception as e:
            logger.error(f"设置阈值失败: {e}")
            return {
                "success": False,
                "message": f"设置阈值失败: {str(e)}"
            }
    
    def _get_timestamp(self) -> str:
        """获取当前时间戳"""
        from datetime import datetime
        return datetime.now().isoformat()
    
    def get_info(self) -> Dict[str, any]:
        """
        获取处理器信息
        
        Returns:
            处理器信息
        """
        return {
            "threshold": self.threshold,
            "sample_rate": self.sample_rate,
            "model_name": self.model_name,
            "user_count": len(self.voiceprint_db),
            "db_path": self.db_path,
            "framework": "SpeechBrain"
        }
    
    def get_model_info(self) -> Dict[str, any]:
        """
        获取模型信息
        
        Returns:
            模型信息
        """
        try:
            return {
                "model_name": self.model_name,
                "model_type": "EncoderClassifier",
                "framework": "SpeechBrain",
                "version": speechbrain.__version__,
                "device": str(next(self.model.parameters()).device),
                "parameters": sum(p.numel() for p in self.model.parameters())
            }
        except Exception as e:
            logger.error(f"获取模型信息失败: {e}")
            return {"error": str(e)}


def test_speechbrain_voiceprint():
    """测试SpeechBrain声纹处理器"""
    import tempfile
    import os
    
    # 创建临时测试文件
    with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
        test_db_path = f.name
    
    try:
        print("🚀 正在初始化SpeechBrain声纹处理器...")
        
        # 创建处理器
        processor = SpeechBrainVoiceprintProcessor(
            threshold=0.6,
            db_path=test_db_path
        )
        
        print("✅ SpeechBrain声纹处理器创建成功")
        print(f"处理器信息: {processor.get_info()}")
        print(f"模型信息: {processor.get_model_info()}")
        
        # 测试空数据库
        users = processor.list_users()
        print(f"注册用户数: {len(users)}")
        
        # 测试阈值设置
        result = processor.set_threshold(0.8)
        print(f"阈值设置: {result}")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        print("请确保已安装SpeechBrain: uv add speechbrain")
        
    finally:
        # 清理测试文件
        if os.path.exists(test_db_path):
            os.unlink(test_db_path)


if __name__ == "__main__":
    test_speechbrain_voiceprint() 