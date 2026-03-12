# 🎤 MyVoice - 智能语音助手系统

一个基于Python的智能语音助手系统，集成了语音识别、自然语言处理、语音合成和声纹识别等功能，提供类似《钢铁侠》中Jarvis的智能管家体验。

## 演示

https://github.com/user-attachments/assets/9da74a86-8dfa-410d-a414-ec60b202beaf


## ✨ 核心特性

### 🎭 Jarvis管家模式
- **智能对话**：基于Ollama qwen3:14b大语言模型
- **优雅服务**：专业的管家式交互体验
- **个性化**：记住用户偏好和习惯
- **主动服务**：提供建议和提醒

### 📚 英语老师模式
- **口语练习**：专业的英语口语指导
- **发音纠正**：温和地纠正发音和语法
- **情境对话**：创造真实的英语对话场景
- **智能切换**：根据语言自动切换角色

### 🎯 语音处理
- **语音识别**：基于SenseVoice的高精度STT
- **语音合成**：基于GPT-SoVITS的自然TTS
- **声纹识别**：基于SpeechBrain的声纹验证
- **语音活动检测**：基于Silero VAD的智能VAD

## 🚀 快速开始

### 环境要求
- Python 3.10+
- 8GB+ 内存
- 10GB+ 磁盘空间

### 安装步骤

1. **克隆项目**
```bash
git clone <repository-url>
cd myvoice
```

2. **安装依赖**
```bash
# 安装uv包管理器（如果未安装）
curl -LsSf https://astral.sh/uv/install.sh | sh

# 安装项目依赖
uv sync
```

3. **配置环境**
```bash
# 复制环境变量文件
cp .env.example .env

# 编辑配置文件
vim .env
```

4. **启动Ollama服务**
```bash
# 安装Ollama（如果未安装）
curl -fsSL https://ollama.ai/install.sh | sh

# 启动Ollama服务
ollama serve

# 下载模型（新终端）
ollama pull qwen3:14b
```

5. **启动应用**
```bash
# 智能启动（推荐）
uv run python scripts/start.py

# 或直接启动
uv run python main.py
```

## 📁 项目结构

```
myvoice/
├── 📁 src/                          # 源代码目录
│   ├── 📁 core/                     # 核心模块
│   │   ├── config.py               # 配置管理
│   │   ├── llm_handler.py          # LLM处理器
│   │   └── websocket_manager.py    # WebSocket管理
│   ├── 📁 processors/              # 处理器模块
│   │   ├── audio_processor.py      # 音频处理
│   │   ├── tts_processor.py        # TTS处理器
│   │   ├── voiceprint_processor.py # 声纹处理器
│   │   └── vad_processor.py        # VAD处理器
│   └── 📁 utils/                   # 工具模块
├── 📁 models/                      # 模型目录
│   └── 📁 voiceprint/              # 声纹模型
├── 📁 data/                        # 数据目录
│   ├── voiceprint_db.json          # 声纹数据库
│   └── logs/                       # 日志文件
├── 📁 scripts/                     # 脚本目录
│   ├── start.py                    # 启动脚本
│   └── install_tts.py              # TTS安装脚本
├── 📁 docs/                        # 文档目录
│   ├── voiceprint/                 # 声纹相关文档
│   ├── tts/                        # TTS相关文档
│   └── features/                   # 功能文档
├── 📁 examples/                    # 示例目录
└── main.py                         # 主入口文件
```

## 🎮 使用方式

### Web界面
访问 `http://localhost:8000` 使用Web界面

### WebSocket API
```javascript
// 连接WebSocket
const ws = new WebSocket('ws://localhost:8000/ws');

// 发送音频数据
ws.send(JSON.stringify({
    type: 'audio',
    data: audioBase64
}));
```

### HTTP API
```bash
# 声纹注册
curl -X POST http://localhost:8000/api/voiceprint/register \
  -F "user_id=user123" \
  -F "audio_data=<base64_audio>"

# 声纹验证
curl -X POST http://localhost:8000/api/voiceprint/verify \
  -F "audio_data=<base64_audio>"
```

## 🔧 配置说明

### 环境变量
```bash
# 应用配置
MYVOICE_APP_NAME=MyVoice
MYVOICE_PORT=8000
MYVOICE_LOG_LEVEL=INFO

# 模型配置
MYVOICE_OLLAMA_URL=http://localhost:11434
MYVOICE_OLLAMA_MODEL=qwen3:14b
MYVOICE_SENSEVOICE_MODEL=iic/SenseVoiceSmall
MYVOICE_GPTSOVITS_API_URL=http://127.0.0.1:9880
```

### 模型路径
- **声纹模型**：`models/voiceprint/spkrec-ecapa-voxceleb/`
- **VAD模型**：自动下载到缓存
- **STT模型**：自动从HuggingFace下载
- **LLM模型**：通过Ollama管理

## 📚 详细文档

- [📖 文档中心](docs/README.md) - 完整的文档索引
- [🎯 声纹识别指南](docs/voiceprint/) - 声纹识别相关文档
- [🔊 TTS配置指南](docs/tts/) - 语音合成相关文档
- [🎤 VAD功能指南](docs/vad/) - 语音活动检测相关文档
- [🎭 功能特性指南](docs/features/) - 核心功能特性文档
- [🔧 故障排除](docs/troubleshooting/) - 常见问题解决方案

## 🛠️ 开发指南

### 添加新功能
1. 在 `src/processors/` 中创建新的处理器
2. 在 `src/core/config.py` 中添加配置
3. 在 `main.py` 中集成新功能
4. 添加相应的测试和文档

### 运行测试
```bash
# 安装开发依赖
uv add --dev pytest pytest-asyncio

# 运行测试
uv run pytest tests/
```

### 代码格式化
```bash
# 安装格式化工具
uv add --dev black isort

# 格式化代码
uv run black src/
uv run isort src/
```

## 🤝 贡献指南

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情

## 🙏 致谢

- [Ollama](https://ollama.ai/) - 本地大语言模型服务
- [SenseVoice](https://github.com/alibaba-damo-academy/FunAudioLLM) - 语音识别
- [GPT-SoVITS](https://github.com/RVC-Boss/GPT-SoVITS) - 语音合成
- [SpeechBrain](https://speechbrain.github.io/) - 声纹识别
- [Silero VAD](https://github.com/snakers4/silero-vad) - 语音活动检测

---

**MyVoice** - 让AI成为你的智能管家 🎭📚
