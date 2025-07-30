"""
学习路径推荐模块
基于用户画像和知识图谱生成个性化学习路径
"""
from typing import Dict, List, Any
from app.core.cache import cache_manager
from app.schemas.schemas import LearningPathStage
from app.database.data_access import UserProfileDAO
import json

class LearningPathRecommendation:
    """学习路径推荐系统"""
    
    def __init__(self):
        """初始化推荐系统"""
        pass
    
    def analyze_user_profile(self, user_id: str) -> Dict[str, Any]:
        """
        分析用户画像
        
        Args:
            user_id: 用户ID
            
        Returns:
            用户画像数据
        """
        # 获取用户长期偏好
        user_preference = cache_manager.get_user_preference(user_id)
        
        # 如果Redis中没有用户偏好数据，尝试从MySQL加载
        if not user_preference:
            try:
                db_profile = UserProfileDAO.get_user_profile(user_id)
                if db_profile:
                    # 将数据库中的数据转换为Redis Hash格式
                    user_preference = {
                        "knowledge_level": db_profile.knowledge_level,
                        "learning_style": db_profile.learning_style,
                        "interests": json.dumps(
                            json.loads(db_profile.interests) if db_profile.interests else []
                        ),
                        "progress": json.dumps(
                            json.loads(db_profile.progress) if db_profile.progress else {}
                        )
                    }
                    # 同步到Redis缓存
                    cache_manager.set_user_preference(user_id, user_preference)
                else:
                    # 数据库中也没有数据，初始化默认数据
                    default_preference = {
                        "knowledge_level": "beginner",
                        "learning_style": "visual",
                        "interests": json.dumps(["math", "science"]),  # 存储为JSON字符串
                        "progress": json.dumps({  # 存储为JSON字符串
                            "math": 0.0,
                            "science": 0.0
                        })
                    }
                    cache_manager.set_user_preference(user_id, default_preference)
                    user_preference = default_preference
            except Exception as e:
                print(f"从数据库加载用户画像时出错: {e}")
                # 出错时使用默认数据
                default_preference = {
                    "knowledge_level": "beginner",
                    "learning_style": "visual",
                    "interests": json.dumps(["math", "science"]),
                    "progress": json.dumps({
                        "math": 0.0,
                        "science": 0.0
                    })
                }
                cache_manager.set_user_preference(user_id, default_preference)
                user_preference = default_preference
        
        # 解析JSON字符串字段
        try:
            interests = json.loads(user_preference.get("interests", "[]"))
        except:
            interests = []
            
        try:
            progress = json.loads(user_preference.get("progress", "{}"))
        except:
            progress = {}
        
        return {
            "user_id": user_id,
            "knowledge_level": user_preference.get("knowledge_level", "beginner"),
            "learning_style": user_preference.get("learning_style", "visual"),
            "interests": interests,
            "progress": progress
        }
    
    def generate_learning_path(self, user_id: str, subject: str) -> List[LearningPathStage]:
        """
        生成个性化学习路径
        
        Args:
            user_id: 用户ID
            subject: 学科
            
        Returns:
            学习路径列表
        """
        # 分析用户画像
        user_profile = self.analyze_user_profile(user_id)
        
        # TODO: 结合知识图谱和用户画像生成个性化学习路径
        
        # 目前根据用户水平返回不同的学习路径
        knowledge_level = user_profile.get("knowledge_level", "beginner")
        
        if knowledge_level == "beginner":
            learning_path = [
                LearningPathStage(
                    stage=1,
                    topic=f"{subject}基础概念",
                    description=f"学习{subject}的基本概念和原理",
                    estimated_time="2小时",
                    resources=["视频教程", "基础文档"]
                ),
                LearningPathStage(
                    stage=2,
                    topic=f"{subject}入门练习",
                    description=f"通过练习巩固{subject}基础知识",
                    estimated_time="3小时",
                    resources=["练习题", "在线实验"]
                )
            ]
        elif knowledge_level == "intermediate":
            learning_path = [
                LearningPathStage(
                    stage=1,
                    topic=f"{subject}核心概念深入",
                    description=f"深入学习{subject}的核心概念和原理",
                    estimated_time="3小时",
                    resources=["进阶文档", "案例分析"]
                ),
                LearningPathStage(
                    stage=2,
                    topic=f"{subject}实践应用",
                    description=f"将{subject}知识应用到实际问题中",
                    estimated_time="4小时",
                    resources=["项目实战", "编程练习"]
                )
            ]
        else:  # advanced
            learning_path = [
                LearningPathStage(
                    stage=1,
                    topic=f"{subject}前沿研究",
                    description=f"了解{subject}领域的最新研究和发展趋势",
                    estimated_time="4小时",
                    resources=["研究论文", "专家讲座"]
                ),
                LearningPathStage(
                    stage=2,
                    topic=f"{subject}创新项目",
                    description=f"开展{subject}相关的创新项目",
                    estimated_time="10小时",
                    resources=["创新实验", "学术合作"]
                )
            ]
        
        return learning_path
    
    def update_user_progress(self, user_id: str, subject: str, progress: float) -> bool:
        """
        更新用户学习进度
        
        Args:
            user_id: 用户ID
            subject: 学科
            progress: 学习进度 (0-1)
            
        Returns:
            是否更新成功
        """
        try:
            # 获取用户现有偏好数据
            user_preference = cache_manager.get_user_preference(user_id)
            if not user_preference:
                user_preference = {
                    "knowledge_level": "beginner",
                    "learning_style": "visual",
                    "interests": json.dumps(["math", "science"]),
                    "progress": json.dumps({})
                }
            
            # 更新进度
            try:
                progress_data = json.loads(user_preference.get("progress", "{}"))
            except:
                progress_data = {}
            
            progress_data[subject] = progress
            
            # 更新用户偏好的进度字段
            cache_manager.update_user_preference_field(
                user_id, 
                "progress", 
                progress_data
            )
            
            # 同时更新MySQL数据库
            try:
                UserProfileDAO.update_user_progress(user_id, subject, progress)
            except Exception as e:
                print(f"更新MySQL用户进度时出错: {e}")
            
            return True
        except Exception as e:
            print(f"更新用户进度时出错: {e}")
            return False

# 全局推荐系统实例
recommendation_system = LearningPathRecommendation()