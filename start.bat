@echo off
chcp 65001 >nul
echo ========================================
echo   智禾碳枢 (Agri-Carbon-KG) 启动脚本
echo ========================================
echo.

:: 检查 Python 虚拟环境
if not exist "venv\Scripts\python.exe" (
    echo [1/3] 创建 Python 虚拟环境...
    python -m venv venv
)

echo [1/3] 激活虚拟环境...
call venv\Scripts\activate.bat

:: 启动前端
echo.
echo [2/3] 启动前端服务 (Vue 2 + Element UI)...
start "Agri-Carbon Frontend" cmd /k "cd frontend && npm run serve"

echo.
echo [3/3] 提示: 后端需要 JDK 21
echo    启动后端: cd backend ^&^& gradlew bootRun
echo.
echo ========================================
echo   前端地址: http://localhost:8080
echo   后端地址: http://localhost:8888
echo ========================================
pause
