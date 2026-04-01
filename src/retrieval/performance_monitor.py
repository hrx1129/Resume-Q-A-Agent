"""
检索性能监控
"""
import time
import threading
from collections import defaultdict
from typing import Dict, List, Optional
from datetime import datetime
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent.parent))

from src.utils.logger import rag_logger


class PerformanceMonitor:
    """性能监控器"""
    
    def __init__(self):
        self.metrics = defaultdict(list)
        self._lock = threading.Lock()
    
    def record(self, operation: str, duration: float):
        """记录操作耗时"""
        with self._lock:
            self.metrics[operation].append({
                'duration': duration,
                'timestamp': datetime.now()
            })
            
            # 只保留最近 100 条记录
            if len(self.metrics[operation]) > 100:
                self.metrics[operation] = self.metrics[operation][-100:]
    
    def get_stats(self, operation: str) -> Dict:
        """获取统计数据"""
        if operation not in self.metrics:
            return {}
        
        durations = [m['duration'] for m in self.metrics[operation]]
        
        if not durations:
            return {}
        
        sorted_durations = sorted(durations)
        p95_index = int(len(sorted_durations) * 0.95)
        
        return {
            'count': len(durations),
            'avg': sum(durations) / len(durations),
            'min': min(durations),
            'max': max(durations),
            'p95': sorted_durations[p95_index] if p95_index < len(sorted_durations) else sorted_durations[-1]
        }
    
    def print_stats(self):
        """打印统计信息"""
        rag_logger.info("=== 检索性能统计 ===")
        for op in self.metrics:
            stats = self.get_stats(op)
            if stats:
                rag_logger.info(
                    f"{op}: avg={stats.get('avg', 0):.3f}s, "
                    f"p95={stats.get('p95', 0):.3f}s, "
                    f"count={stats.get('count', 0)}"
                )


# 全局性能监控器
perf_monitor = PerformanceMonitor()


def monitor(operation: str):
    """性能监控装饰器"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            start = time.time()
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                duration = time.time() - start
                perf_monitor.record(operation, duration)
        return wrapper
    return decorator