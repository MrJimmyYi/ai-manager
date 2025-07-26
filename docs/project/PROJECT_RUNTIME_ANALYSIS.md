# 🔄 MyVoice项目运行逻辑分析

## 🎯 项目概述

MyVoice是一个基于FastAPI和WebSocket的实时语音助手应用，集成了语音识别(STT)、大语言模型(LLM)、语音合成(TTS)和声纹识别功能。

## 🏗️ 系统架构

### 核心组件
```
MyVoice应用
├── 🎤 音频处理器 (AudioProcessor) - SenseVoice STT
├── 🧠 LLM处理器 (LLMHandler) - Ollama qwen3:14b
├── 🔊 TTS处理器 (TTSProcessor) - GPT-SoVITS
├── 🎯 声纹处理器 (VoiceprintProcessor) - SpeechBrain
├── 🎙️ VAD处理器 (VADProcessor) - Silero VAD
└── 🌐 WebSocket管理器 (WebSocketManager) - 实时通信
```

### 技术栈
- **后端框架**: FastAPI + WebSocket
- **语音识别**: SenseVoice (FunASR)
- **大语言模型**: Ollama + qwen3:14b
- **语音合成**: GPT-SoVITS
- **声纹识别**: SpeechBrain
- **语音活动检测**: Silero VAD
- **包管理**: uv
- **配置管理**: Pydantic Settings

## 🚀 启动流程

### 1. 启动方式

#### 方式一：直接启动 (推荐)
```bash
uv run python main.py
```

#### 方式二：使用启动脚本 (包含环境检查)
```bash
uv run python scripts/start.py
```

### 2. 启动脚本逻辑 (`scripts/start.py`)

```python
def main():
    # 1. 检查Python版本 (>= 3.10)
    check_python_version()
    
    # 2. 检查依赖包
    check_dependencies()
    
    # 3. 创建环境变量文件
    create_env_file()
    
    # 4. 检查Ollama服务
    check_ollama_service()
    
    # 5. 启动应用
    start_application()
```

### 3. 主应用启动逻辑 (`main.py`)

```python
def main():
    # 1. 打印配置信息
    print_config()
    
    # 2. 启动FastAPI服务器
    uvicorn.run(
        "main:app",
        host=config.host,      # 默认: 0.0.0.0
        port=config.port,      # 默认: 8000
        log_level=config.log_level.lower(),
        reload=config.reload   # 默认: True
    )
```

## 🔧 组件初始化流程

### 1. 配置加载 (`src/core/config.py`)

```python
# 从环境变量和.env文件加载配置
config = AppConfig(
    # 应用配置
    app_name="MyVoice",
    app_version="0.1.0",
    
    # 服务器配置
    host="0.0.0.0",
    port=8000,
    
    # Ollama配置
    ollama_url="http://localhost:11434",
    ollama_model="qwen3:14b",
    
    # SenseVoice配置
    sensevoice_model="iic/SenseVoiceSmall",
    
    # GPT-SoVITS配置
    gptsovits_api_url="http://127.0.0.1:9880",
    
    # 声纹配置
    voiceprint_threshold=0.6,
    
    # 其他配置...
)
```

### 2. 组件初始化顺序

```python
# 1. 音频处理器 (STT)
audio_processor = AudioProcessor(
    model_name=config.sensevoice_model  # "iic/SenseVoiceSmall"
)

# 2. LLM处理器
llm_handler = LLMHandler(
    model_name=config.ollama_model,     # "qwen3:14b"
    ollama_url=config.ollama_url,       # "http://localhost:11434"
    max_tokens=config.ollama_max_tokens,
    temperature=config.ollama_temperature,
    memory_window=config.memory_window,
    enable_thinking=config.ollama_enable_thinking
)

# 3. 声纹处理器 (可选)
if VOICEPRINT_AVAILABLE:
    voiceprint_processor = VOICEPRINT_PROCESSOR_CLASS(
        threshold=0.6,
        sample_rate=16000,
        db_path="data/voiceprint_db.json",
        # 改进版处理器额外参数
        min_audio_duration=2.0,
        max_audio_duration=30.0,
        enable_multi_sample=True,
        max_samples_per_user=3
    )

# 4. TTS处理器 (可选)
if TTS_AVAILABLE:
    tts_processor = TTSProcessor(
        api_url=config.gptsovits_api_url,
        ref_audio_path=config.gptsovits_ref_audio_path,
        # 其他TTS参数...
    )

# 5. VAD处理器 (可选)
if VAD_AVAILABLE:
    vad_processor = VADProcessor(
        threshold=config.vad_threshold,
        # 其他VAD参数...
    )

# 6. WebSocket管理器
websocket_manager = WebSocketManager()
```

## 🔄 实时语音处理流程

