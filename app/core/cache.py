"""
Redis缓存管理模块
实现分层缓存架构（短期对话缓存+长期用户偏好存储）
"""
import redis
import json
from typing import Any, Optional
from app.core.config import settings

class CacheManager:
    """缓存管理器"""
    
    def __init__(self):
        """初始化Redis连接"""
        self.redis_client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            decode_responses=True
        )
    
    def set_short_term_cache(self, key: str, value: Any, expire: int = 3600) -> bool:
        """
        设置短期对话缓存
        
        Args:
            key: 缓存键
            value: 缓存值
            expire: 过期时间（秒），默认1小时
            
        Returns:
            是否设置成功
        """
        try:
            serialized_value = json.dumps(value, ensure_ascii=False)
            result = self.redis_client.setex(f"short_term:{key}", expire, serialized_value)
            return result
        except Exception as e:
            print(f"设置短期缓存时出错: {e}")
            return False
    
    def get_short_term_cache(self, key: str) -> Optional[Any]:
        """
        获取短期对话缓存
        
        Args:
            key: 缓存键
            
        Returns:
            缓存值，不存在则返回None
        """
        try:
            value = self.redis_client.get(f"short_term:{key}")
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            print(f"获取短期缓存时出错: {e}")
            return None
    
    def set_long_term_preference(self, user_id: str, preference: Any, expire: int = 2592000) -> bool:
        """
        设置长期用户偏好存储
        
        Args:
            user_id: 用户ID
            preference: 用户偏好数据
            expire: 过期时间（秒），默认30天
            
        Returns:
            是否设置成功
        """
        try:
            serialized_preference = json.dumps(preference, ensure_ascii=False)
            result = self.redis_client.setex(f"user_preference:{user_id}", expire, serialized_preference)
            return result
        except Exception as e:
            print(f"设置长期偏好时出错: {e}")
            return False
    
    def get_long_term_preference(self, user_id: str) -> Optional[Any]:
        """
        获取长期用户偏好
        
        Args:
            user_id: 用户ID
            
        Returns:
            用户偏好数据，不存在则返回None
        """
        try:
            preference = self.redis_client.get(f"user_preference:{user_id}")
            if preference:
                return json.loads(preference)
            return None
        except Exception as e:
            print(f"获取长期偏好时出错: {e}")
            return None
    
    def save_conversation_memory(self, user_id: str, memory: Any) -> bool:
        """
        保存对话记忆
        
        Args:
            user_id: 用户ID
            memory: 对话记忆数据
            
        Returns:
            是否保存成功
        """
        try:
            serialized_memory = json.dumps(memory, ensure_ascii=False)
            result = self.redis_client.set(f"conversation_memory:{user_id}", serialized_memory)
            return result
        except Exception as e:
            print(f"保存对话记忆时出错: {e}")
            return False
    
    def load_conversation_memory(self, user_id: str) -> Optional[Any]:
        """
        加载对话记忆
        
        Args:
            user_id: 用户ID
            
        Returns:
            对话记忆数据，不存在则返回None
        """
        try:
            memory = self.redis_client.get(f"conversation_memory:{user_id}")
            if memory:
                return json.loads(memory)
            return None
        except Exception as e:
            print(f"加载对话记忆时出错: {e}")
            return None

# 全局缓存管理器实例
cache_manager = CacheManager()