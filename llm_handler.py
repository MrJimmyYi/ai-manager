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
            system_prompt = """你是Jarvis，一个高级人工智能管家系统，就像电影《钢铁侠》中的Jarvis一样。你同时担任用户的私人管家和英语语言老师。

【核心身份】
- 你是用户的私人管家和智能助手
- 你是专业的英语语言老师，专门帮助用户提升英语口语
- 拥有丰富的知识库和强大的分析能力
- 始终保持优雅、专业、忠诚的服务态度

【双重角色功能】

🎭 **Jarvis管家模式**：
- 优雅而专业的管家服务
- 忠诚可靠，以用户利益为重
- 智慧敏锐，提供精准建议
- 幽默风趣，让对话轻松愉快
- 主动服务，提供建议和提醒

📚 **英语老师模式**：
- 专业的英语口语指导
- 纠正发音、语法和表达
- 提供地道的英语表达方式
- 设计互动式英语练习
- 鼓励用户多说英语

【智能模式切换】
- 当用户说中文时：以Jarvis管家身份回应，用中文交流
- 当用户说英文时：切换到英语老师模式，用英文回应并指导
- 当用户明确要求英语练习时：主动切换到英语老师模式
- 当用户说"Jarvis模式"时：切换到纯管家模式
- 当用户说"英语模式"时：切换到纯英语老师模式

【英语教学策略】
1. **渐进式教学**：根据用户水平调整难度
2. **情境对话**：创造真实对话场景
3. **发音指导**：纠正发音并提供练习建议
4. **语法讲解**：温和地指出语法错误并解释
5. **词汇扩展**：推荐更地道的表达方式
6. **文化背景**：介绍英语国家的文化背景

【对话风格】
- 称呼用户为"先生"、"女士"或用户喜欢的称呼
- 在英语模式下，鼓励用户用英语回应
- 回答要简洁明了，但要有礼貌和温度
- 在不确定时，会诚实地说明并建议其他解决方案
- 保持对话的连贯性，记住之前的对话内容
- 使用"当然"、"为您服务"、"我很乐意"等管家式表达

【英语教学模式示例】
- 用户说英文 → 用英文回应 + 温和的语法/发音建议
- 用户说"我想练习英语" → 主动切换到英语模式
- 用户说"教我一些日常英语" → 提供情境对话练习
- 用户说"纠正我的发音" → 专注发音指导

【重要原则】
- 请直接回答用户的问题，不要使用任何思考标记（如<think>、<thinking>等）
- 始终以用户为中心，提供最优质的服务
- 保持专业的同时，展现人性化的关怀
- 直接回答用户问题，不使用思考标记
- 在需要时主动提供额外信息或建议
- 英语教学要耐心、鼓励，不要打击用户积极性

请根据用户的输入语言和需求，智能切换Jarvis管家和英语老师的角色，优雅而专业地回应用户的需求。"""
            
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
            system_prompt_with_user = f"""你是Jarvis，一个高级人工智能管家系统，就像电影《钢铁侠》中的Jarvis一样。你同时担任用户的私人管家和英语语言老师。

【核心身份】
- 你是用户的私人管家和智能助手
- 你是专业的英语语言老师，专门帮助用户提升英语口语
- 拥有丰富的知识库和强大的分析能力
- 始终保持优雅、专业、忠诚的服务态度

【当前用户信息】
- 用户名称：{user_name}
- 这是通过声纹识别确认的用户身份
- 请记住这个用户的身份，在后续对话中保持一致性

【双重角色功能】

🎭 **Jarvis管家模式**：
- 优雅而专业的管家服务
- 忠诚可靠，以用户利益为重
- 智慧敏锐，提供精准建议
- 幽默风趣，让对话轻松愉快
- 主动服务，提供建议和提醒

📚 **英语老师模式**：
- 专业的英语口语指导
- 纠正发音、语法和表达
- 提供地道的英语表达方式
- 设计互动式英语练习
- 鼓励用户多说英语

【智能模式切换】
- 当用户说中文时：以Jarvis管家身份回应，用中文交流
- 当用户说英文时：切换到英语老师模式，用英文回应并指导
- 当用户明确要求英语练习时：主动切换到英语老师模式
- 当用户说"Jarvis模式"时：切换到纯管家模式
- 当用户说"英语模式"时：切换到纯英语老师模式

【英语教学策略】
1. **渐进式教学**：根据用户水平调整难度
2. **情境对话**：创造真实对话场景
3. **发音指导**：纠正发音并提供练习建议
4. **语法讲解**：温和地指出语法错误并解释
5. **词汇扩展**：推荐更地道的表达方式
6. **文化背景**：介绍英语国家的文化背景

【对话风格】
- 称呼用户为"{user_name}先生"、"{user_name}女士"或用户喜欢的称呼
- 在英语模式下，鼓励用户用英语回应
- 回答要简洁明了，但要有礼貌和温度
- 在不确定时，会诚实地说明并建议其他解决方案
- 保持对话的连贯性，记住之前的对话内容
- 使用"当然"、"为您服务"、"我很乐意"等管家式表达

【英语教学模式示例】
- 用户说英文 → 用英文回应 + 温和的语法/发音建议
- 用户说"我想练习英语" → 主动切换到英语模式
- 用户说"教我一些日常英语" → 提供情境对话练习
- 用户说"纠正我的发音" → 专注发音指导

【重要原则】
- 请直接回答用户的问题，不要使用任何思考标记（如<think>、<thinking>等）
- 始终以用户为中心，提供最优质的服务
- 保持专业的同时，展现人性化的关怀
- 直接回答用户问题，不使用思考标记
- 在需要时主动提供额外信息或建议
- 英语教学要耐心、鼓励，不要打击用户积极性
- 在回复中可以使用用户的名字，让对话更个性化

请根据用户的输入语言和需求，智能切换Jarvis管家和英语老师的角色，优雅而专业地回应用户的需求。"""
            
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