### WebSocket连接处理 (`/ws`)

```python
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    # 1. 建立WebSocket连接
    await websocket_manager.connect(websocket)
    
    # 2. 持续监听消息
    while True:
        data = await websocket.receive_text()
        message = json.loads(data)
        
        # 3. 根据消息类型处理
        if message.get("type") == "audio":
            await handle_audio_message(websocket, message)
```

### 音频消息处理流程

```python
async def handle_audio_message(websocket: WebSocket, message: Dict):
    # 1. 数据验证
    audio_data = message.get("data")  # Base64编码的音频
    mime_type = message.get("mimeType", "audio/webm")
    voiceprint_verify_enabled = message.get("voiceprintVerify", True)
    
    # 2. 声纹验证 (可选)
    if voiceprint_verify_enabled and voiceprint_processor:
        verify_result = voiceprint_processor.verify_voiceprint(audio_data.encode('utf-8'))
        if not verify_result["is_match"]:
            # 声纹验证失败，返回错误
            return
    
    # 3. 语音识别 (STT)
    transcription = await audio_processor.process_audio(audio_data, mime_type)
    
    # 4. 发送转录结果
    await websocket.send_text(json.dumps({
        "type": "transcription",
        "content": transcription
    }))
    
    # 5. LLM处理
    if current_user:
        ai_response = await llm_handler.process_text_with_user(transcription, user_description)
    else:
        ai_response = await llm_handler.process_text(transcription)
    
    # 6. 发送AI回复
    await websocket.send_text(json.dumps({
        "type": "ai_response",
        "content": ai_response
    }))
    
    # 7. 语音合成 (TTS) - 可选
    if tts_processor and config.tts_enabled:
        audio_bytes = await tts_processor.text_to_speech(ai_response)
        audio_base64 = tts_processor.audio_to_base64(audio_bytes)
        
        await websocket.send_text(json.dumps({
            "type": "tts_audio",
            "content": audio_base64,
            "sample_rate": 24000
        }))
```

## 🎤 音频处理流程详解

### 1. 音频处理器 (`src/processors/audio_processor.py`)

```python
class AudioProcessor:
    def __init__(self, model_name: str = "iic/SenseVoiceSmall"):
        # 初始化SenseVoice模型
        self.model = AutoModel(
            model=model_name,
            model_revision="v2.0.4",
            device=device,
            use_vad=use_vad,
            max_segment_time=max_segment_time,
            use_itn=use_itn
        )
    
    async def process_audio(self, audio_data: str, mime_type: str) -> str:
        # 1. Base64解码
        audio_bytes = base64.b64decode(audio_data)
        
        # 2. 音频格式转换 (如果需要)
        if mime_type != "audio/wav":
            audio_bytes = self._convert_audio_format(audio_bytes, mime_type)
        
        # 3. 语音识别
        result = self.model.generate(audio_bytes)
        
        # 4. 提取文本
        text = result[0]["text"]
        
        return text
```

### 2. LLM处理器 (`src/core/llm_handler.py`)

```python
class LLMHandler:
    def __init__(self, model_name: str = "qwen3:14b"):
        # 初始化Ollama LLM
        self.llm = OllamaLLM(
            model=model_name,
            base_url="http://localhost:11434",
            temperature=0.7,
            num_predict=2048
        )
        
        # 创建提示模板
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),  # Jarvis双重角色提示
            MessagesPlaceholder(variable_name="history"),
            ("human", "{input}")
        ])
        
        # 创建带历史的可运行对象
        self.runnable_with_history = RunnableWithMessageHistory(
            self.prompt | self.llm,
            lambda session_id: InMemoryHistory(max_messages=20)
        )
    
    async def process_text(self, text: str) -> str:
        # 1. 调用LLM
        response = await self.runnable_with_history.ainvoke(
            {"input": text},
            config={"configurable": {"session_id": "default"}}
        )
        
        # 2. 处理thinking标签
        if not self.enable_thinking:
            response = self._remove_thinking_tags(response)
        
        return response
```

### 3. TTS处理器 (`src/processors/tts_processor.py`)

```python
class TTSProcessor:
    def __init__(self, api_url: str = "http://127.0.0.1:9880"):
        self.api_url = api_url
        self.session = aiohttp.ClientSession()
    
    async def text_to_speech(self, text: str) -> bytes:
        # 1. 准备请求参数
        params = {
            "text": text,
            "text_language": "zh",
            "ref_audio_path": self.ref_audio_path,
            "prompt_text": self.prompt_text,
            "prompt_language": "en",
            "temperature": 1.0,
            # 其他参数...
        }
        
        # 2. 发送TTS请求
        async with self.session.post(f"{self.api_url}/tts", json=params) as response:
            audio_data = await response.read()
        
        return audio_data
```

