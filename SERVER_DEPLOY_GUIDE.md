# 智禾碳枢部署与启动指南

本文档统一说明这个项目在本地联调和阿里云新服务器部署时的启动方式、端口约定、数据库导入方式与验证步骤。

## 1. 项目统一端口

- 前端开发服务：`http://127.0.0.1:8080`
- Spring Boot 后端：`http://127.0.0.1:8888`
- Python Agent 服务：`http://127.0.0.1:5001`
- Neo4j Browser：`http://127.0.0.1:7474`
- Neo4j Bolt：`bolt://127.0.0.1:7687`

不要再混用旧端口 `8081 / 8901 / 8902 / 5000`。

## 2. 当前默认账号

数据库内置两个账号：

- 管理员：`admin / ZhCarbon@2026`
- 普通用户：`tester / AgriTest@2026`

当前阶段两种身份都默认免费使用全部功能；管理员保留“全部权限”的身份语义。

## 3. 本地统一启动方式

### 3.1 一键启动

Windows：

```powershell
.\start.bat
```

Linux / macOS：

```bash
chmod +x start.sh
./start.sh
```

### 3.2 推荐手动启动

前端：

```powershell
cd frontend
npm install
npm run serve -- --host 127.0.0.1 --port 8080
```

后端：

```powershell
cd backend
.\gradlew.bat bootJar
java -jar .\build\libs\carbon-v2-backend-0.1.0-SNAPSHOT.jar --server.port=8888
```

Agent 服务：

```powershell
cd backend\agent_service
set AGENT_SERVICE_PORT=5001
set PORT=5001
set FLASK_DEBUG=false
start_agent.bat
```

## 4. 当前部署资产位置

### 4.1 MySQL 完整库导出

已导出到：

- [deployment_assets/mysql/carbon_v2_full_2026-04-27.sql](D:/桌面/大二比赛/中国国际大学生创新大赛（2026）/agri-carbon-kg-V1.0/deployment_assets/mysql/carbon_v2_full_2026-04-27.sql)

这是当前本机 `carbon_v2` 的完整导出，包含表结构和数据，适合作为新服务器初始化数据库的统一脚本。

### 4.2 Neo4j 部署数据

已导出到：

- [deployment_assets/neo4j/kg_fact_import.json](D:/桌面/大二比赛/中国国际大学生创新大赛（2026）/agri-carbon-kg-V1.0/deployment_assets/neo4j/kg_fact_import.json)
- [deployment_assets/neo4j/kg_edge_import.json](D:/桌面/大二比赛/中国国际大学生创新大赛（2026）/agri-carbon-kg-V1.0/deployment_assets/neo4j/kg_edge_import.json)
- [deployment_assets/neo4j/manifest.json](D:/桌面/大二比赛/中国国际大学生创新大赛（2026）/agri-carbon-kg-V1.0/deployment_assets/neo4j/manifest.json)

说明：

- 本机当前没有可用的 Neo4j 运行实例和官方导出工具，因此这里不是 `neo4j-admin dump` 产生的二进制快照。
- 这份导出是项目当前真正使用的 `graph_portal` 图谱源数据。
- Spring Boot 在 `NEO4J_ENABLED=true` 时会把这两份 JSON 自动同步进 Neo4j。

如果你前面说的“nejo 图书库”指的是 Neo4j 图谱数据，那么这里就是当前应该用于服务器部署的统一导出结果。

如果你指的是某个单独的 MySQL 库名 `nejo`，当前本机并没有查到这个数据库，因此没有生成对应 SQL dump。

## 5. 阿里云新服务器部署步骤

以下步骤适用于一台全新的 Linux 服务器。示例以常规命令说明，不涉及 Nginx、systemd、Supervisor 等部署配置文件。

### 5.1 准备运行环境

至少准备这些环境：

- JDK 21
- Node.js 18
- npm 8+
- Python 3.10+
- MySQL 8
- Neo4j 5

同时提前放通你真正需要的服务器端口。联调阶段通常至少需要：

- `8080`
- `8888`
- `5001`
- `7474`
- `7687`

如果你后面再接 Nginx，只保留 `80 / 443` 对外即可，`5001 / 8888 / 7474 / 7687` 更适合只在服务器内网或白名单内开放。

## 5.2 上传项目

把整个项目目录上传到服务器，例如：

