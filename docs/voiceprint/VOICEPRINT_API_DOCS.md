# 声纹HTTP接口文档

## 概述

本文档描述了声纹识别系统的HTTP REST API接口。

**基础URL**: `http://localhost:8000/api/voiceprint`

## 接口列表

### 1. 获取系统信息

获取声纹系统的配置信息和状态。

**请求**
```
GET /api/voiceprint/info
```

**响应**
```json
{
  "success": true,
  "info": {
    "threshold": 0.7,
    "sample_rate": 16000,
    "model_name": "speechbrain/spkrec-ecapa-voxceleb",
    "user_count": 1,
    "db_path": "data/voiceprint_db.json",
    "framework": "SpeechBrain"
  },
  "users": [
    {
      "user_id": "jimmy",
      "description": "jimmy",
      "created_at": "2025-07-20T15:06:08.269771",
      "feature_dim": 192,
      "model": "speechbrain/spkrec-ecapa-voxceleb"
    }
  ],
  "user_count": 1
}
```

### 2. 获取用户列表

获取所有注册的声纹用户列表。

**请求**
```
GET /api/voiceprint/users
```

**响应**
```json
{
  "success": true,
  "users": [
    {
      "user_id": "jimmy",
      "description": "jimmy",
      "created_at": "2025-07-20T15:06:08.269771",
      "feature_dim": 192,
      "model": "speechbrain/spkrec-ecapa-voxceleb"
    }
  ],
  "user_count": 1
}
```

### 3. 删除用户

删除指定的声纹用户。

**请求**
```
DELETE /api/voiceprint/users/{user_id}
```

**路径参数**
- `user_id` (string): 要删除的用户ID

**响应**
```json
{
  "success": true,
  "message": "用户 jimmy 删除成功",
  "user_count": 0
}
```

**错误响应**
```json
{
  "success": false,
  "message": "用户 test_user_123 不存在"
}
```

### 4. 设置验证阈值

设置声纹验证的相似度阈值。

**请求**
```
POST /api/voiceprint/threshold
```

**查询参数**
- `threshold` (float): 阈值，范围 0.0-1.0

**响应**
```json
{
  "success": true,
  "threshold": 0.8,
  "message": "阈值设置成功: 0.8"
}
```

**错误响应**
```json
{
  "success": false,
  "message": "阈值设置失败: 无效的阈值"
}
```

### 5. 注册声纹

注册新的声纹用户。

**请求**
```
POST /api/voiceprint/register
```

**请求参数**
- `user_id` (string): 用户ID
- `description` (string, 可选): 用户描述
- `audio_data` (string): Base64编码的音频数据

**响应**
```json
{
  "success": true,
  "message": "声纹注册成功: jimmy",
  "user_id": "jimmy",
  "similarity": 0.95,
  "user_count": 1
}
```

**错误响应**
```json
{
  "success": false,
  "message": "缺少必要参数：user_id 或 audio_data"
}
```

### 6. 验证声纹

验证音频数据是否匹配已注册的声纹。

**请求**
```
POST /api/voiceprint/verify
```

**请求参数**
- `audio_data` (string): Base64编码的音频数据

**响应**
```json
{
  "success": true,
  "is_match": true,
  "similarity": 0.85,
  "threshold": 0.7,
  "best_match": "jimmy",
  "message": "声纹验证通过"
}
```

**错误响应**
```json
{
  "success": false,
  "message": "缺少音频数据"
}
```

## 错误码说明

| 状态码 | 说明 |
|--------|------|
| 200 | 请求成功 |
| 400 | 请求参数错误 |
| 404 | 资源不存在 |
| 422 | 参数验证失败 |
| 500 | 服务器内部错误 |

## 音频格式要求

- **格式**: WAV (推荐) 或 WebM
- **采样率**: 16kHz
- **声道**: 单声道
- **编码**: Base64

## 使用示例

### JavaScript 示例

```javascript
// 获取用户列表
async function getUserList() {
    try {
        const response = await fetch('/api/voiceprint/users');
        const data = await response.json();
        console.log('用户列表:', data.users);
    } catch (error) {
        console.error('获取失败:', error);
    }
}

// 注册声纹
async function registerVoiceprint(userId, audioData) {
    try {
        const response = await fetch('/api/voiceprint/register', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            body: new URLSearchParams({
                user_id: userId,
                audio_data: audioData
            })
        });
        const data = await response.json();
        console.log('注册结果:', data);
    } catch (error) {
        console.error('注册失败:', error);
    }
}

// 验证声纹
async function verifyVoiceprint(audioData) {
    try {
        const response = await fetch('/api/voiceprint/verify', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            body: new URLSearchParams({
                audio_data: audioData
            })
        });
        const data = await response.json();
        console.log('验证结果:', data);
    } catch (error) {
        console.error('验证失败:', error);
    }
}
```

### Python 示例

```python
import requests
import base64

# 获取用户列表
def get_user_list():
    response = requests.get('http://localhost:8000/api/voiceprint/users')
    return response.json()

# 注册声纹
def register_voiceprint(user_id, audio_file_path):
    with open(audio_file_path, 'rb') as f:
        audio_data = base64.b64encode(f.read()).decode('utf-8')
    
    response = requests.post('http://localhost:8000/api/voiceprint/register', 
                           params={'user_id': user_id, 'audio_data': audio_data})
    return response.json()

# 验证声纹
def verify_voiceprint(audio_file_path):
    with open(audio_file_path, 'rb') as f:
        audio_data = base64.b64encode(f.read()).decode('utf-8')
    
    response = requests.post('http://localhost:8000/api/voiceprint/verify',
                           params={'audio_data': audio_data})
    return response.json()
```

## 注意事项

1. **音频质量**: 确保音频质量良好，避免噪音干扰
2. **录音时长**: 建议录音时长在3-10秒之间
3. **阈值设置**: 阈值越高，验证越严格，但可能增加误拒率
4. **并发限制**: 避免同时进行多个声纹操作
5. **数据安全**: 音频数据通过HTTPS传输，确保安全性

## 性能建议

1. **音频压缩**: 在保证质量的前提下适当压缩音频
2. **缓存策略**: 对用户列表等静态数据使用缓存
3. **批量操作**: 避免频繁的单个操作
4. **连接复用**: 使用HTTP连接池提高性能 