# KGFac4LLM - 基于知识图谱的Dash FAC组件文档检索系统

本项目是一个基于知识图谱(KG)和向量检索(RAG)技术构建的Dash的feffery-antd-components组件知识库系统，旨在增强大语言模型(LLM)在生成Dash代码方面的能力。

## 项目概述

该系统整合了三大Dash组件库文档：
- **feffery-antd-components** (FAC)：基于Ant Design的丰富UI组件库
- **feffery-utils-components** (FUC)：实用功能组件集合
- **feffery-antd-charts** (FACT)：数据可视化图表组件库

通过知识图谱和嵌入向量技术，为LLM提供外部知识支持，提升其生成高质量Dash应用程序的能力。

## 核心功能

### 1. 多维度数据存储
- 使用Neo4j图数据库存储实体关系（标签、组件、案例等）
- 使用Chroma向量数据库存储文本嵌入向量
- 支持标签、组件、案例等多种实体类型

### 2. 智能检索能力
- 基础语义搜索：直接通过向量相似度检索相关内容
- 自适应深度检索：结合知识图谱关系进行多跳检索
- 重排序功能：使用reranker模型优化检索结果



## 项目架构
```
KGFac4LLM/ 
├── cache/ # 缓存数据目录 
├── config/ # 配置文件目录 
├── demo/ # 示例代码目录 
├── kbretriever/ # 知识库检索模块 
│ ├── init.py 
│ ├── reranker.py # 重排序模块 
│ └── retriever.py # 检索器模块 
├── mcpserver/ # MCP服务端 
│ ├── app.py # 应用入口 
│ └── src/ 
│ ├── response.py # 响应处理 
│ └── service.py # 服务接口 
├── store/ # 数据存储模块 .
│ ├── init.py 
│ ├── init_db.py # 数据库初始化 
│ ├── models.py # 数据模型定义 
│ ├── schemas.py # 数据模式定义 
│ ├── utils.py # 工具函数 
│ └── orm/ 
│ ├── chromaorm.py # Chroma向量数据库ORM 
│ └── neo4jorm.py # Neo4j图数据库ORM 
└── README.md
```

## MCP接口

### 组件信息接口
- `GET /getDashComponentsList` - 获取组件列表
- `GET /getComponentDetailByName` - 根据名称获取组件详情

### 检索接口
- `GET /deepLevelRetrieve` - 自适应深度检索

## 部署方式

### 环境要求
- Python 3.11
- Neo4j数据库
- Chroma向量数据库



### 安装步骤

#### NEO4J安装
建议通过Docker安装
```
docker run -d \
  --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -v $PWD/data:/data \
  -v $PWD/logs:/logs \
  -e NEO4J_AUTH=user/password \
  -e NEO4J_PLUGINS='["apoc"]' \
  neo4j:5.26.13-community-bullseye
```

#### 项目启动
1. 克隆项目代码
2. 安装依赖：`pip install -r requirements.txt`
3. 配置环境变量和数据库连接。仅需配置硅基流动、neo4j和chromadb的配置
```
cp .env.example .env
vim .env
``` 
4. 初始化数据库：运行 `python store/init_db.py`

5. 若启用MCP则服务：`python mcpserver/app.py`

## 使用示例

### 基础检索
```python
from kbretriever.retriever import Retriever

retriever = Retriever()

# 基础语义搜索
res = retriever.basic_semantic_retrieve(
    query="设计一个用户登录页面",
    top_k=2,
    target="tag"
)

# 自适应深度检索
res = retriever.retrieve_deeplevel(
    query="设计一个用户登录页面",
    top_k_cases=2,
    top_k_tags=5,
    use_reranker=True,
    return_components=False,
    return_mode="text"
)
```

### MCP使用
在CherryStudio中配置MCP,并进行使用
![MCP使用](/example/example1-1.png)


![生成效果](/example/example1-2.png)




## TODO
- [ ] 添加服务端向量数据库支持
- [ ] 添加知识图谱构建的支持：从项目中提取案例并丰富图谱
