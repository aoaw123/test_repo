#!/bin/bash

# MAS 简化 API 包装层启动脚本

set -e

echo "=========================================="
echo "  MAS 简化 API 包装层启动脚本"
echo "=========================================="

# 检查是否在虚拟环境中
if [ -z "$VIRTUAL_ENV" ]; then
    echo "⚠️  警告: 未检测到虚拟环境"
    echo "   建议先激活虚拟环境: source .venv/bin/activate"
    read -p "   是否继续? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# 配置环境变量（可根据需要修改）
export LANGGRAPH_SERVER="${LANGGRAPH_SERVER:-http://localhost:2024}"
export LANGGRAPH_API_KEY="${LANGGRAPH_API_KEY:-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}"
export WRAPPER_PORT="${WRAPPER_PORT:-8080}"

echo ""
echo "配置信息:"
echo "  - 后端 LangGraph Server: $LANGGRAPH_SERVER"
echo "  - API Wrapper 端口: $WRAPPER_PORT"
echo ""

# 检查 LangGraph Server 是否运行
echo "检查 LangGraph Server 状态..."
if curl -s --connect-timeout 3 "$LANGGRAPH_SERVER" > /dev/null 2>&1; then
    echo "✓ LangGraph Server 运行中"
else
    echo "✗ 无法连接到 LangGraph Server: $LANGGRAPH_SERVER"
    echo ""
    echo "请先启动 LangGraph Server:"
    echo "  langgraph dev"
    echo ""
    echo "或者设置正确的 LANGGRAPH_SERVER 环境变量"
    exit 1
fi

# 检查依赖
echo ""
echo "检查依赖..."
if ! python -c "import fastapi, uvicorn" 2>/dev/null; then
    echo "⚠️  缺少依赖: fastapi 或 uvicorn"
    echo ""
    read -p "是否自动安装? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        pip install fastapi uvicorn
    else
        echo "请手动安装: pip install fastapi uvicorn"
        exit 1
    fi
fi

echo "✓ 依赖检查通过"
echo ""

# 启动 API Wrapper
echo "=========================================="
echo "  启动 API Wrapper..."
echo "=========================================="
echo ""

cd "$(dirname "$0")/.."
python api_wrapper.py
