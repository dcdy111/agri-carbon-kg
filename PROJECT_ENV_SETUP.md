# 智禾碳枢项目环境配置说明

本文档面向项目部署与环境搭建，重点说明本项目在本地和阿里云服务器运行所需的环境、版本、依赖、环境变量和启动前提。

如果你准备部署到阿里云服务器，优先看：

1. 本文档
2. `SERVER_DEPLOY_GUIDE.md`

---

## 1. 项目整体结构

本项目由三部分组成：

### 1.1 前端

- 目录：`frontend/`
- 技术栈：Vue 2 + Element UI + Axios + ECharts
- 默认端口：`127.0.0.1:8080`

### 1.2 Java 后端

- 目录：`backend/`
- 技术栈：Spring Boot 2.7 + MyBatis + Flyway + MySQL + Neo4j Java Driver
- 默认端口：`127.0.0.1:8888`

### 1.3 Python Agent 服务

- 目录：`backend/agent_service/`
- 技术栈：Flask + LangChain + LLM API + 可选 Redis / MongoDB / Neo4j
- 默认端口：`127.0.0.1:5001`

---

## 2. 统一端口约定

本项目当前统一使用以下端口：

- 前端开发服务：`127.0.0.1:8080`
- Spring Boot 后端：`127.0.0.1:8888`
- Python Agent 服务：`127.0.0.1:5001`
- Neo4j Browser：`127.0.0.1:7474`
- Neo4j Bolt：`127.0.0.1:7687`

不要再默认使用这些历史端口：

- `8081`
- `8901`
- `8902`
- `5000`

---

## 3. 服务器基础环境要求

部署到阿里云服务器时，建议至少准备：

- Linux 64 位系统
- JDK 21
- Node.js 18.20.8
- npm 8+
- Python 3.10+
- MySQL 8
- Neo4j 5

可选：

- Redis 6/7
- MongoDB 6/7

说明：

- Redis 和 MongoDB 不是当前主链路强依赖
- MySQL、Java、Node、Python 是主链路必需
- Neo4j 现在默认启用，建议服务器部署时一起准备

---

## 4. 前端环境

### 4.1 版本要求

来自 `frontend/package.json`：

- Node.js：`18.20.8`
- npm：`>=8.0.0`

### 4.2 前端主要依赖

主要运行依赖：

- `vue`
- `vue-router`
- `element-ui`
- `axios`
- `echarts`
- `bootstrap`
- `jquery`
- `less`

### 4.3 前端环境变量

前端当前关键环境变量主要有：

- `VUE_APP_API_BASE`
- `VUE_APP_PROXY_TARGET`

开发环境约定：

- `VUE_APP_API_BASE` 默认留空
- 前端通过 `vue.config.js` 代理到 `http://127.0.0.1:8888`

生产环境：

- 如果前端和后端通过同域反代，`VUE_APP_API_BASE` 可以留空
- 如果前端静态资源和后端不是同域，需要按部署方式设置成真实后端地址

---

## 5. Java 后端环境

### 5.1 版本要求

来自 `backend/build.gradle`：

- Java：`21`
- Spring Boot：`2.7.18`
- Gradle Wrapper：项目自带

### 5.2 主要依赖

Java 后端当前主要依赖：

- `spring-boot-starter-web`
- `spring-boot-starter-validation`
- `spring-boot-starter-security`
- `flyway-core`
- `flyway-mysql`
- `mybatis-spring-boot-starter`
- `mysql-connector-j`
- `neo4j-java-driver`
- `catboost-prediction`
- `jjwt`

### 5.3 Java 后端环境变量

后端主要通过 `backend/src/main/resources/application.yml` 读取这些环境变量：

- `SERVER_PORT`
- `MYSQL_URL`
- `MYSQL_USER`
- `MYSQL_PASSWORD`
- `JWT_SECRET`
- `JWT_EXPIRES_SECONDS`
- `AGENT_SERVICE_BASE_URL`
- `AGENT_SERVICE_CONNECT_TIMEOUT_MS`
- `AGENT_SERVICE_READ_TIMEOUT_MS`
- `NEO4J_ENABLED`
- `NEO4J_URI`
- `NEO4J_USERNAME`
- `NEO4J_PASSWORD`
- `NEO4J_DATABASE`

### 5.4 推荐服务器环境变量

```bash
export SERVER_PORT=8888
export MYSQL_URL='jdbc:mysql://127.0.0.1:3306/carbon_v2?useUnicode=true&characterEncoding=utf8&useSSL=false&serverTimezone=Asia/Shanghai&allowPublicKeyRetrieval=true'
export MYSQL_USER='root'
export MYSQL_PASSWORD='你的MySQL密码'
export JWT_SECRET='请改成你自己的长随机字符串'
export AGENT_SERVICE_BASE_URL='http://127.0.0.1:5001'
export NEO4J_ENABLED='true'
export NEO4J_URI='bolt://127.0.0.1:7687'
export NEO4J_USERNAME='neo4j'
export NEO4J_PASSWORD='你的Neo4j密码'
export NEO4J_DATABASE='neo4j'
```

