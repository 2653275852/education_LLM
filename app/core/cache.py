"""
Redis缓存管理模块
实现分层缓存架构（短期对话缓存+长期用户偏好存储）
"""
import redis
import json
from typing import Any, Optional, Dict, List
from app.core.config import settings
from app.database.data_access import UserProfileDAO, ConversationDAO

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
    
    def add_conversation_history(self, user_id: str, question: str, answer: str, sources: List[str] = None, max_history: int = 3) -> bool:
        """
        添加对话历史记录（使用Redis List实现LRU缓存策略）
        
        Args:
            user_id: 用户ID
            question: 用户问题
            answer: AI回答
            sources: 信息来源列表
            max_history: 最大历史记录数，默认3轮对话
            
        Returns:
            是否添加成功
        """
        try:
            list_key = f"conversation_history:{user_id}"
            
            # 创建对话记录
            conversation = {
                "question": question,
                "answer": answer,
                "sources": sources or [],
                "timestamp": self.redis_client.time()[0]  # Unix时间戳
            }
            
            # 将对话记录添加到列表头部
            serialized_conversation = json.dumps(conversation, ensure_ascii=False)
            self.redis_client.lpush(list_key, serialized_conversation)
            
            # 限制列表长度为max_history
            self.redis_client.ltrim(list_key, 0, max_history - 1)
            
            # 设置过期时间（1小时）
            self.redis_client.expire(list_key, 3600)
            
            # 同时保存到MySQL数据库
            try:
                ConversationDAO.add_conversation(user_id, question, answer, sources)
            except Exception as e:
                print(f"保存对话记录到MySQL时出错: {e}")
            
            return True
        except Exception as e:
            print(f"添加对话历史记录时出错: {e}")
            return False
    
    def get_conversation_history(self, user_id: str) -> List[Dict[str, Any]]:
        """
        获取对话历史记录
        
        Args:
            user_id: 用户ID
            
        Returns:
            对话历史记录列表
        """
        try:
            list_key = f"conversation_history:{user_id}"
            history = self.redis_client.lrange(list_key, 0, -1)
            
            # 反序列化历史记录
            conversation_history = []
            for item in history:
                conversation_history.append(json.loads(item))
            
            # 按时间顺序排序（从旧到新）
            conversation_history.sort(key=lambda x: x["timestamp"])
            return conversation_history
        except Exception as e:
            print(f"获取对话历史记录时出错: {e}")
            return []
    
    def clear_conversation_history(self, user_id: str) -> bool:
        """
        清除对话历史记录
        
        Args:
            user_id: 用户ID
            
        Returns:
            是否清除成功
        """
        try:
            list_key = f"conversation_history:{user_id}"
            result = self.redis_client.delete(list_key)
            return result > 0
        except Exception as e:
            print(f"清除对话历史记录时出错: {e}")
            return False
    
    def set_user_preference(self, user_id: str, preference: Dict[str, Any], expire: int = 2592000) -> bool:
        """
        设置用户偏好（使用Redis Hash结构）
        
        Args:
            user_id: 用户ID
            preference: 用户偏好数据字典
            expire: 过期时间（秒），默认30天
            
        Returns:
            是否设置成功
        """
        try:
            # 使用HSET命令将字典存储为Hash
            hash_key = f"user_preference:{user_id}"
            result = self.redis_client.hset(hash_key, mapping=preference)
            
            # 设置过期时间
            self.redis_client.expire(hash_key, expire)
            
            # 同时保存到MySQL数据库
            try:
                # 解析偏好数据
                knowledge_level = preference.get("knowledge_level", "beginner")
                learning_style = preference.get("learning_style", "visual")
                
                # 解析JSON字符串字段
                try:
                    interests = json.loads(preference.get("interests", "[]"))
                except:
                    interests = []
                    
                try:
                    progress = json.loads(preference.get("progress", "{}"))
                except:
                    progress = {}
                
                UserProfileDAO.create_or_update_user_profile(
                    user_id=user_id,
                    knowledge_level=knowledge_level,
                    learning_style=learning_style,
                    interests=interests,
                    progress=progress
                )
            except Exception as e:
                print(f"保存用户偏好到MySQL时出错: {e}")
            
            return result >= 0
        except Exception as e:
            print(f"设置用户偏好时出错: {e}")
            return False
    
    def get_user_preference(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        获取用户偏好（使用Redis Hash结构）
        
        Args:
            user_id: 用户ID
            
        Returns:
            用户偏好数据字典，不存在则返回None
        """
        try:
            hash_key = f"user_preference:{user_id}"
            preference = self.redis_client.hgetall(hash_key)
            return preference if preference else None
        except Exception as e:
            print(f"获取用户偏好时出错: {e}")
            return None
    
    def update_user_preference_field(self, user_id: str, field: str, value: Any, expire: int = 2592000) -> bool:
        """
        更新用户偏好的特定字段
        
        Args:
            user_id: 用户ID
            field: 字段名
            value: 字段值
            expire: 过期时间（秒），默认30天
            
        Returns:
            是否更新成功
        """
        try:
            hash_key = f"user_preference:{user_id}"
            # 序列化复杂对象
            serialized_value = json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value
            result = self.redis_client.hset(hash_key, field, serialized_value)
            
            # 设置过期时间
            self.redis_client.expire(hash_key, expire)
            
            # 同时更新MySQL数据库
            try:
                if field == "progress":
                    # 如果是进度更新，需要特殊处理
                    try:
                        progress_data = json.loads(serialized_value) if isinstance(serialized_value, str) else value
                        # 这里需要进一步处理，因为progress_data可能包含多个学科的进度
                        # 在实际应用中，我们可能需要从完整数据中提取特定学科的进度
                        pass
                    except Exception as e:
                        print(f"处理进度更新时出错: {e}")
            except Exception as e:
                print(f"更新MySQL用户偏好字段时出错: {e}")
            
            return result >= 0
        except Exception as e:
            print(f"更新用户偏好字段时出错: {e}")
            return False
    
    def get_user_preference_field(self, user_id: str, field: str) -> Optional[Any]:
        """
        获取用户偏好的特定字段
        
        Args:
            user_id: 用户ID
            field: 字段名
            
        Returns:
            字段值，不存在则返回None
        """
        try:
            hash_key = f"user_preference:{user_id}"
            value = self.redis_client.hget(hash_key, field)
            if value:
                # 尝试反序列化，如果失败则返回原始值
                try:
                    return json.loads(value)
                except:
                    return value
            return None
        except Exception as e:
            print(f"获取用户偏好字段时出错: {e}")
            return None

# 全局缓存管理器实例
cache_manager = CacheManager()