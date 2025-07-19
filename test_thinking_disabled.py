#!/usr/bin/env python3
"""
Thinking 功能禁用测试脚本

测试 Ollama 的 thinking 功能是否被正确禁用
"""

import asyncio
import json
from llm_handler import LLMHandler

async def test_thinking_disabled():
    """测试 thinking 功能是否被禁用"""
    
    print("🧪 开始测试 thinking 功能禁用...")
    
    # 创建 LLM 处理器，明确禁用 thinking
    llm = LLMHandler(
        model_name="qwen3:14b",
        ollama_url="http://localhost:11434",
        max_tokens=512,
        temperature=0.7,
        memory_window=5,
        enable_thinking=False  # 明确禁用 thinking
    )
    
    # 测试容易触发 thinking 的问题
    test_questions = [
        "请帮我分析一下今天天气怎么样？",
        "你能解释一下量子物理的基本原理吗？",
        "请给我一个详细的计划来学习编程。",
        "你能帮我分析一下这个数学问题吗？1+1等于几？",
        "请给我一些关于健康饮食的建议。"
    ]
    
    thinking_indicators = [
        '<thinking>', '</thinking>',
        '<THINKING>', '</THINKING>',
        '<think>', '</think>',
        '<THINK>', '</THINK>',
        '思考：', '分析：', '让我想想',
        'thinking:', 'THINKING:',
        'Let me think', 'Let me analyze'
    ]
    
    print(f"\n📝 测试问题数量: {len(test_questions)}")
    print(f"🔍 检测的 thinking 标记: {thinking_indicators}")
    
    for i, question in enumerate(test_questions, 1):
        print(f"\n--- 测试 {i}: {question[:30]}... ---")
        
        try:
            # 获取 AI 回复
            response = await llm.process_text(question)
            
            if response:
                print(f"✅ AI 回复: {response[:100]}...")
                
                # 检查是否包含 thinking 标记
                found_thinking = []
                for indicator in thinking_indicators:
                    if indicator.lower() in response.lower():
                        found_thinking.append(indicator)
                
                if found_thinking:
                    print(f"❌ 发现 thinking 标记: {found_thinking}")
                    print(f"   完整回复: {response}")
                else:
                    print(f"✅ 无 thinking 标记")
                    
            else:
                print(f"❌ 未获得有效回复")
                
        except Exception as e:
            print(f"❌ 处理问题时出错: {e}")
    
    # 测试配置信息
    print(f"\n--- 配置信息 ---")
    handler_info = llm.get_handler_info()
    print(f"模型名称: {handler_info['model_name']}")
    print(f"Ollama URL: {handler_info['ollama_url']}")
    print(f"最大 Token: {handler_info['max_tokens']}")
    print(f"温度参数: {handler_info['temperature']}")
    print(f"记忆窗口: {handler_info['memory_window']}")
    print(f"LLM 已初始化: {handler_info['llm_initialized']}")
    
    # 检查模型可用性
    print(f"\n--- 模型可用性检查 ---")
    is_available = await llm.check_model_availability()
    if is_available:
        print(f"✅ 模型 {llm.model_name} 可用")
    else:
        print(f"❌ 模型 {llm.model_name} 不可用")
        print("请确保 Ollama 服务正在运行且模型已安装")

def main():
    """主函数"""
    print("=" * 60)
    print("🧠 Ollama Thinking 功能禁用测试")
    print("=" * 60)
    
    # 运行测试
    asyncio.run(test_thinking_disabled())
    
    print("\n" + "=" * 60)
    print("🏁 测试完成")
    print("=" * 60)
    print("\n💡 说明:")
    print("- 如果所有测试都没有发现 thinking 标记，说明禁用成功")
    print("- 如果发现 thinking 标记，可能需要检查 Ollama 模型配置")
    print("- 某些模型可能默认启用 thinking，需要在模型层面禁用")

if __name__ == "__main__":
    main() 