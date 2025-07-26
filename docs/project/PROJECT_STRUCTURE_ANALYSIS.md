# MyVoice项目结构分析与工程化整理方案

## 📊 当前项目分析

### 1. 启动方式差异分析

#### `uv run python start.py` vs `uv run python main.py`

**`start.py` - 智能启动脚本**
- ✅ **预检查功能**：检查Python版本、依赖安装、Ollama服务状态
- ✅ **自动修复**：自动安装缺失依赖、创建.env文件
- ✅ **用户友好**：提供详细的错误信息和解决建议
- ✅ **安全启动**：验证环境后再启动应用
- ✅ **交互式配置**：询问用户是否安装TTS依赖

**`main.py` - 直接启动**
- ⚠️ **无预检查**：直接启动，可能因环境问题失败
- ⚠️ **无自动修复**：需要手动解决依赖问题
- ⚠️ **适合开发**：开发时快速启动，无需检查

**推荐使用**：`uv run python start.py`（生产环境）

### 2. 依赖模型分析

#### 当前使用的模型

| 模型类型 | 模型名称 | 当前位置 | 大小 | 状态 |
|---------|---------|---------|------|------|
| **LLM模型** | qwen3:14b | Ollama服务 | ~8GB | ✅ 已集成 |
| **STT模型** | iic/SenseVoiceSmall | HuggingFace | ~1GB | ✅ 自动下载 |
| **TTS模型** | GPT-SoVITS | 外部服务 | ~2GB | ⚠️ 需单独部署 |
| **声纹模型** | speechbrain/spkrec-ecapa-voxceleb | pretrained_models/ | ~85MB | ✅ 已集成 |
| **VAD模型** | Silero VAD | 自动下载 | ~10MB | ✅ 自动下载 |

#### 模型存储建议

**✅ 可以放在项目目录的模型**：
- `pretrained_models/spkrec-ecapa-voxceleb/` - 声纹识别模型（已存在）
- `models/silero_vad/` - VAD模型（建议添加）
- `models/sensevoice/` - STT模型缓存（建议添加）

**❌ 不建议放在项目目录的模型**：
- `qwen3:14b` - 太大（8GB），建议使用Ollama管理
- `GPT-SoVITS` - 需要独立服务，建议外部部署

## 🏗️ 工程化整理方案

### 1. 目录结构重组

```
myvoice/
├── 📁 src/                          # 源代码目录
│   ├── 📁 core/                     # 核心模块
│   │   ├── __init__.py
│   │   ├── config.py               # 配置管理
│   │   ├── llm_handler.py          # LLM处理器
│   │   └── websocket_manager.py    # WebSocket管理
│   ├── 📁 processors/              # 处理器模块
│   │   ├── __init__.py
│   │   ├── audio_processor.py      # 音频处理
│   │   ├── tts_processor.py        # TTS处理器
│   │   ├── voiceprint_processor.py # 声纹处理器
│   │   └── vad_processor.py        # VAD处理器
│   ├── 📁 api/                     # API模块
│   │   ├── __init__.py
│   │   ├── routes.py               # 路由定义
│   │   └── middleware.py           # 中间件
│   └── 📁 utils/                   # 工具模块
│       ├── __init__.py
│       ├── logger.py               # 日志工具
│       └── helpers.py              # 辅助函数
├── 📁 models/                      # 模型目录
│   ├── 📁 voiceprint/              # 声纹模型
│   │   └── spkrec-ecapa-voxceleb/
│   ├── 📁 vad/                     # VAD模型
│   │   └── silero_vad/
│   └── 📁 stt/                     # STT模型缓存
│       └── sensevoice/
├── 📁 data/                        # 数据目录
│   ├── voiceprint_db.json          # 声纹数据库
│   ├── audio_cache/                # 音频缓存
│   └── logs/                       # 日志文件
├── 📁 scripts/                     # 脚本目录
│   ├── start.py                    # 启动脚本
│   ├── install_tts.py              # TTS安装脚本
│   └── setup.py                    # 环境设置脚本
├── 📁 docs/                        # 文档目录
│   ├── README.md                   # 主文档
│   ├── API.md                      # API文档
│   ├── SETUP.md                    # 安装指南
│   └── USAGE.md                    # 使用指南
├── 📁 tests/                       # 测试目录
│   ├── __init__.py
│   ├── test_llm.py
│   ├── test_voiceprint.py
│   └── test_tts.py
├── 📁 examples/                    # 示例目录
│   ├── voiceprint_http_example.html
│   └── websocket_example.html
├── main.py                         # 主入口文件
├── pyproject.toml                  # 项目配置
├── uv.lock                         # 依赖锁定
├── .env.example                    # 环境变量示例
├── .gitignore                      # Git忽略文件
└── README.md                       # 项目说明
```

### 2. 文件分类整理

#### 🔧 核心文件（保留）
- `main.py` - 主入口
- `config.py` - 配置管理
- `llm_handler.py` - LLM处理
- `websocket_manager.py` - WebSocket管理

