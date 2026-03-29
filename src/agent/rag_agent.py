import re
from langchain_ollama import OllamaLLM

from src.config import LLM_MODEL, TOPK
from src.retrieval.vector_store import get_retriever
from src.utils.deduplication import dedupe_docs
from src.utils.text_cleaner import normalize_pdf_text
from .prompt_templates import get_agent_prompt

# 初始化 LLM
llm = OllamaLLM(model=LLM_MODEL)

# 初始化检索器（单例模式，避免重复加载）
_retriever = None

def get_retriever_instance():
    global _retriever
    if _retriever is None:
        _retriever = get_retriever()
    return _retriever

def my_agent(question: str) -> str:
    # 1. 检索
    retriever = get_retriever_instance()
    docs = dedupe_docs(retriever.invoke(question))
    if not docs:
        return "我不知道。"

    # 2. 构建上下文
    context = "\n\n".join(
        [f"〈证据{i}〉\n{d.page_content}" for i, d in enumerate(docs, 1)]
    )

    # 3. 简单的关键词过滤（可选）
    if any(k in question for k in ["姓名", "学校", "专业"]) and all("Python" not in c.page_content for c in docs):
        return "我没有找到相关信息。"

    # 4. 生成回答
    prompt = get_agent_prompt(context, question)
    answer = normalize_pdf_text(llm.invoke(prompt).strip())

    # 5. 后处理
    answer = postprocess(answer)
    return answer

def postprocess(answer: str) -> str:
    # 如果回答包含“我不知道”，直接返回
    if "我不知道" in answer:
        return "我不知道"

    # 尝试提取第一个句号之前的内容
    match = re.search(r"^(.+?)[。！？]", answer)
    if match:
        return match.group(1) + "。"
    # 如果没有标点，取前50字
    return answer[:50] + ("..." if len(answer) > 50 else "")