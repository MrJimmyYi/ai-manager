#!/usr/bin/env python3
"""
改进的声纹识别处理器
提高声纹识别成功率和稳定性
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
from datetime import datetime

logger = logging.getLogger(__name__)

class ImprovedVoiceprintProcessor:
    """改进的声纹识别处理器"""
    
    def __init__(self, 
                 threshold: float = 0.6,  # 降低默认阈值
                 sample_rate: int = 16000,
                 db_path: str = "data/voiceprint_db.json",
                 model_name: str = "speechbrain/spkrec-ecapa-voxceleb",
                 min_audio_duration: float = 2.0,  # 最小音频时长
                 max_audio_duration: float = 30.0,  # 最大音频时长
                 enable_multi_sample: bool = True,  # 启用多样本注册
                 max_samples_per_user: int = 3):  # 每个用户最大样本数
        """
        初始化改进的声纹处理器
        
        Args:
            threshold: 声纹验证阈值（降低到0.6提高成功率）
            sample_rate: 音频采样率
            db_path: 声纹数据库文件路径
            model_name: SpeechBrain模型名称
            min_audio_duration: 最小音频时长（秒）
            max_audio_duration: 最大音频时长（秒）
            enable_multi_sample: 是否启用多样本注册
            max_samples_per_user: 每个用户最大样本数
        """
        self.threshold = threshold
        self.sample_rate = sample_rate
        self.db_path = db_path
        self.model_name = model_name
        self.min_audio_duration = min_audio_duration
        self.max_audio_duration = max_audio_duration
        self.enable_multi_sample = enable_multi_sample
        self.max_samples_per_user = max_samples_per_user
        self.voiceprint_db: Dict[str, Dict] = {}
        
        # 初始化SpeechBrain模型
        self._init_model()
        
        # 加载现有声纹数据库
        self._load_voiceprint_db()
        
        logger.info(f"改进的声纹处理器初始化完成，阈值: {threshold}, 模型: {model_name}")
    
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
        解码音频数据，增加音频质量检查
        
        Args:
            audio_data: Base64编码的音频数据
            
        Returns:
            音频数组
        """
        try:
            # 解码Base64
            audio_bytes = base64.b64decode(audio_data)
            
            # 尝试使用soundfile读取（优先支持WAV）
            try:
                audio_array, sr = sf.read(io.BytesIO(audio_bytes))
                logger.info(f"使用soundfile解码成功，原始采样率: {sr}Hz")
            except Exception as sf_error:
                logger.warning(f"soundfile解码失败: {sf_error}，尝试使用librosa")
                try:
                    audio_array, sr = librosa.load(io.BytesIO(audio_bytes), sr=None)
                    logger.info(f"使用librosa解码成功，原始采样率: {sr}Hz")
                except Exception as lb_error:
                    logger.error(f"librosa解码也失败: {lb_error}")
                    raise ValueError(f"音频解码失败: {sf_error}, {lb_error}")
            
            # 检查音频质量
            duration = len(audio_array) / sr
            logger.info(f"音频时长: {duration:.2f}秒")
            
            if duration < self.min_audio_duration:
                raise ValueError(f"音频时长过短: {duration:.2f}秒 < {self.min_audio_duration}秒")
            
            if duration > self.max_audio_duration:
                logger.warning(f"音频时长过长，将截取前{self.max_audio_duration}秒")
                max_samples = int(self.max_audio_duration * sr)
                audio_array = audio_array[:max_samples]
            
            # 重采样到目标采样率
            if sr != self.sample_rate:
                audio_array = librosa.resample(audio_array, orig_sr=sr, target_sr=self.sample_rate)
                logger.info(f"音频重采样: {sr}Hz -> {self.sample_rate}Hz")
            
            # 确保是单声道
            if len(audio_array.shape) > 1:
                audio_array = np.mean(audio_array, axis=1)
                logger.info("转换为单声道音频")
            
            # 音频预处理：去除静音、归一化
            audio_array = self._preprocess_audio(audio_array)
            
            return audio_array
            
        except Exception as e:
            logger.error(f"音频解码失败: {e}")
            raise ValueError(f"音频解码失败: {e}")
    
    def _preprocess_audio(self, audio_array: np.ndarray) -> np.ndarray:
        """
        音频预处理
        
        Args:
            audio_array: 音频数组
            
        Returns:
            预处理后的音频数组
        """
        try:
            # 去除静音
            non_silent_intervals = librosa.effects.split(
                audio_array, 
                top_db=30,  # 静音阈值
                frame_length=2048,
                hop_length=512
            )
            
            if len(non_silent_intervals) > 0:
                # 合并非静音片段
                audio_parts = []
                for interval in non_silent_intervals:
                    audio_parts.append(audio_array[interval[0]:interval[1]])
                
                if audio_parts:
                    audio_array = np.concatenate(audio_parts)
                    logger.info(f"去除静音后音频时长: {len(audio_array)/self.sample_rate:.2f}秒")
            
            # 音频归一化
            if np.max(np.abs(audio_array)) > 0:
                audio_array = audio_array / np.max(np.abs(audio_array))
            
            return audio_array
            
        except Exception as e:
            logger.warning(f"音频预处理失败: {e}，使用原始音频")
            return audio_array
    
    def _save_temp_audio(self, audio_array: np.ndarray, temp_path: str = "temp_audio.wav"):
        """保存临时音频文件"""
        try:
            sf.write(temp_path, audio_array, self.sample_rate)
        except Exception as e:
            logger.warning(f"保存临时音频失败: {e}")
    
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
        注册用户声纹（支持多样本）
        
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
                if self.enable_multi_sample:
                    # 多样本模式：添加新样本
                    user_data = self.voiceprint_db[user_id]
                    samples = user_data.get("samples", [])
                    
                    # 检查样本数量限制
                    if len(samples) >= self.max_samples_per_user:
                        # 移除最旧的样本
                        samples.pop(0)
                        logger.info(f"用户 {user_id} 样本数已达上限，移除最旧样本")
                    
                    # 添加新样本
                    samples.append({
                        "voiceprint": voiceprint.tolist(),
                        "created_at": self._get_timestamp()
                    })
                    
                    user_data["samples"] = samples
                    user_data["description"] = description
                    user_data["updated_at"] = self._get_timestamp()
                    user_data["sample_count"] = len(samples)
                    
                    logger.info(f"用户 {user_id} 添加新样本，总样本数: {len(samples)}")
                else:
                    # 单样本模式：更新现有样本
                    logger.warning(f"用户 {user_id} 已存在，将更新声纹")
                    self.voiceprint_db[user_id] = {
                        "voiceprint": voiceprint.tolist(),
                        "description": description,
                        "created_at": self._get_timestamp(),
                        "updated_at": self._get_timestamp(),
                        "feature_dim": len(voiceprint),
                        "model": self.model_name,
                        "sample_count": 1
                    }
            else:
                # 新用户注册
                if self.enable_multi_sample:
                    self.voiceprint_db[user_id] = {
                        "samples": [{
                            "voiceprint": voiceprint.tolist(),
                            "created_at": self._get_timestamp()
                        }],
                        "description": description,
                        "created_at": self._get_timestamp(),
                        "updated_at": self._get_timestamp(),
                        "feature_dim": len(voiceprint),
                        "model": self.model_name,
                        "sample_count": 1
                    }
                else:
                    self.voiceprint_db[user_id] = {
                        "voiceprint": voiceprint.tolist(),
                        "description": description,
                        "created_at": self._get_timestamp(),
                        "updated_at": self._get_timestamp(),
                        "feature_dim": len(voiceprint),
                        "model": self.model_name,
                        "sample_count": 1
                    }
            
            # 保存数据库
            self._save_voiceprint_db()
            
            logger.info(f"用户 {user_id} 声纹注册成功")
            return {
                "success": True,
                "user_id": user_id,
                "message": "声纹注册成功",
                "feature_dim": len(voiceprint),
                "model": self.model_name,
                "sample_count": self.voiceprint_db[user_id].get("sample_count", 1)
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
        验证声纹（支持多样本匹配）
        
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
            all_similarities = []
            
            for user_id, user_data in self.voiceprint_db.items():
                if self.enable_multi_sample and "samples" in user_data:
                    # 多样本模式：与所有样本比较
                    samples = user_data["samples"]
                    user_max_similarity = 0.0
                    
                    for sample in samples:
                        registered_voiceprint = np.array(sample["voiceprint"])
                        similarity = self._cosine_similarity(current_voiceprint, registered_voiceprint)
                        user_max_similarity = max(user_max_similarity, similarity)
                        all_similarities.append(similarity)
                    
                    if user_max_similarity > max_similarity:
                        max_similarity = user_max_similarity
                        best_match = user_id
                else:
                    # 单样本模式
                    registered_voiceprint = np.array(user_data["voiceprint"])
                    similarity = self._cosine_similarity(current_voiceprint, registered_voiceprint)
                    all_similarities.append(similarity)
                    
                    if similarity > max_similarity:
                        max_similarity = similarity
                        best_match = user_id
            
            # 判断是否匹配
            is_match = max_similarity >= self.threshold
            
            # 计算统计信息
            avg_similarity = np.mean(all_similarities) if all_similarities else 0.0
            std_similarity = np.std(all_similarities) if all_similarities else 0.0
            
            result = {
                "success": True,
                "is_match": bool(is_match),
                "similarity": float(max_similarity),
                "best_match": best_match,
                "threshold": float(self.threshold),
                "avg_similarity": float(avg_similarity),
                "std_similarity": float(std_similarity),
                "message": f"声纹验证{'通过' if is_match else '失败'} (相似度: {max_similarity:.3f}, 阈值: {self.threshold:.3f})"
            }
            
            logger.info(f"声纹验证结果: {result['message']}")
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
                "updated_at": user_data.get("updated_at", ""),
                "feature_dim": user_data.get("feature_dim", 0),
                "model": user_data.get("model", "unknown"),
                "sample_count": user_data.get("sample_count", 1)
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
            logger.error(f"删除用户失败: {e}")
            return {
                "success": False,
                "message": f"删除用户失败: {str(e)}"
            }
    
    def set_threshold(self, threshold: float) -> Dict[str, any]:
        """
        设置声纹验证阈值
        
        Args:
            threshold: 新的阈值
            
        Returns:
            设置结果
        """
        try:
            if threshold < 0.0 or threshold > 1.0:
                return {
                    "success": False,
                    "message": "阈值必须在0.0到1.0之间"
                }
            
            old_threshold = self.threshold
            self.threshold = threshold
            
            logger.info(f"声纹验证阈值已更新: {old_threshold:.3f} -> {threshold:.3f}")
            
            return {
                "success": True,
                "old_threshold": float(old_threshold),
                "new_threshold": float(threshold),
                "message": f"阈值设置成功: {threshold:.3f}"
            }
            
        except Exception as e:
            logger.error(f"设置阈值失败: {e}")
            return {
                "success": False,
                "message": f"设置阈值失败: {str(e)}"
            }
    
    def _get_timestamp(self) -> str:
        """获取当前时间戳"""
        return datetime.now().isoformat()
    
    def get_info(self) -> Dict[str, any]:
        """
        获取声纹系统信息
        
        Returns:
            系统信息
        """
        return {
            "threshold": self.threshold,
            "sample_rate": self.sample_rate,
            "model_name": self.model_name,
            "user_count": len(self.voiceprint_db),
            "db_path": self.db_path,
            "framework": "SpeechBrain",
            "min_audio_duration": self.min_audio_duration,
            "max_audio_duration": self.max_audio_duration,
            "enable_multi_sample": self.enable_multi_sample,
            "max_samples_per_user": self.max_samples_per_user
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
                "model_type": "SpeechBrain EncoderClassifier",
                "feature_dim": 192,  # ECAPA-TDNN的固定特征维度
                "sample_rate": self.sample_rate,
                "framework_version": speechbrain.__version__
            }
        except Exception as e:
            logger.error(f"获取模型信息失败: {e}")
            return {
                "model_name": self.model_name,
                "error": str(e)
            } 