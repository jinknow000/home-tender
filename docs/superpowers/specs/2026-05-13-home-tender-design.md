# HomeTender —— AI 家庭事务管家

## 项目定位

基于 RAG 和 Agent 工具调用的家庭事务管理助手，帮助记录和追踪日常问题（家电故障、水电维修、物品采购、生活杂事），通过知识库提供解决方案，自动创建待办事务并跟踪处理进度。

**技术标签：** FastAPI + LangChain + LangGraph + ChromaDB + Vue 3 + Pinia + DeepSeek

---

## 核心功能（MVP）

### 知识库管理
- 上传家庭相关资料（家电说明书、物业维修手册、常见问题记录等），后端自动分块 + 向量化存入 ChromaDB
- 每个 chunk 的 ChromaDB metadata 存储 `document_id` 和 `document_name`，保证删除时可按文档清除关联向量
- 知识库列表展示（文件名、分块数、删除操作）
- 删除文档同步清除对应向量

### RAG 对话
- 用户提问 → 向量检索（ChromaDB，默认 top_k=4）→ 召回相关文档片段 → DeepSeek 生成回答带来源引用
- 多轮对话上下文由 LangGraph 状态管理
- 分块参数：chunk_size=500, chunk_overlap=50（可在代码常量中调整）

### Agent 工具调用
- Agent 在对话中自主判断是否调用工具：`create_task`（创建待办事项）、`query_task`（查询事项进度）
- 工具调用结果回注到对话上下文，SSE 事件流中实时呈现中间步骤

### 事务管理
- Agent 自动创建家庭待办事项，生成编号（HT-YYYYMMDD-NNN），记录字段：标题、描述、状态（pending/in_progress/done）、来源对话ID、创建时间、补充备注
- 事项状态流转：待处理 → 处理中 → 已完成
- 可筛选、补充备注、标记完成

### 对话历史
- 前端首次访问时调用 `POST /api/chat/sessions` 创建会话，后端返回 `session_id`（UUID），前端存入 localStorage
- 后续所有请求携带 `session_id`，后端按 session_id 隔离对话
- 会话持久化到 SQLite，支持历史对话列表和上下文恢复

### 明确不做（MVP 外）
- 用户注册/登录、多人协作、实时 WebSocket、消息推送通知、复杂权限管理

---

## 技术架构

```
前端 (Vue 3 + Pinia + Naive UI)
  │  REST API + SSE
  ▼
后端 (FastAPI)
  ├── API 路由层：chat / knowledge / task
  ├── 核心服务层：RAG引擎 / Agent编排 / 事务服务
  └── 数据层：SQLite（业务数据）+ ChromaDB（向量存储）
  │  OpenAI-compatible API (with retry)
  ▼
DeepSeek API（LLM + Embedding）
```

### 技术选型

| 层 | 技术 | 理由 |
|------|------|------|
| 前端 | Vue 3 + Vite + Naive UI + Pinia | 组件库齐全，Pinia 管理跨页面状态（session_id 等） |
| 后端框架 | FastAPI | 异步支持，自动 API 文档，AI 生态整合顺滑 |
| RAG 引擎 | LangChain | 文档加载、分块、向量检索、prompt 模板；如遇抽象障碍可降级为直接调用 chromadb client |
| Agent | LangGraph | 状态图多轮对话 + 工具调用编排 |
| 向量数据库 | ChromaDB | 嵌入式、零配置、单机友好 |
| 业务数据库 | SQLite | 嵌入式零配置，与 ChromaDB 一致追求 |
| LLM | DeepSeek（deepseek-chat） | OpenAI API 兼容，LangChain 无缝切换 |
| Embedding | DeepSeek Embedding | 同上，base_url 统一 |
| 部署 | Docker Compose | 一键启动前后端 + DB |

### 配置（唯一 .env 文件）

```bash
# 必填
DEEPSEEK_API_KEY=sk-xxx

# 以下有默认值，可不填
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
```

