import gradio as gr
import os
import sys

root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)
from src.agent.rag_agent import my_agent

def respond(message, history):
    """处理用户消息并返回回答"""
    # message: 用户输入的当前问题
    # history: 对话历史（自动维护）
    answer = my_agent(message)
    return answer

# 创建聊天界面
demo = gr.ChatInterface(
    fn=respond,
    title="简历问答 Agent",
    description="基于你个人简历的智能问答助手，可以询问你的技能、经历、求职方向等信息。",
    # theme="soft",  # 注释掉这一行
    examples=["你的专业是什么？", "你会哪些技能？", "你的求职方向？"],
)

if __name__ == "__main__":
    demo.launch(share=False)  # share=True 会生成公网链接，但需要网络