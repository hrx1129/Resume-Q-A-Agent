import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 简历路径
RESUME_PATH = os.getenv("RESUME_PATH", os.path.join(BASE_DIR, "data", "example_resume.pdf"))

# 个人信息文件路径（可放在 data/ 下）
MY_INFO_PATH = os.getenv("MY_INFO_PATH", os.path.join(BASE_DIR, "data", "my_info.txt"))

# 向量库目录
CHROMA_DIR = os.getenv("CHROMA_DIR", os.path.join(BASE_DIR, "chroma_db"))

# 模型配置
LLM_MODEL = os.getenv("LLM_MODEL", "qwen2:1.5b")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "nomic-embed-text")
USE_HF_EMBEDDINGS = os.getenv("USE_HF_EMBEDDINGS", "false").lower() == "true"

# 检索配置
TOPK = int(os.getenv("TOPK", "4"))

# 是否使用重排序（预留）
USE_RERANK = os.getenv("USE_RERANK", "false").lower() == "true"

# 个人信息内容（从文件加载，如果文件不存在则使用默认提示）
def load_my_info():
    if os.path.exists(MY_INFO_PATH):
        with open(MY_INFO_PATH, "r", encoding="utf-8") as f:
            return f.read().strip()
    else:
        # 如果文件不存在，返回提示信息（可自定义）
        return "请将你的个人信息放在 data/my_info.txt 文件中，格式如：姓名：xxx\n学校：xxx\n..."