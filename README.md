# 简历问答 Agent

一个基于 RAG（检索增强生成）的智能问答助手，能够根据个人简历和知识库，回答关于你的个人信息、技能、经历等相关问题。使用本地部署的 Ollama 模型，保护隐私，无需联网（除首次下载模型外）。

## 特性

- 📄 **PDF 简历支持**：自动加载 PDF 简历，清洗文本中的字间空格、数字拆分等问题
- 🧠 **本地向量检索**：基于 Chroma 持久化向量库，检索速度快，无需重复构建
- 🔒 **隐私保护**：所有模型运行在本地，无需上传数据到云端
- 🛠 **模块化设计**：结构清晰，易于扩展（可方便地加入重排序、Web 界面等）
- 💬 **命令行交互**：简单易用的交互式问答

## 环境要求

- Python 3.9 或更高版本
- [Ollama](https://ollama.ai/) 已安装并运行
- 已拉取以下 Ollama 模型：
  ```bash
  ollama pull qwen2:1.5b
  ollama pull nomic-embed-text
  ```

## 安装与配置

### 1. 克隆仓库（或直接下载代码）

```bash
git clone https://github.com/yourusername/resume-qa-agent.git
cd resume-qa-agent
```

### 2. 创建虚拟环境（推荐）

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置环境变量

复制 `.env.example` 为 `.env`，并修改其中的配置：

```bash
cp .env.example .env
```

编辑 `.env`，至少修改 `RESUME_PATH` 为你的简历文件路径（可以是绝对路径或相对于项目根目录的路径）。

### 5. 放置简历文件

将你的简历 PDF 文件放在 `data/` 目录下（或任何你指定的路径），并确保 `.env` 中的 `RESUME_PATH` 指向该文件。

### 6. 配置个人信息

编辑 `data/my_info.txt` 文件，将示例内容替换为你自己的个人信息（如姓名、学校、技能、求职方向等）。格式自由，但建议每行一个信息。

> **注意**：首次运行时会自动构建向量库，并将分割后的文档存入 `chroma_db/` 目录。如果更换了嵌入模型，需要删除该目录后重新运行。

## 使用方式

### 命令行交互

```bash
python src/main.py
```

输入问题，例如：
```
请输入问题：xxx的专业是什么？
最终回答：xxx的专业是xxx。
```

输入 `exit` 或 `quit` 退出程序。

### Gradio Web 界面

如果你希望有 Web 界面，可以运行：

```bash
python src/web/gradio_app.py
```

然后在浏览器中打开显示的地址即可对话。（注：当前 `gradio_app.py` 为占位文件，需要自行实现或使用后续版本。）

## 配置说明

| 环境变量 | 说明 | 默认值 |
|----------|------|--------|
| `RESUME_PATH` | 简历 PDF 文件路径 | `data/example_resume.pdf` |
| `CHROMA_DIR` | 向量库持久化目录 | `chroma_db` |
| `LLM_MODEL` | 使用的 Ollama 大模型名称 | `qwen2:1.5b` |
| `EMBEDDING_MODEL` | 使用的 Ollama 嵌入模型名称 | `nomic-embed-text` |
| `USE_HF_EMBEDDINGS` | 是否使用 HuggingFace 嵌入（需联网） | `false` |
| `USE_RERANK` | 是否启用重排序（预留功能） | `false` |
| `TOPK` | 检索时返回的文档数量 | `4` |

## 项目结构

```
resume-qa-agent/
├── .env.example          # 环境变量模板
├── .gitignore            # Git 忽略规则
├── LICENSE               # MIT 许可证
├── README.md             # 本文件
├── requirements.txt      # Python 依赖
├── data/                 # 存放简历文件
│   └── example_resume.pdf
├── src/
│   ├── __init__.py
│   ├── config.py         # 配置加载
│   ├── main.py           # 命令行入口
│   ├── agent/            # Agent 核心
│   │   ├── __init__.py
│   │   ├── rag_agent.py  # 问答逻辑
│   │   └── prompt_templates.py
│   ├── retrieval/        # 检索模块
│   │   ├── __init__.py
│   │   └── vector_store.py
│   ├── utils/            # 工具函数
│   │   ├── __init__.py
│   │   ├── pdf_loader.py
│   │   ├── text_cleaner.py
│   │   └── deduplication.py
│   └── web/              # Web 界面（可选）
│       ├── __init__.py
│       └── gradio_app.py
├── chroma_db/            # 向量库持久化（自动生成）
└── tests/                # 单元测试（可选）
```

## 注意事项

- **首次运行**：如果 `chroma_db` 目录为空，会自动构建向量库，耗时取决于简历大小和机器性能。
- **更换嵌入模型**：如果更改 `EMBEDDING_MODEL` 或切换 `USE_HF_EMBEDDINGS`，需要删除 `chroma_db` 目录，否则检索结果会不准确。
- **PDF 文本清洗**：部分 PDF 提取文本时可能出现乱码或错字，这是源文件问题，建议使用可复制的 PDF 或尝试其他 PDF 生成方式。
- **隐私保护**：所有数据均在本地处理，不会上传到任何服务器。

## 贡献指南

欢迎提交 Issue 和 Pull Request！如果你想添加新功能（如重排序、支持更多文档格式），请先开 Issue 讨论。

## 许可证

本项目采用 [MIT 许可证](LICENSE)。

---

**享受你的智能简历助手！** 🚀