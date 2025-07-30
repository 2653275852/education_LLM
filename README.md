# AI教育助手

集知识问答、个性化学习路径推荐于一体的AI教育助手。

## 技术栈
- LangChain/LLM Chain (0.3版本)
- Qwen API (通过dashscope库调用)
- FastAPI
- Redis
- Milvus
- Elasticsearch

## 环境要求
- Python 3.10
- MySQL 5.7+
- Redis
- Milvus 2.4+
- Elasticsearch 8.8+

## 项目架构
项目采用分层架构设计，基于FastAPI构建高并发微服务，通过LangChain实现智能流程编排；算法层依托Qwen API的先进NLP能力，结合Redis高性能缓存与Milvus向量数据库构建混合存储引擎。

## 功能特性

### 模型优化
- 混合检索增强生成：融合Milvus向量相似度与Elasticsearch关键词权重排序，解决单一检索偏差问题，采用动态分块策略

### 文档处理
- 纯文本采用Textloader解析器
- Pdf文档的提取是PyMuPDF和MinerU相结合
  - 对纯文本页用PyMuPDF直接处理
  - 仅对含公式页面或者部分调用MinerU

### 对话记忆优化
- 实现Redis分层缓存架构（短期对话缓存+长期用户偏好存储）
- 保存了大模型记忆，提高了用户交互的准确度

## 安装与运行

1. 确保已安装Python 3.10

2. 创建并激活虚拟环境:
   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate
   
   # Linux/Mac
   python3.10 -m venv venv
   source venv/bin/activate
   ```

3. 安装依赖:
   ```bash
   pip install -r requirements.txt
   ```

4. 配置环境变量:
   复制 `.env.example` 文件为 `.env` 并根据实际情况修改配置

5. 初始化数据库:
   ```bash
   python -m app.database.init_db
   ```

6. 运行应用:
   ```bash
   python main.py
   ```

7. 访问应用:
   打开浏览器访问 `http://localhost:8000`

## API接口

- `POST /api/query` - 知识问答
- `POST /api/recommend` - 学习路径推荐
- `POST /api/process_document` - 文档处理
- `POST /api/update_progress` - 更新学习进度
- `GET /api/user_profile/{user_id}` - 获取用户画像

## Qwen模型调用

本项目通过阿里云官方dashscope库调用通义千问(Qwen)模型：

```python
from langchain_community.llms import Tongyi

llm = Tongyi(
    model_name="qwen-plus",
    dashscope_api_key="sk-ca6531ca..."
)
```

## 注意事项

1. 本项目使用LangChain 0.3版本，部分API可能与旧版本有所不同
2. HuggingFaceEmbeddings已从langchain-community迁移到langchain-huggingface包
3. Elasticsearch客户端使用8.x版本以确保兼容性