# MyVoice - 智能语音助手

基于LangChain的实时语音助手应用，集成WebSocket、STT（语音转文字）和本地Ollama大模型。

## 功能特性

- 🎤 **高效语音识别**：使用阿里巴巴SenseVoice模型
- 🔊 **智能语音合成**：集成GPT-SoVITS API服务，将AI回复转换为自然语音
- 🎯 **VAD语音检测**：基于Silero-VAD的智能语音活动检测，支持自动开始/停止录音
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
# 确保已安装 httpx
uv add httpx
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
cp env.example .env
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

# GPT-SoVITS语音合成配置
MYVOICE_GPTSOVITS_API_URL=http://127.0.0.1:9880
MYVOICE_GPTSOVITS_REF_AUDIO_PATH=/Volumes/WD_DISK/data/code/github/GPT-SoVITS/output/slicer_opt/jarvis.wav_0000018560_0000302400.wav
MYVOICE_GPTSOVITS_PROMPT_TEXT=Allow me to introduce myself. I am Jarvis, a virtual artificial intelligence, and I'm here to assist you with a variety of tasks as best I can.
MYVOICE_GPTSOVITS_PROMPT_LANG=en
MYVOICE_GPTSOVITS_TEXT_LANG=zh
MYVOICE_GPTSOVITS_TEMPERATURE=1.0
MYVOICE_GPTSOVITS_TOP_P=1.0
MYVOICE_GPTSOVITS_TOP_K=5
MYVOICE_TTS_ENABLED=true
```

### 4. 启动GPT-SoVITS服务

确保GPT-SoVITS服务已启动并运行在配置的地址上：
```bash
# 检查GPT-SoVITS服务状态
curl http://127.0.0.1:9880/health
```

如果服务未启动，请按照GPT-SoVITS官方文档启动服务。

### 5. 启动应用

```bash
# 直接运行
python main.py

# 或者使用启动脚本
python start.py
```

### 6. 访问应用

打开浏览器访问：`http://localhost:8000`

## 使用指南

### Web界面使用

#### 手动录音模式
1. 打开应用后，点击"开始录音"按钮
2. 对着麦克风说话
3. 点击"停止录音"按钮结束录音
4. 系统会自动：
   - 将音频转换为文字（显示在转录区域）
   - 将文字发送给AI模型进行分析
   - 显示AI的回复
   - 自动播放AI回复的语音（如果启用TTS）

#### VAD自动录音模式
1. 点击"启用VAD"按钮启动语音活动检测
2. 系统会自动监听麦克风
3. 当检测到语音时，自动开始录音
4. 当检测到静音时，自动停止录音并处理
5. 无需手动点击开始/停止按钮，更加智能便捷

**VAD模式优势**：
- 🎯 自动检测语音开始和结束
- ⚡ 无需手动操作，更加流畅
- 🎤 支持连续对话，提升用户体验
- 🔧 可调节灵敏度参数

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
| `MYVOICE_OLLAMA_TEMPERATURE` | 0.7 | 温度参数 |
| `MYVOICE_OLLAMA_MAX_TOKENS` | 2048 | 最大生成token数 |
| `MYVOICE_OLLAMA_TIMEOUT` | 60 | 请求超时时间(秒) |
| `MYVOICE_OLLAMA_ENABLE_THINKING` | false | 是否启用thinking功能 |
| `MYVOICE_VAD_ENABLED` | false | 是否启用VAD功能 |
| `MYVOICE_VAD_THRESHOLD` | 0.5 | VAD阈值(0-1) |
| `MYVOICE_VAD_MIN_SPEECH_DURATION_MS` | 250 | 最小语音持续时间(毫秒) |
| `MYVOICE_VAD_MAX_SPEECH_DURATION_S` | 30.0 | 最大语音持续时间(秒) |
| `MYVOICE_VAD_MIN_SILENCE_DURATION_MS` | 100 | 最小静音持续时间(毫秒) |
| `MYVOICE_SENSEVOICE_MODEL` | iic/SenseVoiceSmall | SenseVoice模型名称 |
| `MYVOICE_SENSEVOICE_LANGUAGE` | auto | 语音识别语言(auto/zh/en/yue/ja/ko) |
| `MYVOICE_SENSEVOICE_USE_VAD` | true | 是否使用语音活动检测 |
| `MYVOICE_GPTSOVITS_API_URL` | http://127.0.0.1:9880 | GPT-SoVITS API服务地址 |
| `MYVOICE_GPTSOVITS_REF_AUDIO_PATH` | /Volumes/WD_DISK/data/code/github/GPT-SoVITS/is.wav_0000018560_0000302400.wav | 参考音频路径 |
| `MYVOICE_GPTSOVITS_PROMPT_TEXT` | Allow me to introduce myself... | 提示文本 |
| `MYVOICE_GPTSOVITS_PROMPT_LANG` | en | 提示文本语言 |
| `MYVOICE_GPTSOVITS_TEXT_LANG` | zh | 合成文本语言 |
| `MYVOICE_GPTSOVITS_TEMPERATURE` | 1.0 | GPT-SoVITS温度参数 |
| `MYVOICE_GPTSOVITS_TOP_P` | 1.0 | GPT-SoVITS Top P参数 |
| `MYVOICE_GPTSOVITS_TOP_K` | 5 | GPT-SoVITS Top K参数 |
| `MYVOICE_GPTSOVITS_TIMEOUT` | 120.0 | TTS请求超时时间(秒) |
| `MYVOICE_GPTSOVITS_MAX_RETRIES` | 3 | TTS请求最大重试次数 |
| `MYVOICE_GPTSOVITS_RETRY_DELAY` | 2.0 | TTS重试延迟时间(秒) |
| `MYVOICE_TTS_ENABLED` | true | 是否启用TTS语音合成 |
| `MYVOICE_MEMORY_WINDOW` | 10 | 对话记忆窗口大小 |

