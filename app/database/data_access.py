"""
数据访问层
实现MySQL数据库操作，用于数据持久化存储
"""
from typing import Optional, Dict, List, Any
from app.models.models import User, UserProfile, Conversation, SessionLocal
from app.schemas.schemas import LearningPathStage
import json
from datetime import datetime

class UserDAO:
    """用户数据访问对象"""
    
    @staticmethod
    def get_user_by_user_id(user_id: str) -> Optional[User]:
        """
        根据用户ID获取用户信息
        
        Args:
            user_id: 用户ID
            
        Returns:
            User对象或None
        """
        db = SessionLocal()
        try:
            return db.query(User).filter(User.user_id == user_id).first()
        finally:
            db.close()
    
    @staticmethod
    def create_user(user_id: str, username: str = None, email: str = None) -> User:
        """
        创建新用户
        
        Args:
            user_id: 用户ID
            username: 用户名
            email: 邮箱
            
        Returns:
            User对象
        """
        db = SessionLocal()
        try:
            user = User(user_id=user_id, username=username, email=email)
            db.add(user)
            db.commit()
            db.refresh(user)
            return user
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()

class UserProfileDAO:
    """用户画像数据访问对象"""
    
    @staticmethod
    def get_user_profile(user_id: str) -> Optional[UserProfile]:
        """
        获取用户画像
        
        Args:
            user_id: 用户ID
            
        Returns:
            UserProfile对象或None
        """
        db = SessionLocal()
        try:
            return db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
        finally:
            db.close()
    
    @staticmethod
    def create_or_update_user_profile(
        user_id: str, 
        knowledge_level: str = "beginner",
        learning_style: str = "visual",
        interests: List[str] = None,
        progress: Dict[str, float] = None
    ) -> UserProfile:
        """
        创建或更新用户画像
        
        Args:
            user_id: 用户ID
            knowledge_level: 知识水平
            learning_style: 学习风格
            interests: 兴趣列表
            progress: 学习进度
            
        Returns:
            UserProfile对象
        """
        db = SessionLocal()
        try:
            # 检查用户画像是否存在
            profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
            
            if profile:
                # 更新现有画像
                profile.knowledge_level = knowledge_level
                profile.learning_style = learning_style
                profile.interests = json.dumps(interests or [])
                profile.progress = json.dumps(progress or {})
                profile.updated_at = datetime.utcnow()
            else:
                # 创建新画像
                profile = UserProfile(
                    user_id=user_id,
                    knowledge_level=knowledge_level,
                    learning_style=learning_style,
                    interests=json.dumps(interests or []),
                    progress=json.dumps(progress or {})
                )
                db.add(profile)
            
            db.commit()
            db.refresh(profile)
            return profile
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()
    
    @staticmethod
    def update_user_progress(user_id: str, subject: str, progress: float) -> bool:
        """
        更新用户学习进度
        
        Args:
            user_id: 用户ID
            subject: 学科
            progress: 进度值
            
        Returns:
            是否更新成功
        """
        db = SessionLocal()
        try:
            profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
            if not profile:
                return False
            
            # 解析现有进度数据
            progress_data = json.loads(profile.progress) if profile.progress else {}
            progress_data[subject] = progress
            
            # 更新进度
            profile.progress = json.dumps(progress_data)
            profile.updated_at = datetime.utcnow()
            
            db.commit()
            return True
        except Exception as e:
            db.rollback()
            print(f"更新用户进度时出错: {e}")
            return False
        finally:
            db.close()

class ConversationDAO:
    """对话记录数据访问对象"""
    
    @staticmethod
    def add_conversation(user_id: str, question: str, answer: str, sources: List[str] = None) -> Conversation:
        """
        添加对话记录
        
        Args:
            user_id: 用户ID
            question: 问题
            answer: 回答
            sources: 来源列表
            
        Returns:
            Conversation对象
        """
        db = SessionLocal()
        try:
            conversation = Conversation(
                user_id=user_id,
                question=question,
                answer=answer,
                sources=json.dumps(sources or [])
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
            return conversation
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()
    
    @staticmethod
    def get_conversation_history(user_id: str, limit: int = 3) -> List[Conversation]:
        """
        获取对话历史记录
        
        Args:
            user_id: 用户ID
            limit: 限制记录数
            
        Returns:
            Conversation对象列表
        """
        db = SessionLocal()
        try:
            return db.query(Conversation)\
                     .filter(Conversation.user_id == user_id)\
                     .order_by(Conversation.created_at.desc())\
                     .limit(limit)\
                     .all()
        finally:
            db.close()