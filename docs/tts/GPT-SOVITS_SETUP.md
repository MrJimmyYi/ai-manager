# GPT-SoVITS 设置指南

本指南将帮助您设置 GPT-SoVITS 服务以配合 MyVoice 语音助手使用。

## 1. 安装 GPT-SoVITS

### 方法一：使用官方仓库

```bash
# 克隆 GPT-SoVITS 仓库
git clone https://github.com/RVC-Boss/GPT-SoVITS.git
cd GPT-SoVITS

# 安装依赖
pip install -r requirements.txt

# 下载预训练模型（可选）
# 请参考官方文档下载必要的模型文件
```

### 方法二：使用 Docker

```bash
# 拉取 GPT-SoVITS Docker 镜像
docker pull gptsovits/gptsovits:latest

# 运行容器
docker run -d \
  --name gptsovits \
  -p 9880:9880 \
  -v /path/to/your/models:/app/models \
  -v /path/to/your/audio:/app/audio \
  gptsovits/gptsovits:latest
```

## 2. 启动 GPT-SoVITS 服务

### 启动 API 服务

```bash
# 进入 GPT-SoVITS 目录
cd GPT-SoVITS

# 启动 API 服务
python api.py --port 9880 --host 0.0.0.0
```

### 验证服务状态

```bash
# 检查服务是否正常运行
curl http://127.0.0.1:9880/health

# 或者使用浏览器访问
# http://127.0.0.1:9880/docs
```

## 3. 准备参考音频

### 音频要求

- **格式**：WAV、MP3、FLAC 等常见格式
- **时长**：建议 10-30 秒
- **质量**：清晰、无噪音、单一说话人
- **内容**：包含完整的语音特征

### 音频处理

```bash
# 使用 ffmpeg 处理音频（可选）
ffmpeg -i input.wav -ar 22050 -ac 1 -c:a pcm_s16le output.wav
```

## 4. 配置 MyVoice

### 环境变量配置

在 `.env` 文件中配置 GPT-SoVITS 相关参数：

```env
# GPT-SoVITS 配置
MYVOICE_GPTSOVITS_API_URL=http://127.0.0.1:9880
MYVOICE_GPTSOVITS_REF_AUDIO_PATH=/path/to/your/reference.wav
MYVOICE_GPTSOVITS_PROMPT_TEXT=你的提示文本
MYVOICE_GPTSOVITS_PROMPT_LANG=zh
MYVOICE_GPTSOVITS_TEXT_LANG=zh
MYVOICE_GPTSOVITS_TEMPERATURE=1.0
MYVOICE_GPTSOVITS_TOP_P=1.0
MYVOICE_GPTSOVITS_TOP_K=5
MYVOICE_TTS_ENABLED=true
```

### 参数说明

| 参数 | 说明 | 建议值 |
|------|------|--------|
| `MYVOICE_GPTSOVITS_API_URL` | API 服务地址 | `http://127.0.0.1:9880` |
| `MYVOICE_GPTSOVITS_REF_AUDIO_PATH` | 参考音频路径 | 绝对路径 |
| `MYVOICE_GPTSOVITS_PROMPT_TEXT` | 提示文本 | 定义说话人特征 |
| `MYVOICE_GPTSOVITS_PROMPT_LANG` | 提示文本语言 | `zh` 或 `en` |
| `MYVOICE_GPTSOVITS_TEXT_LANG` | 合成文本语言 | `zh` 或 `en` |
| `MYVOICE_GPTSOVITS_TEMPERATURE` | 温度参数 | `0.5-1.5` |
| `MYVOICE_GPTSOVITS_TOP_P` | Top P 参数 | `0.5-1.0` |
| `MYVOICE_GPTSOVITS_TOP_K` | Top K 参数 | `1-20` |

## 5. 测试集成

### 运行测试脚本

```bash
# 测试 GPT-SoVITS 集成
python test_gptsovits.py
```

### 手动测试

```bash
# 使用 curl 测试 API
curl -X 'POST' \
  'http://127.0.0.1:9880/tts' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "text": "你好，这是一个测试。",
    "text_lang": "zh",
    "ref_audio_path": "/path/to/your/reference.wav",
    "prompt_lang": "zh",
    "prompt_text": "你的提示文本",
    "temperature": 1.0,
    "top_p": 1.0,
    "top_k": 5
  }' \
  -o test_output.wav
```

## 6. 故障排除

### 常见问题

1. **API 连接失败**
   - 检查 GPT-SoVITS 服务是否启动
   - 确认端口 9880 未被占用
   - 检查防火墙设置

2. **参考音频文件不存在**
   - 确认文件路径正确
   - 检查文件权限
   - 使用绝对路径

3. **语音合成质量差**
   - 更换更高质量的参考音频
   - 调整温度、top_p、top_k 参数
   - 确保参考音频与目标语言匹配

4. **服务启动失败**
   - 检查依赖是否完整安装
   - 查看错误日志
   - 确认模型文件存在

### 日志查看

```bash
# 查看 GPT-SoVITS 日志
tail -f logs/gptsovits.log

# 查看 MyVoice 日志
tail -f logs/myvoice.log
```

## 7. 性能优化

### 硬件要求

- **CPU**：建议 8 核以上
- **内存**：建议 16GB 以上
- **GPU**：支持 CUDA 的显卡（可选，但推荐）

### 优化建议

1. **使用 GPU 加速**（如果可用）
2. **调整批处理大小**
3. **启用并行推理**
4. **使用流式模式**（适用于长文本）

## 8. 高级配置

### 自定义模型

如需使用自定义训练的模型，请参考 GPT-SoVITS 官方文档进行模型训练和部署。

### 多说话人支持

可以通过切换不同的参考音频文件来实现多说话人支持：

```python
# 在代码中动态切换参考音频
tts_processor.set_ref_audio("/path/to/another/speaker.wav")
```

## 9. 相关链接

- [GPT-SoVITS 官方仓库](https://github.com/RVC-Boss/GPT-SoVITS)
- [GPT-SoVITS 文档](https://github.com/RVC-Boss/GPT-SoVITS/blob/main/README.md)
- [MyVoice 项目](https://github.com/your-repo/myvoice)

## 10. 支持

如果遇到问题，请：

1. 查看本文档的故障排除部分
2. 检查 GPT-SoVITS 官方文档
3. 在项目 Issues 中提交问题
4. 联系技术支持 