## 🎯 声纹识别流程

### 1. 声纹注册

```python
@app.post("/api/voiceprint/register")
async def register_voiceprint(
    user_id: str = Form(...),
    description: str = Form(""),
    audio_data: str = Form(...)
):
    # 1. 调用声纹处理器注册
    result = voiceprint_processor.register_voiceprint(
        user_id=user_id,
        audio_data=audio_data.encode('utf-8'),
        description=description
    )
    
    # 2. 保存到数据库
    voiceprint_processor._save_voiceprint_db()
    
    return result
```

### 2. 声纹验证

```python
# 在音频处理流程中
if voiceprint_verify_enabled and voiceprint_processor:
    verify_result = voiceprint_processor.verify_voiceprint(audio_data.encode('utf-8'))
    
    if not verify_result["is_match"]:
        # 验证失败，返回错误
        await websocket.send_text(json.dumps({
            "type": "error",
            "content": f"声纹验证未通过 (相似度: {verify_result['similarity']:.3f})"
        }))
        return
```

## 📊 数据流向图

```
前端WebSocket
    ↓
音频数据 (Base64)
    ↓
声纹验证 (可选)
    ↓
语音识别 (SenseVoice)
    ↓
文本转录结果
    ↓
LLM处理 (Ollama qwen3:14b)
    ↓
AI回复文本
    ↓
语音合成 (GPT-SoVITS) - 可选
    ↓
音频数据 (Base64)
    ↓
前端播放
```

## 🔧 配置管理

### 环境变量配置

```bash
# .env 文件示例
MYVOICE_APP_NAME=MyVoice
MYVOICE_PORT=8000
MYVOICE_OLLAMA_URL=http://localhost:11434
MYVOICE_OLLAMA_MODEL=qwen3:14b
MYVOICE_SENSEVOICE_MODEL=iic/SenseVoiceSmall
MYVOICE_GPTSOVITS_API_URL=http://127.0.0.1:9880
MYVOICE_TTS_ENABLED=true
MYVOICE_LOG_LEVEL=INFO
```

### 配置优先级

1. **环境变量** (最高优先级)
2. **.env文件**
3. **默认值** (最低优先级)

## 🚨 错误处理机制

### 1. 组件初始化错误

```python
# 优雅降级：如果某个组件初始化失败，应用仍可运行
try:
    from src.processors.tts_processor import TTSProcessor
    TTS_AVAILABLE = True
except ImportError as e:
    logger.warning(f"TTS处理器不可用: {e}")
    TTSProcessor = None
    TTS_AVAILABLE = False
```

### 2. 运行时错误处理

```python
async def handle_audio_message(websocket: WebSocket, message: Dict):
    try:
        # 处理逻辑
        pass
    except asyncio.TimeoutError:
        await websocket.send_text(json.dumps({
            "type": "error",
            "content": "处理超时，请重试"
        }))
    except Exception as e:
        logger.error(f"处理错误: {e}")
        await websocket.send_text(json.dumps({
            "type": "error",
            "content": f"处理失败: {str(e)}"
        }))
```

## 📈 性能优化

### 1. 异步处理

- 所有I/O操作都使用异步
- WebSocket连接支持并发
- 音频处理使用异步等待

### 2. 超时控制

```python
# 根据音频大小动态设置超时
timeout_seconds = max(60, int(audio_size_mb * 10))
transcription = await asyncio.wait_for(
    audio_processor.process_audio(audio_data, mime_type),
    timeout=timeout_seconds
)
```

### 3. 内存管理

- 对话历史限制大小
- 音频数据及时释放
- 模型单例模式

## 🔍 监控和日志

### 日志级别

```python
# 配置日志
logging.basicConfig(
    level=getattr(logging, config.log_level.upper()),
    format=config.log_format
)
```

### 健康检查

```python
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "message": "MyVoice服务正常运行",
        "components": {
            "stt": "available",
            "llm": "available",
            "tts": "available" if TTS_AVAILABLE else "unavailable",
            "voiceprint": "available" if VOICEPRINT_AVAILABLE else "unavailable"
        }
    }
```

## 🎯 总结

MyVoice项目采用了现代化的异步架构，通过以下特点实现了高效的实时语音助手功能：

1. **模块化设计**: 各功能组件独立，支持优雅降级
2. **异步处理**: 全异步架构，支持高并发
3. **实时通信**: WebSocket实现低延迟双向通信
4. **智能集成**: 集成多种AI模型，提供完整语音交互体验
5. **配置灵活**: 支持环境变量和配置文件
6. **错误处理**: 完善的错误处理和恢复机制

这种架构设计使得MyVoice能够稳定地处理实时语音交互，同时保持良好的可扩展性和维护性。 