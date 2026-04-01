"""
优化的文档切分策略
"""
from typing import List, Dict, Optional
import re
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).parent.parent.parent))

from src.utils.logger import rag_logger


class SmartChunker:
    """智能文档切分器（不依赖 langchain）"""
    
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        # 分隔符优先级
        self.separators = ["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""]
    
    def chunk_document(self, text: str, metadata: Optional[Dict] = None) -> List[Dict]:
        """
        智能切分文档
        
        Args:
            text: 文档文本
            metadata: 元数据
        
        Returns:
            List[Dict]: 切分后的文档块，每个包含 content 和 metadata
        """
        # 1. 预处理：清理文本
        text = self._clean_text(text)
        
        if not text:
            return []
        
        # 2. 切分
        chunks = self._split_text(text)
        
        # 3. 后处理：确保每个块有意义
        processed_chunks = []
        for i, chunk in enumerate(chunks):
            # 跳过过短的块
            if len(chunk.strip()) < 20:
                continue
            
            # 构建元数据
            chunk_metadata = metadata.copy() if metadata else {}
            chunk_metadata.update({
                'chunk_id': i,
                'chunk_size': len(chunk),
                'total_chunks': len(chunks)
            })
            
            processed_chunks.append({
                'content': chunk,
                'metadata': chunk_metadata
            })
        
        rag_logger.info(f"文档切分完成: {len(processed_chunks)} 个块")
        return processed_chunks
    
    def _clean_text(self, text: str) -> str:
        """清理文本"""
        # 移除多余空白行
        text = re.sub(r'\n\s*\n', '\n\n', text)
        # 移除首尾空白
        text = text.strip()
        # 移除不可见字符
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
        return text
    
    def _split_text(self, text: str) -> List[str]:
        """按分隔符切分文本"""
        chunks = []
        current_chunk = ""
        
        for separator in self.separators:
            if not text:
                break
                
            # 按当前分隔符切分
            parts = text.split(separator)
            
            for part in parts:
                if len(current_chunk) + len(part) < self.chunk_size:
                    current_chunk += part + separator
                else:
                    if current_chunk:
                        chunks.append(current_chunk.strip())
                    
                    # 如果 part 本身超过 chunk_size，继续切分
                    if len(part) > self.chunk_size:
                        # 递归切分长文本
                        sub_chunks = self._split_long_text(part)
                        chunks.extend(sub_chunks)
                        current_chunk = ""
                    else:
                        current_chunk = part + separator
            
            # 如果还有剩余，继续用下一个分隔符
            if current_chunk:
                text = current_chunk
                current_chunk = ""
            else:
                break
        
        # 添加最后一块
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def _split_long_text(self, text: str) -> List[str]:
        """切分超长文本"""
        chunks = []
        for i in range(0, len(text), self.chunk_size - self.chunk_overlap):
            chunk = text[i:i + self.chunk_size]
            if chunk.strip():
                chunks.append(chunk.strip())
        return chunks
    
    def chunk_by_paragraph(self, text: str, max_chunk_size: int = 1000) -> List[str]:
        """按段落切分"""
        # 按段落分割
        paragraphs = re.split(r'\n\s*\n', text)
        
        chunks = []
        current_chunk = ""
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            
            # 如果当前块加上新段落不超过限制
            if len(current_chunk) + len(para) < max_chunk_size:
                current_chunk += para + "\n\n"
            else:
                # 保存当前块
                if current_chunk:
                    chunks.append(current_chunk.strip())
                # 如果段落本身超过限制，继续切分
                if len(para) > max_chunk_size:
                    sub_chunks = self._split_long_text(para)
                    chunks.extend(sub_chunks)
                    current_chunk = ""
                else:
                    current_chunk = para + "\n\n"
        
        # 添加最后一块
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks


# 便捷函数
def chunk_text(text: str, chunk_size: int = 500, chunk_overlap: int = 50) -> List[str]:
    """快速切分文本"""
    chunker = SmartChunker(chunk_size, chunk_overlap)
    chunks = chunker._split_text(text)
    return [chunk for chunk in chunks if len(chunk.strip()) > 20]