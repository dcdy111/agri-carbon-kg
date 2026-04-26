#!/bin/bash
# 智禾碳枢 (Agri-Carbon-KG) 启动脚本 (Linux/macOS)
set -e

echo "========================================"
echo "  智禾碳枢 (Agri-Carbon-KG) 启动脚本"
echo "========================================"
echo ""

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"

echo "[1/4] 启动 Agent Service (Flask)..."
(cd backend/agent_service && export AGENT_SERVICE_PORT=5001 && chmod +x start_agent.sh && ./start_agent.sh) &
AGENT_PID=$!

echo ""
echo "[2/4] 启动 Spring Boot 后端..."
(cd backend && export AGENT_SERVICE_BASE_URL=http://127.0.0.1:5001 && ./gradlew bootRun) &
BACKEND_PID=$!

echo ""
echo "[3/4] 启动前端服务 (Vue 2 + Element UI)..."
(cd frontend && npm run serve) &
FRONTEND_PID=$!

echo ""
echo "[4/4] 所有服务已发起启动，请等待 10-30 秒"
echo ""
echo "========================================"
echo "   Agent Service: http://localhost:5001"
echo "   Spring Boot : http://localhost:8888"
echo "   Frontend    : http://localhost:8080"
echo "========================================"
echo ""
echo "按 Ctrl+C 停止服务"

trap "kill $FRONTEND_PID 2>/dev/null; kill $BACKEND_PID 2>/dev/null; kill $AGENT_PID 2>/dev/null; exit" SIGINT SIGTERM
wait $FRONTEND_PID
