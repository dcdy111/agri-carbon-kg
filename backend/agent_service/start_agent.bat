@echo off
chcp 65001 >nul
setlocal

cd /d "%~dp0"

echo ========================================
echo   Agent Service 启动脚本
echo ========================================

if "%PIP_INDEX_URL%"=="" (
  set PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple
)

if "%PIP_TRUSTED_HOST%"=="" (
  set PIP_TRUSTED_HOST=pypi.tuna.tsinghua.edu.cn
)

if not exist ".venv\Scripts\python.exe" (
  echo [1/3] 创建 Python 虚拟环境...
  python -m venv .venv
  if errorlevel 1 (
    echo 创建虚拟环境失败，请确认已安装 Python 3.10+
    exit /b 1
  )
)

echo [2/3] 安装 / 校验依赖...
call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip >nul
echo     使用镜像源: %PIP_INDEX_URL%
pip install -r requirements.txt
if errorlevel 1 (
  echo 安装依赖失败
  exit /b 1
)

if not exist ".env" (
  echo [提示] 当前没有 .env，将使用环境变量或默认配置
  echo        可复制 .env.example 为 .env 后再补充 API Key
)

echo [3/3] 启动 Agent Service...
if "%AGENT_SERVICE_PORT%"=="" (
  set AGENT_SERVICE_PORT=5001
)
set PORT=%AGENT_SERVICE_PORT%
set FLASK_DEBUG=false
python app.py