---

## 6. Python Agent 服务环境

这是你这次特别关心的部分。

### 6.1 Python 版本要求

建议使用：

- Python `3.10` 或 `3.11`

当前代码里使用了：

- Flask 3
- Pydantic 2
- LangChain 0.1+
- OpenAI 1.x / 兼容 API
- XGBoost / scikit-learn / statsmodels

所以不建议再用过低版本 Python。

### 6.2 Python 虚拟环境

推荐在服务器中单独给 `agent_service` 建虚拟环境：

```bash
cd backend/agent_service
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 6.3 Python 依赖说明

来自 `backend/agent_service/requirements.txt`，主要包括：

#### Web 服务

- `Flask`
- `Flask-CORS`

#### LLM / Agent

- `langchain-openai`
- `langchain`
- `langchain-core`

#### 异步与缓存

- `celery`
- `redis`

#### 数据与配置

- `pydantic`
- `python-dotenv`
- `pymysql`
- `pymongo`
- `neo4j`

#### 文档处理

- `pdfminer.six`
- `python-docx`
- `pypdf`

#### ML 算子

- `xgboost`
- `scikit-learn`
- `joblib`
- `statsmodels`

### 6.4 Python Agent 当前配置来源

Agent 服务会读取两层 `.env`：

1. 仓库根目录 `.env`
2. `backend/agent_service/.env`

代码入口在：

- `backend/agent_service/app.py`

配置类在：

- `backend/agent_service/config/settings.py`

### 6.5 Python Agent 核心环境变量

建议你部署时至少理解这些变量：

#### 必要变量

- `PORT`
- `AGENT_SERVICE_PORT`
- `FLASK_DEBUG`
- `SECRET_KEY`

#### 大模型相关

- `DASHSCOPE_API_KEY`
- `OPENAI_API_KEY`
- `LLM_MODEL`
- `TAVILY_API_KEY`

#### Celery / Redis

- `CELERY_BROKER_URL`
- `CELERY_RESULT_BACKEND`
- `REDIS_URL`

#### MySQL 持久化

- `MYSQL_HOST`
- `MYSQL_PORT`
- `MYSQL_USER`
- `MYSQL_PASSWORD`
- `MYSQL_DATABASE`
- `MYSQL_URL`

#### 可选存储

- `MONGODB_URI`
- `NEO4J_URI`
- `NEO4J_USER`
- `NEO4J_PASSWORD`

#### 其他

- `CORS_ORIGINS`
- `LOG_LEVEL`
- `FLASK_ENV`

### 6.6 推荐 Python `.env` 模板

你在服务器上可以以 `backend/agent_service/.env.example` 为基础，整理成下面这种：

```env
# ============ Flask ============
FLASK_ENV=production
FLASK_DEBUG=false
SECRET_KEY=请改成你自己的随机字符串
PORT=5001
AGENT_SERVICE_PORT=5001

# ============ LLM ============
# 推荐优先用阿里云百炼
DASHSCOPE_API_KEY=你的百炼APIKey
LLM_MODEL=deepseek-v4-flash

# 可选兼容
OPENAI_API_KEY=

# 可选联网搜索
TAVILY_API_KEY=

# ============ MySQL ============
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=你的MySQL密码
MYSQL_DATABASE=carbon_v2
MYSQL_URL=jdbc:mysql://127.0.0.1:3306/carbon_v2?useUnicode=true&characterEncoding=utf8&useSSL=false&serverTimezone=Asia/Shanghai&allowPublicKeyRetrieval=true

# ============ Redis / Celery（可选） ============
CELERY_BROKER_URL=redis://127.0.0.1:6379/0
CELERY_RESULT_BACKEND=redis://127.0.0.1:6379/0
REDIS_URL=redis://127.0.0.1:6379/0

# ============ 可选存储 ============
MONGODB_URI=
NEO4J_URI=bolt://127.0.0.1:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=你的Neo4j密码