### SenseVoice模型选择

| 模型 | 大小 | 支持语言 | 特性 | 推荐用途 |
|------|------|----------|------|----------|
| iic/SenseVoiceSmall | ~220M | 中文、英文、日文、韩文、粤语 | 低延迟、情感识别、事件检测 | 实时应用、快速响应 |
| iic/SenseVoiceLarge | ~1.2G | 50+种语言 | 高精度、更多语言支持 | 高精度转录、多语言场景 |

### GPT-SoVITS语音合成特性

| 特性 | 说明 | 可配置参数 |
|------|------|-----------|
| 声音克隆 | 基于参考音频进行高质量声音克隆 | ref_audio_path, prompt_text |
| 多语言支持 | 支持中文、英文、日文、韩文等多种语言 | text_lang, prompt_lang |
| 高质量合成 | 基于GPT和SoVITS的高质量语音合成 | temperature, top_p, top_k |
| 实时推理 | 支持实时语音合成和流式处理 | streaming_mode, parallel_infer |

**配置说明**：
- `ref_audio_path`: 参考音频文件路径，用于声音克隆
- `prompt_text`: 提示文本，用于定义说话人的语音特征
- `text_lang`: 合成文本的语言
- `prompt_lang`: 提示文本的语言


## 开发指南

### 项目结构

```
myvoice/
├── main.py                  # 主应用服务器
├── config.py                # 配置管理
├── audio_processor.py       # 音频处理器
├── tts_processor.py         # GPT-SoVITS TTS处理器
├── llm_handler.py           # LLM处理器
├── websocket_manager.py     # WebSocket管理器
├── start.py                 # 启动脚本
├── deploy.sh                # 部署脚本
├── pyproject.toml           # 项目配置
├── README.md               # 文档
└── env.example             # 环境变量示例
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
# 运行单元测试
uv run pytest

# 测试GPT-SoVITS集成
python test_gptsovits.py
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

5. **TTS转换超时问题**
   - 增加超时时间：`MYVOICE_GPTSOVITS_TIMEOUT=180.0`
   - 增加重试次数：`MYVOICE_GPTSOVITS_MAX_RETRIES=5`
   - 检查GPT-SoVITS服务状态：`curl http://127.0.0.1:9880/`
   - 确保参考音频文件存在且可访问
   - 对于长文本，考虑分段处理

6. **Ollama Thinking功能问题**
   - 禁用thinking功能：`MYVOICE_OLLAMA_ENABLE_THINKING=false`
   - 检查模型配置：某些模型可能默认启用thinking
   - 如果仍有thinking标记，尝试重新加载模型：`ollama pull qwen3:14b`
   - 检查Ollama版本：确保使用最新版本

7. **VAD功能问题**
   - 启用VAD功能：`MYVOICE_VAD_ENABLED=true`
   - 调整VAD阈值：`MYVOICE_VAD_THRESHOLD=0.5`（0-1之间，值越小越敏感）
   - 调整静音检测时间：`MYVOICE_VAD_MIN_SILENCE_DURATION_MS=100`
   - 检查PyTorch依赖：确保已安装PyTorch和torchaudio
   - 测试VAD功能：运行`python test_vad.py`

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
