# HomeTender —— AI 家庭事务管家

基于 RAG 和 Agent 工具调用的家庭事务管理助手。上传家电说明书、维修手册等家庭资料后，通过自然对话解决问题，并自动创建待办事务追踪处理进度。

## 功能

- **知识库问答**：上传 PDF/Word/Markdown 文档，AI 基于文档内容回答家庭问题
- **Agent 工具调用**：对话中自动创建待办事务、查询事务进度
- **事务管理面板**：跟踪家庭事务的处理状态（待处理 → 处理中 → 已完成）
- **对话历史**：会话持久化，可随时恢复上下文

## 技术栈

| 层 | 技术 |
|------|------|
| 前端 | Vue 3 + Vite + Naive UI + Pinia |
| 后端 | FastAPI + LangChain + LangGraph |
| 向量存储 | ChromaDB |
| 业务数据库 | SQLite |
| AI 模型 | DeepSeek（deepseek-chat） |
| 部署 | Docker Compose |

## 快速启动

### 1. 配置 API Key

```bash
cp .env.example .env
# 编辑 .env，填入你的 DEEPSEEK_API_KEY
```

### 2. Docker Compose 一键启动

```bash
docker compose up -d
```

访问 http://localhost:3000

### 3. 本地开发

后端：
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

前端：
```bash
cd frontend
npm install
npm run dev
```

访问 http://localhost:5173

## 演示脚本

1. 在知识库页面上传一份家电说明书（demo 目录下有示例文档）
2. 在对话页提问："洗衣机显示 E3 错误代码怎么办？"
3. 继续对话："帮我创建联系维修师傅的待办事项"
4. 在事务面板查看创建的待办事务
5. 问 AI："我之前创建的维修任务进度如何？"

## 架构

```
Vue 3 前端 (SSE 流式消费)
    │ REST API + SSE
FastAPI 后端
    ├── RAG 引擎 (LangChain + ChromaDB)
    ├── Agent 编排 (LangGraph + 工具调用)
    └── 数据层 (SQLite + ChromaDB)
    │ OpenAI-compatible API
DeepSeek API
```

## 项目结构

```
home-tender/
├── backend/           # FastAPI 后端
│   └── app/
│       ├── api/       # REST API 路由
│       ├── core/      # RAG 引擎 + Agent
│       ├── models/    # SQLAlchemy 模型
│       ├── schemas/   # Pydantic 校验
│       └── db/        # SQLite + ChromaDB
├── frontend/          # Vue 3 前端
│   └── src/
│       ├── views/     # 页面组件
│       ├── stores/    # Pinia 状态管理
│       ├── api/       # API 客户端
│       └── router/    # 路由配置
├── demo/              # 演示用文档
├── docker-compose.yml
└── README.md
```
