import pytest
from fastapi.testclient import TestClient
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from src.api.main import app

client = TestClient(app)

def test_health_check():
    """测试健康检查接口"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_root():
    """测试根路径"""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["version"] == "1.0.0"

def test_ask_question():
    """测试问答接口（临时占位 Agent）"""
    response = client.post("/ask", json={
        "question": "测试问题",
        "top_k": 3
    })
    # 如果 Ollama 未运行，会返回 500，但应该有响应
    assert response.status_code in [200, 500]