# ============ 其他 ============
CORS_ORIGINS=*
LOG_LEVEL=INFO
```

### 6.7 Python 服务的必配与可选项

#### 必配

如果你希望 Agent 页面和对话功能真正可用，至少要有：

- Python 3.10+
- `.venv`
- `requirements.txt` 安装完成
- `PORT=5001`
- `FLASK_DEBUG=false`
- 至少一个可用的大模型 Key：
  - `DASHSCOPE_API_KEY`
  - 或 `OPENAI_API_KEY`

#### 强烈建议配置

- `MYSQL_*` 或 `MYSQL_URL`

原因：

- Agent 的会话和消息存储优先走 MySQL
- 不配 MySQL 时，服务仍可能启动，但持久化能力会降级

#### 可选

- `TAVILY_API_KEY`
- `CELERY_BROKER_URL`
- `CELERY_RESULT_BACKEND`
- `REDIS_URL`
- `MONGODB_URI`
- `NEO4J_URI / NEO4J_USER / NEO4J_PASSWORD`

### 6.8 Python 侧当前真实行为

根据代码现状：

- MySQL：主会话与消息存储，建议配置
- Redis：缓存和 Celery 可选
- MongoDB：图谱快照可选
- Neo4j：Agent 侧图同步可选

也就是说，**Python Agent 服务最核心的依赖是 LLM Key + MySQL**。

---

## 7. MySQL 环境

### 7.1 版本要求

- MySQL 8

### 7.2 当前数据库

项目当前主库：

- `carbon_v2`

统一导出文件：

- `deployment_assets/mysql/carbon_v2_full_2026-04-27.sql`

### 7.3 部署时建议

```sql
CREATE DATABASE carbon_v2 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

导入：

```bash
mysql -uroot -p carbon_v2 < deployment_assets/mysql/carbon_v2_full_2026-04-27.sql
```

---

## 8. Neo4j 环境

### 8.1 当前角色

项目现在默认优先走 Neo4j 查询知识图谱。

### 8.2 必要端口

- Browser：`7474`
- Bolt：`7687`

### 8.3 当前导出数据

部署用数据位于：

- `deployment_assets/neo4j/kg_fact_import.json`
- `deployment_assets/neo4j/kg_edge_import.json`
- `deployment_assets/neo4j/manifest.json`

Spring Boot 启动后会把这些图谱源数据同步进 Neo4j。

---

## 9. 阿里云服务器推荐部署顺序

推荐顺序如下：

1. 安装 JDK 21
2. 安装 Node.js 18.20.8 和 npm
3. 安装 Python 3.10+
4. 安装 MySQL 8
5. 安装 Neo4j 5
6. 上传项目代码
7. 导入 `carbon_v2` 数据库
8. 配置 `backend/agent_service/.env`
9. 启动 Python Agent 服务
10. 启动 Spring Boot 后端
11. 启动前端开发服务或构建前端静态包

---

## 10. 安全与配置注意事项

### 10.1 不要把本地真实 `.env` 直接上传到公开仓库

当前仓库里存在本地开发用 `.env` 文件。部署服务器时应：

- 使用 `.env.example` 重新生成服务器 `.env`
- 更换所有真实密钥
- 不要把本地开发密钥继续沿用到正式服务器

### 10.2 必须修改的敏感项

至少应修改：

- `JWT_SECRET`
- Python `SECRET_KEY`
- `MYSQL_PASSWORD`
- `NEO4J_PASSWORD`
- `DASHSCOPE_API_KEY`
- `OPENAI_API_KEY`

### 10.3 安全组建议

调试阶段可临时放通：

- `8080`
- `8888`
- `5001`
- `7474`
- `7687`

正式对外时更建议：

- 只开放前端入口
- 内部服务端口尽量走内网或白名单

---

## 11. 推荐启动命令

### 11.1 Python Agent 服务

```bash
cd /srv/agri-carbon-kg-V1.0/backend/agent_service
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

### 11.2 Java 后端

```bash
cd /srv/agri-carbon-kg-V1.0/backend
./gradlew bootJar
java -jar build/libs/carbon-v2-backend-0.1.0-SNAPSHOT.jar --server.port=8888
```

### 11.3 前端

开发联调：

```bash
cd /srv/agri-carbon-kg-V1.0/frontend
npm install
npm run serve -- --host 0.0.0.0 --port 8080
```

静态打包：

```bash
cd /srv/agri-carbon-kg-V1.0/frontend
npm install
npm run build
```

---

## 12. 你当前最该记住的结论

如果你只想把这套项目稳稳部署到阿里云，最关键的是：

1. Java 用 `JDK 21`
2. Node 用 `18.20.8`
3. Python 用 `3.10+`
4. MySQL 主库一定要用 `carbon_v2`
5. Python Agent 一定要配好：
   - `DASHSCOPE_API_KEY` 或 `OPENAI_API_KEY`
   - `MYSQL_*`
   - `PORT=5001`
6. Spring Boot 一定要配好：
   - `MYSQL_URL`
   - `AGENT_SERVICE_BASE_URL`
   - `NEO4J_*`
   - `JWT_SECRET`

如果你后面要，我可以继续把这个文档再压缩成一版“阿里云服务器最小可执行清单”，直接按步骤勾选部署。
