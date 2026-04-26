# Agri-Carbon-KG Environment Setup
# 智禾碳枢 - 农业碳汇智能分析平台

## 当前统一端口

- 前端开发服务：`http://127.0.0.1:8080`
- Spring Boot 后端：`http://127.0.0.1:8888`
- Python Agent 服务：`http://127.0.0.1:5001`
- Neo4j Browser：`http://127.0.0.1:7474`
- Neo4j Bolt：`bolt://127.0.0.1:7687`

## 本地快速启动

### Windows

```powershell
.\start.bat
```

### Linux / macOS

```bash
chmod +x start.sh
./start.sh
```

## 推荐手动启动方式

### 1. 前端

```powershell
cd frontend
npm install
npm run serve -- --host 127.0.0.1 --port 8080
```

### 2. Spring Boot 后端

```powershell
cd backend
.\gradlew.bat bootJar
java -jar .\build\libs\carbon-v2-backend-0.1.0-SNAPSHOT.jar --server.port=8888
```

### 3. Python Agent 服务

```powershell
cd backend\agent_service
set AGENT_SERVICE_PORT=5001
set PORT=5001
set FLASK_DEBUG=false
start_agent.bat
```

## 部署与数据导出说明

完整的本地联调、阿里云新服务器部署、MySQL 导入、Neo4j 数据导入说明已统一整理到：

- `SERVER_DEPLOY_GUIDE.md`

部署所需导出资产位于：

- `deployment_assets/mysql/`
- `deployment_assets/neo4j/`
