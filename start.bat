@echo off
chcp 65001 >nul
setlocal

echo ========================================
echo   智禾碳枢 (Agri-Carbon-KG) 启动脚本
echo ========================================
echo.

set ROOT=%~dp0
cd /d "%ROOT%"

echo [1/5] 启动 Agent Service (Flask)...
start "Agri-Carbon Agent Service" cmd /k "cd /d backend\agent_service && set ""AGENT_SERVICE_PORT=5001"" && start_agent.bat"

echo.
echo [2/5] 构建 Spring Boot 可执行 JAR...
call backend\gradlew.bat bootJar
if errorlevel 1 (
  echo 后端 JAR 构建失败，请先检查 JDK / Gradle 环境
  pause
  exit /b 1
)

echo.
echo [3/5] 启动 Spring Boot 后端...
start "Agri-Carbon Backend" cmd /k "cd /d backend && set ""SERVER_PORT=8888"" && set ""AGENT_SERVICE_BASE_URL=http://127.0.0.1:5001"" && java -jar build\libs\carbon-v2-backend-0.1.0-SNAPSHOT.jar --server.port=8888"

echo.
echo [4/5] 启动前端服务 (Vue 2 + Element UI)...
start "Agri-Carbon Frontend" cmd /k "cd /d frontend && npm run serve -- --host 127.0.0.1 --port 8080"

echo.
echo [5/5] 所有服务已发起启动，请等待 10-30 秒
echo    Agent Service: http://127.0.0.1:5001
echo    Spring Boot : http://127.0.0.1:8888
echo    Frontend    : http://127.0.0.1:8080
echo ========================================
echo   统一前端入口: http://127.0.0.1:8080
echo   默认后端接口: http://127.0.0.1:8888/api/v1/...
echo   默认 Agent 服务: http://127.0.0.1:5001
echo   默认 Neo4j Browser: http://127.0.0.1:7474
echo ========================================
pause
