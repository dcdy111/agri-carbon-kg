#!/bin/bash
# 智禾碳枢 (Agri-Carbon-KG) 启动脚本 (Linux/macOS)
set -e

echo "========================================"
echo "  智禾碳枢 (Agri-Carbon-KG) 启动脚本"
echo "========================================"
echo ""

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"

echo "[1/5] 启动 Agent Service (Flask)..."
(cd backend/agent_service && export AGENT_SERVICE_PORT=5001 && chmod +x start_agent.sh && ./start_agent.sh) &
AGENT_PID=$!

echo ""
echo "[2/5] 构建 Spring Boot 可执行 JAR..."
(cd backend && ./gradlew bootJar)

echo ""
echo "[3/5] 启动 Spring Boot 后端..."
(cd backend && export SERVER_PORT=8888 && export AGENT_SERVICE_BASE_URL=http://127.0.0.1:5001 && java -jar build/libs/carbon-v2-backend-0.1.0-SNAPSHOT.jar --server.port=8888) &
BACKEND_PID=$!

echo ""
echo "[4/5] 启动前端服务 (Vue 2 + Element UI)..."
(cd frontend && npm run serve -- --host 127.0.0.1 --port 8080) &
FRONTEND_PID=$!

echo ""
echo "[5/5] 所有服务已发起启动，请等待 10-30 秒"
echo ""
echo "========================================"
echo "   Agent Service: http://127.0.0.1:5001"
echo "   Spring Boot : http://127.0.0.1:8888"
echo "   Frontend    : http://127.0.0.1:8080"
echo "========================================"
echo ""
echo "按 Ctrl+C 停止服务"

trap "kill $FRONTEND_PID 2>/dev/null; kill $BACKEND_PID 2>/dev/null; kill $AGENT_PID 2>/dev/null; exit" SIGINT SIGTERM
wait $FRONTEND_PID
