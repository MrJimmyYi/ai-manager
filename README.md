# MyVoice - 智能语音助手

基于LangChain的实时语音助手应用，集成WebSocket、STT（语音转文字）和本地Ollama大模型。

## 功能特性

- 🎤 **实时语音识别**：使用OpenAI Whisper进行高质量语音转文字
- 🤖 **本地大模型**：集成Ollama :14b模型进行智能对话
- 🌐 **WebSocket实时通信**：支持实时音频流处理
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

安装项目依赖：
```bash
uv sync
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

# Whisper模型配置
MYVOICE_WHISPER_MODEL=base
MYVOICE_WHISPER_LANGUAGE=zh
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
| `MYVOICE_OLLAMA_MODEL` | :14b | Ollama模型名称 |
| `MYVOICE_WHISPER_MODEL` | base | Whisper模型大小 |
| `MYVOICE_WHISPER_LANGUAGE` | zh | 语音识别语言 |
| `MYVOICE_MEMORY_WINDOW` | 10 | 对话记忆窗口大小 |

### Whisper模型选择

| 模型 | 参数量 | 内存使用 | 速度 | 质量 |
|------|--------|----------|------|------|
| tiny | 39M | ~1GB | 最快 | 较低 |
| base | 74M | ~1GB | 快 | 中等 |
| small | 244M | ~2GB | 中等 | 较好 |
| medium | 769M | ~5GB | 较慢 | 好 |
| large | 1550M | ~10GB | 最慢 | 最好 |

## 开发指南

### 项目结构

```
myvoice/
├── main.py                  # 主应用服务器
├── config.py                # 配置管理
├── audio_processor.py       # 音频处理器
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

3. **Whisper模型加载失败**
   - 检查网络连接（首次使用会下载模型）
   - 确保有足够的磁盘空间
   - 尝试使用较小的模型（如tiny或base）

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

**注意**：首次运行时，Whisper会自动下载模型文件，可能需要较长时间。建议在良好的网络环境下进行初始化。
