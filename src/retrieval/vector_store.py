"""
向量数据库模块（优化版）
"""
from pathlib import Path
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.append(str(Path(__file__).parent.parent.parent))

from src.config import settings
from src.utils.logger import rag_logger
from src.retrieval.performance_monitor import perf_monitor, monitor


class CacheManager:
    """简单的内存缓存管理器"""
    
    def __init__(self, max_size: int = 100):
        self.cache = {}
        self.max_size = max_size
    
    def get(self, question: str, top_k: int) -> Optional[List[Dict]]:
        """获取缓存"""
        key = f"{question}_{top_k}"
        return self.cache.get(key)
    
    def set(self, question: str, top_k: int, docs: List[Dict]):
        """设置缓存"""
        key = f"{question}_{top_k}"
        # 如果缓存满了，删除最早的
        if len(self.cache) >= self.max_size:
            oldest_key = next(iter(self.cache))
            del self.cache[oldest_key]
        self.cache[key] = docs
        rag_logger.info(f"缓存已保存: {question[:30]}...")


class Reranker:
    """简单的结果重排序器"""
    
    def __init__(self):
        pass
    
    def rerank(self, question: str, docs: List[Dict], top_k: int = 3) -> List[Dict]:
        """
        重排序检索结果
        基于关键词匹配度
        """
        if not docs:
            return []
        
        scored_docs = []
        question_words = set(question.lower().split())
        
        for doc in docs:
            # 计算关键词匹配分数
            content = doc.get('content', '')
            content_words = set(content.lower().split())
            if question_words:
                score = len(question_words & content_words) / len(question_words)
            else:
                score = 0
            
            # 考虑文档长度（适中最好）
            length = len(content)
            if 100 < length < 800:
                score *= 1.2
            
            scored_docs.append((score, doc))
        
        # 按分数排序
        scored_docs.sort(key=lambda x: x[0], reverse=True)
        
        return [doc for _, doc in scored_docs[:top_k]]


class OptimizedVectorStore:
    """优化的向量存储"""
    
    def __init__(self):
        try:
            # 确保目录存在
            chroma_dir = Path(settings.CHROMA_PERSIST_DIR)
            chroma_dir.mkdir(parents=True, exist_ok=True)
            
            self.client = chromadb.PersistentClient(
                path=str(chroma_dir),
                settings=ChromaSettings(anonymized_telemetry=False)
            )
            self.collection = self.client.get_or_create_collection(
                name="resumes",
                metadata={"hnsw:space": "cosine"}
            )
            rag_logger.info(f"向量库初始化完成，共 {self.collection.count()} 个文档")
        except Exception as e:
            rag_logger.error(f"向量库初始化失败: {e}")
            raise
        
        self.cache_manager = CacheManager()
        self.reranker = Reranker()
    
    @monitor("vector_search")
    def search(self, question: str, top_k: int = 3, use_cache: bool = True) -> List[Dict]:
        """
        优化的检索
        
        Args:
            question: 查询问题
            top_k: 返回文档数
            use_cache: 是否使用缓存
        
        Returns:
            List[Dict]: 检索结果列表，每个包含 content 和 metadata
        """
        # 1. 检查缓存
        if use_cache:
            cached = self.cache_manager.get(question, top_k)
            if cached:
                rag_logger.info(f"命中缓存: {question[:30]}...")
                return cached
        
        try:
            # 2. 执行检索（多检索一些用于重排序）
            results = self.collection.query(
                query_texts=[question],
                n_results=min(top_k * 2, 20)  # 最多检索20个
            )
            
            # 3. 转换为字典格式
            docs = self._to_documents(results)
            
            if not docs:
                return []
            
            # 4. 重排序
            docs = self.reranker.rerank(question, docs, top_k)
            
            # 5. 保存缓存
            if use_cache:
                self.cache_manager.set(question, top_k, docs)
            
            return docs
            
        except Exception as e:
            rag_logger.error(f"检索失败: {e}")
            return []
    
    def _to_documents(self, results: dict) -> List[Dict]:
        """转换 ChromaDB 结果为字典格式"""
        docs = []
        
        if not results.get('documents') or not results['documents'][0]:
            return docs
        
        for i, content in enumerate(results['documents'][0]):
            # 获取元数据
            metadata = {}
            if results.get('metadatas') and results['metadatas'][0]:
                metadata = results['metadatas'][0][i] if i < len(results['metadatas'][0]) else {}
            
            # 获取距离分数（如果有）
            if results.get('distances') and results['distances'][0]:
                metadata['score'] = 1 - results['distances'][0][i] if i < len(results['distances'][0]) else 0
            
            docs.append({
                'content': content,
                'metadata': metadata
            })
        
        return docs
    
    def add_documents(self, documents: List[Dict[str, Any]]):
        """添加文档到向量库"""
        try:
            ids = []
            texts = []
            metadatas = []
            
            for i, doc in enumerate(documents):
                doc_id = f"doc_{self.collection.count() + i}_{hash(doc['content'])}"
                ids.append(doc_id)
                texts.append(doc['content'])
                metadatas.append(doc.get('metadata', {}))
            
            self.collection.add(
                ids=ids,
                documents=texts,
                metadatas=metadatas
            )
            rag_logger.info(f"成功添加 {len(documents)} 个文档")
            
        except Exception as e:
            rag_logger.error(f"添加文档失败: {e}")
            raise
    
    def get_stats(self) -> Dict:
        """获取统计信息"""
        return {
            'total_documents': self.collection.count(),
            'collection_name': self.collection.name,
        }


# 全局实例
vector_store = OptimizedVectorStore()


def get_retriever():
    """获取检索器（兼容旧接口）"""
    return vector_store