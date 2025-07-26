# 🎵 MyVoice 语音设置指南

## 🌟 概述

这个指南将帮你为MyVoice语音助手设置喜欢的女生音色。通过ChatTTS的说话人定制功能，你可以获得固定的、高质量的女生音色。

## 🚀 快速开始

### 1. 生成语音样本

```bash
# 生成甜美女生风格的语音（5个样本）
python create_voice.py --style 甜美女生 --generate 5

# 生成成熟女生风格的语音（8个样本）
python create_voice.py --style 成熟女生 --generate 8
```

### 2. 试听选择

运行完成后，在 `voices/` 目录中会生成：
- `sweet_girl_XX_20241221_143000.wav` - 甜美女生测试音频
- `mature_woman_XX_20241221_143000.wav` - 成熟女生测试音频

### 3. 选择最喜欢的音色

```bash
# 例如：选择第3个甜美女生音色
python create_voice.py --style 甜美女生 --generate 5 --select 3

# 或者选择第2个成熟女生音色
python create_voice.py --style 成熟女生 --generate 5 --select 2
```

### 4. 更新配置

根据脚本输出的建议，更新 `.env` 文件：

```env
# 启用固定说话人
MYVOICE_CHATTTS_USE_FIXED_SPEAKER=true
MYVOICE_CHATTTS_SPEAKER_FILE=voices/selected_甜美女生_20241221_143000.npy
MYVOICE_CHATTTS_VOICE_STYLE=甜美女生
```

### 5. 重启应用

```bash
uv run python start.py
```

## 🎨 音色风格说明

### 甜美女生 (推荐)
- **特点**: 声音甜美可爱，温柔亲切，适合日常对话
- **测试文本**: "你好呀，我是你的语音助手，很高兴为你服务哦~"
- **参数**: 温度0.3, Top P 0.7, Top K 20
- **韵律**: 支持口语化、笑声、停顿

### 成熟女生
- **特点**: 声音成熟稳重，优雅大方，适合正式场合
- **测试文本**: "您好，我是您的智能语音助手，很荣幸为您提供专业服务。"
- **参数**: 温度0.4, Top P 0.8, Top K 30
- **韵律**: 减少口语化特征，保持专业感

## 🔧 使用说明

### 基本用法

```bash
# 显示帮助信息
python create_voice.py --help

# 生成默认数量的样本（5个）
python create_voice.py --style 甜美女生

# 生成指定数量的样本
python create_voice.py --style 成熟女生 --generate 10

# 生成并选择特定样本
python create_voice.py --style 甜美女生 --generate 5 --select 3
```

### 参数说明

- `--style`: 语音风格，支持 "甜美女生" 或 "成熟女生"
- `--generate`: 生成样本数量，默认5个
- `--select`: 选择并保存指定编号的样本

### 高级设置

如果你想进一步调整音色，可以修改这些参数：

- `MYVOICE_CHATTTS_TEMPERATURE`: 0.1-0.5 (越小越稳定)
- `MYVOICE_CHATTTS_TOP_P`: 0.6-0.9 (控制多样性)
- `MYVOICE_CHATTTS_TOP_K`: 10-30 (控制词汇选择范围)

### 切换到随机音色

如果想回到随机音色：

```env
MYVOICE_CHATTTS_USE_FIXED_SPEAKER=false
```

## 🎵 测试文本

### 甜美女生测试文本
1. "你好呀，我是你的语音助手，很高兴为你服务哦~"
2. "嘻嘻，有什么问题尽管问我吧！"
3. "哇，这个问题好有趣呢！"
4. "让我来帮你解决这个问题吧~"
5. "你真聪明，一问就懂了呢！"

### 成熟女生测试文本
1. "您好，我是您的智能语音助手，很荣幸为您提供专业服务。"
2. "请问有什么可以帮助您的吗？"
3. "我会认真为您分析这个问题。"
4. "基于您的需求，我推荐以下方案。"
5. "希望我的回答能够帮助到您。"

## 🛠️ 故障排除

### Q: 音色文件加载失败
A: 检查 `voices/selected_*.npy` 文件是否存在，确保路径正确。

### Q: 生成的音色不满意
A: 尝试生成更多样本数量，或者尝试不同的风格。

### Q: 音质不清晰
A: 降低 `temperature` 参数到 0.2-0.3 范围。

### Q: 语速问题
A: 检查测试文本中的标点符号和韵律标记。

## 📁 文件结构

```
myvoice/
├── voices/                           # 语音文件目录
│   ├── sweet_girl_01_20241221_143000.wav    # 甜美女生测试音频
│   ├── mature_woman_01_20241221_143000.wav  # 成熟女生测试音频
│   ├── selected_甜美女生_20241221_143000.npy  # 选中的音色嵌入
│   └── selected_成熟女生_20241221_143000.npy  # 选中的音色嵌入
├── create_voice.py                   # 语音生成器
├── select_voice.py                   # 通用音色选择器
└── .env                              # 配置文件
```

## 🎉 享受你的专属音色！

设置完成后，你的AI助手就会用你选择的女生音色和你对话了。每次启动应用都会使用相同的音色，确保体验的一致性。

如果想要更换音色，只需重新运行选择流程即可！

### 💡 小提示

- 甜美女生风格适合轻松、友好的对话场景
- 成熟女生风格适合正式、专业的对话场景
- 可以为不同的应用场景准备多个音色文件
- 试听时建议在安静的环境中进行，以便更好地判断音色质量 