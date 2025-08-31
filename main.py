"""
MyVoice 主应用服务器

基于FastAPI和WebSocket的语音助手服务
"""

import asyncio
import logging
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Form
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import json
from typing import Dict, List

from src.processors.audio_processor import AudioProcessor
from src.core.llm_handler import LLMHandler
from src.core.websocket_manager import WebSocketManager
from src.core.config import config, print_config, get_gptsovits_config, get_vad_config

# 配置日志
logging.basicConfig(
    level=getattr(logging, config.log_level.upper()),
    format=config.log_format
)
logger = logging.getLogger(__name__)

# 尝试导入改进的声纹处理器，如果失败则尝试导入原始处理器
try:
    from src.processors.voiceprint_processor_improved import ImprovedVoiceprintProcessor
    VOICEPRINT_AVAILABLE = True
    VOICEPRINT_PROCESSOR_CLASS = ImprovedVoiceprintProcessor
    logger.info("使用改进的声纹处理器")
except ImportError as e:
    logger.warning(f"改进的声纹处理器不可用: {e}，尝试导入原始处理器")
    try:
        from src.processors.voiceprint_processor import SpeechBrainVoiceprintProcessor
        VOICEPRINT_AVAILABLE = True
        VOICEPRINT_PROCESSOR_CLASS = SpeechBrainVoiceprintProcessor
        logger.info("使用原始声纹处理器")
    except ImportError as e2:
        logger.warning(f"声纹处理器不可用: {e2}")
        VOICEPRINT_PROCESSOR_CLASS = None
        VOICEPRINT_AVAILABLE = False

# 尝试导入VAD处理器，如果失败则设为None
try:
    from src.processors.vad_processor import VADProcessor
    VAD_AVAILABLE = True
except ImportError as e:
    logger.warning(f"VAD处理器不可用: {e}")
    VADProcessor = None
    VAD_AVAILABLE = False

# 尝试导入GPT-SoVITS处理器，如果失败则设为None
try:
    from src.processors.tts_processor import TTSProcessor
    TTS_AVAILABLE = True
except ImportError as e:
    logger.warning(f"GPT-SoVITS处理器不可用: {e}")
    TTSProcessor = None
    TTS_AVAILABLE = False

# 创建FastAPI应用
app = FastAPI(
    title="MyVoice - 语音助手",
    description="基于LangChain的实时语音助手应用",
    version=config.app_version
)

# 初始化组件
audio_processor = AudioProcessor(model_name=config.sensevoice_model)
llm_handler = LLMHandler(
    model_name=config.ollama_model,
    ollama_url=config.ollama_url,
    max_tokens=config.ollama_max_tokens,
    temperature=config.ollama_temperature,
    memory_window=config.memory_window,
    enable_thinking=config.ollama_enable_thinking
)

# 初始化声纹处理器
voiceprint_processor = None
if VOICEPRINT_AVAILABLE and VOICEPRINT_PROCESSOR_CLASS:
    try:
        if VOICEPRINT_PROCESSOR_CLASS.__name__ == "ImprovedVoiceprintProcessor":
            # 使用改进的处理器，降低阈值提高成功率
                            voiceprint_processor = VOICEPRINT_PROCESSOR_CLASS(
                    threshold=0.6,  # 降低阈值提高成功率
                    sample_rate=16000,
                    db_path="data/voiceprint_db.json",
                    min_audio_duration=2.0,  # 最小音频时长2秒
                    max_audio_duration=30.0,  # 最大音频时长30秒
                    enable_multi_sample=True,  # 启用多样本注册
                    max_samples_per_user=3  # 每个用户最多3个样本
                )
        else:
            # 使用原始处理器
            voiceprint_processor = VOICEPRINT_PROCESSOR_CLASS(
                threshold=0.6,  # 降低阈值提高成功率
                sample_rate=16000,
                db_path="data/voiceprint_db.json"
            )
        logger.info("声纹处理器初始化成功")
    except Exception as e:
        logger.error(f"声纹处理器初始化失败: {e}")
        voiceprint_processor = None
else:
    logger.info("声纹功能不可用")

# 初始化VAD处理器
vad_processor = None
if config.vad_enabled and VAD_AVAILABLE and VADProcessor:
    try:
        vad_config = get_vad_config()
        vad_processor = VADProcessor(
            threshold=vad_config["threshold"],
            min_speech_duration_ms=vad_config["min_speech_duration_ms"],
            max_speech_duration_s=vad_config["max_speech_duration_s"],
            min_silence_duration_ms=vad_config["min_silence_duration_ms"],
            window_size_ms=vad_config["window_size_ms"],
            speech_pad_ms=vad_config["speech_pad_ms"],
            sample_rate=vad_config["sample_rate"]
        )
        logger.info("VAD处理器初始化成功")
    except Exception as e:
        logger.error(f"VAD处理器初始化失败: {e}")
        vad_processor = None
elif not config.vad_enabled:
    logger.info("VAD功能已禁用")
else:
    logger.warning("VAD依赖不可用，VAD功能将不可用")
tts_processor = None
if config.tts_enabled and TTS_AVAILABLE and TTSProcessor:
    try:
        gptsovits_config = get_gptsovits_config()
        tts_processor = TTSProcessor(
            api_url=gptsovits_config["api_url"],
            ref_audio_path=gptsovits_config["ref_audio_path"],
            prompt_text=gptsovits_config["prompt_text"],
            prompt_lang=gptsovits_config["prompt_lang"],
            text_lang=gptsovits_config["text_lang"],
            temperature=gptsovits_config["temperature"],
            top_p=gptsovits_config["top_p"],
            top_k=gptsovits_config["top_k"],
            text_split_method=gptsovits_config["text_split_method"],
            batch_size=gptsovits_config["batch_size"],
            batch_threshold=gptsovits_config["batch_threshold"],
            split_bucket=gptsovits_config["split_bucket"],
            speed_factor=gptsovits_config["speed_factor"],
            fragment_interval=gptsovits_config["fragment_interval"],
            seed=gptsovits_config["seed"],
            media_type=gptsovits_config["media_type"],
            streaming_mode=gptsovits_config["streaming_mode"],
            parallel_infer=gptsovits_config["parallel_infer"],
            repetition_penalty=gptsovits_config["repetition_penalty"],
            sample_steps=gptsovits_config["sample_steps"],
            super_sampling=gptsovits_config["super_sampling"],
            timeout=gptsovits_config["timeout"],
            max_retries=gptsovits_config["max_retries"],
            retry_delay=gptsovits_config["retry_delay"]
        )
        logger.info("GPT-SoVITS处理器初始化成功")
    except Exception as e:
        logger.error(f"GPT-SoVITS处理器初始化失败: {e}")
        tts_processor = None
elif not config.tts_enabled:
    logger.info("TTS功能已禁用")
else:
    logger.warning("GPT-SoVITS依赖不可用，TTS功能将不可用")
websocket_manager = WebSocketManager()

