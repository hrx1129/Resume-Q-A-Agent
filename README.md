# 简历问答 Agent

基于 RAG（检索增强生成）的本地智能问答助手，使用 Ollama 运行大模型和嵌入模型，根据个人简历回答技能、经历等问题，保护隐私，无需联网。支持 **Web 界面**、**REST API**、**Docker 容器化部署**，并内置性能监控与日志系统。

## ✨ 特性

- 📄 **PDF 简历支持**：自动加载 PDF，智能清洗字间空格、数字拆分等文本噪音。
- 🧠 **本地向量检索**：基于 Chroma 持久化向量库，支持检索优化与缓存。
- 🔒 **隐私保护**：所有模型与数据均运行在本地，不依赖外部 API。
- 🛠 **模块化设计**：结构清晰，易于扩展（重排序、混合检索等）。
- 🌐 **多种交互方式**：
  - 命令行交互（CLI）
  - Gradio Web 聊天界面
  - REST API 服务（FastAPI）
- 🐳 **Docker 支持**：一键启动完整服务，无需手动配置 Python 环境。
- 📊 **性能监控**：记录各环节耗时（检索、LLM 生成），便于优化。
- 📝 **日志系统**：统一日志输出，支持文件与控制台。

## 📦 环境要求

- Python 3.9+ （本地运行方式）
- [Ollama](https://ollama.ai/) 已安装并运行，且已拉取模型：
  ```bash
  ollama pull qwen2:1.5b
  ollama pull nomic-embed-text
  ```
- （可选）Docker 与 Docker Compose（容器化部署方式）

## 🚀 快速开始

### 方式一：本地运行

1. **克隆仓库**
   ```bash
   git clone https://github.com/hrx1129/Resume-Q-A-Agent.git
   cd Resume-Q-A-Agent
   ```

2. **创建虚拟环境并安装依赖**
   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # Linux/Mac
   source venv/bin/activate
   pip install -r requirements.txt
   ```

3. **配置个人信息与简历**
   - 复制 `.env.example` 为 `.env`，修改 `RESUME_PATH` 指向你的简历 PDF。
   - 编辑 `data/my_info.txt`，填入你的姓名、学校、技能等信息。

4. **运行**
   - **命令行交互**：`python src/main.py`
   - **Gradio Web 界面**：`python src/web/gradio_app.py`
   - **API 服务**：`python src/api/main.py`（默认端口 8000，访问 `http://localhost:8000/docs` 查看交互文档）

### 方式二：Docker 部署（推荐）

1. **确保已安装 Docker 与 Docker Compose**
2. **准备配置文件**
   - 修改 `.env` 中的路径（使用容器内路径，如 `/app/data/resume.pdf`）
   - 将简历 PDF 放入 `data/` 目录
3. **构建并启动**
   ```bash
   docker-compose up -d
   ```
4. **访问服务**
   - Gradio 界面：`http://localhost:7860`
   - API 文档：`http://localhost:8000/docs`
5. **停止服务**：`docker-compose down` 或使用 `stop.bat`

> Windows 用户也可直接双击 `run.bat` 启动（需已配置好 Python 环境与 Ollama）。

## 📡 API 使用示例

启动 API 服务后，可通过 HTTP 请求调用问答接口：

```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "你的专业是什么？"}'
```

返回示例：
```json
{
  "answer": "我的专业是人工智能。",
  "processing_time": 3.21
}
```

详细接口定义请访问 `http://localhost:8000/docs`。

## 📁 项目结构

```
Resume-Q-A-Agent/
├── .env.example               # 环境变量模板
├── .gitignore                 # Git 忽略规则
├── docker-compose.yml         # Docker Compose 配置
├── Dockerfile                 # Docker 镜像构建文件
├── README.md                  # 项目说明
├── requirements.txt           # Python 依赖
├── run.bat / stop.bat         # Windows 快速启动/停止脚本
├── data/                      # 存放简历与个人信息（用户提供）
│   ├── example_resume.pdf
│   └── my_info.txt
├── src/
│   ├── __init__.py
│   ├── config.py              # 配置管理（加载 .env）
│   ├── main.py                # 命令行入口
│   ├── agent/                 # Agent 核心逻辑
│   │   ├── rag_agent.py       # 问答主流程
│   │   └── prompt_templates.py
│   ├── retrieval/             # 检索与重排序
│   │   ├── vector_store.py    # 向量库构建与检索器
│   │   ├── optimized_retriever.py  # 优化版检索器（缓存/批处理）
│   │   └── performance_monitor.py  # 性能监控
│   ├── utils/                 # 工具模块
│   │   ├── pdf_loader.py      # PDF 加载
│   │   ├── text_cleaner.py    # 文本清洗
│   │   ├── deduplication.py   # 文档去重
│   │   ├── chunking.py        # 文档分块策略
│   │   └── logger.py          # 日志配置
│   ├── web/                   # Gradio Web 界面
│   │   └── gradio_app.py
│   └── api/                   # FastAPI 服务
│       └── main.py
├── chroma_db/                 # 向量库持久化（自动生成）
├── logs/                      # 日志文件目录
└── tests/                     # 单元测试
```

## ⚙️ 配置说明

| 环境变量 | 说明 | 默认值 |
|----------|------|--------|
| `RESUME_PATH` | 简历 PDF 文件路径 | `data/example_resume.pdf` |
| `MY_INFO_PATH` | 个人信息文本路径 | `data/my_info.txt` |
| `CHROMA_DIR` | 向量库目录 | `chroma_db` |
| `LLM_MODEL` | Ollama 大模型名称 | `qwen2:1.5b` |
| `EMBEDDING_MODEL` | Ollama 嵌入模型名称 | `nomic-embed-text` |
| `TOPK` | 检索文档数量 | `4` |
| `USE_RERANK` | 是否启用重排序（预留） | `false` |
| `LOG_LEVEL` | 日志级别 | `INFO` |

更多配置请参考 `.env.example`。

## 📊 性能监控

系统会自动记录以下耗时并输出到日志：
- 文档检索耗时
- LLM 生成耗时
- 总请求处理时间

可通过 `performance_monitor.py` 查看历史统计。

## 🐛 常见问题

1. **Ollama 连接失败**  
   确保 Ollama 服务已启动（`ollama serve`），且模型已拉取。

2. **首次启动向量库构建慢**  
   正常现象，后续启动会直接加载已有索引。

3. **Gradio 界面无法启动**  
   检查是否安装了 `gradio`，或尝试升级：`pip install -U gradio`。

4. **Docker 容器内无法连接 Ollama**  
   - 若 Ollama 在宿主机运行，需在 `docker-compose.yml` 中设置 `extra_hosts` 或使用 `host.docker.internal`。
   - 推荐将 Ollama 也容器化运行。

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！新增功能前建议先开 Issue 讨论。

## 📄 许可证

本项目采用 [MIT 许可证](LICENSE)。

---

**享受你的智能简历助手！** 🚀
```
