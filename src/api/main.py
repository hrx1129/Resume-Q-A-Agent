"""
FastAPI 入口 - 简历问答系统 API
"""

import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
sys.path.append(str(Path(__file__).parent.parent.parent))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List

# 导入日志模块
from src.utils.logger import api_logger

# ========== RAG Agent 适配器 ==========
class ResumeRAGAgent:
    """适配器类，包装你现有的 RAG 功能"""
    def __init__(self):
        api_logger.info("正在初始化 RAG Agent...")
        try:
            # 导入你的真实 agent
            from src.agent.rag_agent import ask_with_sources
            self.ask_func = ask_with_sources
            api_logger.info("✅ RAG Agent 初始化成功")
        except Exception as e:
            api_logger.error(f"❌ RAG Agent 初始化失败: {e}")
            raise
    
    def ask(self, question: str, top_k: int = 3) -> dict:
        """问答接口"""
        try:
            # 调用你的真实 agent
            result = self.ask_func(question, top_k=top_k)
            return result
        except Exception as e:
            api_logger.error(f"问答出错: {e}")
            return {
                "answer": f"处理问题时出错: {str(e)}",
                "sources": []
            }

# ========== FastAPI 应用 ==========
app = FastAPI(
    title="简历问答系统 API",
    description="基于 RAG 的简历智能问答系统",
    version="1.0.0"
)

# 添加 CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局 RAG Agent
rag_agent = None

@app.on_event("startup")
async def startup_event():
    """应用启动时初始化 RAG Agent"""
    global rag_agent
    try:
        rag_agent = ResumeRAGAgent()
        api_logger.info("✅ RAG Agent 初始化成功")
    except Exception as e:
        api_logger.error(f"❌ RAG Agent 初始化失败: {e}")
        # 如果真实 Agent 初始化失败，回退到临时占位
        class TempRAGAgent:
            def ask(self, question, top_k=3):
                return {
                    "answer": f"⚠️ 真实 Agent 未初始化。请检查配置。\n\n错误: {e}\n\n你的问题: {question}",
                    "sources": []
                }
        rag_agent = TempRAGAgent()
        api_logger.warning("⚠️ 使用临时占位 Agent")

@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭时清理资源"""
    global rag_agent
    if rag_agent:
        api_logger.info("🛑 应用关闭")

# ========== 请求/响应模型 ==========

class QuestionRequest(BaseModel):
    """问答请求"""
    question: str = Field(..., description="用户问题", min_length=1, max_length=500)
    top_k: int = Field(3, description="检索的文档数量", ge=1, le=10)

class AnswerResponse(BaseModel):
    """问答响应"""
    answer: str = Field(..., description="回答内容")
    sources: List[str] = Field(..., description="参考来源")
    question: str = Field(..., description="原始问题")

class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str
    version: str

# ========== API 端点 ==========

@app.get("/", response_model=HealthResponse, tags=["系统"])
async def root():
    """根路径 - 健康检查"""
    api_logger.info("健康检查请求")
    return {
        "status": "healthy",
        "version": "1.0.0"
    }

@app.get("/health", response_model=HealthResponse, tags=["系统"])
async def health_check():
    """健康检查接口"""
    if rag_agent is None:
        api_logger.error("健康检查失败: RAG Agent 未初始化")
        raise HTTPException(status_code=503, detail="RAG Agent 未初始化")
    
    api_logger.info("健康检查通过")
    return {
        "status": "healthy",
        "version": "1.0.0"
    }

@app.post("/ask", response_model=AnswerResponse, tags=["问答"])
async def ask_question(request: QuestionRequest):
    """
    问答接口
    
    - **question**: 用户问题
    - **top_k**: 检索的文档数量
    
    返回回答内容和参考来源
    """
    if rag_agent is None:
        api_logger.error("RAG Agent 未初始化")
        raise HTTPException(status_code=503, detail="RAG Agent 未初始化")
    
    try:
        # 调用 RAG Agent
        result = rag_agent.ask(
            question=request.question,
            top_k=request.top_k
        )
        
        api_logger.info(f"问答成功 - 问题: {request.question[:50]}...")
        
        return AnswerResponse(
            answer=result.get("answer", "抱歉，无法回答该问题"),
            sources=result.get("sources", []),
            question=request.question
        )
        
    except Exception as e:
        api_logger.error(f"问答失败: {e}, 问题: {request.question}")
        raise HTTPException(status_code=500, detail=f"问答处理失败: {str(e)}")

# ========== 运行入口 ==========
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.api.main:app",
        host="0.0.0.0",
        port=8888,
        reload=True
    )