#### 🎯 处理器文件（移动到src/processors/）
- `audio_processor.py` → `src/processors/audio_processor.py`
- `tts_processor.py` → `src/processors/tts_processor.py`
- `voiceprint_processor.py` → `src/processors/voiceprint_processor.py`
- `voiceprint_processor_improved.py` → `src/processors/voiceprint_processor_improved.py`
- `vad_processor.py` → `src/processors/vad_processor.py`

#### 📜 脚本文件（移动到scripts/）
- `start.py` → `scripts/start.py`
- `install_tts.py` → `scripts/install_tts.py`
- `create_voice.py` → `scripts/create_voice.py`
- `select_voice.py` → `scripts/select_voice.py`
- `run_chattts.py` → `scripts/run_chattts.py`
- `run_sensevoice.py` → `scripts/run_sensevoice.py`
- `demo_vad.py` → `scripts/demo_vad.py`
- `diagnose.py` → `scripts/diagnose.py`
- `quick_fix.py` → `scripts/quick_fix.py`

#### 📚 文档文件（移动到docs/）
- `README.md` → `docs/README.md`
- `VOICEPRINT_*.md` → `docs/voiceprint/`
- `VAD_*.md` → `docs/vad/`
- `GPT-SOVITS_*.md` → `docs/tts/`
- `JARVIS_DUAL_ROLE_GUIDE.md` → `docs/features/`
- `MIGRATION_*.md` → `docs/migration/`
- `TIMEOUT_*.md` → `docs/troubleshooting/`
- `THINKING_*.md` → `docs/features/`

#### 🗂️ 数据文件（移动到data/）
- `voiceprint_db.json` → `data/voiceprint_db.json`
- `debug_audio/` → `data/debug_audio/`

#### 🎨 示例文件（移动到examples/）
- `voiceprint_http_example.html` → `examples/voiceprint_http_example.html`

#### 🧪 测试文件（移动到tests/）
- 创建测试文件结构

### 3. 模型管理优化

#### 当前模型状态
```
pretrained_models/
└── spkrec-ecapa-voxceleb/
    ├── classifier.ckpt (5.3MB)
    ├── embedding_model.ckpt (79MB)
    ├── hyperparams.yaml (1.9KB)
    ├── label_encoder.ckpt (126KB)
    └── mean_var_norm_emb.ckpt (1.9KB)
```

#### 建议的模型目录结构
```
models/
├── voiceprint/
│   └── spkrec-ecapa-voxceleb/      # 声纹识别模型
├── vad/
│   └── silero_vad/                 # VAD模型缓存
├── stt/
│   └── sensevoice/                 # STT模型缓存
└── tts/
    └── gptsovits/                  # TTS模型缓存（可选）
```

### 4. 配置文件优化

#### 环境变量分类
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

# 路径配置
MYVOICE_MODELS_DIR=models/
MYVOICE_DATA_DIR=data/
MYVOICE_LOGS_DIR=data/logs/
```

### 5. 依赖管理优化

#### pyproject.toml 结构优化
```toml
[project]
name = "myvoice"
version = "0.1.0"
description = "智能语音助手系统"
authors = [{name = "Your Name", email = "your.email@example.com"}]
dependencies = [
    "fastapi>=0.104.0",
    "uvicorn[standard]>=0.24.0",
    "langchain-ollama>=0.1.0",
    "funasr>=0.10.0",
    "torch>=2.0.0",
    "torchaudio>=2.0.0",
    "soundfile>=0.12.0",
    "librosa>=0.10.0",
    "speechbrain>=0.5.0",
    "httpx>=0.25.0",
    "aiohttp>=3.9.0",
    "pydantic>=2.5.0",
    "pydantic-settings>=2.1.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.4.0",
    "pytest-asyncio>=0.21.0",
    "black>=23.0.0",
    "isort>=5.12.0",
    "flake8>=6.0.0",
]

[project.scripts]
myvoice = "main:main"
myvoice-start = "scripts.start:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.black]
line-length = 88
target-version = ['py310']

[tool.isort]
profile = "black"
multi_line_output = 3
```

## 🚀 实施计划

### 阶段1：基础重组（1-2天）
1. 创建新的目录结构
2. 移动核心文件到src/
3. 移动脚本文件到scripts/
4. 移动文档文件到docs/

### 阶段2：模型优化（1天）
1. 创建models/目录
2. 移动声纹模型到models/voiceprint/
3. 配置模型路径

### 阶段3：配置优化（1天）
1. 更新配置文件路径
2. 优化环境变量
3. 更新pyproject.toml

### 阶段4：测试验证（1天）
1. 创建测试文件
2. 验证所有功能正常
3. 更新文档

## 📋 迁移检查清单

- [ ] 创建新的目录结构
- [ ] 移动所有文件到对应目录
- [ ] 更新所有import路径
- [ ] 更新配置文件中的路径
- [ ] 更新模型加载路径
- [ ] 创建新的README.md
- [ ] 更新启动脚本路径
- [ ] 测试所有功能
- [ ] 更新文档链接
- [ ] 清理旧文件

## 🎯 预期收益

1. **更好的可维护性**：清晰的目录结构
2. **更容易扩展**：模块化的代码组织
3. **更好的测试**：独立的测试目录
4. **更清晰的文档**：分类整理的文档
5. **更专业的项目**：符合Python项目标准
6. **更容易部署**：清晰的依赖管理 