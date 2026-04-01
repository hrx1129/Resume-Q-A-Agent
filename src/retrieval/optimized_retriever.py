"""
优化的检索模块
包含缓存、批量检索、混合检索等功能
"""
import hashlib
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from functools import lru_cache
import pickle
from datetime import datetime, timedelta

from src.utils.logger import rag_logger


class CacheManager:
    """缓存管理器"""
    
    def __init__(self, cache_dir: Path = Path("./cache"), ttl: int = 3600):
        """
        Args:
            cache_dir: 缓存目录
            ttl: 缓存过期时间（秒）
        """
        self.cache_dir = cache_dir
        self.ttl = ttl
        cache_dir.mkdir(exist_ok=True)
    
    def _get_cache_key(self, question: str, top_k: int) -> str:
        """生成缓存键"""
        content = f"{question}_{top_k}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _get_cache_path(self, cache_key: str) -> Path:
        """获取缓存文件路径"""
        return self.cache_dir / f"{cache_key}.pkl"
    
    def get(self, question: str, top_k: int) -> Optional[Dict]:
        """获取缓存"""
        cache_key = self._get_cache_key(question, top_k)
        cache_path = self._get_cache_path(cache_key)
        
        if not cache_path.exists():
            return None
        
        try:
            with open(cache_path, 'rb') as f:
                cache_data = pickle.load(f)
            
            # 检查是否过期
            cache_time = cache_data.get('timestamp')
            if cache_time and datetime.now() - cache_time > timedelta(seconds=self.ttl):
                rag_logger.info(f"缓存过期: {cache_key}")
                return None
            
            rag_logger.info(f"命中缓存: {question[:30]}...")
            return cache_data.get('result')
            
        except Exception as e:
            rag_logger.error(f"读取缓存失败: {e}")
            return None
    
    def set(self, question: str, top_k: int, result: Dict):
        """设置缓存"""
        cache_key = self._get_cache_key(question, top_k)
        cache_path = self._get_cache_path(cache_key)
        
        try:
            cache_data = {
                'timestamp': datetime.now(),
                'result': result
            }
            with open(cache_path, 'wb') as f:
                pickle.dump(cache_data, f)
            rag_logger.info(f"缓存已保存: {question[:30]}...")
        except Exception as e:
            rag_logger.error(f"保存缓存失败: {e}")


class HybridRetriever:
    """混合检索器（向量 + 关键词）"""
    
    def __init__(self, vector_retriever, bm25_retriever=None):
        """
        Args:
            vector_retriever: 向量检索器
            bm25_retriever: BM25 检索器（可选）
        """
        self.vector_retriever = vector_retriever
        self.bm25_retriever = bm25_retriever
        self.alpha = 0.5  # 向量检索权重
    
    def hybrid_search(self, question: str, top_k: int = 3) -> List[Dict]:
        """
        混合检索
        
        Returns:
            List[Dict]: 检索结果列表
        """
        # 1. 向量检索
        vector_docs = self.vector_retriever.invoke(question)
        
        # 如果没有 BM25 检索器，直接返回向量检索结果
        if not self.bm25_retriever:
            return vector_docs[:top_k]
        
        # 2. BM25 检索
        bm25_docs = self.bm25_retriever.invoke(question)
        
        # 3. 融合结果（RRF - Reciprocal Rank Fusion）
        combined = self._reciprocal_rank_fusion(
            [vector_docs, bm25_docs], 
            top_k
        )
        
        return combined[:top_k]
    
    def _reciprocal_rank_fusion(self, doc_lists: List[List], k: int = 60) -> List:
        """
        RRF 融合算法
        """
        scores = {}
        
        for doc_list in doc_lists:
            for rank, doc in enumerate(doc_list):
                doc_id = doc.metadata.get('id', doc.page_content[:50])
                score = 1.0 / (k + rank + 1)
                scores[doc_id] = scores.get(doc_id, 0) + score
        
        # 按分数排序
        sorted_docs = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        
        # 返回原始文档对象
        result = []
        for doc_id, _ in sorted_docs[:len(doc_lists[0])]:
            for doc in doc_lists[0]:
                if doc.metadata.get('id', doc.page_content[:50]) == doc_id:
                    result.append(doc)
                    break
        
        return result


class BatchRetriever:
    """批量检索器"""
    
    def __init__(self, retriever, batch_size: int = 10):
        self.retriever = retriever
        self.batch_size = batch_size
    
    def batch_search(self, questions: List[str], top_k: int = 3) -> List[List[Dict]]:
        """
        批量检索
        
        Args:
            questions: 问题列表
            top_k: 每个问题返回的文档数
        
        Returns:
            List[List[Dict]]: 批量检索结果
        """
        results = []
        
        for i in range(0, len(questions), self.batch_size):
            batch = questions[i:i + self.batch_size]
            batch_results = []
            
            for question in batch:
                docs = self.retriever.invoke(question, top_k=top_k)
                batch_results.append(docs)
            
            results.extend(batch_results)
            rag_logger.info(f"批量检索完成: {len(batch)} 个问题")
        
        return results


class Reranker:
    """检索结果重排序器"""
    
    def __init__(self):
        self.model = None  # 可以接入重排序模型
        
    def rerank(self, question: str, docs: List[Dict], top_k: int = 3) -> List[Dict]:
        """
        重排序检索结果
        
        使用简单的相关性评分：基于关键词匹配和文档长度
        """
        scored_docs = []
        
        for doc in docs:
            # 计算相关性分数
            score = self._calculate_relevance(question, doc.page_content)
            scored_docs.append((score, doc))
        
        # 按分数排序
        scored_docs.sort(key=lambda x: x[0], reverse=True)
        
        return [doc for _, doc in scored_docs[:top_k]]
    
    def _calculate_relevance(self, question: str, content: str) -> float:
        """计算相关性分数"""
        # 1. 关键词匹配分数
        question_words = set(question.lower().split())
        content_words = set(content.lower().split())
        
        if not question_words:
            return 0.0
        
        keyword_score = len(question_words & content_words) / len(question_words)
        
        # 2. 长度惩罚（太短或太长都不好）
        length = len(content)
        if length < 50:
            length_penalty = 0.5
        elif length > 1000:
            length_penalty = 0.8
        else:
            length_penalty = 1.0
        
        # 3. 综合分数
        return keyword_score * length_penalty