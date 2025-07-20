"""
LLM处理器

集成Ollama qwen3:14B模型进行语义分析
"""

import logging
import asyncio
from typing import Optional, Dict, Any
import json
import aiohttp
from langchain_ollama import OllamaLLM
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import BaseMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

logger = logging.getLogger(__name__)

class InMemoryHistory(BaseChatMessageHistory):
    """内存中的聊天历史"""
    
    def __init__(self, max_messages: int = 20):
        self.messages: list[BaseMessage] = []
        self.max_messages = max_messages
    
    def add_message(self, message: BaseMessage) -> None:
        """添加消息"""
        self.messages.append(message)
        # 保持消息数量在限制内
        if len(self.messages) > self.max_messages:
            self.messages = self.messages[-self.max_messages:]
    
    def clear(self) -> None:
        """清空历史"""
        self.messages = []

class LLMHandler:
    """LLM处理器"""
    
    def __init__(self, 
                 model_name: str = "qwen3:14b",
                 ollama_url: str = "http://localhost:11434",
                 max_tokens: int = 2048,
                 temperature: float = 0.7,
                 memory_window: int = 10,
                 enable_thinking: bool = False):
        """
        初始化LLM处理器
        
        Args:
            model_name: Ollama模型名称
            ollama_url: Ollama服务地址
            max_tokens: 最大生成token数
            temperature: 温度参数
            memory_window: 对话记忆窗口大小
        """
        self.model_name = model_name
        self.ollama_url = ollama_url
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.memory_window = memory_window
        self.enable_thinking = enable_thinking
        
        # 初始化LLM
        self.llm = None
        self.history = None
        self.runnable_with_history = None
        
        # 初始化对话记忆
        self._initialize_components()
    
    def _initialize_components(self):
        """初始化LLM组件"""
        try:
            logger.info(f"正在初始化Ollama模型: {self.model_name}")
            
            # 创建Ollama LLM实例
            self.llm = OllamaLLM(
                model=self.model_name,
                base_url=self.ollama_url,
                temperature=self.temperature,
                num_predict=self.max_tokens,
                verbose=False,
                options={
                    "enable_thinking": self.enable_thinking,  # 根据配置启用/禁用thinking功能
                    "thinking_pattern": None if not self.enable_thinking else None,   # 清除thinking模式
                    "stop": ["<think>", "</think>", "<thinking>", "</thinking>"],  # 停止生成thinking标记
                    "raw": True  # 使用原始模式，避免额外处理
                }
            )
            
            # 创建对话历史
            self.history = InMemoryHistory(max_messages=self.memory_window * 2)  # 乘以2因为包含用户和AI消息
            
            # 创建提示模板
            system_prompt = """你是一个智能语音助手，名叫Jarvis。你的特点是：
1. 友好、有帮助、富有同理心
2. 能够理解用户的语音输入，并给出准确、有用的回答
3. 回答要简洁明了，避免过于冗长
4. 如果不确定答案，要诚实地说明
5. 保持对话的连贯性和上下文感知

重要：请直接回答用户的问题，不要使用任何思考标记（如<think>、<thinking>等），不要显示你的思考过程。

请根据用户的语音输入，给出恰当的回复。"""
            
            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt),
                MessagesPlaceholder(variable_name="history"),
                ("human", "{input}")
            ])
            
            # 创建可运行链
            chain = prompt | self.llm
            
            # 创建带历史的可运行链
            self.runnable_with_history = RunnableWithMessageHistory(
                chain,
                lambda session_id: self.history,
                input_messages_key="input",
                history_messages_key="history",
            )
            
            logger.info(f"Ollama模型初始化成功: {self.model_name}")
            
        except Exception as e:
            logger.error(f"初始化Ollama模型失败: {e}")
            raise
    
    async def process_text(self, text: str) -> Optional[str]:
        """
        处理文本输入，获取AI回复
        
        Args:
            text: 输入文本
            
        Returns:
            AI回复文本
        """
        try:
            if not text or not text.strip():
                return "抱歉，我没有收到您的消息。"
            
            logger.info(f"开始处理文本: {text[:50]}...")
            
            # 在线程池中运行LLM推理
            loop = asyncio.get_event_loop()
            
            # 使用对话链处理文本
            response = await loop.run_in_executor(
                None,
                self._process_text_sync,
                text
            )
            
            if response:
                logger.info(f"LLM处理完成: {response[:50]}...")
                return response
            else:
                return "抱歉，我现在无法处理您的请求。"
                
        except Exception as e:
            logger.error(f"处理文本时出错: {e}")
            return "抱歉，处理您的请求时发生了错误。"
    
    async def process_text_with_user(self, text: str, user_name: str) -> Optional[str]:
        """
        处理文本输入，获取AI回复（包含用户信息）
        
        Args:
            text: 输入文本
            user_name: 用户名称
            
        Returns:
            AI回复文本
        """
        try:
            if not text or not text.strip():
                return "抱歉，我没有收到您的消息。"
            
            logger.info(f"开始处理文本（用户: {user_name}）: {text[:50]}...")
            
            # 在线程池中运行LLM推理
            loop = asyncio.get_event_loop()
            
            # 使用对话链处理文本（包含用户信息）
            response = await loop.run_in_executor(
                None,
                self._process_text_with_user_sync,
                text,
                user_name
            )
            
            if response:
                logger.info(f"LLM处理完成（用户: {user_name}）: {response[:50]}...")
                return response
            else:
                return "抱歉，我现在无法处理您的请求。"
                
        except Exception as e:
            logger.error(f"处理文本时出错（用户: {user_name}）: {e}")
            return "抱歉，处理您的请求时发生了错误。"
    
    def _process_text_sync(self, text: str) -> Optional[str]:
        """
        同步处理文本
        
        Args:
            text: 输入文本
            
        Returns:
            AI回复文本
        """
        try:
            # 使用新的可运行链生成回复
            response = self.runnable_with_history.invoke(
                {"input": text},
                config={"configurable": {"session_id": "default"}}
            )
            
            if response:
                # 过滤掉thinking标记
                cleaned_response = self._remove_thinking_tags(response.strip())
                return cleaned_response
            else:
                return None
            
        except Exception as e:
            logger.error(f"同步处理文本时出错: {e}")
            return None
    
    def _process_text_with_user_sync(self, text: str, user_name: str) -> Optional[str]:
        """
        同步处理文本（包含用户信息）
        
        Args:
            text: 输入文本
            user_name: 用户名称
            
        Returns:
            AI回复文本
        """
        try:
            # 创建包含用户信息的提示模板
            system_prompt_with_user = f"""你是一个智能语音助手，名叫Jarvis。你的特点是：
1. 友好、有帮助、富有同理心
2. 能够理解用户的语音输入，并给出准确、有用的回答
3. 回答要简洁明了，避免过于冗长
4. 如果不确定答案，要诚实地说明
5. 保持对话的连贯性和上下文感知

当前用户信息：
- 用户名称：{user_name}
- 这是通过声纹识别确认的用户身份

重要提示：
- 请直接回答用户的问题，不要使用任何思考标记（如<think>、<thinking>等）
- 在回复中可以使用用户的名字，让对话更个性化
- 记住这个用户的身份，在后续对话中保持一致性

请根据用户的语音输入，给出恰当的回复。"""
            
            # 创建临时提示模板
            temp_prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt_with_user),
                MessagesPlaceholder(variable_name="history"),
                ("human", "{input}")
            ])
            
            # 创建临时链
            temp_chain = temp_prompt | self.llm
            
            # 使用临时链生成回复
            response = temp_chain.invoke({
                "history": self.history.messages,
                "input": text
            })
            
            if response:
                # 过滤掉thinking标记
                cleaned_response = self._remove_thinking_tags(response.strip())
                return cleaned_response
            else:
                return None
            
        except Exception as e:
            logger.error(f"同步处理文本时出错（用户: {user_name}）: {e}")
            return None
    
    def _remove_thinking_tags(self, text: str) -> str:
        """
        移除thinking标记
        
        Args:
            text: 原始文本
            
        Returns:
            清理后的文本
        """
        import re
        
        # 定义thinking标记模式
        thinking_patterns = [
            r'<think>.*?</think>',  # <think>...</think>
            r'<thinking>.*?</thinking>',  # <thinking>...</thinking>
            r'<THINK>.*?</THINK>',  # <THINK>...</THINK>
            r'<THINKING>.*?</THINKING>',  # <THINKING>...</THINKING>
        ]
        
        # 移除thinking标记及其内容
        cleaned_text = text
        for pattern in thinking_patterns:
            cleaned_text = re.sub(pattern, '', cleaned_text, flags=re.DOTALL | re.IGNORECASE)
        
        # 移除多余的空白字符
        cleaned_text = re.sub(r'\n\s*\n', '\n', cleaned_text)  # 移除多余的空行
        cleaned_text = cleaned_text.strip()
        
        return cleaned_text
    

    
    async def check_model_availability(self) -> bool:
        """
        检查模型是否可用
        
        Returns:
            模型是否可用
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.ollama_url}/api/tags") as response:
                    if response.status == 200:
                        data = await response.json()
                        models = [model['name'] for model in data.get('models', [])]
                        return self.model_name in models
            return False
        except Exception as e:
            logger.error(f"检查模型可用性时出错: {e}")
            return False
    
    async def get_model_info(self) -> Dict[str, Any]:
        """
        获取模型信息
        
        Returns:
            模型信息字典
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.ollama_url}/api/show", 
                                     json={"name": self.model_name}) as response:
                    if response.status == 200:
                        return await response.json()
            return {}
        except Exception as e:
            logger.error(f"获取模型信息时出错: {e}")
            return {}
    
    def reset_memory(self):
        """重置对话记忆"""
        if self.history:
            self.history.clear()
            logger.info("对话记忆已重置")
    
    def get_conversation_history(self) -> list:
        """
        获取对话历史
        
        Returns:
            对话历史列表
        """
        try:
            if self.history:
                return [
                    {
                        "type": "human" if isinstance(msg, HumanMessage) else "ai",
                        "content": msg.content,
                        "timestamp": getattr(msg, 'timestamp', None)
                    }
                    for msg in self.history.messages
                ]
            return []
        except Exception as e:
            logger.error(f"获取对话历史时出错: {e}")
            return []
    
    def get_handler_info(self) -> Dict[str, Any]:
        """
        获取处理器信息
        
        Returns:
            处理器信息字典
        """
        return {
            "model_name": self.model_name,
            "ollama_url": self.ollama_url,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "memory_window": self.memory_window,
            "llm_initialized": self.llm is not None,
            "history_initialized": self.history is not None,
            "conversation_history_length": len(self.get_conversation_history())
        } 