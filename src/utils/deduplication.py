from langchain_core.documents import Document
from .text_cleaner import normalize_pdf_text

def dedupe_docs(docs):
    """去掉检索到的完全重复片段，避免上下文里同一段出现两次。"""
    seen, out = set(), []
    for d in docs:
        text = normalize_pdf_text(d.page_content)
        if not text or text in seen:
            continue
        seen.add(text)
        out.append(Document(page_content=text, metadata=d.metadata))
    return out