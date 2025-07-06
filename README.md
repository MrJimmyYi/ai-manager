# MyVoice - 智能语音助手

基于LangChain的实时语音助手应用，集成WebSocket、STT（语音转文字）和本地Ollama大模型。

## 功能特性

- 🎤 **高效语音识别**：使用阿里巴巴SenseVoice模型
- 🔊 **智能语音合成**：集成ChatTTS模型，将AI回复转换为自然语音
- 🌍 **多语言支持**：支持中文、英文、日文、韩文、粤语等多种语言
- 🎭 **情感识别**：内置语音情感识别和音频事件检测功能
- 🤖 **本地大模型**：集成Ollama qwen3:14b模型进行智能对话
- 🌐 **WebSocket实时通信**：支持实时音频流处理和状态反馈
- 💾 **对话记忆**：智能对话上下文管理
- 🎯 **易于部署**：使用uv包管理器，一键安装依赖

## 系统要求

- Python 3.10+
- uv包管理器
- Ollama（本地运行）
- 支持音频输入的设备（麦克风）

## 快速开始

### 1. 安装依赖

确保已安装uv包管理器：
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

安装核心依赖：
```bash
uv sync
```

安装TTS依赖（可选，用于语音合成功能）：
```bash
python install_tts.py
```

### 2. 安装和配置Ollama

#### 安装Ollama
```bash
# macOS
brew install ollama

# Linux
curl -fsSL https://ollama.com/install.sh | sh

# Windows (使用WSL)
curl -fsSL https://ollama.com/install.sh | sh
```

#### 启动Ollama服务
```bash
ollama serve
```

#### 下载qwen3:14b模型
```bash
ollama pull qwen3:14b
```

### 3. 配置环境变量

创建`.env`文件：
```bash
cp .env.example .env
```

根据需要修改配置：
```env
# 应用基础配置
MYVOICE_APP_NAME=MyVoice
MYVOICE_PORT=8000

# Ollama模型配置
MYVOICE_OLLAMA_URL=http://localhost:11434
MYVOICE_OLLAMA_MODEL=qwen3:14b

# SenseVoice模型配置
MYVOICE_SENSEVOICE_MODEL=iic/SenseVoiceSmall
MYVOICE_SENSEVOICE_LANGUAGE=auto

# ChatTTS语音合成配置
MYVOICE_CHATTTS_TEMPERATURE=0.3
MYVOICE_CHATTTS_TOP_P=0.7
MYVOICE_CHATTTS_TOP_K=20
MYVOICE_TTS_ENABLED=true
```

### 4. 启动应用

```bash
# 直接运行
python main.py

# 或者使用启动脚本
python start.py
```

### 5. 访问应用

打开浏览器访问：`http://localhost:8000`

## 使用指南

### Web界面使用

1. 打开应用后，点击"开始录音"按钮
2. 对着麦克风说话
3. 点击"停止录音"按钮结束录音
4. 系统会自动：
   - 将音频转换为文字（显示在转录区域）
   - 将文字发送给AI模型进行分析
   - 显示AI的回复
   - 自动播放AI回复的语音（如果启用TTS）

### API接口

#### WebSocket连接
```javascript
const ws = new WebSocket('ws://localhost:8000/ws');

// 发送音频数据
ws.send(JSON.stringify({
    type: 'audio',
    data: base64AudioData
}));

// 接收响应
ws.onmessage = function(event) {
    const data = JSON.parse(event.data);
    if (data.type === 'transcription') {
        console.log('转录结果:', data.content);
    } else if (data.type === 'ai_response') {
        console.log('AI回复:', data.content);
    } else if (data.type === 'tts_audio') {
        console.log('TTS音频:', data.content);
        // data.content 是Base64编码的音频数据
        // data.sample_rate 是音频采样率
    }
};
```

#### 健康检查
```bash
curl http://localhost:8000/health
```

## 配置说明

### 环境变量

所有配置都可以通过环境变量进行设置，变量名以`MYVOICE_`开头：

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `MYVOICE_PORT` | 8000 | 服务器端口 |
| `MYVOICE_OLLAMA_URL` | http://localhost:11434 | Ollama服务地址 |
| `MYVOICE_OLLAMA_MODEL` | qwen3:14b | Ollama模型名称 |
| `MYVOICE_SENSEVOICE_MODEL` | iic/SenseVoiceSmall | SenseVoice模型名称 |
| `MYVOICE_SENSEVOICE_LANGUAGE` | auto | 语音识别语言(auto/zh/en/yue/ja/ko) |
| `MYVOICE_SENSEVOICE_USE_VAD` | true | 是否使用语音活动检测 |
| `MYVOICE_CHATTTS_TEMPERATURE` | 0.3 | ChatTTS温度参数(0.0-1.0) |
| `MYVOICE_CHATTTS_TOP_P` | 0.7 | ChatTTS Top P参数(0.0-1.0) |
| `MYVOICE_CHATTTS_TOP_K` | 20 | ChatTTS Top K参数 |
| `MYVOICE_TTS_ENABLED` | true | 是否启用TTS语音合成 |
| `MYVOICE_MEMORY_WINDOW` | 10 | 对话记忆窗口大小 |

