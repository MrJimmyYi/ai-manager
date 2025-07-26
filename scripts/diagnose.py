#!/usr/bin/env python3
"""
MyVoice 诊断脚本

帮助用户诊断和解决常见问题
"""

import sys
import subprocess
import platform
import requests
import os
from pathlib import Path

def print_section(title):
    """打印分节标题"""
    print("\n" + "=" * 50)
    print(f"📋 {title}")
    print("=" * 50)

def check_python():
    """检查Python环境"""
    print_section("Python环境检查")
    
    print(f"Python版本: {sys.version}")
    print(f"Python路径: {sys.executable}")
    print(f"操作系统: {platform.platform()}")
    
    if sys.version_info < (3, 10):
        print("❌ Python版本过低，需要3.10+")
        return False
    else:
        print("✅ Python版本符合要求")
        return True

def check_uv():
    """检查uv包管理器"""
    print_section("uv包管理器检查")
    
    try:
        result = subprocess.run(["uv", "--version"], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ uv版本: {result.stdout.strip()}")
            return True
        else:
            print("❌ uv命令执行失败")
            return False
    except FileNotFoundError:
        print("❌ uv未安装")
        print("安装命令: curl -LsSf https://astral.sh/uv/install.sh | sh")
        return False

def check_core_dependencies():
    """检查核心依赖"""
    print_section("核心依赖检查")
    
    core_deps = [
        ("langchain", "LangChain"),
        ("torch", "PyTorch"),
        ("fastapi", "FastAPI"),
        ("uvicorn", "Uvicorn"),
        ("pydantic", "Pydantic")
    ]
    
    missing_deps = []
    
    for module, name in core_deps:
        try:
            __import__(module)
            print(f"✅ {name}")
        except ImportError:
            print(f"❌ {name} 缺失")
            missing_deps.append(module)
    
    if missing_deps:
        print(f"\n缺失的核心依赖: {', '.join(missing_deps)}")
        print("安装命令: uv sync")
        return False
    
    return True

def check_audio_dependencies():
    """检查音频处理依赖"""
    print_section("音频处理依赖检查")
    
    audio_deps = [
        ("funasr", "FunASR (SenseVoice)"),
        ("modelscope", "ModelScope"),
        ("numpy", "NumPy")
    ]
    
    missing_deps = []
    
    for module, name in audio_deps:
        try:
            __import__(module)
            print(f"✅ {name}")
        except ImportError:
            print(f"❌ {name} 缺失")
            missing_deps.append(module)
    
    if missing_deps:
        print(f"\n缺失的音频依赖: {', '.join(missing_deps)}")
        return False
    
    return True

def check_tts_dependencies():
    """检查TTS依赖"""
    print_section("TTS依赖检查")
    
    tts_deps = [
        ("soundfile", "SoundFile"),
        ("torchaudio", "TorchAudio"),
        ("transformers", "Transformers"),
        ("librosa", "Librosa")
    ]
    
    missing_deps = []
    
    for module, name in tts_deps:
        try:
            __import__(module)
            print(f"✅ {name}")
        except ImportError:
            print(f"❌ {name} 缺失")
            missing_deps.append(module)
    
    # 检查CosyVoice
    try:
        from cosyvoice.cli.cosyvoice import CosyVoice
        print("✅ CosyVoice")
    except ImportError:
        print("❌ CosyVoice 缺失")
        missing_deps.append("cosyvoice")
    
    if missing_deps:
        print(f"\n缺失的TTS依赖: {', '.join(missing_deps)}")
        print("安装命令: python install_tts.py")
        return False
    
    return True

def check_ollama():
    """检查Ollama服务"""
    print_section("Ollama服务检查")
    
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            print("✅ Ollama服务运行正常")
            
            models = response.json().get("models", [])
            model_names = [model.get("name", "") for model in models]
            
            if "qwen3:14b" in model_names:
                print("✅ qwen3:14b模型已安装")
            else:
                print("❌ qwen3:14b模型未安装")
                print("安装命令: ollama pull qwen3:14b")
            
            print(f"已安装模型: {', '.join(model_names) if model_names else '无'}")
            return True
        else:
            print(f"❌ Ollama服务响应异常: {response.status_code}")
            return False
    except requests.RequestException as e:
        print(f"❌ 无法连接Ollama服务: {e}")
        print("启动命令: ollama serve")
        return False

def check_config_files():
    """检查配置文件"""
    print_section("配置文件检查")
    
    files_to_check = [
        (".env", "环境变量配置"),
        ("main.py", "主应用文件"),
        ("config.py", "配置文件"),
        ("audio_processor.py", "音频处理器"),
        ("tts_processor.py", "TTS处理器"),
        ("llm_handler.py", "LLM处理器"),
        ("pyproject.toml", "项目配置")
    ]
    
    missing_files = []
    
    for filename, description in files_to_check:
        file_path = Path(filename)
        if file_path.exists():
            print(f"✅ {description} ({filename})")
        else:
            print(f"❌ {description} ({filename}) 缺失")
            missing_files.append(filename)
    
    if missing_files:
        print(f"\n缺失的文件: {', '.join(missing_files)}")
        return False
    
    return True

def check_memory_disk():
    """检查系统资源"""
    print_section("系统资源检查")
    
    try:
        import psutil
        
        # 检查内存
        memory = psutil.virtual_memory()
        memory_gb = memory.total / (1024**3)
        print(f"总内存: {memory_gb:.1f} GB")
        print(f"可用内存: {memory.available / (1024**3):.1f} GB")
        
        if memory_gb < 8:
            print("⚠️  建议至少8GB内存以获得最佳性能")
        else:
            print("✅ 内存充足")
        
        # 检查磁盘空间
        disk = psutil.disk_usage('.')
        disk_free_gb = disk.free / (1024**3)
        print(f"可用磁盘空间: {disk_free_gb:.1f} GB")
        
        if disk_free_gb < 5:
            print("⚠️  磁盘空间不足，可能影响模型下载")
        else:
            print("✅ 磁盘空间充足")
        
        return True
        
    except ImportError:
        print("❌ 无法检查系统资源 (psutil未安装)")
        return False

def generate_report():
    """生成诊断报告"""
    print_section("诊断报告")
    
    checks = [
        ("Python环境", check_python()),
        ("uv包管理器", check_uv()),
        ("核心依赖", check_core_dependencies()),
        ("音频依赖", check_audio_dependencies()),
        ("TTS依赖", check_tts_dependencies()),
        ("Ollama服务", check_ollama()),
        ("配置文件", check_config_files()),
        ("系统资源", check_memory_disk())
    ]
    
    passed = sum(1 for _, result in checks if result)
    total = len(checks)
    
    print(f"\n检查结果: {passed}/{total} 项通过")
    
    failed_checks = [name for name, result in checks if not result]
    if failed_checks:
        print(f"失败的检查: {', '.join(failed_checks)}")
        
        print("\n🔧 建议的修复步骤:")
        print("1. 安装核心依赖: uv sync")
        print("2. 安装TTS依赖: python install_tts.py")
        print("3. 启动Ollama服务: ollama serve")
        print("4. 下载模型: ollama pull qwen3:14b")
        print("5. 运行应用: python start.py")
    else:
        print("✅ 所有检查都通过，可以正常运行应用！")

def main():
    """主函数"""
    print("🔍 MyVoice 诊断工具")
    print("此工具将检查您的环境配置和依赖项")
    
    generate_report()
    
    print("\n" + "=" * 50)
    print("诊断完成")
    print("=" * 50)

if __name__ == "__main__":
    main() 