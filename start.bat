@echo off
chcp 65001 >nul
setlocal
echo ========================================
echo   智禾碳枢 (Agri-Carbon-KG) 启动脚本
echo ========================================
echo.

set ROOT=%~dp0
cd /d "%ROOT%"

echo [1/4] 启动 Agent Service (Flask)...
start "Agri-Carbon Agent Service" cmd /k "cd /d backend\agent_service && set AGENT_SERVICE_PORT=5001 && start_agent.bat"

echo.
echo [2/4] 启动 Spring Boot 后端...
start "Agri-Carbon Backend" cmd /k "cd /d backend && set AGENT_SERVICE_BASE_URL=http://127.0.0.1:5001 && gradlew.bat bootRun"

echo.
echo [3/4] 启动前端服务 (Vue 2 + Element UI)...
start "Agri-Carbon Frontend" cmd /k "cd /d frontend && npm run serve"

echo.
echo [4/4] 所有服务已发起启动，请等待 10-30 秒
echo    Agent Service: http://localhost:5001
echo    Spring Boot : http://localhost:8888
echo    Frontend    : http://localhost:8080
echo ========================================
echo   统一前端入口: http://localhost:8080
echo   前端只请求 Spring Boot 8888
echo   Spring Boot 再代理到 Agent Service 5001
echo ========================================
pause
