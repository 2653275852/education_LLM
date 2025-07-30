"""
问答系统核心模块
实现基于LangChain和Qwen API的知识问答功能
"""
from typing import Dict, List, Any, Optional
from langchain.chains import LLMChain
from langchain.prompts import PromptTemplate
from langchain_community.vectorstores import Milvus
from langchain_community.llms import Tongyi
from elasticsearch import Elasticsearch
# 移除QwenAPI导入，使用更通用的实现或模拟
from app.core.config import settings
from app.core.cache import cache_manager
import json
import dashscope
from http import HTTPStatus
import urllib3

# 禁用不安全请求的警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class QwenEmbeddings:
    """Qwen Embeddings模型包装类"""
    
    def __init__(self, model_name: str = "multimodal-embedding-v1"):
        """
        初始化Qwen Embeddings模型
        
        Args:
            model_name: 模型名称，默认为multimodal-embedding-v1
        """
        self.model_name = model_name
        dashscope.api_key = settings.QWEN_API_KEY
    
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        对文档列表进行嵌入编码
        
        Args:
            texts: 文本列表
            
        Returns:
            嵌入向量列表
        """
        embeddings = []
        for text in texts:
            try:
                response = dashscope.TextEmbedding.call(
                    model="text-embedding-v1",
                    input=text
                )
                if response.status_code == HTTPStatus.OK:
                    embeddings.append(response.output["embeddings"][0]["embedding"])
                else:
                    print(f"Error calling TextEmbedding: {response}")
                    # 如果调用失败，添加一个默认的零向量
                    embeddings.append([0.0] * 1024)
            except Exception as e:
                print(f"Error generating embedding for text: {e}")
                # 如果出现异常，添加一个默认的零向量
                embeddings.append([0.0] * 1024)
        return embeddings
    
    def embed_query(self, text: str) -> List[float]:
        """
        对查询文本进行嵌入编码
        
        Args:
            text: 查询文本
            
        Returns:
            嵌入向量
        """
        try:
            # 对于查询，我们使用multimodal-embedding-v1模型
            response = dashscope.MultiModalEmbedding.call(
                model=self.model_name,
                input=[{"text": text}]
            )
            if response.status_code == HTTPStatus.OK:
                return response.output["embedding"]
            else:
                print(f"Error calling MultiModalEmbedding: {response}")
                # 如果调用失败，返回一个默认的零向量
                return [0.0] * 1024
        except Exception as e:
            print(f"Error generating embedding for query: {e}")
            # 如果出现异常，返回一个默认的零向量
            return [0.0] * 1024


class QASystem:
    """问答系统类"""
    
    def __init__(self):
        """初始化问答系统"""
        # 初始化Qwen API
        self.llm = Tongyi(
            model_name="qwen-plus",
            dashscope_api_key=settings.QWEN_API_KEY
        )
        
        # 初始化Elasticsearch客户端 (适配8.x版本)
        # 根据用户提供的信息配置Elasticsearch客户端
        self.es_client = Elasticsearch(
            hosts=[f"https://{settings.ELASTICSEARCH_HOST}:{settings.ELASTICSEARCH_PORT}"],
            basic_auth=("elastic", "U3sp9t+A3ghrWa1HRiI="),
            verify_certs=False,
            # 禁用警告信息
            ssl_show_warn=False
        )
        
        # 初始化Milvus连接
        self.milvus_host = settings.MILVUS_HOST
        self.milvus_port = settings.MILVUS_PORT
        
        # 初始化嵌入模型，使用Qwen的multimodal-embedding-v1
        self.embeddings = QwenEmbeddings(model_name="multimodal-embedding-v1")
    
    def elasticsearch_retrieval(self, query: str, index_name: str = "knowledge_base") -> List[Dict[str, Any]]:
        """
        Elasticsearch关键词检索
        
        Args:
            query: 查询语句
            index_name: Elasticsearch索引名称
            
        Returns:
            检索结果列表
        """
        try:
            # 执行Elasticsearch搜索
            search_body = {
                "query": {
                    "multi_match": {
                        "query": query,
                        "fields": ["content", "title"],
                        "type": "best_fields"
                    }
                },
                "size": 5
            }
            
            response = self.es_client.search(
                index=index_name,
                body=search_body
            )
            
            # 解析结果
            results = []
            for hit in response['hits']['hits']:
                results.append({
                    "content": hit['_source'].get('content', ''),
                    "source": hit['_source'].get('source', ''),
                    "score": hit['_score'],
                    "id": hit['_id']
                })
            
            return results
        except Exception as e:
            print(f"Elasticsearch检索出错: {e}")
            return []
    
    def milvus_retrieval(self, query: str, collection_name: str = "knowledge_base") -> List[Dict[str, Any]]:
        """
        Milvus语义检索
        
        Args:
            query: 查询语句
            collection_name: Milvus集合名称
            
        Returns:
            检索结果列表
        """
        try:
            # 连接到Milvus
            vector_store = Milvus(
                embedding_function=self.embeddings,
                collection_name=collection_name,
                host=self.milvus_host,
                port=self.milvus_port
            )
            
            # 执行相似性搜索
            docs = vector_store.similarity_search_with_score(query, k=5)
            
            # 解析结果
            results = []
            for doc, score in docs:
                results.append({
                    "content": doc.page_content,
                    "source": ", ".join([f"{k}:{v}" for k, v in doc.metadata.items()]) if doc.metadata else "",
                    "score": float(score)
                })
            
            return results
        except Exception as e:
            print(f"Milvus检索出错: {e}")
            return []
    
    def hybrid_retrieval(self, query: str) -> List[Dict[str, Any]]:
        """
        混合检索：先Elasticsearch关键词检索，再Milvus语义检索
        
        Args:
            query: 查询语句
            
        Returns:
            检索结果列表
        """
        # 1. 先进行Elasticsearch关键词检索
        es_results = self.elasticsearch_retrieval(query)
        
        # 2. 再进行Milvus语义检索
        milvus_results = self.milvus_retrieval(query)
        
        # 3. 合并和排序结果
        # 给Elasticsearch结果更高的权重（因为是关键词匹配）
        for result in es_results:
            result["score"] = result["score"] * 1.2  # 提高关键词匹配的权重
            
        # 合并结果
        combined_results = es_results + milvus_results
        
        # 根据分数排序
        combined_results.sort(key=lambda x: x["score"], reverse=True)
        
        # 去重（基于内容相似度）
        unique_results = []
        for result in combined_results:
            # 检查是否已存在相似内容
            is_duplicate = False
            for existing in unique_results:
                if self._is_similar_content(result["content"], existing["content"]):
                    is_duplicate = True
                    break
            
            if not is_duplicate and len(unique_results) < 5:  # 最多返回5个结果
                unique_results.append(result)
        
        return unique_results
    
    def _is_similar_content(self, content1: str, content2: str, threshold: float = 0.8) -> bool:
        """
        判断两个内容是否相似
        
        Args:
            content1: 内容1
            content2: 内容2
            threshold: 相似度阈值
            
        Returns:
            是否相似
        """
        # 简单实现：基于字符重叠率
        set1 = set(content1)
        set2 = set(content2)
        intersection = set1.intersection(set2)
        union = set1.union(set2)
        
        if len(union) == 0:
            return False
            
        similarity = len(intersection) / len(union)
        return similarity > threshold
    
    def dynamic_chunking(self, document: str) -> List[str]:
        """
        动态分块策略
        
        Args:
            document: 原始文档内容
            
        Returns:
            分块后的文档片段列表
        """
        # TODO: 实现动态分块逻辑
        # 根据内容语义和长度动态调整分块大小和策略
        
        # 目前简单按字符数分块
        chunk_size = 500
        chunks = []
        for i in range(0, len(document), chunk_size):
            chunks.append(document[i:i+chunk_size])
        return chunks
    
    def answer_question(self, question: str, user_id: str) -> Dict[str, Any]:
        """
        回答用户问题
        
        Args:
            question: 用户问题
            user_id: 用户ID
            
        Returns:
            回答结果
        """
        # 获取对话历史记录
        conversation_history = cache_manager.get_conversation_history(user_id)
        
        # 1. 混合检索相关知识
        retrieval_results = self.hybrid_retrieval(question)
        
        # 2. 构造提示词，包含对话历史
        context = "\n".join([f"来源: {r['source']}\n内容: {r['content']}" for r in retrieval_results])
        
        # 构建对话历史字符串
        history_str = ""
        if conversation_history:
            history_str = "\n\n对话历史:\n"
            for conv in conversation_history:
                history_str += f"用户: {conv['question']}\n助手: {conv['answer']}\n"
        
        prompt = f"""
        请根据以下背景知识和对话历史回答问题。如果背景知识中没有相关信息，请说明无法根据提供的资料回答该问题。

        背景知识:
        {context}
        
        {history_str}
        问题: {question}

        请提供准确、简洁的回答:
        """
        
        # 3. 调用Qwen API生成回答
        try:
            response = self.llm.invoke(prompt)
            answer = response if response else "抱歉，我无法生成回答。"
        except Exception as e:
            print(f"调用Qwen API出错: {e}")
            answer = "抱歉，暂时无法回答您的问题。"
        
        # 4. 保存对话历史记录（最多保留3轮对话）
        sources = [r['source'] for r in retrieval_results]
        cache_manager.add_conversation_history(user_id, question, answer, sources, max_history=3)
        
        # 5. 返回结果
        return {
            "question": question,
            "answer": answer,
            "sources": sources,
            "confidence": retrieval_results[0]['score'] if retrieval_results else 0.0
        }

# 全局问答系统实例
qa_system = QASystem()