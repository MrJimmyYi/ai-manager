# ChatTTS 到 GPT-SoVITS 迁移总结

本文档总结了将 MyVoice 项目从 ChatTTS 迁移到 GPT-SoVITS 的完整过程。

## 迁移概述

### 变更内容

1. **TTS 引擎替换**：从 ChatTTS 本地模型替换为 GPT-SoVITS API 服务
2. **配置系统更新**：更新配置参数以适配 GPT-SoVITS
3. **依赖管理**：移除 ChatTTS 依赖，添加 httpx 依赖
4. **文档更新**：更新 README 和配置说明

### 主要优势

- **更高质量**：GPT-SoVITS 提供更高质量的语音合成
- **声音克隆**：支持基于参考音频的声音克隆
- **多语言支持**：更好的多语言语音合成支持
- **API 架构**：更灵活的部署和扩展方式

## 文件变更清单

### 核心文件修改

1. **`tts_processor.py`** - 完全重写
   - 移除 ChatTTS 相关代码
   - 实现 GPT-SoVITS API 客户端
   - 添加 API 可用性检查
   - 支持参考音频配置

2. **`config.py`** - 配置更新
   - 移除 ChatTTS 配置项
   - 添加 GPT-SoVITS 配置项
   - 更新配置函数

3. **`main.py`** - 初始化更新
   - 更新 TTS 处理器初始化
   - 修改配置导入

4. **`pyproject.toml`** - 依赖更新
   - 移除 `chattts>=0.2.4`
   - 添加 `httpx>=0.24.0`

### 新增文件

1. **`env.example`** - 环境变量示例
   - 包含完整的 GPT-SoVITS 配置示例

2. **`test_gptsovits.py`** - 集成测试脚本
   - 测试 GPT-SoVITS API 连接
   - 验证语音合成功能

3. **`GPT-SOVITS_SETUP.md`** - 设置指南
   - 详细的 GPT-SoVITS 安装和配置说明

4. **`MIGRATION_SUMMARY.md`** - 本文档
   - 迁移过程总结

### 文档更新

1. **`README.md`** - 主要文档更新
   - 更新功能特性描述
   - 修改安装和配置说明
   - 更新环境变量配置
   - 添加 GPT-SoVITS 特性说明

## 配置参数对比

### ChatTTS 配置（已移除）

```env
MYVOICE_CHATTTS_TEMPERATURE=0.3
MYVOICE_CHATTTS_TOP_P=0.7
MYVOICE_CHATTTS_TOP_K=20
MYVOICE_CHATTTS_DEVICE=auto
MYVOICE_CHATTTS_SAMPLE_RATE=24000
MYVOICE_CHATTTS_COMPILE=false
MYVOICE_CHATTTS_VOICE_STYLE=sweet
```

### GPT-SoVITS 配置（新增）

```env
MYVOICE_GPTSOVITS_API_URL=http://127.0.0.1:9880
MYVOICE_GPTSOVITS_REF_AUDIO_PATH=/Volumes/WD_DISK/data/code/github/GPT-SoVITS/output/slicer_opt/jarvis.wav_0000018560_0000302400.wav
MYVOICE_GPTSOVITS_PROMPT_TEXT=Allow me to introduce myself. I am Jarvis...
MYVOICE_GPTSOVITS_PROMPT_LANG=en
MYVOICE_GPTSOVITS_TEXT_LANG=zh
MYVOICE_GPTSOVITS_TEMPERATURE=1.0
MYVOICE_GPTSOVITS_TOP_P=1.0
MYVOICE_GPTSOVITS_TOP_K=5
MYVOICE_GPTSOVITS_TEXT_SPLIT_METHOD=cut5
MYVOICE_GPTSOVITS_BATCH_SIZE=1
MYVOICE_GPTSOVITS_BATCH_THRESHOLD=0.75
MYVOICE_GPTSOVITS_SPLIT_BUCKET=true
MYVOICE_GPTSOVITS_SPEED_FACTOR=1.0
MYVOICE_GPTSOVITS_FRAGMENT_INTERVAL=0.3
MYVOICE_GPTSOVITS_SEED=-1
MYVOICE_GPTSOVITS_MEDIA_TYPE=wav
MYVOICE_GPTSOVITS_STREAMING_MODE=false
MYVOICE_GPTSOVITS_PARALLEL_INFER=true
MYVOICE_GPTSOVITS_REPETITION_PENALTY=1.35
MYVOICE_GPTSOVITS_SAMPLE_STEPS=32
MYVOICE_GPTSOVITS_SUPER_SAMPLING=false
```

## 使用方法

### 1. 安装依赖

```bash
# 更新依赖
uv sync

# 确保 httpx 已安装
uv add httpx
```

### 2. 配置环境

```bash
# 复制环境变量示例
cp env.example .env

# 编辑配置文件
nano .env
```

### 3. 启动 GPT-SoVITS 服务

```bash
# 确保 GPT-SoVITS 服务运行在 http://127.0.0.1:9880
# 参考 GPT-SOVITS_SETUP.md 进行设置
```

### 4. 测试集成

```bash
# 运行集成测试
python test_gptsovits.py
```

### 5. 启动应用

```bash
# 启动 MyVoice 应用
python main.py
```

## 兼容性说明

### 保持兼容的接口

- `TTSProcessor.synthesize()` - 语音合成方法
- `TTSProcessor.synthesize_sync()` - 同步语音合成
- `TTSProcessor.text_to_speech()` - 文本转语音
- `TTSProcessor.audio_to_base64()` - 音频转 Base64

### 新增功能

- `TTSProcessor.check_api_availability()` - API 可用性检查
- `TTSProcessor.set_ref_audio()` - 设置参考音频
- `TTSProcessor.set_prompt()` - 设置提示文本
- `TTSProcessor.set_text_lang()` - 设置文本语言

## 故障排除

### 常见问题

1. **API 连接失败**
   - 检查 GPT-SoVITS 服务是否启动
   - 确认端口 9880 可访问
   - 检查防火墙设置

2. **参考音频文件不存在**
   - 确认文件路径正确
   - 使用绝对路径
   - 检查文件权限

3. **配置错误**
   - 确保 `.env` 文件格式正确
   - 检查环境变量名称
   - 验证参数值范围

### 调试方法

```bash
# 测试 API 连接
curl http://127.0.0.1:9880/health

# 运行集成测试
python test_gptsovits.py

# 查看应用日志
python main.py --log-level DEBUG
```

## 性能对比

### ChatTTS（原）
- **优点**：本地运行，无需网络
- **缺点**：模型质量一般，功能有限

### GPT-SoVITS（新）
- **优点**：高质量语音合成，声音克隆，多语言支持
- **缺点**：需要网络连接，依赖外部服务

## 后续优化建议

1. **缓存机制**：实现音频缓存以提高响应速度
2. **错误重试**：添加 API 调用重试机制
3. **负载均衡**：支持多个 GPT-SoVITS 实例
4. **流式处理**：实现流式语音合成
5. **多说话人**：支持动态切换多个参考音频

## 总结

迁移已成功完成，主要变更包括：

✅ **TTS 引擎替换**：从 ChatTTS 迁移到 GPT-SoVITS  
✅ **配置系统更新**：适配新的配置参数  
✅ **依赖管理**：更新项目依赖  
✅ **文档完善**：提供详细的设置和测试指南  
✅ **向后兼容**：保持主要接口兼容性  

项目现在可以使用 GPT-SoVITS 进行高质量的语音合成，支持声音克隆和多语言功能。 