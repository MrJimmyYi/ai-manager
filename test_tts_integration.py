#!/usr/bin/env python3
"""
TTS 集成测试脚本

测试 MyVoice 应用中的 TTS 功能是否正常工作
"""

import asyncio
import json
import websockets
import base64
import time

async def test_tts_integration():
    """测试 TTS 集成"""
    
    print("🧪 开始测试 TTS 集成...")
    
    # 连接到 WebSocket
    uri = "ws://localhost:8000/ws"
    
    try:
        async with websockets.connect(uri) as websocket:
            print("✅ WebSocket 连接成功")
            
            # 发送一个简单的文本消息来测试 TTS
            test_message = {
                "type": "test_tts",
                "text": "你好，这是一个 TTS 测试。"
            }
            
            await websocket.send(json.dumps(test_message))
            print("📤 发送测试消息")
            
            # 等待响应
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                data = json.loads(response)
                print(f"📥 收到响应: {data.get('type', 'unknown')}")
                
                if data.get('type') == 'tts_audio':
                    audio_data = data.get('content', '')
                    sample_rate = data.get('sample_rate', 24000)
                    print(f"✅ TTS 音频生成成功")
                    print(f"   音频大小: {len(audio_data)} 字符 (Base64)")
                    print(f"   采样率: {sample_rate}")
                    
                    # 保存音频文件
                    audio_bytes = base64.b64decode(audio_data)
                    with open("test_tts_integration.wav", "wb") as f:
                        f.write(audio_bytes)
                    print(f"💾 音频已保存为: test_tts_integration.wav")
                    
                elif data.get('type') == 'error':
                    print(f"❌ TTS 错误: {data.get('content', '未知错误')}")
                else:
                    print(f"ℹ️  其他响应: {data}")
                    
            except asyncio.TimeoutError:
                print("⏰ 等待响应超时")
                
    except Exception as e:
        print(f"❌ WebSocket 连接失败: {e}")

async def test_direct_tts():
    """直接测试 TTS 处理器"""
    
    print("\n🔧 直接测试 TTS 处理器...")
    
    try:
        from tts_processor import TTSProcessor
        
        # 创建 TTS 处理器
        tts = TTSProcessor(
            api_url="http://127.0.0.1:9880",
            ref_audio_path="/Volumes/WD_DISK/data/code/github/GPT-SoVITS/output/slicer_opt/jarvis.wav_0000018560_0000302400.wav",
            text_lang="zh"
        )
        
        # 测试语音合成
        test_text = "你好，这是直接 TTS 测试。"
        print(f"📝 合成文本: {test_text}")
        
        audio_bytes = await tts.synthesize(test_text)
        
        if audio_bytes and len(audio_bytes) > 0:
            print(f"✅ 直接 TTS 测试成功")
            print(f"   音频大小: {len(audio_bytes)} bytes")
            
            # 保存音频文件
            with open("test_direct_tts.wav", "wb") as f:
                f.write(audio_bytes)
            print(f"💾 音频已保存为: test_direct_tts.wav")
        else:
            print("❌ 直接 TTS 测试失败：未生成音频")
            
    except Exception as e:
        print(f"❌ 直接 TTS 测试失败: {e}")

def main():
    """主函数"""
    print("=" * 60)
    print("🎤 MyVoice TTS 集成测试")
    print("=" * 60)
    
    # 运行测试
    asyncio.run(test_direct_tts())
    asyncio.run(test_tts_integration())
    
    print("\n" + "=" * 60)
    print("🏁 测试完成")
    print("=" * 60)

if __name__ == "__main__":
    main() 