```bash
/srv/agri-carbon-kg-V1.0
```

## 5.3 初始化 MySQL

先登录 MySQL：

```bash
mysql -uroot -p
```

创建数据库：

```sql
CREATE DATABASE carbon_v2 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

导入完整数据：

```bash
mysql -uroot -p carbon_v2 < deployment_assets/mysql/carbon_v2_full_2026-04-27.sql
```

## 5.4 启动 Neo4j

先确保 Neo4j 自己已经可访问：

- Browser：`http://服务器IP:7474`
- Bolt：`bolt://服务器IP:7687`

当前项目默认会优先走 Neo4j。

## 5.5 启动 Python Agent 服务

```bash
cd /srv/agri-carbon-kg-V1.0/backend/agent_service
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export AGENT_SERVICE_PORT=5001
export PORT=5001
export FLASK_DEBUG=false
python app.py
```

## 5.6 启动 Spring Boot 后端

```bash
cd /srv/agri-carbon-kg-V1.0/backend
./gradlew bootJar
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
java -jar build/libs/carbon-v2-backend-0.1.0-SNAPSHOT.jar --server.port=8888
```

说明：

- 当前配置默认 `NEO4J_ENABLED=true`
- 后端启动后会自动把 `graph_portal` 数据同步到 Neo4j

## 5.7 前端启动方式

### 方案 A：服务器联调 / 演示用

```bash
cd /srv/agri-carbon-kg-V1.0/frontend
npm install
npm run serve -- --host 0.0.0.0 --port 8080
```

这种方式最接近你当前本地联调体验，适合先把整套服务跑通。

### 方案 B：前端静态打包

```bash
cd /srv/agri-carbon-kg-V1.0/frontend
npm install
npm run build
```

打包产物位于：

```text
frontend/dist
```

静态部署时需要你自己决定静态资源托管方式，并保证前端能访问后端 `8888` 接口。

## 6. Neo4j 数据说明

这个项目现在已经改成默认优先走 Neo4j，但仍保留容错：

1. 默认先尝试 Neo4j
2. Neo4j 可用时，知识图谱页面走 Neo4j
3. Neo4j 不可用时，后端会回退到本地 `graph_portal` JSON 资源

所以：

- 页面能查到结果，不一定代表 Neo4j 已经部署成功
- 要确认真的走了 Neo4j，应该看 Neo4j 是否启动、后端是否完成同步、图中是否有 `KgEntity / KG_EDGE / KG_FACT`

## 7. 登录注册持久化验证

注册和登录现在是写 MySQL 的，不是临时内存数据。

验证方式：

1. 打开登录页：
   - `http://127.0.0.1:8080/#/login`
2. 打开注册页：
   - `http://127.0.0.1:8080/#/register`
3. 注册一个新账号
4. 在 MySQL 中检查：

```sql
SELECT id, account, role, created_at
FROM app_user
ORDER BY id DESC
LIMIT 10;
```

能查到新账号，就说明注册结果已经永久写入数据库。

## 8. 基础联调检查清单

后端健康检查：

```text
GET http://127.0.0.1:8888/api/v1/health
```

前端页面检查：

- 登录页是否能正常登录
- 注册页是否只有 `账号 / 密码 / 确认密码`
- 管理员账号是否能进入系统
- 普通用户账号是否能进入系统
- 算子计算页是否能正常写入记录
- 知识服务页是否能正常查询

数据库检查：

```sql
SELECT COUNT(*) FROM app_user;
SELECT COUNT(*) FROM operator_calc_record;
SELECT COUNT(*) FROM kg_fact;
SELECT COUNT(*) FROM kg_edge;
```

## 9. 关于 SQL 脚本删除

目前不建议直接删除 `backend/src/main/resources/db/migration/` 下的 Flyway 脚本。

原因很简单：

- 后端启动仍依赖 Flyway
- 这些 migration 不是“碎片垃圾”，而是后端初始化链路的一部分
- 即使现在已经导出了统一 SQL，删掉 migration 仍可能影响后续新环境初始化、版本校验和启动一致性

所以当前建议是：

1. 保留 Flyway migration
2. 把 `deployment_assets/mysql/carbon_v2_full_2026-04-27.sql` 作为服务器初始化统一脚本
3. 后续如果真要移除 Flyway，再单独做一次数据库初始化策略改造
