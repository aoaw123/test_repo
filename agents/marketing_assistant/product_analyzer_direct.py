"""产品分析专用工作流 - 直接调用工具版本

这是一个简化的工作流，直接调用product_content_analyzer工具，
不需要经过复杂的Plan-and-Execute对话流程，适合直接API调用。

输入格式：
{
    "goal_prompt": "产品背景描述",
    "product_comment_prompt": "分析要求",
    "product_comment_type": 0,
    "product_task_list": [
        {
            "like_num": 1000,
            "comment_num": 500,
            "collect_num": 100,
            "forward_num": 200,
            "product_content": "内容文本"
        }
    ]
}
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Sequence, TypedDict
from langchain_core.messages import BaseMessage

from langgraph.graph import StateGraph, START, END


# ==================== 数据模型 ====================

class ProductAnalyzerInput(TypedDict):
    """产品分析输入"""
    goal_prompt: str  # 产品背景和目标描述
    product_comment_prompt: str  # 分析要求或展示重点
    product_comment_type: int  # 分析类型：0=广度, 1=深度, 2=亮点
    product_task_list: List[Dict[str, Any]]  # 产品数据列表


class ProductAnalyzerOutput(TypedDict):
    """产品分析输出"""
    analysis_result: str  # JSON格式的分析结果
    success: bool  # 是否成功


class ProductAnalyzerState(TypedDict):
    """产品分析状态"""
    # 输入字段
    goal_prompt: str
    product_comment_prompt: str
    product_comment_type: int
    product_task_list: List[Dict[str, Any]]

    # 输出字段
    analysis_result: Optional[str]
    success: bool
    error: Optional[str]


# ==================== 工作流节点 ====================

async def analyze_node(state: ProductAnalyzerState) -> Dict[str, Any]:
    """产品分析节点 - 直接调用工具"""
    try:
        import asyncio
        from agents.marketing_assistant.marketing_tool.product_analysis_tool import product_content_analyzer

        # 获取输入参数
        goal_prompt = state.get("goal_prompt", "")
        product_comment_prompt = state.get("product_comment_prompt", "")
        product_comment_type = state.get("product_comment_type", 0)
        product_task_list = state.get("product_task_list", [])

        # 构建工具输入参数
        tool_input = {
            "goal_prompt": goal_prompt,
            "product_comment_prompt": product_comment_prompt,
            "product_comment_type": product_comment_type,
            "product_task_list": product_task_list
        }

        print(f"📊 开始产品分析")
        print(f"🎯 分析类型: {product_comment_type}")
        print(f"📝 任务数量: {len(product_task_list)}")

        # 使用 asyncio.to_thread 在线程池中执行阻塞的LLM调用
        result = await asyncio.to_thread(product_content_analyzer.invoke, tool_input)

        print(f"✅ 产品分析完成")

        return {
            "analysis_result": result,
            "success": True,
            "error": None
        }

    except Exception as e:
        error_msg = f"产品分析失败: {str(e)}"
        print(f"❌ {error_msg}")
        import traceback
        print(f"错误堆栈: {traceback.format_exc()}")

        return {
            "analysis_result": None,
            "success": False,
            "error": error_msg
        }


def create_output(state: ProductAnalyzerState) -> Dict[str, Any]:
    """创建最终输出"""
    return {
        "analysis_result": state.get("analysis_result", ""),
        "success": state.get("success", False)
    }


# ==================== 工作流构建 ====================

def create_product_analyzer_workflow():
    """创建产品分析工作流 - 直接调用工具版本"""
    try:
        # 创建状态图
        builder = StateGraph(
            ProductAnalyzerState,
            input=ProductAnalyzerInput,
            output=ProductAnalyzerOutput
        )

        # 添加节点
        builder.add_node("analyze", analyze_node)
        builder.add_node("output", create_output)

        # 添加边
        builder.add_edge(START, "analyze")
        builder.add_edge("analyze", "output")
        builder.add_edge("output", END)

        # 编译工作流
        return builder.compile()

    except Exception as e:
        print(f"构建产品分析工作流失败: {e}")
        import traceback
        print(f"错误堆栈: {traceback.format_exc()}")
        raise e


# ==================== 导出 ====================

# 编译工作流
product_analyzer_direct_graph = create_product_analyzer_workflow()

__all__ = [
    "ProductAnalyzerInput",
    "ProductAnalyzerOutput",
    "ProductAnalyzerState",
    "product_analyzer_direct_graph"
]
