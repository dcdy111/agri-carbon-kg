## Carbon V2 Backend

这是 V2 后端（Spring Boot）目录骨架，用于承接 `系统接口设计_v1.md` 中 `/api/v1/**` 的新接口实现。

### 目录约定

- `src/main/java/com/carbon/v2/api/v1/controller/`：对外 API（只放 `/api/v1/**`）
- `src/main/java/com/carbon/v2/api/v1/dto/`：请求/响应 DTO（含统一 `BaseResponse`）
- `src/main/java/com/carbon/v2/api/v1/service/`：业务服务接口/实现（后续补）
- `src/main/java/com/carbon/v2/api/v1/repository/`：Repository/Mapper（后续补）
- `src/main/java/com/carbon/v2/api/v1/entity/`：实体（后续补）
- `src/main/java/com/carbon/v2/config/`：配置（跨域、鉴权、异常处理等，后续补）
- `src/main/java/com/carbon/v2/common/`：通用工具与常量（后续补）

### 本地启动

```bash
gradle bootRun
```

默认端口：`8888`，健康检查：`GET /api/v1/health`

### Agent 统一接入

当前大系统中的 Agent 能力来自 `backend/agent_service/` 目录下的 Flask 服务。

统一调用链路如下：

1. 前端请求 Spring Boot：`POST /api/v1/agent/chat`
2. Spring Boot `AgentChatService` 代理到 Flask Agent：默认 `http://127.0.0.1:5001/api/chat`
3. Flask Agent 返回结构化结果，Spring Boot 原样透传给前端

可通过环境变量覆盖代理地址与超时：

```env
AGENT_SERVICE_BASE_URL=http://127.0.0.1:5001
AGENT_SERVICE_CONNECT_TIMEOUT_MS=5000
AGENT_SERVICE_READ_TIMEOUT_MS=120000
```

单独启动 Agent：

```bat
cd backend\agent_service
start_agent.bat
```
