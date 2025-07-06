#!/bin/bash

# MyVoice 应用部署脚本
# 用于自动化部署和启动MyVoice语音助手应用

set -e

echo "=================================================="
echo "🎤 MyVoice 语音助手 - 自动化部署脚本"
echo "=================================================="

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 打印带颜色的消息
print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

# 检查Python版本
check_python() {
    print_info "检查Python版本..."
    if ! command -v python3 &> /dev/null; then
        print_error "Python3未安装，请先安装Python 3.10+"
        exit 1
    fi
    
    python_version=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
    if [[ $(echo "$python_version >= 3.10" | bc -l) -eq 1 ]]; then
        print_success "Python版本检查通过: $python_version"
    else
        print_error "需要Python 3.10或更高版本，当前版本: $python_version"
        exit 1
    fi
}

# 安装uv包管理器
install_uv() {
    print_info "检查uv包管理器..."
    if ! command -v uv &> /dev/null; then
        print_info "正在安装uv包管理器..."
        curl -LsSf https://astral.sh/uv/install.sh | sh
        export PATH="$HOME/.local/bin:$PATH"
        print_success "uv包管理器安装成功"
    else
        print_success "uv包管理器已安装"
    fi
}

# 安装Python依赖
install_dependencies() {
    print_info "安装Python依赖..."
    uv sync
    print_success "Python依赖安装成功"
}

# 检查和安装Ollama
install_ollama() {
    print_info "检查Ollama..."
    if ! command -v ollama &> /dev/null; then
        print_info "正在安装Ollama..."
        
        # 检测操作系统
        if [[ "$OSTYPE" == "linux-gnu"* ]]; then
            curl -fsSL https://ollama.com/install.sh | sh
        elif [[ "$OSTYPE" == "darwin"* ]]; then
            if command -v brew &> /dev/null; then
                brew install ollama
            else
                print_error "请先安装Homebrew或手动安装Ollama"
                exit 1
            fi
        else
            print_error "不支持的操作系统，请手动安装Ollama"
            exit 1
        fi
        
        print_success "Ollama安装成功"
    else
        print_success "Ollama已安装"
    fi
}

# 启动Ollama服务
start_ollama() {
    print_info "启动Ollama服务..."
    
    # 检查Ollama是否已经运行
    if curl -s http://localhost:11434/api/tags &> /dev/null; then
        print_success "Ollama服务已在运行"
    else
        print_info "正在启动Ollama服务..."
        nohup ollama serve > /tmp/ollama.log 2>&1 &
        sleep 3
        
        # 等待服务启动
        local max_attempts=30
        local attempt=0
        while [ $attempt -lt $max_attempts ]; do
            if curl -s http://localhost:11434/api/tags &> /dev/null; then
                print_success "Ollama服务启动成功"
                break
            fi
            sleep 1
            ((attempt++))
        done
        
        if [ $attempt -eq $max_attempts ]; then
            print_error "Ollama服务启动失败"
            exit 1
        fi
    fi
}

# 下载Ollama模型
download_model() {
    print_info "检查qwen3:14b模型..."
    
    # 检查模型是否已安装
    if ollama list | grep -q "qwen3:14b"; then
        print_success "qwen3:14b模型已安装"
    else
        print_info "正在下载qwen3:14b模型（这可能需要一些时间）..."
        ollama pull qwen3:14b
        print_success "qwen3:14b模型下载成功"
    fi
}

# 创建环境变量文件
create_env_file() {
    print_info "创建环境变量文件..."
    
    if [ ! -f ".env" ]; then
        cat > .env << EOF
# MyVoice 环境变量配置
MYVOICE_APP_NAME=MyVoice
MYVOICE_PORT=8000
MYVOICE_OLLAMA_URL=http://localhost:11434
MYVOICE_OLLAMA_MODEL=qwen3:14b
MYVOICE_SENSEVOICE_MODEL=iic/SenseVoiceSmall
MYVOICE_SENSEVOICE_LANGUAGE=auto
MYVOICE_SENSEVOICE_USE_VAD=true
MYVOICE_LOG_LEVEL=INFO
EOF
        print_success "环境变量文件创建成功"
    else
        print_success "环境变量文件已存在"
    fi
}

# 运行应用
run_app() {
    print_info "启动MyVoice应用..."
    echo "=================================================="
    echo "🚀 应用启动中..."
    echo "请在浏览器中访问: http://localhost:8000"
    echo "按 Ctrl+C 停止应用"
    echo "=================================================="
    
    # 运行应用
    python3 start.py
}

# 主函数
main() {
    echo
    print_info "开始部署MyVoice语音助手..."
    echo
    
    # 执行部署步骤
    check_python
    install_uv
    install_dependencies
    install_ollama
    start_ollama
    download_model
    create_env_file
    
    echo
    print_success "部署完成！"
    echo
    
    # 询问是否立即启动应用
    read -p "是否立即启动应用？(y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        run_app
    else
        echo
        print_info "部署完成。要启动应用，请运行："
        echo "  python start.py"
        echo "  或者直接运行："
        echo "  python main.py"
        echo
    fi
}

# 错误处理
trap 'print_error "部署过程中发生错误，请检查日志"; exit 1' ERR

# 运行主函数
main "$@" 