其余全部走代码内默认值：ChromaDB 数据目录 `./chroma_data`，SQLite 文件 `./data/app.db`，启动时自动创建。

---

## SSE 事件协议

Agent 对话涉及多个阶段，前端需要根据事件类型区分渲染：

| SSE event | 含义 | 前端显示 |
|-----------|------|----------|
| `thinking` | Agent 正在决策下一步动作 | "思考中…" 加载动画 |
| `tool_call` | Agent 正在调用工具 | 系统消息："正在创建待办事项…" |
| `tool_result` | 工具调用完成 | 系统消息："已创建事项 #HT-xxx" |
| `token` | LLM 生成的回答文本（流式） | 逐字追加到 AI 气泡 |
| `source` | 引用来源列表 | 消息末尾显示来源文档链接 |
| `done` | 本轮回答结束 | 停止加载动画，输入框恢复 |
| `error` | 发生错误 | 显示错误提示，允许重试 |

前端 ChatView 维护一个消息数组，根据 event 类型决定追加新系统消息还是追加 token 到当前 AI 气泡。

---

## 目录结构

```
home-tender/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── chat.py          # 对话接口（含 SSE）
│   │   │   ├── knowledge.py     # 知识库管理接口
│   │   │   └── task.py          # 家庭事务接口
│   │   ├── core/
│   │   │   ├── rag.py           # RAG 引擎（检索+生成）
│   │   │   ├── agent.py         # LangGraph Agent 状态图
│   │   │   └── tools.py         # Agent 工具（create_task / query_task）
│   │   ├── models/              # SQLAlchemy 模型
│   │   ├── schemas/             # Pydantic 校验
│   │   └── db/
│   │       ├── chroma.py        # ChromaDB 操作
│   │       └── sql.py           # SQL 数据库操作
│   ├── config.py                # 配置加载（.env + 默认值）
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── views/
│   │   │   ├── ChatView.vue      # 对话主界面
│   │   │   ├── KnowledgeView.vue # 知识库管理
│   │   │   └── TaskView.vue      # 家庭事务面板
│   │   ├── stores/
│   │   │   └── app.ts            # Pinia store（session_id, 状态共享）
│   │   ├── components/
│   │   ├── api/                  # 后端 API 封装
│   │   └── router/
│   ├── vite.config.ts
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## 前端页面设计

### 1. 对话界面（主页面）
- 对话历史区域：AI 消息显示来源引用，Agent 工具调用以系统消息形式穿插（如"正在创建待办事项 #HT-xxx"）
- SSE 事件驱动的实时更新：思考动画 → 工具调用提示 → 逐字流式文本 → 来源引用
- 底部输入区（发送按钮，Enter 快捷发送）
- 顶部导航：对话 | 事务面板 | 知识库

### 2. 知识库管理
- 已上传文档列表（文件名、分块数、上传时间、删除按钮）
- 上传按钮，支持 PDF / Word / Markdown，前端限制单文件 10MB
- 上传后自动分块 + 向量化，返回结果提示

### 3. 家庭事务面板
- 状态筛选 Tab（全部 / 待处理 / 处理中 / 已完成）
- 事务卡片：编号、标题、描述摘要、状态标签、创建时间
- 操作按钮：标记处理中 / 补充备注 / 标记已完成
- 单用户视角，无需角色切换

---

## 数据流

### 对话流程
1. 前端调用 `POST /api/chat/sessions` 获取 session_id（首次）
2. 用户输入 → `POST /api/chat/send?session_id=xxx`
3. ChromaDB 检索 top-4 相关文档片段
4. 构建 prompt（system prompt + 检索上下文 + 对话历史 + 用户消息）
5. LangGraph Agent 决策：直接回答 或 调用工具
6. 如需工具调用：执行工具 → 结果回注 → Agent 再次决策
7. SSE 流式返回：`thinking` → `tool_call`（如有）→ `tool_result`（如有）→ `token` × N → `source` → `done`

### 知识库流程
1. 用户上传文件 → `POST /api/knowledge/upload`
2. LangChain DocumentLoader 解析文件（PyPDFLoader / Docx2txtLoader / TextLoader）
3. RecursiveCharacterTextSplitter 分块（chunk_size=500, chunk_overlap=50）
4. DeepSeek Embedding 向量化
5. 存入 ChromaDB collection，每个 chunk metadata 记录 `document_id` + `document_name`
6. 返回结果（文件名、分块数）

### 家庭事务流程
1. Agent 调用 `create_task(title, description)` → 写入 SQLite，状态 `pending`，关联来源对话ID
2. 用户在事务面板查看 → 标记 `in_progress` → 补充备注 → 标记 `done`
3. 对话中 Agent 可调用 `query_task(ht_id)` 查询进度并回复用户

---

## API 端点概览

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/chat/sessions` | 创建新会话，返回 session_id |
| GET | `/api/chat/sessions` | 获取所有会话列表 |
| GET | `/api/chat/sessions/{id}` | 获取指定会话的完整对话历史 |
| POST | `/api/chat/send?session_id=xxx` | 发送消息，SSE 流式返回 |
| POST | `/api/knowledge/upload` | 上传文档（multipart/form-data, max 10MB） |
| GET | `/api/knowledge/documents` | 文档列表 |
| DELETE | `/api/knowledge/documents/{id}` | 删除文档及关联向量 |
| GET | `/api/tasks` | 事务列表（支持 `?status=` 筛选） |
| PATCH | `/api/tasks/{id}` | 更新事务状态 |
| POST | `/api/tasks/{id}/note` | 补充事务备注 |

