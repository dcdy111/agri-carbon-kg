# Agent Service

这个目录是从独立 Agent 仓库迁入的大系统内嵌 Python 服务，职责是：

1. 提供知识问答与图上计算能力
2. 返回结构化结果：`response / graph / calculation / reasoning_chain / evidence / answer_blocks`
3. 由 Spring Boot 后端统一代理，对前端暴露 `/api/v1/agent/**`

## 目录角色

- `app.py`：Flask 入口
- `api/`：Agent 路由
- `agents/`：主 Agent / 子 Agent / RAG / 推理链
- `operators/`：算子库与 ML 算子
- `data/knowledge_base/`：本地知识库与 `rag_kb_*` 索引
- `storage/`：短时记忆与会话存储适配

## 运行要求

- Python 3.10+
- 需要 `.env` 中配置大模型与联网检索密钥

推荐最少配置：

```env
DASHSCOPE_API_KEY=your-key
LLM_MODEL=deepseek-v4-flash
TAVILY_API_KEY=your-key
PORT=5001
FLASK_DEBUG=false
```

如果没有 `.env`，服务仍可启动，但调用大模型时会报错。

## 启动方式

### Windows

```bat
cd backend\agent_service
start_agent.bat
```

### Linux / macOS

```bash
cd backend/agent_service
chmod +x start_agent.sh
./start_agent.sh
```

## 对外接口

本服务自身监听默认端口 `5001`，主要接口：

- `POST /api/chat`
- `GET /api/chat/history`
- `GET /api/chat/operators`
- `GET /health`

但在大系统联调时，前端不应直接请求 `5000`，而是统一请求 Spring Boot：

- `POST /api/v1/agent/chat`

Spring Boot 会将请求代理到这里。

## 与大系统的集成关系

- 前端 `frontend/src/utils/agentApi.js` 只请求 Spring Boot
- Spring Boot `AgentChatService` 再代理到本服务
- 本服务保留独立运行能力，方便单独调试 Agent 链路

# 终端2: 启动 Flask
flask run --host=0.0.0.0 --port=5000
```

### 4. 测试 API

健康检查:
```bash
curl http://localhost:5000/health
```

对话接口:
```bash
curl -X POST http://localhost:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "小麦的碳汇量如何计算？"}'
```

## API 文档

### POST /api/chat
主对话接口

```json
// Request
{
  "message": "用户输入",
  "session_id": "可选会话ID"
}

// Response
{
  "success": true,
  "data": {
    "response": "Agent 响应",
    "intent": "知识问答 或 图上计算",
    "session_id": "会话ID"
  }
}
```

### GET /api/chat/operators
获取内置算子列表

### POST /api/chat/calculate
直接调用算子计算

```json
// Request
{
  "operator": "农作物碳汇计算",
  "parameters": {
    "crop_type": "小麦",
    "yield_amount": 5000
  }
}
```

## 项目结构

```
backend/
├── app.py                 # Flask 应用入口
├── celery_app.py          # Celery 配置
├── config/
│   └── settings.py        # 配置管理
├── api/
│   ├── routes.py         # 基础路由
│   └── chat.py           # 对话接口
├── agents/
│   ├── agent_config.py   # Agent 配置
│   └── tools/
│       ├── search_tool.py # 搜索工具
│       └── rag_tool.py   # RAG 工具
├── operators/
│   ├── carbon_operators.py    # 碳汇算子
│   └── operator_registry.py   # 算子注册表
├── requirements.txt
└── .env.example
```

## 环境变量说明

| 变量名 | 必填 | 默认值 | 说明 |
|--------|------|--------|------|
| OPENAI_API_KEY | 是 | - | OpenAI API Key |
| LLM_MODEL | 否 | gpt-4o-mini | LLM 模型名称 |
| FLASK_DEBUG | 否 | true | 调试模式 |
| CELERY_BROKER_URL | 否 | redis://localhost:6379/0 | Celery 消息代理 |
| PORT | 否 | 5000 | 服务端口 |

## 开发说明

### 添加新算子

1. 在 `operators/carbon_operators.py` 中创建新算子类，继承 `BaseOperator`
2. 实现 `name`, `description`, `parameters`, `calculate` 方法
3. 在 `operator_registry.py` 的 `_register_default_operators` 中注册

### 添加新工具

1. 在 `agents/tools/` 目录创建新工具类，继承 `BaseTool`
2. 实现 `run` 方法
3. 在 `AgentConfig` 中添加工具到 Agent

## 注意事项

1. 当前版本工具为演示模式，未接入真实搜索API和向量数据库
2. 算子计算基于 IPCC 碳汇系数估算，仅供演示参考
3. 生产环境请配置真实的环境变量和数据库

## License

MIT License
