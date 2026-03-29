import os
from langchain_community.document_loaders import PyPDFLoader
from .text_cleaner import normalize_pdf_text

def load_pdf_documents(path: str):
    """优先用 PyMuPDF 提取中文简历，通常比纯 PyPDF 少错字、少字间空格。未安装 pymupdf 时回退。"""
    try:
        from langchain_community.document_loaders import PyMuPDFLoader
        return PyMuPDFLoader(path).load()
    except Exception:
        return PyPDFLoader(path).load()