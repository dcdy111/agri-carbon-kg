# AGENTS.md

## 项目名称

智禾碳枢（`agri-carbon-kg-V1.0`）

这是一个面向中国国际大学生创新大赛（2026）的农业碳汇智能分析平台，当前重点是把前端页面、Spring Boot 后端、Python `agent_service`、MySQL/Neo4j 联调稳定下来。

## Codex 在本项目中的默认工作方式

- 默认直接落地，不长时间停留在空泛分析
- 默认中文回复、中文注释、中文说明
- 先读现有代码和配置，再做改动
- 优先最小改动完成闭环，不随意大改结构
- 前端改动后，尽量做真实页面验证
- 后端改动后，尽量做真实接口或真实流程验证
- 除非用户明确要求，否则不要顺手重构不相关模块

## 当前技术栈

- 前端：Vue 2 + Element UI + Axios + ECharts
- 后端：Spring Boot 2.7 + MyBatis + Gradle
- Agent 服务：Flask（`backend/agent_service`）
- 数据库：MySQL
- 图谱：Neo4j（可选）

## 项目结构

```text
agri-carbon-kg-V1.0/
├── frontend/                 # Vue 2 前端
├── backend/                  # Spring Boot 后端
│   ├── agent_service/        # Python Flask Agent 服务
│   └── src/main/resources/
│       └── db/migration/     # Flyway SQL
```

## 统一端口约定

Codex 在这个项目里默认只使用下面这套端口，不要再混用历史临时端口：

- 前端开发服务：`http://127.0.0.1:8080`
- Spring Boot 后端：`http://127.0.0.1:8888`
- Python `agent_service`：`http://127.0.0.1:5001`
- Neo4j Browser：`http://127.0.0.1:7474`
- Neo4j Bolt：`bolt://127.0.0.1:7687`

### 明确禁止混用的旧端口

除非用户明确要求排障，否则不要再把这些端口当默认值：

- `8081`
- `8901`
- `8902`
- `5000`

## 联调规则

### 前端

- 前端开发统一跑在 `8080`
- `frontend/.env.development` 中 `VUE_APP_API_BASE` 默认保持空串
- 前端请求统一走同源 `/api/v1/...`
- 由 `frontend/vue.config.js` 代理到 `8888`
- 不要让前端开发态默认直连旧端口

### Spring Boot 后端

- 后端统一监听 `8888`
- 健康检查：`GET /api/v1/health`
- 前端页面、用户态接口、算子计算页、记录页，都默认经由 `8080 -> 8888`
- 与 Python Agent 联调时，统一代理到 `http://127.0.0.1:5001`

### Python agent_service

- `agent_service` 默认监听 `5001`
- 不要再把 `5000` 当联调默认端口
- Spring Boot 通过 `app.agent.base-url` 或环境变量 `AGENT_SERVICE_BASE_URL` 指向 `5001`

## 启动建议

### 前端

```powershell
cd frontend
npm run serve
```

### Spring Boot 后端

优先使用可控、稳定的 jar 方式：

```powershell
cd backend
.\gradlew.bat bootJar
java -jar .\build\libs\carbon-v2-backend-0.1.0-SNAPSHOT.jar --server.port=8888
```

### Python agent_service

```powershell
cd backend\agent_service
$env:PORT="5001"
$env:FLASK_DEBUG="false"
python app.py
```

## 改动约束

- 不要破坏现有 AI Agent 对话模块
- 算子计算页相关改动，优先限制在：
  - `frontend/src/components/userComponent/calculate/`
  - `backend/src/main/java/com/carbon/v2/api/v1/controller/OperatorCalcRecord*`
  - `backend/src/main/java/com/carbon/v2/api/v1/service/OperatorCalcRecord*`
  - `backend/src/main/resources/mapper/OperatorCalcRecord*`
- 对记录接口的改动，默认以“当前登录用户”作为唯一可信用户来源，不信任前端传入的 `userId`

## 验证要求

- 前端问题不要只看代码，尽量看真实页面
- 记录页问题要同时验证：
  - 计算是否成功
  - 记录是否写库
  - 是否绑定当前登录用户
  - 查询/更新/删除是否正常
- 如果没有实际验证，不要直接说“已修复”

## 给 Codex 的补充提醒

- 这个项目历史上残留过多套端口配置，遇到 `404/403/请求打错服务` 时，先检查是不是端口漂移
- `.cursor/AGENTS.md` 可能落后于当前联调状态；以本文件为准
- 如果需要统一启停服务，优先统一为 `8080 / 8888 / 5001`
