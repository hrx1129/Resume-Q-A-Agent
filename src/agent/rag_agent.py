"""
RAG Agent 核心模块
"""
import sys
from pathlib import Path
# 添加 src 目录到路径
sys.path.append(str(Path(__file__).parent.parent))
import re
from langchain_ollama import OllamaLLM
from src.config import LLM_MODEL, TOPK, CHROMA_DIR, OLLAMA_BASE_URL
from src.retrieval.vector_store import get_retriever
from src.utils.deduplication import dedupe_docs
from src.utils.text_cleaner import normalize_pdf_text
from .prompt_templates import get_agent_prompt
from src.utils.logger import rag_logger

# 初始化 LLM（配置 Ollama 地址）
try:
    # 如果 langchain_ollama 支持 base_url 参数
    llm = OllamaLLM(model=LLM_MODEL, base_url=OLLAMA_BASE_URL)
    rag_logger.info(f"LLM 初始化成功: {LLM_MODEL}, 地址: {OLLAMA_BASE_URL}")
except Exception as e:
    # 如果不支持，尝试不传 base_url
    rag_logger.warning(f"LLM 初始化失败: {e}, 尝试使用默认配置")
    llm = OllamaLLM(model=LLM_MODEL)

# 初始化检索器（单例模式，避免重复加载）
_retriever = None

def get_retriever_instance():
    """获取检索器实例"""
    global _retriever
    if _retriever is None:
        _retriever = get_retriever()
    return _retriever


def my_agent(question: str) -> str:
    """原始问答函数"""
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
    """后处理回答"""
    # 如果回答包含“我不知道”，直接返回
    if "我不知道" in answer:
        return "我不知道"

    # 尝试提取第一个句号之前的内容
    match = re.search(r"^(.+?)[。！？]", answer)
    if match:
        return match.group(1) + "。"
    # 如果没有标点，取前50字
    return answer[:50] + ("..." if len(answer) > 50 else "")


# 创建一个问答函数，返回结构化数据
def ask_with_sources(question: str, top_k: int = 3, use_cache: bool = True) -> dict:
    """
    优化的问答接口（返回带来源的结构化数据）
    
    Args:
        question: 用户问题
        top_k: 检索文档数
        use_cache: 是否使用缓存
    
    Returns:
        dict: {"answer": str, "sources": list}
    """
    from src.utils.text_cleaner import normalize_pdf_text
    from src.retrieval.vector_store import get_retriever
    import re
    
    try:
        # 1. 获取检索器并检索
        retriever = get_retriever()
        
        # 检查检索器是否有 search 方法（优化版），否则使用 invoke
        if hasattr(retriever, 'search'):
            docs = retriever.search(question, top_k=top_k, use_cache=use_cache)
        else:
            # 兼容旧版本
            docs_raw = retriever.invoke(question)
            # 转换为字典格式
            docs = []
            for doc in docs_raw:
                if hasattr(doc, 'page_content'):
                    docs.append({
                        'content': doc.page_content,
                        'metadata': getattr(doc, 'metadata', {})
                    })
                else:
                    docs.append({
                        'content': str(doc),
                        'metadata': {}
                    })
        
        if not docs:
            return {
                "answer": "我没有找到相关信息。",
                "sources": []
            }
        
        # 2. 提取来源
        sources = []
        for doc in docs:
            if isinstance(doc, dict):
                metadata = doc.get('metadata', {})
                content = doc.get('content', '')
            else:
                metadata = getattr(doc, 'metadata', {})
                content = getattr(doc, 'page_content', str(doc))
            
            source = metadata.get("source", metadata.get("file_name", "未知文件"))
            if "\\" in source:
                source = source.split("\\")[-1]
            if "/" in source:
                source = source.split("/")[-1]
            sources.append(source)
        
        # 3. 构建上下文
        contexts = []
        for i, doc in enumerate(docs):
            if isinstance(doc, dict):
                content = doc.get('content', '')
            else:
                content = getattr(doc, 'page_content', str(doc))
            contexts.append(f"证据{i+1}:\n{content}")
        
        context = "\n\n".join(contexts)
        
        # 4. 生成回答
        prompt = get_agent_prompt(context, question)
        answer = llm.invoke(prompt).strip()
        answer = normalize_pdf_text(answer)
        
        # 5. 后处理
        if len(answer) > 200:
            match = re.search(r"^(.+?[。！？])", answer)
            if match:
                answer = match.group(1)
        
        return {
            "answer": answer,
            "sources": list(dict.fromkeys(sources))  # 去重
        }
        
    except Exception as e:
        rag_logger.error(f"问答出错: {e}")
        return {
            "answer": f"处理问题时出错: {str(e)}",
            "sources": []
        }