#!/bin/bash
set -e

cd "$(dirname "$0")"

echo "========================================"
echo "  Agent Service 启动脚本"
echo "========================================"

if [ -z "${PIP_INDEX_URL:-}" ]; then
  export PIP_INDEX_URL="https://pypi.tuna.tsinghua.edu.cn/simple"
fi

if [ -z "${PIP_TRUSTED_HOST:-}" ]; then
  export PIP_TRUSTED_HOST="pypi.tuna.tsinghua.edu.cn"
fi

if [ ! -f ".venv/bin/python" ]; then
  echo "[1/3] 创建 Python 虚拟环境..."
  python3 -m venv .venv
fi

echo "[2/3] 安装 / 校验依赖..."
source .venv/bin/activate
python -m pip install --upgrade pip >/dev/null
echo "    使用镜像源: ${PIP_INDEX_URL}"
pip install -r requirements.txt

if [ ! -f ".env" ]; then
  echo "[提示] 当前没有 .env，将使用环境变量或默认配置"
  echo "      可复制 .env.example 为 .env 后再补充 API Key"
fi

echo "[3/3] 启动 Agent Service..."
export AGENT_SERVICE_PORT="${AGENT_SERVICE_PORT:-5001}"
export PORT="$AGENT_SERVICE_PORT"
export FLASK_DEBUG=false
python app.py