### SenseVoice模型选择

| 模型 | 大小 | 支持语言 | 特性 | 推荐用途 |
|------|------|----------|------|----------|
| iic/SenseVoiceSmall | ~220M | 中文、英文、日文、韩文、粤语 | 低延迟、情感识别、事件检测 | 实时应用、快速响应 |
| iic/SenseVoiceLarge | ~1.2G | 50+种语言 | 高精度、更多语言支持 | 高精度转录、多语言场景 |

### ChatTTS语音合成特性

| 特性 | 说明 | 可配置参数 |
|------|------|-----------|
| 对话优化 | 专为对话场景设计，支持自然的语音节奏 | temperature, top_p, top_k |
| 多说话人 | 支持随机生成多种音色的说话人 | speaker_idx |
| 韵律控制 | 支持笑声、停顿等韵律特征控制 | 内置标签控制 |
| 双语支持 | 支持中文和英文语音合成 | 自动语言检测 |

**说话人选择**：
- 中文女、中文男
- 英文女、英文男  
- 日文女、韩文女


## 开发指南

### 项目结构

```
myvoice/
├── main.py                  # 主应用服务器
├── config.py                # 配置管理
├── audio_processor.py       # 音频处理器
├── tts_processor.py         # TTS语音合成处理器
├── llm_handler.py           # LLM处理器
├── websocket_manager.py     # WebSocket管理器
├── start.py                 # 启动脚本
├── deploy.sh                # 部署脚本
├── pyproject.toml           # 项目配置
├── README.md               # 文档
└── .env.example            # 环境变量示例
```

### 开发环境设置

```bash
# 安装开发依赖
uv sync --dev

# 运行代码格式化
uv run black *.py

# 运行代码检查
uv run flake8 *.py

# 运行类型检查
uv run mypy *.py
```

### 运行测试

```bash
uv run pytest
```


### 手动升级

1. **更新依赖**：
```bash
uv sync
```

2. **配置**：
```
MYVOICE_SENSEVOICE_MODEL=iic/SenseVoiceSmall
MYVOICE_SENSEVOICE_LANGUAGE=auto
```

3. **首次运行**：
启动时会自动下载SenseVoice模型（约220MB），请确保网络连接正常。

### 升级后的变化

- ✅ **更快的识别速度**：处理速度提升15倍
- ✅ **更好的中文支持**：专门优化的中文识别能力
- ✅ **自动语言检测**：无需手动指定语言
- ✅ **新增功能**：情感识别和音频事件检测
- ✅ **更低的延迟**：非自回归架构带来更快响应

## 故障排除

### 常见问题

1. **Ollama连接失败**
   - 确保Ollama服务正在运行：`ollama serve`
   - 检查模型是否已下载：`ollama list`
   - 验证服务地址：`curl http://localhost:11434/api/tags`

2. **音频录制问题**
   - 检查浏览器是否允许麦克风权限
   - 确保音频设备正常工作
   - 使用HTTPS或localhost来避免浏览器安全限制

3. **SenseVoice模型加载失败**
   - 检查网络连接（首次使用会下载模型）
   - 确保有足够的磁盘空间
   - 尝试使用较小的模型（如iic/SenseVoiceSmall）

4. **依赖安装问题**
   - 确保Python版本>=3.10
   - 更新uv：`curl -LsSf https://astral.sh/uv/install.sh | sh`
   - 清理缓存：`uv cache clean`

### 日志调试

启用详细日志：
```bash
export MYVOICE_LOG_LEVEL=DEBUG
uv run myvoice
```

## 贡献指南

1. Fork本项目
2. 创建功能分支：`git checkout -b feature/new-feature`
3. 提交更改：`git commit -am 'Add new feature'`
4. 推送到分支：`git push origin feature/new-feature`
5. 创建Pull Request

## 许可证

MIT License

## 技术支持

如果您遇到问题或有建议，请通过以下方式联系：

- 创建GitHub Issue
- 发送邮件至：support@myvoice.com

---

**注意**：首次运行时，SenseVoice会自动下载模型文件，可能需要较长时间。建议在良好的网络环境下进行初始化。
