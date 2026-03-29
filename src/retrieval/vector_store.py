import os

from langchain_community.embeddings import HuggingFaceEmbeddings, OllamaEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from src.config import (
    CHROMA_DIR,
    EMBEDDING_MODEL,
    RESUME_PATH,
    TOPK,
    USE_HF_EMBEDDINGS,
    load_my_info,
)
from src.utils.pdf_loader import load_pdf_documents
from src.utils.text_cleaner import normalize_pdf_text


def get_embeddings():
    if USE_HF_EMBEDDINGS:
        os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
        return HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    return OllamaEmbeddings(model=EMBEDDING_MODEL)


def build_or_load_vectorstore():
    # 1. 准备文档
    my_info_text = load_my_info()
    docs = [Document(page_content=my_info_text, metadata={"source": "my_info"})]
    if os.path.exists(RESUME_PATH):
        pdf_docs = load_pdf_documents(RESUME_PATH)
        for d in pdf_docs:
            d.metadata = {**(d.metadata or {}), "source": RESUME_PATH}
            d.page_content = normalize_pdf_text(d.page_content)
        docs.extend(pdf_docs)

    # 2. 分割
    splitter = RecursiveCharacterTextSplitter(
        separators=["\n\n", "\n", "。", "！", "？", "，", " ", ""],
        chunk_size=400,
        chunk_overlap=50,
        length_function=len
    )
    splits = splitter.split_documents(docs)

    # 3. 嵌入模型
    embeddings = get_embeddings()

    # 4. 加载或创建向量库
    if os.path.isdir(CHROMA_DIR) and os.listdir(CHROMA_DIR):
        db = Chroma(persist_directory=CHROMA_DIR, embedding_function=embeddings)
    else:
        db = Chroma.from_documents(splits, embeddings, persist_directory=CHROMA_DIR)

    return db

def get_retriever():
    db = build_or_load_vectorstore()
    # 暂时不加 rerank，直接返回基础检索器
    retriever = db.as_retriever(search_kwargs={"k": TOPK})
    return retriever