@app.get("/")
async def read_root():
    """根路径返回简单的HTML测试页面"""
    return HTMLResponse(content="""
    <!DOCTYPE html>
    <html>
    <head>
        <title>MyVoice 语音助手</title>
        <meta charset="UTF-8">
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            .container { max-width: 800px; margin: 0 auto; }
            button { padding: 10px 20px; margin: 10px; font-size: 16px; }
            #output { border: 1px solid #ccc; padding: 20px; margin: 20px 0; height: 400px; overflow-y: auto; }
            .message { margin: 10px 0; padding: 10px; border-radius: 5px; }
            .user-message { background-color: #e3f2fd; }
            .ai-message { background-color: #f1f8e9; }
            .transcription { background-color: #fff3e0; }
            .audio-controls { margin-top: 8px; display: flex; align-items: center; gap: 10px; }
            .audio-btn { 
                background: #007bff; 
                color: white; 
                border: none; 
                padding: 6px 12px; 
                border-radius: 4px; 
                cursor: pointer; 
                font-size: 12px; 
                transition: background-color 0.2s; 
            }
            .audio-btn:hover { background: #0056b3; }
            .audio-btn:disabled { background: #ccc; cursor: not-allowed; }
            .audio-status { font-size: 12px; color: #666; font-style: italic; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>MyVoice 语音助手</h1>
            <p>点击"开始录音"按钮开始与AI助手对话</p>
            <div style="background-color: #f0f8ff; padding: 15px; border-radius: 5px; margin: 20px 0; border-left: 4px solid #007bff;">
                <h3>使用提示：</h3>
                <ul style="margin: 10px 0; padding-left: 20px;">
                    <li>请使用现代浏览器（Chrome、Firefox、Safari等）</li>
                    <li>确保您的设备有麦克风并已连接</li>
                    <li>首次使用时浏览器会请求麦克风权限，请点击"允许"</li>
                    <li>录音时请靠近麦克风，减少背景噪音</li>
                    <li>支持中文语音识别和语音合成</li>
                    <li>AI回复将自动播放语音，请确保音量适中</li>
                </ul>
            </div>
            
            <div>
                <button id="startBtn">开始录音</button>
                <button id="stopBtn" disabled>停止录音</button>
                <button id="vadBtn" style="background-color: #28a745; color: white;">启用VAD</button>
                <button id="clearBtn">清空对话</button>
            </div>
            
            <!-- 声纹识别控制面板 -->
            <div style="margin-top: 20px; padding: 15px; background-color: #f8f9fa; border-radius: 5px; border: 1px solid #dee2e6;">
                <h3 style="margin-top: 0; color: #495057;">声纹识别管理</h3>
                
                <div style="display: flex; gap: 10px; margin-bottom: 15px; flex-wrap: wrap;">
                    <button id="voiceprintRegisterBtn" style="background-color: #007bff; color: white;">注册声纹</button>
                    <button id="voiceprintVerifyBtn" style="background-color: #28a745; color: white;">验证声纹</button>
                    <button id="voiceprintListBtn" style="background-color: #17a2b8; color: white;">用户列表</button>
                    <button id="voiceprintDeleteBtn" style="background-color: #dc3545; color: white;">删除用户</button>
                </div>
                
                <div style="display: flex; gap: 10px; align-items: center; margin-bottom: 15px;">
                    <label for="voiceprintThreshold" style="font-weight: bold;">验证阈值:</label>
                    <input type="range" id="voiceprintThreshold" min="0.5" max="0.9" step="0.05" value="0.7" style="flex: 1;">
                    <span id="thresholdValue" style="min-width: 40px;">0.7</span>
                    <button id="setThresholdBtn" style="background-color: #6c757d; color: white;">设置</button>
                </div>
                <div style="margin-bottom: 15px;">
                    <label style="display: flex; align-items: center; gap: 8px;">
                        <input type="checkbox" id="enableVoiceprintVerify" checked style="margin: 0;">
                        <span style="font-weight: bold;">启用声纹验证</span>
                    </label>
                    <div style="font-size: 12px; color: #666; margin-top: 5px;">
                        💡 启用后只有注册用户才能使用语音交互，禁用后任何人都可以使用
                    </div>
                </div>
                
                <div style="font-size: 14px; color: #666;">
                    <span id="voiceprintStatus">声纹状态: 未启用</span>
                    <span id="voiceprintUserCount" style="margin-left: 20px;">注册用户: 0</span>
                </div>
            </div>
            
            <!-- 声纹注册对话框 -->
            <div id="voiceprintModal" style="display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background-color: rgba(0,0,0,0.5); z-index: 1000;">
                <div style="position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); background-color: white; padding: 20px; border-radius: 8px; min-width: 500px; max-width: 700px; max-height: 80vh; overflow-y: auto;">
                    <h3 id="modalTitle">声纹注册</h3>
                    
                    <!-- 提示文本区域 -->
                    <div id="voiceprintPrompt" style="margin-bottom: 20px; padding: 15px; background-color: #f8f9fa; border: 1px solid #dee2e6; border-radius: 5px; font-size: 14px; line-height: 1.6; color: #333;">
                        <strong style="color: #007bff;">📝 请朗读以下文本进行声纹注册：</strong>
                        <div style="margin-top: 10px; font-family: 'Courier New', monospace; background-color: white; padding: 10px; border-radius: 3px; border: 1px solid #ddd;">
                            Hello, this is my voice for registration.<br>
                            你好，这是我的声音用于注册。<br>
                            My name is [您的姓名], and I am using this system.<br>
                            我的名字是[您的姓名]，我正在使用这个系统。<br>
                            Today is a beautiful day for voice recognition.<br>
                            今天是语音识别的好日子。<br>
                            I hope this system works perfectly for me.<br>
                            我希望这个系统能完美地为我工作。<br>
                            Thank you for providing this amazing technology.<br>
                            感谢您提供这项令人惊叹的技术。
                        </div>
                        <div style="margin-top: 10px; font-size: 12px; color: #666;">
                            💡 请清晰地朗读上述文本，确保每个单词和字符都发音准确。
                        </div>
                    </div>
                    
                    <div style="margin-bottom: 15px;">
                        <label for="userId">用户ID:</label>
                        <input type="text" id="userId" style="width: 100%; padding: 8px; margin-top: 5px; border: 1px solid #ddd; border-radius: 4px;">
                    </div>
                    <div style="margin-bottom: 15px;">
                        <label for="userDescription">描述:</label>
                        <input type="text" id="userDescription" style="width: 100%; padding: 8px; margin-top: 5px; border: 1px solid #ddd; border-radius: 4px;">
                    </div>
                    <div style="margin-bottom: 15px;">
                        <button id="recordVoiceprintBtn" style="background-color: #dc3545; color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer;">开始录音</button>
                        <span id="voiceprintRecordingStatus" style="margin-left: 10px; font-style: italic;">未录音</span>
                    </div>
                    <div style="text-align: right;">
                        <button id="cancelVoiceprintBtn" style="background-color: #6c757d; color: white; padding: 8px 16px; border: none; border-radius: 4px; cursor: pointer; margin-right: 10px;">取消</button>
                        <button id="confirmVoiceprintBtn" style="background-color: #007bff; color: white; padding: 8px 16px; border: none; border-radius: 4px; cursor: pointer;">确认</button>
                    </div>
                </div>
            </div>
            
            <div style="margin-top: 10px; font-size: 14px; color: #666;">
                <span id="vadStatus">VAD状态: 未启用</span>
                <span id="recordingStatus" style="margin-left: 20px;">录音状态: 未录音</span>
            </div>
            
            <div id="output"></div>
        </div>

        <script>
            let websocket;
            let mediaRecorder;
            let audioChunks = [];
            let vadEnabled = false;
            let isRecording = false;
            let vadStream = null;
            let isAiResponding = false; // 新增：跟踪AI是否正在回复
            
            // 声纹识别相关变量
            let voiceprintEnabled = false;
            let voiceprintAudioData = null;
            let voiceprintRecording = false;
            let voiceprintStream = null;
            let voiceprintMediaRecorder = null;
            let voiceprintAudioChunks = [];
            
            const startBtn = document.getElementById('startBtn');
            const stopBtn = document.getElementById('stopBtn');
            const vadBtn = document.getElementById('vadBtn');
            const clearBtn = document.getElementById('clearBtn');
            const output = document.getElementById('output');
            const vadStatus = document.getElementById('vadStatus');
            const recordingStatus = document.getElementById('recordingStatus');
            
            // VAD按钮事件处理
            vadBtn.addEventListener('click', function() {
                if (vadEnabled) {
                    disableVAD();
                } else {
                    enableVAD();
                }
            });
            
            // 启用VAD
            async function enableVAD() {
                try {
                    // 请求麦克风权限
                    const stream = await navigator.mediaDevices.getUserMedia({ 
                        audio: {
                            sampleRate: 16000,
                            channelCount: 1,
                            echoCancellation: true,
                            noiseSuppression: true
                        } 
                    });
                    
                    vadStream = stream;
                    vadEnabled = true;
                    vadBtn.textContent = '禁用VAD';
                    vadBtn.style.backgroundColor = '#dc3545';
                    vadStatus.textContent = 'VAD状态: 已启用 (监听中)';
                    
                    // 开始VAD监听
                    startVADListening();
                    
                    addMessage('系统', 'VAD已启用，请开始说话', 'ai-message');
                    
                } catch (error) {
                    console.error('启用VAD失败:', error);
                    addMessage('错误', '启用VAD失败: ' + error.message, 'user-message');
                }
            }
            
            // 禁用VAD
            function disableVAD() {
                if (vadStream) {
                    vadStream.getTracks().forEach(track => track.stop());
                    vadStream = null;
                }
                
                vadEnabled = false;
                vadBtn.textContent = '启用VAD';
                vadBtn.style.backgroundColor = '#28a745';
                vadStatus.textContent = 'VAD状态: 未启用';
                
                // 停止录音
                if (isRecording) {
                    stopRecording();
                }
                
                addMessage('系统', 'VAD已禁用', 'ai-message');
            }
            
            // 开始VAD监听
            function startVADListening() {
                if (!vadStream) return;
                
                const audioContext = new AudioContext();
                const source = audioContext.createMediaStreamSource(vadStream);
                const processor = audioContext.createScriptProcessor(4096, 1, 1);
                
                processor.onaudioprocess = function(e) {
                    if (!vadEnabled || isAiResponding) return; // 在AI回复期间禁用VAD
                    
                    const inputData = e.inputBuffer.getChannelData(0);
                    
                    // 检测音频能量
                    const energy = calculateAudioEnergy(inputData);
                    
                    // 防抖动的VAD检测
                    if (energy > 0.006) {  // 进一步降低阈值，提高灵敏度
                        // 清除停止录音的延迟
                        if (window.vadStopTimeout) {
                            clearTimeout(window.vadStopTimeout);
                            window.vadStopTimeout = null;
                        }
                        
                        if (!isRecording) {
                            // 延迟开始录音，避免误触发
                            if (!window.vadStartTimeout) {
                                window.vadStartTimeout = setTimeout(() => {
                                    startVADRecording();
                                    window.vadStartTimeout = null;
                                }, 200); // 200ms延迟确认
                            }
                        }
                    } else {
                        // 清除开始录音的延迟
                        if (window.vadStartTimeout) {
                            clearTimeout(window.vadStartTimeout);
                            window.vadStartTimeout = null;
                        }
                        
                        // 静音检测，延迟停止录音
                        if (isRecording && vadEnabled) {
                            if (!window.vadStopTimeout) {
                                window.vadStopTimeout = setTimeout(() => {
                                    if (isRecording && vadEnabled) {
                                        stopRecording();
                                    }
                                    window.vadStopTimeout = null;
                                }, 4000);  // 4秒静音后停止
                            }
                        }
                    }
                };
                
                source.connect(processor);
                processor.connect(audioContext.destination);
            }
            
            // VAD模式下的录音开始函数
            async function startVADRecording() {
                try {
                    if (isRecording) {
                        return; // 已经在录音中
                    }
                    
                    addMessage('系统', '检测到语音，开始录音...', 'ai-message');
                    
                    const stream = await navigator.mediaDevices.getUserMedia({ 
                        audio: {
                            echoCancellation: true,
                            noiseSuppression: true,
                            sampleRate: 16000
                        }
                    });
                    
                    // 检查支持的MIME类型
                    let mimeType = 'audio/webm';
                    if (MediaRecorder.isTypeSupported('audio/webm;codecs=opus')) {
                        mimeType = 'audio/webm;codecs=opus';
                    } else if (MediaRecorder.isTypeSupported('audio/webm')) {
                        mimeType = 'audio/webm';
                    } else if (MediaRecorder.isTypeSupported('audio/mp4')) {
                        mimeType = 'audio/mp4';
                    }
                    
                    mediaRecorder = new MediaRecorder(stream, { mimeType: mimeType });
                    audioChunks = [];
                    
                    // 记录录音开始时间
                    const recordingStartTime = Date.now();
                    
                    mediaRecorder.ondataavailable = event => {
                        if (event.data.size > 0) {
                            audioChunks.push(event.data);
                        }
                    };
                    
                    mediaRecorder.onstop = async () => {
                        try {
                            // 检查录音时长
                            const recordingDuration = Date.now() - recordingStartTime;
                            const minDuration = 800; // 最小录音时长0.8秒
                            
                            if (recordingDuration < minDuration) {
                                console.log('录音时长过短: ' + recordingDuration + 'ms，跳过处理');
                                isRecording = false;
                                recordingStatus.textContent = '录音状态: 未录音';
                                return;
                            }
                            
                            const audioBlob = new Blob(audioChunks, { type: mimeType });
                            
                            // 转换为WAV格式
                            let wavBlob;
                            try {
                                wavBlob = await convertToWav(audioBlob);
                                console.log('VAD音频已转换为WAV格式');
                            } catch (error) {
                                console.error('VAD音频转换WAV失败:', error);
                                // 如果转换失败，使用原始格式
                                wavBlob = audioBlob;
                            }
                            
                            const arrayBuffer = await wavBlob.arrayBuffer();
                            
                            // 检查音频大小
                            const audioSizeMB = (arrayBuffer.byteLength / (1024 * 1024)).toFixed(2);
                            console.log('VAD录音大小: ' + audioSizeMB + 'MB，时长: ' + recordingDuration + 'ms，格式: WAV');
                            
                            // 如果音频太小，跳过处理
                            if (arrayBuffer.byteLength < 1000) { // 小于1KB
                                console.log('音频数据太小，跳过处理');
                                isRecording = false;
                                recordingStatus.textContent = '录音状态: 未录音';
                                return;
                            }
                            
                            // 安全地将ArrayBuffer转换为Base64，避免栈溢出
                            function arrayBufferToBase64(buffer) {
                                const bytes = new Uint8Array(buffer);
                                let binary = '';
                                const chunkSize = 0x8000; // 32KB 块大小
                                
                                for (let i = 0; i < bytes.length; i += chunkSize) {
                                    const chunk = bytes.subarray(i, Math.min(i + chunkSize, bytes.length));
                                    const chunkArray = [];
                                    for (let j = 0; j < chunk.length; j++) {
                                        chunkArray.push(chunk[j]);
                                    }
                                    binary += String.fromCharCode.apply(null, chunkArray);
                                }
                                
                                return btoa(binary);
                            }
                            
                            const base64Audio = arrayBufferToBase64(arrayBuffer);
                            
                            if (websocket.readyState === WebSocket.OPEN) {
                                websocket.send(JSON.stringify({
                                    type: 'audio',
                                    data: base64Audio,
                                    mimeType: 'audio/wav',  // 强制使用WAV格式
                                    voiceprintVerify: document.getElementById('enableVoiceprintVerify').checked
                                }));
                            } else {
                                addMessage('系统', 'WebSocket连接已断开，请刷新页面重试', 'user-message');
                            }
                        } catch (error) {
                            console.error('VAD音频处理错误:', error);
                            addMessage('系统', 'VAD音频处理失败: ' + error.message, 'user-message');
                        } finally {
                            isRecording = false;
                            recordingStatus.textContent = '录音状态: 未录音';
                        }
                    };
                    
                    mediaRecorder.onerror = (event) => {
                        addMessage('系统', 'VAD录音过程中出现错误: ' + event.error, 'user-message');
                        isRecording = false;
                        recordingStatus.textContent = '录音状态: 未录音';
                    };
                    
                    mediaRecorder.start(100); // 每100ms收集一次数据，提高响应速度
                    isRecording = true;
                    recordingStatus.textContent = '录音状态: VAD录音中';
                    
                    addMessage('系统', 'VAD录音已开始...', 'ai-message');
                    
                } catch (error) {
                    console.error('VAD录音错误:', error);
                    addMessage('系统', 'VAD录音失败: ' + error.message, 'user-message');
                    isRecording = false;
                    recordingStatus.textContent = '录音状态: 未录音';
                }
            }
            
            // 计算音频能量
            function calculateAudioEnergy(audioData) {
                let sum = 0;
                for (let i = 0; i < audioData.length; i++) {
                    sum += audioData[i] * audioData[i];
                }
                return Math.sqrt(sum / audioData.length);
            }
            
            // 将Blob转换为Base64
            function blobToBase64(blob) {
                return new Promise((resolve, reject) => {
                    const reader = new FileReader();
                    reader.onload = () => {
                        const base64 = reader.result.split(',')[1];
                        resolve(base64);
                    };
                    reader.onerror = reject;
                    reader.readAsDataURL(blob);
                });
            }
            
            // 将WebM音频转换为WAV格式
            async function convertToWav(webmBlob) {
                return new Promise((resolve, reject) => {
                    try {
                        // 创建音频上下文
                        const audioContext = new (window.AudioContext || window.webkitAudioContext)();
                        
                        // 读取WebM文件
                        const fileReader = new FileReader();
                        fileReader.onload = async function(e) {
                            try {
                                // 解码音频数据
                                const audioBuffer = await audioContext.decodeAudioData(e.target.result);
                                
                                // 创建WAV文件
                                const wavBlob = audioBufferToWav(audioBuffer);
                                resolve(wavBlob);
                            } catch (error) {
                                console.error('音频解码失败:', error);
                                reject(error);
                            }
                        };
                        fileReader.onerror = reject;
                        fileReader.readAsArrayBuffer(webmBlob);
                    } catch (error) {
                        reject(error);
                    }
                });
            }
            
            // 将AudioBuffer转换为WAV格式
            function audioBufferToWav(buffer) {
                const length = buffer.length;
                const numberOfChannels = buffer.numberOfChannels;
                const sampleRate = buffer.sampleRate;
                const arrayBuffer = new ArrayBuffer(44 + length * numberOfChannels * 2);
                const view = new DataView(arrayBuffer);
                
                // WAV文件头
                const writeString = (offset, string) => {
                    for (let i = 0; i < string.length; i++) {
                        view.setUint8(offset + i, string.charCodeAt(i));
                    }
                };
                
                writeString(0, 'RIFF');
                view.setUint32(4, 36 + length * numberOfChannels * 2, true);
                writeString(8, 'WAVE');
                writeString(12, 'fmt ');
                view.setUint32(16, 16, true);
                view.setUint16(20, 1, true);
                view.setUint16(22, numberOfChannels, true);
                view.setUint32(24, sampleRate, true);
                view.setUint32(28, sampleRate * numberOfChannels * 2, true);
                view.setUint16(32, numberOfChannels * 2, true);
                view.setUint16(34, 16, true);
                writeString(36, 'data');
                view.setUint32(40, length * numberOfChannels * 2, true);
                
                // 写入音频数据
                let offset = 44;
                for (let i = 0; i < length; i++) {
                    for (let channel = 0; channel < numberOfChannels; channel++) {
                        const sample = Math.max(-1, Math.min(1, buffer.getChannelData(channel)[i]));
                        view.setInt16(offset, sample < 0 ? sample * 0x8000 : sample * 0x7FFF, true);
                        offset += 2;
                    }
                }
                
                return new Blob([arrayBuffer], { type: 'audio/wav' });
            }
            
            // 连接WebSocket
            function connectWebSocket() {
                const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
                const wsUrl = protocol + '//' + window.location.host + '/ws';
                
                websocket = new WebSocket(wsUrl);
                
                websocket.onopen = function(event) {
                    addMessage('系统', '已连接到服务器', 'ai-message');
                };
                
                // 存储当前对话的音频ID
                let currentAudioId = null;
                
                websocket.onmessage = function(event) {
                    const data = JSON.parse(event.data);
                    if (data.type === 'transcription') {
                        addMessage('转录', data.content, 'transcription');
                    } else if (data.type === 'ai_response') {
                        // AI回复状态已经在状态消息中设置，这里只需要存储消息
                        // 存储AI回复的消息元素，以便后续添加音频按钮
                        window.lastAiMessage = addMessage('AI助手', data.content, 'ai-message');
                    } else if (data.type === 'status') {
                        addMessage('状态', data.content, 'ai-message');
                        
                        // 如果状态消息包含"正在生成AI回复"或"正在处理"，立即禁用VAD
                        if (data.content.includes('正在生成AI回复') || data.content.includes('正在处理')) {
                            isAiResponding = true;
                            addMessage('系统', 'AI正在处理，VAD已暂停', 'ai-message');
                        }
                    } else if (data.type === 'error') {
                        addMessage('错误', data.content, 'user-message');
                        // 错误消息不触发重新录音，避免循环
                        console.log('收到错误消息，不重新开始录音');
                        
                        // 错误时也重置AI回复状态
                        isAiResponding = false;
                        addMessage('系统', 'VAD已恢复监听', 'ai-message');
                    } else if (data.type === 'tts_audio') {
                        // 播放TTS音频并获取音频ID
                        const audioId = playTTSAudio(data.content, data.sample_rate);
                        
                        // 为最后一条AI回复消息添加音频播放按钮
                        if (audioId && window.lastAiMessage) {
                            addAudioControlsToMessage(window.lastAiMessage, audioId);
                        }
                    } else if (data.type === 'voiceprint_result') {
                        // 处理声纹识别结果
                        console.log('收到声纹结果:', data);
                        if (data.success) {
                            if (data.is_match !== undefined) {
                                // 这是验证结果
                                if (data.is_match) {
                                    addMessage('声纹验证', '✅ ' + data.message, 'ai-message');
                                    // 验证通过时显示临时状态，然后恢复
                                    const originalStatus = document.getElementById('voiceprintStatus').textContent;
                                    document.getElementById('voiceprintStatus').textContent = '声纹状态: 验证通过';
                                    setTimeout(() => {
                                        updateVoiceprintStatus();
                                    }, 2000);
                                } else {
                                    addMessage('声纹验证', '❌ ' + data.message, 'user-message');
                                    // 验证失败时显示临时状态，然后恢复
                                    const originalStatus = document.getElementById('voiceprintStatus').textContent;
                                    document.getElementById('voiceprintStatus').textContent = '声纹状态: 验证失败';
                                    setTimeout(() => {
                                        updateVoiceprintStatus();
                                    }, 2000);
                                }
                            } else {
                                // 这是注册结果
                                addMessage('声纹注册', '✅ ' + data.message, 'ai-message');
                                // 更新用户数量
                                if (data.user_count !== undefined) {
                                    document.getElementById('voiceprintUserCount').textContent = '注册用户: ' + data.user_count;
                                    // 更新声纹状态
                                    updateVoiceprintStatus();
                                }
                            }
                        } else {
                            addMessage('声纹错误', data.message, 'user-message');
                        }
                    } else if (data.type === 'voiceprint_list_result') {
                        // 处理声纹用户列表结果
                        console.log('收到声纹用户列表:', data);
                        if (data.success) {
                            const userCount = data.users ? data.users.length : 0;
                            document.getElementById('voiceprintUserCount').textContent = '注册用户: ' + userCount;
                            
                            // 更新声纹状态
                            updateVoiceprintStatus();
                            
                            if (userCount > 0) {
                                addMessage('声纹系统', '当前有 ' + userCount + ' 个注册用户', 'ai-message');
                            } else {
                                addMessage('声纹系统', '当前没有注册用户', 'ai-message');
                            }
                        } else {
                            addMessage('声纹错误', data.message, 'user-message');
                        }
                    } else if (data.type === 'voiceprint_list_result') {
                        // 处理声纹用户列表
                        if (data.success) {
                            const userCount = data.users.length;
                            document.getElementById('voiceprintUserCount').textContent = '注册用户: ' + userCount;
                            
                            if (userCount > 0) {
                                let userList = '注册用户列表:\\n';
                                data.users.forEach(user => {
                                    userList += '- ' + user.user_id + ' (' + (user.description || '无描述') + ')\\n';
                                });
                                addMessage('声纹管理', userList, 'ai-message');
                            } else {
                                addMessage('声纹管理', '暂无注册用户', 'ai-message');
                            }
                        } else {
                            addMessage('声纹错误', data.message, 'user-message');
                        }
                    }
                };
                
                websocket.onclose = function(event) {
                    addMessage('系统', '连接已断开', 'ai-message');
                };
                
                websocket.onerror = function(event) {
                    addMessage('系统', '连接错误', 'user-message');
                };
            }
            
            // 存储音频数据
            const audioStorage = {};
            
            // 添加消息到输出区域
            function addMessage(sender, content, className, audioId = null) {
                const messageDiv = document.createElement('div');
                messageDiv.className = 'message ' + className;
                
                // 创建消息内容
                const messageContent = document.createElement('div');
                messageContent.innerHTML = '<strong>' + sender + ':</strong> ' + content;
                messageDiv.appendChild(messageContent);
                
                // 如果是AI回复且有音频ID，添加音频播放按钮
                if (audioId && audioStorage[audioId]) {
                    const audioControls = document.createElement('div');
                    audioControls.className = 'audio-controls';
                    audioControls.style.cssText = 'margin-top: 5px; display: flex; align-items: center; gap: 10px;';
                    
                    const playButton = document.createElement('button');
                    playButton.className = 'audio-btn';
                    playButton.innerHTML = '🔊 播放语音';
                    playButton.style.cssText = 'background: #007bff; color: white; border: none; padding: 5px 10px; border-radius: 3px; cursor: pointer; font-size: 12px;';
                    
                    const audioStatus = document.createElement('span');
                    audioStatus.className = 'audio-status';
                    audioStatus.style.cssText = 'font-size: 12px; color: #666;';
                    
                    playButton.addEventListener('click', () => {
                        playStoredAudio(audioId, playButton, audioStatus);
                    });
                    
                    // 鼠标悬停效果
                    playButton.addEventListener('mouseenter', () => {
                        playButton.style.backgroundColor = '#0056b3';
                    });
                    
                    playButton.addEventListener('mouseleave', () => {
                        playButton.style.backgroundColor = '#007bff';
                    });
                    
                    audioControls.appendChild(playButton);
                    audioControls.appendChild(audioStatus);
                    messageDiv.appendChild(audioControls);
                }
                
                output.appendChild(messageDiv);
                output.scrollTop = output.scrollHeight;
                
                // 返回消息元素的引用，以便后续操作
                return messageDiv;
            }
            
            // 为现有消息添加音频控件
            function addAudioControlsToMessage(messageElement, audioId) {
                if (!messageElement || !audioId || !audioStorage[audioId]) {
                    return;
                }
                
                // 检查是否已经有音频控件
                if (messageElement.querySelector('.audio-controls')) {
                    return;
                }
                
                const audioControls = document.createElement('div');
                audioControls.className = 'audio-controls';
                audioControls.style.cssText = 'margin-top: 5px; display: flex; align-items: center; gap: 10px;';
                
                const playButton = document.createElement('button');
                playButton.className = 'audio-btn';
                playButton.innerHTML = '🔊 播放语音';
                playButton.style.cssText = 'background: #007bff; color: white; border: none; padding: 5px 10px; border-radius: 3px; cursor: pointer; font-size: 12px;';
                
                const audioStatus = document.createElement('span');
                audioStatus.className = 'audio-status';
                audioStatus.style.cssText = 'font-size: 12px; color: #666;';
                
                playButton.addEventListener('click', () => {
                    playStoredAudio(audioId, playButton, audioStatus);
                });
                
                // 鼠标悬停效果
                playButton.addEventListener('mouseenter', () => {
                    playButton.style.backgroundColor = '#0056b3';
                });
                
                playButton.addEventListener('mouseleave', () => {
                    playButton.style.backgroundColor = '#007bff';
                });
                
                audioControls.appendChild(playButton);
                audioControls.appendChild(audioStatus);
                messageElement.appendChild(audioControls);
            }
            
            // 播放TTS音频
            function playTTSAudio(audioBase64, sampleRate) {
                try {
                    // 生成唯一的音频ID
                    const audioId = 'audio_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
                    
                    // 将Base64转换为音频数据
                    const audioData = atob(audioBase64);
                    const audioBytes = new Uint8Array(audioData.length);
                    for (let i = 0; i < audioData.length; i++) {
                        audioBytes[i] = audioData.charCodeAt(i);
                    }
                    
                    // 创建音频Blob
                    const audioBlob = new Blob([audioBytes], { type: 'audio/wav' });
                    const audioUrl = URL.createObjectURL(audioBlob);
                    
                    // 存储音频数据
                    audioStorage[audioId] = {
                        audioUrl: audioUrl,
                        audioBlob: audioBlob,
                        sampleRate: sampleRate,
                        isPlaying: false,
                        audio: null
                    };
                    
                    // 创建音频元素
                    const audio = new Audio(audioUrl);
                    audio.volume = 0.8;
                    audioStorage[audioId].audio = audio;
                    
                    // 添加事件监听器
                    audio.onloadeddata = function() {
                        console.log('音频加载完成');
                    };
                    
                    audio.onplay = function() {
                        audioStorage[audioId].isPlaying = true;
                        addMessage('系统', '开始播放语音', 'ai-message');
                    };
                    
                    audio.onended = function() {
                        audioStorage[audioId].isPlaying = false;
                        addMessage('系统', '语音播放完成', 'ai-message');
                        
                        // 音频播放完成后，重新启用VAD
                        isAiResponding = false;
                        addMessage('系统', 'VAD已恢复监听', 'ai-message');
                    };
                    
                    audio.onerror = function(e) {
                        console.error('音频播放错误:', e);
                        audioStorage[audioId].isPlaying = false;
                        addMessage('系统', '语音播放失败', 'user-message');
                        
                        // 音频播放错误时也重置AI回复状态
                        isAiResponding = false;
                        addMessage('系统', 'VAD已恢复监听', 'ai-message');
                    };
                    
                    // 自动播放音频
                    addMessage('系统', '正在播放AI语音回复...', 'ai-message');
                    audio.play().catch(error => {
                        console.error('自动播放音频失败:', error);
                        audioStorage[audioId].isPlaying = false;
                        addMessage('系统', '语音自动播放失败，请点击播放按钮手动播放', 'user-message');
                    });
                    
                    // 返回音频ID用于后续显示播放按钮
                    return audioId;
                    
                } catch (error) {
                    console.error('处理TTS音频时出错:', error);
                    addMessage('系统', '处理语音数据时出错', 'user-message');
                    return null;
                }
            }
            
            // 播放存储的音频
            function playStoredAudio(audioId, playButton, audioStatus) {
                if (!audioStorage[audioId]) {
                    audioStatus.textContent = '音频数据已丢失';
                    return;
                }
                
                const audioData = audioStorage[audioId];
                const audio = audioData.audio;
                
                if (audioData.isPlaying) {
                    // 停止播放
                    audio.pause();
                    audio.currentTime = 0;
                    audioData.isPlaying = false;
                    playButton.innerHTML = '🔊 播放语音';
                    audioStatus.textContent = '已停止';
                } else {
                    // 开始播放
                    audioStatus.textContent = '正在播放...';
                    playButton.innerHTML = '⏸️ 停止播放';
                    
                    audio.onplay = function() {
                        audioData.isPlaying = true;
                        audioStatus.textContent = '正在播放...';
                    };
                    
                    audio.onended = function() {
                        audioData.isPlaying = false;
                        playButton.innerHTML = '🔊 播放语音';
                        audioStatus.textContent = '播放完成';
                    };
                    
                    audio.onerror = function(e) {
                        console.error('音频播放错误:', e);
                        audioData.isPlaying = false;
                        playButton.innerHTML = '🔊 播放语音';
                        audioStatus.textContent = '播放失败';
                    };
                    
                    audio.play().catch(error => {
                        console.error('播放音频失败:', error);
                        audioData.isPlaying = false;
                        playButton.innerHTML = '🔊 播放语音';
                        audioStatus.textContent = '播放失败';
                    });
                }
            }
            
            // 检查浏览器支持
            function checkBrowserSupport() {
                if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
                    addMessage('系统', '您的浏览器不支持录音功能，请使用现代浏览器（Chrome、Firefox、Safari等）', 'user-message');
                    startBtn.disabled = true;
                    return false;
                }
                if (!window.MediaRecorder) {
                    addMessage('系统', '您的浏览器不支持MediaRecorder API', 'user-message');
                    startBtn.disabled = true;
                    return false;
                }
                return true;
            }
            
            // 开始录音
            startBtn.addEventListener('click', async () => {
                if (vadEnabled) {
                    addMessage('系统', 'VAD已启用，请使用VAD模式', 'ai-message');
                    return;
                }
                
                if (!checkBrowserSupport()) {
                    return;
                }
                
                await startManualRecording();
            });
            
            // 手动开始录音
            async function startManualRecording() {
                try {
                    addMessage('系统', '正在请求麦克风权限...', 'ai-message');
                    
                    const stream = await navigator.mediaDevices.getUserMedia({ 
                        audio: {
                            echoCancellation: true,
                            noiseSuppression: true,
                            sampleRate: 16000
                        }
                    });
                    
                    addMessage('系统', '麦克风权限已获取', 'ai-message');
                    
                    // 检查支持的MIME类型
                    let mimeType = 'audio/webm';
                    if (MediaRecorder.isTypeSupported('audio/webm;codecs=opus')) {
                        mimeType = 'audio/webm;codecs=opus';
                    } else if (MediaRecorder.isTypeSupported('audio/webm')) {
                        mimeType = 'audio/webm';
                    } else if (MediaRecorder.isTypeSupported('audio/mp4')) {
                        mimeType = 'audio/mp4';
                    }
                    
                    mediaRecorder = new MediaRecorder(stream, { mimeType: mimeType });
                    audioChunks = [];
                    
                    mediaRecorder.ondataavailable = event => {
                        if (event.data.size > 0) {
                            audioChunks.push(event.data);
                        }
                    };
                    
                    mediaRecorder.onstop = async () => {
                        try {
                            const audioBlob = new Blob(audioChunks, { type: mimeType });
                            const arrayBuffer = await audioBlob.arrayBuffer();
                            
                            // 安全地将ArrayBuffer转换为Base64，避免栈溢出
                            function arrayBufferToBase64(buffer) {
                                const bytes = new Uint8Array(buffer);
                                let binary = '';
                                const chunkSize = 0x8000; // 32KB 块大小
                                
                                for (let i = 0; i < bytes.length; i += chunkSize) {
                                    const chunk = bytes.subarray(i, Math.min(i + chunkSize, bytes.length));
                                    const chunkArray = [];
                                    for (let j = 0; j < chunk.length; j++) {
                                        chunkArray.push(chunk[j]);
                                    }
                                    binary += String.fromCharCode.apply(null, chunkArray);
                                }
                                
                                return btoa(binary);
                            }
                            
                            const base64Audio = arrayBufferToBase64(arrayBuffer);
                            
                            // 检查音频大小，给用户提示
                            const audioSizeMB = (arrayBuffer.byteLength / (1024 * 1024)).toFixed(2);
                            console.log('音频大小: ' + audioSizeMB + 'MB');
                            
                            if (audioSizeMB > 10) {
                                addMessage('系统', '音频较大(' + audioSizeMB + 'MB)，处理可能需要更长时间...', 'ai-message');
                            }
                            
                            if (websocket.readyState === WebSocket.OPEN) {
                                websocket.send(JSON.stringify({
                                    type: 'audio',
                                    data: base64Audio,
                                    mimeType: mimeType,
                                    voiceprintVerify: document.getElementById('enableVoiceprintVerify').checked
                                }));
                            } else {
                                addMessage('系统', 'WebSocket连接已断开，请刷新页面重试', 'user-message');
                            }
                        } catch (error) {
                            console.error('音频处理错误详情:', error);
                            addMessage('系统', '音频处理失败: ' + error.message, 'user-message');
                        }
                    };
                    
                    mediaRecorder.onerror = (event) => {
                        addMessage('系统', '录音过程中出现错误: ' + event.error, 'user-message');
                    };
                    
                    mediaRecorder.start(1000); // 每秒收集一次数据
                    startBtn.disabled = true;
                    stopBtn.disabled = false;
                    
                    // 开始计时
                    let recordingStartTime = Date.now();
                    let recordingTimer = setInterval(() => {
                        const elapsed = Math.floor((Date.now() - recordingStartTime) / 1000);
                        const minutes = Math.floor(elapsed / 60);
                        const seconds = elapsed % 60;
                                                    stopBtn.textContent = '停止录音 (' + minutes + ':' + seconds.toString().padStart(2, '0') + ')';
                        
                        // 提醒用户不要录制过长的音频
                        if (elapsed === 60) {
                            addMessage('提示', '录音已超过1分钟，建议及时停止以获得更好的处理效果', 'ai-message');
                        } else if (elapsed === 180) {
                            addMessage('提示', '录音已超过3分钟，过长的音频可能导致处理缓慢', 'ai-message');
                        }
                    }, 1000);
                    
                    // 停止计时的函数
                    window.stopRecordingTimer = () => {
                        if (recordingTimer) {
                            clearInterval(recordingTimer);
                            recordingTimer = null;
                            stopBtn.textContent = '停止录音';
                        }
                    };
                    
                    addMessage('系统', '开始录音... (建议录音时长: 10秒-2分钟)', 'ai-message');
                    
                } catch (error) {
                    console.error('录音错误:', error);
                    let errorMessage = '无法访问麦克风: ';
                    
                    if (error.name === 'NotAllowedError') {
                        errorMessage += '麦克风权限被拒绝，请在浏览器设置中允许访问麦克风';
                    } else if (error.name === 'NotFoundError') {
                        errorMessage += '未找到麦克风设备，请检查您的音频设备';
                    } else if (error.name === 'NotSupportedError') {
                        errorMessage += '浏览器不支持音频录制';
                    } else if (error.name === 'NotReadableError') {
                        errorMessage += '麦克风被其他应用占用';
                    } else {
                        errorMessage += error.message || '未知错误';
                    }
                    
                    addMessage('系统', errorMessage, 'user-message');
                }
            }
            
            // 停止录音
            stopBtn.addEventListener('click', () => {
                stopRecording();
            });
            
            // 停止录音函数
            function stopRecording() {
                if (mediaRecorder && mediaRecorder.state !== 'inactive') {
                    mediaRecorder.stop();
                    
                    // 停止计时
                    if (window.stopRecordingTimer) {
                        window.stopRecordingTimer();
                    }
                    
                    // 停止所有音频轨道
                    if (mediaRecorder.stream) {
                        mediaRecorder.stream.getTracks().forEach(track => {
                            track.stop();
                            console.log('音频轨道已停止:', track.kind);
                        });
                    }
                    
                    isRecording = false;
                    
                    // 更新UI状态
                    if (!vadEnabled) {
                        startBtn.disabled = false;
                        stopBtn.disabled = true;
                    }
                    recordingStatus.textContent = '录音状态: 未录音';
                    addMessage('系统', '录音已停止，正在处理...', 'ai-message');
                }
            }
            
            // 清空对话
            clearBtn.addEventListener('click', () => {
                output.innerHTML = '';
                // 清理存储的音频数据
                for (let audioId in audioStorage) {
                    if (audioStorage[audioId].audioUrl) {
                        URL.revokeObjectURL(audioStorage[audioId].audioUrl);
                    }
                }
                // 清空音频存储
                Object.keys(audioStorage).forEach(key => delete audioStorage[key]);
                console.log('已清理音频数据');
            });
            
            // 声纹识别相关函数
            function showVoiceprintModal(title) {
                document.getElementById('modalTitle').textContent = title;
                document.getElementById('voiceprintModal').style.display = 'block';
                document.getElementById('userId').value = '';
                document.getElementById('userDescription').value = '';
                voiceprintAudioData = null;
                document.getElementById('voiceprintRecordingStatus').textContent = '未录音';
                
                // 根据模式设置按钮文本
                if (title === '声纹验证') {
                    document.getElementById('confirmVoiceprintBtn').textContent = '开始验证';
                    // 隐藏用户ID和描述输入框
                    document.getElementById('userId').parentElement.style.display = 'none';
                    document.getElementById('userDescription').parentElement.style.display = 'none';
                } else {
                    document.getElementById('confirmVoiceprintBtn').textContent = '确认注册';
                    // 显示用户ID和描述输入框
                    document.getElementById('userId').parentElement.style.display = 'block';
                    document.getElementById('userDescription').parentElement.style.display = 'block';
                }
                
                // 提示词已直接写在HTML中，无需隐藏
            }
            
            function hideVoiceprintModal() {
                document.getElementById('voiceprintModal').style.display = 'none';
                stopVoiceprintRecording();
            }
            
            async function startVoiceprintRecording() {
                try {
                    voiceprintStream = await navigator.mediaDevices.getUserMedia({ audio: true });
                    voiceprintMediaRecorder = new MediaRecorder(voiceprintStream);
                    voiceprintAudioChunks = [];
                    
                    voiceprintMediaRecorder.ondataavailable = (event) => {
                        voiceprintAudioChunks.push(event.data);
                    };
                    
                    voiceprintMediaRecorder.onstop = async () => {
                        try {
                            // 首先创建WebM blob
                            const webmBlob = new Blob(voiceprintAudioChunks, { type: 'audio/webm' });
                            
                            // 转换为WAV格式
                            const wavBlob = await convertToWav(webmBlob);
                            voiceprintAudioData = await blobToBase64(wavBlob);
                            
                            document.getElementById('voiceprintRecordingStatus').textContent = '录音完成 (WAV格式, ' + voiceprintAudioData.length + ' 字符)';
                            console.log('声纹录音完成，WAV格式，数据长度:', voiceprintAudioData.length);
                        } catch (error) {
                            console.error('声纹录音处理失败:', error);
                            document.getElementById('voiceprintRecordingStatus').textContent = '录音处理失败';
                            voiceprintAudioData = null;
                        }
                    };
                    
                    voiceprintMediaRecorder.start();
                    voiceprintRecording = true;
                    document.getElementById('recordVoiceprintBtn').textContent = '停止录音';
                    document.getElementById('recordVoiceprintBtn').style.backgroundColor = '#28a745';
                    document.getElementById('voiceprintRecordingStatus').textContent = '正在录音...';
                    
                } catch (error) {
                    console.error('声纹录音失败:', error);
                    addMessage('系统', '声纹录音失败: ' + error.message, 'user-message');
                }
            }
            
            function stopVoiceprintRecording() {
                if (voiceprintMediaRecorder && voiceprintRecording) {
                    voiceprintMediaRecorder.stop();
                    voiceprintRecording = false;
                    document.getElementById('recordVoiceprintBtn').textContent = '开始录音';
                    document.getElementById('recordVoiceprintBtn').style.backgroundColor = '#dc3545';
                    
                    if (voiceprintStream) {
                        voiceprintStream.getTracks().forEach(track => track.stop());
                    }
                }
            }
            
            // 声纹注册
            document.getElementById('voiceprintRegisterBtn').addEventListener('click', () => {
                // 直接显示模态框，提示词已写死在HTML中
                showVoiceprintModal('声纹注册');
            });
            
            // 声纹验证
            document.getElementById('voiceprintVerifyBtn').addEventListener('click', async () => {
                // 显示声纹验证模态框
                showVoiceprintModal('声纹验证');
                
                // 修改模态框标题和按钮
                document.getElementById('modalTitle').textContent = '声纹验证';
                document.getElementById('confirmVoiceprintBtn').textContent = '开始验证';
                document.getElementById('confirmVoiceprintBtn').onclick = async () => {
                    if (!voiceprintAudioData) {
                        alert('请先录制声纹音频');
                        return;
                    }
                    
                    try {
                        const response = await fetch('/api/voiceprint/verify', {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/x-www-form-urlencoded',
                            },
                            body: new URLSearchParams({
                                audio_data: voiceprintAudioData
                            })
                        });
                        
                        const data = await response.json();
                        
                        if (data.success) {
                            if (data.is_match) {
                                addMessage('系统', '声纹验证通过！相似度: ' + data.similarity + ', 最佳匹配: ' + data.best_match, 'ai-message');
                                                          } else {
                                  addMessage('系统', '声纹验证失败！相似度: ' + data.similarity + ', 阈值: ' + data.threshold, 'ai-message');
                            }
                                                  } else {
                              addMessage('系统', '声纹验证失败: ' + data.message, 'ai-message');
                        }
                                          } catch (error) {
                          addMessage('系统', '声纹验证请求失败: ' + error.message, 'ai-message');
                    }
                    
                    hideVoiceprintModal();
                };
            });
            
            // 用户列表
            document.getElementById('voiceprintListBtn').addEventListener('click', async () => {
                try {
                    const response = await fetch('/api/voiceprint/users');
                    const data = await response.json();
                    
                    if (data.success) {
                        let userList = '用户列表:\\n';
                        if (data.users && data.users.length > 0) {
                            data.users.forEach(user => {
                                userList += '- ' + user.user_id + ' (' + (user.description || '无描述') + ') - ' + user.created_at + '\\n';
                            });
                        } else {
                            userList = '暂无注册用户';
                        }
                        addMessage('系统', userList, 'ai-message');
                        
                        // 更新用户数量显示
                        document.getElementById('voiceprintUserCount').textContent = '用户数量: ' + data.user_count;
                    } else {
                        addMessage('系统', '获取用户列表失败: ' + data.message, 'ai-message');
                    }
                } catch (error) {
                    addMessage('系统', '获取用户列表请求失败: ' + error.message, 'ai-message');
                }
            });
            
            // 删除用户
            document.getElementById('voiceprintDeleteBtn').addEventListener('click', async () => {
                const userId = prompt('请输入要删除的用户ID:');
                if (userId) {
                    try {
                        const response = await fetch('/api/voiceprint/users/' + userId, {
                            method: 'DELETE'
                        });
                        const data = await response.json();
                        
                        if (data.success) {
                            addMessage('系统', '用户 ' + userId + ' 删除成功', 'ai-message');
                            // 更新用户数量显示
                            document.getElementById('voiceprintUserCount').textContent = '用户数量: ' + data.user_count;
                        } else {
                            addMessage('系统', '删除用户失败: ' + data.message, 'ai-message');
                        }
                    } catch (error) {
                        addMessage('系统', '删除用户请求失败: ' + error.message, 'ai-message');
                    }
                }
            });
            
            // 设置阈值
            document.getElementById('setThresholdBtn').addEventListener('click', async () => {
                const threshold = parseFloat(document.getElementById('voiceprintThreshold').value);
                try {
                    const response = await fetch('/api/voiceprint/threshold', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/x-www-form-urlencoded',
                        },
                        body: new URLSearchParams({
                            threshold: threshold
                        })
                    });
                    const data = await response.json();
                    
                    if (data.success) {
                        addMessage('系统', '阈值设置成功: ' + data.threshold, 'ai-message');
                    } else {
                        addMessage('系统', '阈值设置失败: ' + data.message, 'ai-message');
                    }
                } catch (error) {
                    addMessage('系统', '阈值设置请求失败: ' + error.message, 'ai-message');
                }
            });
            
            // 阈值滑块
            document.getElementById('voiceprintThreshold').addEventListener('input', (e) => {
                document.getElementById('thresholdValue').textContent = e.target.value;
            });
            
            // 声纹录音按钮
            document.getElementById('recordVoiceprintBtn').addEventListener('click', () => {
                if (voiceprintRecording) {
                    stopVoiceprintRecording();
                } else {
                    startVoiceprintRecording();
                }
            });
            
            // 取消声纹操作
            document.getElementById('cancelVoiceprintBtn').addEventListener('click', hideVoiceprintModal);
            
            // 确认声纹操作
            document.getElementById('confirmVoiceprintBtn').addEventListener('click', async () => {
                const modalTitle = document.getElementById('modalTitle').textContent;
                
                if (modalTitle === '声纹验证') {
                    // 验证模式 - 已在上面处理
                    return;
                } else {
                    // 注册模式
                    const userId = document.getElementById('userId').value.trim();
                    const description = document.getElementById('userDescription').value.trim();
                    
                    if (!userId) {
                        alert('请输入用户ID');
                        return;
                    }
                    
                    console.log('检查声纹音频数据:', voiceprintAudioData ? '存在 (' + voiceprintAudioData.length + ' 字符)' : '不存在');
                    
                    if (!voiceprintAudioData) {
                        alert('请先录制声纹音频');
                        return;
                    }
                    
                    if (voiceprintAudioData.length < 100) {
                        alert('录音数据太短，请重新录制');
                        return;
                    }
                    
                    try {
                        const response = await fetch('/api/voiceprint/register', {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/x-www-form-urlencoded',
                            },
                            body: new URLSearchParams({
                                user_id: userId,
                                audio_data: voiceprintAudioData,
                                description: description
                            })
                        });
                        
                        const data = await response.json();
                        
                        if (data.success) {
                            addMessage('系统', '声纹注册成功: ' + data.message, 'ai-message');
                            // 更新用户数量显示
                            document.getElementById('voiceprintUserCount').textContent = '用户数量: ' + data.user_count;
                        } else {
                            addMessage('系统', '声纹注册失败: ' + data.message, 'ai-message');
                        }
                    } catch (error) {
                        addMessage('系统', '声纹注册请求失败: ' + error.message, 'ai-message');
                    }
                    
                    hideVoiceprintModal();
                }
            });
            
            // 更新声纹状态显示
            function updateVoiceprintStatus() {
                const checkbox = document.getElementById('enableVoiceprintVerify');
                const statusElement = document.getElementById('voiceprintStatus');
                const userCountElement = document.getElementById('voiceprintUserCount');
                
                if (checkbox.checked) {
                    // 复选框已勾选，检查是否有注册用户
                    const userCountText = userCountElement.textContent;
                    const userCount = parseInt(userCountText.match(/\d+/)) || 0;
                    
                    if (userCount > 0) {
                        statusElement.textContent = '声纹状态: 已启用';
                    } else {
                        statusElement.textContent = '声纹状态: 已启用 (无注册用户)';
                    }
                } else {
                    // 复选框未勾选
                    statusElement.textContent = '声纹状态: 未启用';
                }
            }
            
            // 页面加载时初始化
            window.addEventListener('load', () => {
                connectWebSocket();
                
                // 检查浏览器支持并显示状态
                if (checkBrowserSupport()) {
                    addMessage('系统', '浏览器支持录音功能，点击"开始录音"开始对话', 'ai-message');
                } else {
                    addMessage('系统', '浏览器不支持录音，请使用最新版本的Chrome、Firefox或Safari', 'user-message');
                }
                
                // 添加复选框事件监听器
                document.getElementById('enableVoiceprintVerify').addEventListener('change', updateVoiceprintStatus);
                
                // 延迟获取声纹状态
                setTimeout(async () => {
                    try {
                        const response = await fetch('/api/voiceprint/users');
                        const data = await response.json();
                        
                        if (data.success) {
                            // 更新用户数量显示
                            document.getElementById('voiceprintUserCount').textContent = '用户数量: ' + data.user_count;
                        }
                    } catch (error) {
                        console.error('获取声纹用户列表失败:', error);
                    }
                }, 1000);
                
                // 初始化声纹状态
                updateVoiceprintStatus();
            });
        </script>
    </body>
    </html>
    """)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket连接处理"""
    await websocket_manager.connect(websocket)
    logger.info("新的WebSocket连接建立")
    
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            if message.get("type") == "audio":
                # 处理音频数据
                await handle_audio_message(websocket, message)

            else:
                logger.warning(f"收到未知消息类型: {message.get('type')}")
                
    except WebSocketDisconnect:
        websocket_manager.disconnect(websocket)
        logger.info("WebSocket连接已断开")
    except Exception as e:
        logger.error(f"WebSocket错误: {e}")
        await websocket.send_text(json.dumps({
            "type": "error",
            "content": f"处理错误: {str(e)}"
        }))

async def handle_audio_message(websocket: WebSocket, message: Dict):
    """处理音频消息"""
    try:
        # 解码音频数据
        audio_data = message.get("data")
        if not audio_data:
            logger.warning("收到空的音频数据")
            await websocket.send_text(json.dumps({
                "type": "error",
                "content": "音频数据为空，请重新录音"
            }))
            return
        
        # 检查音频数据是否太短（Base64编码后的大小）
        if len(audio_data) < 100:  # Base64编码的音频数据至少应该有100个字符
            logger.warning(f"音频数据太短: {len(audio_data)} 字符")
            await websocket.send_text(json.dumps({
                "type": "error",
                "content": "音频数据太短，请录制更长的音频"
            }))
            return
        
        # 检查音频数据大小（Base64编码后的大小）
        audio_size_mb = len(audio_data) * 3 / 4 / (1024 * 1024)  # Base64解码后的近似大小
        logger.info(f"接收到音频数据，估计大小: {audio_size_mb:.2f}MB")
        
        # 设置音频大小限制（默认50MB）
        max_audio_size_mb = 50
        if audio_size_mb > max_audio_size_mb:
            await websocket.send_text(json.dumps({
                "type": "error",
                "content": f"音频文件过大({audio_size_mb:.2f}MB)，请录制较短的音频（最大{max_audio_size_mb}MB）"
            }))
            return
        
        # 获取音频格式
        mime_type = message.get("mimeType", "audio/webm")
        
        # 检查前端是否启用了声纹验证
        voiceprint_verify_enabled = message.get("voiceprintVerify", True)
        
        # 如果启用了声纹验证且有注册的声纹，则进行声纹验证
        current_user = None  # 存储当前用户信息
        
        if voiceprint_verify_enabled and voiceprint_processor and voiceprint_processor.voiceprint_db:
            logger.info("前端启用了声纹验证，检测到已注册的声纹，开始声纹验证...")
            await websocket.send_text(json.dumps({
                "type": "status",
                "content": "正在进行声纹验证..."
            }))
            
            try:
                # 进行声纹验证
                verify_result = voiceprint_processor.verify_voiceprint(audio_data.encode('utf-8'))
                
                if not verify_result["success"]:
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "content": f"声纹验证失败: {verify_result['message']}"
                    }))
                    return
                
                if not verify_result["is_match"]:
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "content": f"声纹验证未通过 (相似度: {verify_result['similarity']:.3f})，请使用注册的声纹进行语音交互"
                    }))
                    return
                
                # 获取用户信息
                current_user = verify_result['best_match']
                user_info = voiceprint_processor.voiceprint_db.get(current_user, {})
                user_description = user_info.get('description', current_user)
                
                logger.info(f"声纹验证通过，用户: {current_user} ({user_description}), 相似度: {verify_result['similarity']:.3f}")
                await websocket.send_text(json.dumps({
                    "type": "status",
                    "content": f"声纹验证通过，用户: {user_description}"
                }))
                
            except Exception as e:
                logger.error(f"声纹验证过程中出错: {e}")
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "content": f"声纹验证失败: {str(e)}"
                }))
                return
        elif voiceprint_verify_enabled and (not voiceprint_processor or not voiceprint_processor.voiceprint_db):
            logger.info("前端启用了声纹验证，但没有注册的声纹")
            await websocket.send_text(json.dumps({
                "type": "error",
                "content": "声纹验证已启用，但系统中没有注册的声纹，请先注册声纹或禁用声纹验证"
            }))
            return
        else:
            logger.info("声纹验证已禁用，跳过声纹验证")
        
        # 发送处理状态
        await websocket.send_text(json.dumps({
            "type": "status",
            "content": f"正在处理音频({audio_size_mb:.2f}MB)，请稍候..."
        }))
        
        # 使用音频处理器转换音频为文本，添加超时处理
        logger.info(f"开始处理音频数据 (格式: {mime_type}, 大小: {audio_size_mb:.2f}MB)")
        
        try:
            # 为长音频设置更长的超时时间
            timeout_seconds = max(60, int(audio_size_mb * 10))  # 至少60秒，大文件每MB增加10秒
            transcription = await asyncio.wait_for(
                audio_processor.process_audio(audio_data, mime_type),
                timeout=timeout_seconds
            )
        except asyncio.TimeoutError:
            await websocket.send_text(json.dumps({
                "type": "error",
                "content": f"音频处理超时({timeout_seconds}秒)，请尝试录制较短的音频"
            }))
            return
        
        if transcription:
            # 发送转录结果
            await websocket.send_text(json.dumps({
                "type": "transcription",
                "content": transcription
            }))
            
            # 使用LLM处理转录文本
            logger.info(f"开始LLM处理: {transcription}")
            await websocket.send_text(json.dumps({
                "type": "status",
                "content": "正在生成AI回复..."
            }))
            
            # 如果有用户信息，将其添加到提示中
            if current_user:
                user_info = voiceprint_processor.voiceprint_db.get(current_user, {})
                user_description = user_info.get('description', current_user)
                logger.info(f"LLM处理时包含用户信息: {user_description}")
                ai_response = await llm_handler.process_text_with_user(transcription, user_description)
            else:
                ai_response = await llm_handler.process_text(transcription)
            
            # 发送AI回复
            await websocket.send_text(json.dumps({
                "type": "ai_response",
                "content": ai_response
            }))
            
            # 如果启用TTS，生成语音
            if tts_processor and config.tts_enabled and ai_response:
                logger.info("开始TTS转换...")
                await websocket.send_text(json.dumps({
                    "type": "status",
                    "content": "正在生成语音..."
                }))
                
                try:
                    # 生成语音
                    audio_bytes = await tts_processor.text_to_speech(ai_response)
                    
                    if audio_bytes:
                        # 转换为Base64
                        audio_base64 = tts_processor.audio_to_base64(audio_bytes)
                        
                        # 发送音频数据
                        await websocket.send_text(json.dumps({
                            "type": "tts_audio",
                            "content": audio_base64,
                            "sample_rate": 24000  # GPT-SoVITS 默认采样率
                        }))
                        
                        logger.info("TTS转换完成")
                    else:
                        logger.warning("TTS转换失败")
                        
                except Exception as e:
                    logger.error(f"TTS转换时出错: {e}")
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "content": f"语音生成失败: {str(e)}"
                    }))
            
        else:
            await websocket.send_text(json.dumps({
                "type": "error",
                "content": "音频转录失败，可能音频质量较差或包含较少语音内容"
            }))
            
    except Exception as e:
        logger.error(f"处理音频消息时出错: {e}")
        await websocket.send_text(json.dumps({
            "type": "error",
            "content": f"处理音频时出错: {str(e)}"
        }))



@app.get("/api/voiceprint/users")
async def get_voiceprint_users():
    """获取声纹用户列表 - HTTP接口"""
    try:
        if not voiceprint_processor:
            return {"success": False, "message": "声纹功能不可用"}
        
        users = voiceprint_processor.list_users()
        return {
            "success": True,
            "users": users,
            "user_count": len(users)
        }
        
    except Exception as e:
        logger.error(f"获取声纹用户列表失败: {e}")
        return {"success": False, "message": f"获取用户列表失败: {str(e)}"}

@app.delete("/api/voiceprint/users/{user_id}")
async def delete_voiceprint_user(user_id: str):
    """删除声纹用户 - HTTP接口"""
    try:
        if not voiceprint_processor:
            return {"success": False, "message": "声纹功能不可用"}
        
        result = voiceprint_processor.delete_user(user_id)
        
        # 如果删除成功，添加用户数量信息
        if result.get("success"):
            users = voiceprint_processor.list_users()
            result["user_count"] = len(users)
        
        return result
        
    except Exception as e:
        logger.error(f"声纹删除失败: {e}")
        return {"success": False, "message": f"声纹删除失败: {str(e)}"}

@app.post("/api/voiceprint/threshold")
async def set_voiceprint_threshold(threshold: float = Form(...)):
    """设置声纹验证阈值 - HTTP接口"""
    try:
        if not voiceprint_processor:
            return {"success": False, "message": "声纹功能不可用"}
        
        result = voiceprint_processor.set_threshold(threshold)
        return result
        
    except Exception as e:
        logger.error(f"声纹阈值设置失败: {e}")
        return {"success": False, "message": f"阈值设置失败: {str(e)}"}

@app.post("/api/voiceprint/register")
async def register_voiceprint(
    user_id: str = Form(...),
    description: str = Form(""),
    audio_data: str = Form(...)
):
    """注册声纹 - HTTP接口"""
    try:
        if not voiceprint_processor:
            return {"success": False, "message": "声纹功能不可用"}
        
        if not user_id or not audio_data:
            return {"success": False, "message": "缺少必要参数：user_id 或 audio_data"}
        
        # 注册声纹
        result = voiceprint_processor.register_voiceprint(
            user_id=user_id,
            audio_data=audio_data.encode('utf-8'),
            description=description
        )
        
        # 如果注册成功，添加用户数量信息
        if result.get("success"):
            users = voiceprint_processor.list_users()
            result["user_count"] = len(users)
        
        return result
        
    except Exception as e:
        logger.error(f"声纹注册失败: {e}")
        return {"success": False, "message": f"声纹注册失败: {str(e)}"}

@app.post("/api/voiceprint/verify")
async def verify_voiceprint(audio_data: str = Form(...)):
    """验证声纹 - HTTP接口"""
    try:
        if not voiceprint_processor:
            return {"success": False, "message": "声纹功能不可用"}
        
        if not audio_data:
            return {"success": False, "message": "缺少音频数据"}
        
        # 验证声纹
        result = voiceprint_processor.verify_voiceprint(
            audio_data=audio_data.encode('utf-8')
        )
        
        return result
        
    except Exception as e:
        logger.error(f"声纹验证失败: {e}")
        return {"success": False, "message": f"声纹验证失败: {str(e)}"}

@app.get("/api/voiceprint/info")
async def get_voiceprint_info():
    """获取声纹系统信息 - HTTP接口"""
    try:
        if not voiceprint_processor:
            return {"success": False, "message": "声纹功能不可用"}
        
        info = voiceprint_processor.get_info()
        users = voiceprint_processor.list_users()
        
        return {
            "success": True,
            "info": info,
            "users": users,
            "user_count": len(users)
        }
        
    except Exception as e:
        logger.error(f"获取声纹信息失败: {e}")
        return {"success": False, "message": f"获取声纹信息失败: {str(e)}"}

@app.get("/health")
async def health_check():
    """健康检查接口"""
    return {"status": "healthy", "message": "MyVoice服务正常运行"}

def main():
    """主函数"""
    print_config()
    logger.info("启动MyVoice语音助手服务...")
    uvicorn.run(
        "main:app",
        host=config.host,
        port=config.port,
        log_level=config.log_level.lower(),
        reload=config.reload
    )

if __name__ == "__main__":
    main() 