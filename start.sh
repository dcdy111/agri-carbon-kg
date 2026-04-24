#!/bin/bash
# 智禾碳枢 (Agri-Carbon-KG) 启动脚本 (Linux/macOS)

echo "========================================"
echo "  智禾碳枢 (Agri-Carbon-KG) 启动脚本"
echo "========================================"
echo ""

# 检查 Python 虚拟环境
if [ ! -f "venv/bin/python" ]; then
    echo "[1/3] 创建 Python 虚拟环境..."
    python3 -m venv venv
fi

echo "[1/3] 激活虚拟环境..."
source venv/bin/activate

# 启动前端
echo ""
echo "[2/3] 启动前端服务 (Vue 2 + Element UI)..."
cd frontend && npm run serve &
FRONTEND_PID=$!

echo ""
echo "[3/3] 提示: 后端需要 JDK 17"
echo "   启动后端: cd backend && ./gradlew bootRun"
echo ""
echo "========================================"
echo "   前端地址: http://localhost:8080"
echo "   后端地址: http://localhost:8081"
echo "========================================"
echo ""
echo "按 Ctrl+C 停止服务"

# 等待前端进程
trap "kill $FRONTEND_PID 2>/dev/null; deactivate; exit" SIGINT SIGTERM
wait $FRONTEND_PID
