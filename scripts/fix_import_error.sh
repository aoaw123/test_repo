#!/bin/bash

# ================================================================
# 自动修复 ModuleNotFoundError 错误
# ================================================================

set -e

echo "================================================================"
echo "修复 utils.state_loader 导入错误"
echo "================================================================"

# 进入项目目录
cd /home/liuz747/extra/huanmu/MAS

# 设置环境
echo ""
echo "1. 设置环境..."
export PATH="$HOME/.local/bin:$PATH"
source .venv/bin/activate
echo "✓ 环境已设置"

# 检查 __init__.py
echo ""
echo "2. 检查 utils/__init__.py..."
if [ -f "utils/__init__.py" ]; then
    echo "✓ utils/__init__.py 已存在"
else
    echo "✗ utils/__init__.py 不存在"
    exit 1
fi

# 重新安装项目
echo ""
echo "3. 重新安装项目（可编辑模式）..."
pip install -e . --quiet
echo "✓ 项目已重新安装"

# 验证修复
echo ""
echo "4. 验证修复..."
if python -c "from utils.state_loader import auto_load_main_thread_state; print('导入成功')" 2>&1 | grep -q "导入成功"; then
    echo "✓ utils.state_loader 导入成功！"
else
    echo "✗ 导入失败，请检查错误信息"
    exit 1
fi

# 测试其他导入
echo ""
echo "5. 测试其他关键模块..."

# 测试 agents 导入
if python -c "from agents.user_profile.label_agent_v2 import profile_label_graph" 2>&1; then
    echo "✓ profile_label_agent 导入成功"
else
    echo "⚠️  profile_label_agent 导入可能有问题"
fi

if python -c "from agents.analysis_report.user_analysis_reports import user_analysis_graph" 2>&1; then
    echo "✓ user_analysis_reports_agent 导入成功"
else
    echo "⚠️  user_analysis_reports_agent 导入可能有问题"
fi

echo ""
echo "================================================================"
echo "修复完成！"
echo "================================================================"
echo ""
echo "现在可以运行："
echo "  langgraph dev"
echo ""
echo "或者运行测试："
echo "  python scripts/test_local_api.py"
echo ""