---

## 错误处理策略

- **DeepSeek API 调用失败**：LangChain 内置 retry（最多 3 次，指数退避）；最终失败时通过 SSE `error` 事件通知前端，显示"服务暂时不可用，请稍后重试"
- **文件上传异常**：前端校验文件类型和大小（10MB 上限），后端解析失败返回 400 并说明原因
- **ChromaDB / SQLite 操作失败**：返回 500 并记录错误日志，不暴露内部细节
- **Agent 工具调用失败**：工具异常结果回注到 Agent 上下文，Agent 可据此告知用户操作失败

---

## 关键依赖

**后端（Python 3.11+）：**
```
fastapi, uvicorn[standard]
langchain, langchain-community, langgraph
chromadb
sqlalchemy, aiosqlite
pypdf, docx2txt, markdown
python-multipart
python-dotenv
```

**前端（Node 18+）：**
```
vue 3, vite, pinia, vue-router
naive-ui
```

---

## 分阶段实施计划（1-2 月）

### 第 1-2 周：基础 RAG 对话
- FastAPI 骨架 + DeepSeek 连通
- 知识库上传 + ChromaDB 向量化
- RAG 对话（无 Agent，纯检索增强生成）
- 简单前端对话界面（非流式）

### 第 3-4 周：Agent + SSE 流式
- LangGraph Agent 状态图 + 工具定义
- SSE 事件协议实现
- 前端 SSE 消费 + 动画过渡
- 事务 CRUD API + 事务面板

### 第 5-6 周：完善 & 交付
- 对话历史持久化 + 会话列表
- Docker Compose 编排
- 预置 2-3 份中文家庭文档作为 demo 数据
- README + 截图/GIF + 架构说明
- 可选：10 条测试用例验证检索质量

---

## 演示准备

- **预置文档**：洗衣机说明书（中文 PDF）、小区物业维修手册、家庭药箱清单
- **演示对话脚本**：
  1. "洗衣机显示 E3 错误代码怎么办？" → RAG 检索 + 引用来源
  2. "帮我创建一个联系维修师傅的待办事项" → Agent 调用 create_task
  3. "我之前创建的洗衣机维修任务进度如何？" → Agent 调用 query_task
- **Docker Compose 一键启动**，README 中附 30 秒屏幕录制截图
