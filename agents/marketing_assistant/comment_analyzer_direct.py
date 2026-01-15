"""评论分析专用工作流 - 直接调用工具版本

这是一个简化的工作流，用于分析社交媒体评论并生成回复，
适合直接API调用。

输入格式：
{
    "goal_prompt": "业务背景描述",
    "comment_comment_prompt": "评论生成要求",
    "comment_comment_type": 0,
    "comment_task_list": [
        {
            "id": 1,
            "file_type": 1,
            "file_url": "https://...",
            "comment_content": "评论内容"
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

class CommentAnalyzerInput(TypedDict):
    """评论分析输入"""
    goal_prompt: str  # 业务背景和目标描述
    comment_comment_prompt: str  # 评论生成要求或风格
    comment_comment_type: int  # 评论类型：0=广度, 1=深度, 2=亮点
    comment_task_list: List[Dict[str, Any]]  # 评论数据列表


class CommentAnalyzerOutput(TypedDict):
    """评论分析输出"""
    analysis_result: str  # JSON格式的分析结果
    success: bool  # 是否成功


class CommentAnalyzerState(TypedDict):
    """评论分析状态"""
    # 输入字段
    goal_prompt: str
    comment_comment_prompt: str
    comment_comment_type: int
    comment_task_list: List[Dict[str, Any]]

    # 输出字段
    analysis_result: Optional[str]
    success: bool
    error: Optional[str]


# ==================== 工作流节点 ====================

async def analyze_node(state: CommentAnalyzerState) -> Dict[str, Any]:
    """评论分析节点 - 直接调用LLM生成回复"""
    try:
        import asyncio
        from llm import create_llm

        # 获取输入参数
        goal_prompt = state.get("goal_prompt", "")
        comment_comment_prompt = state.get("comment_comment_prompt", "")
        comment_comment_type = state.get("comment_comment_type", 0)
        comment_task_list = state.get("comment_task_list", [])

        # 构建类型描述
        type_descriptions = {
            0: "展示回复广度 - 针对不同类型评论生成多样化回复",
            1: "展示回复深度 - 针对评论内容生成深入有深度的回复",
            2: "展示回复亮点 - 生成突出优势和特色的回复"
        }

        analysis_type = type_descriptions.get(comment_comment_type, "综合回复分析")

        print(f"💬 开始评论分析")
        print(f"🎯 分析类型: {comment_comment_type}")
        print(f"📝 任务数量: {len(comment_task_list)}")

        # 格式化评论列表
        comments_data = []
        for idx, comment in enumerate(comment_task_list, 1):
            comment_info = {
                "序号": idx,
                "ID": comment.get("id", idx),
                "文件类型": comment.get("file_type", "未知"),
                "文件URL": comment.get("file_url", ""),
                "评论内容": comment.get("comment_content", "")
            }
            comments_data.append(comment_info)

        # 构建提示词
        prompt = f"""你是一位专业的社交媒体运营专家，擅长根据业务背景生成合适的评论回复。

## 业务背景
{goal_prompt}

## 回复要求
{comment_comment_prompt}

## 回复类型
{analysis_type}

## 待回复评论列表
以下是{len(comments_data)}条需要回复的评论：

{json.dumps(comments_data, ensure_ascii=False, indent=2)}

## 任务要求
请对以上每条评论生成合适的回复，要求：

1. **理解评论意图**：识别评论的真实需求（询价、咨询、质疑、闲聊等）
2. **匹配回复策略**：根据不同类型的评论采用不同的回复策略
3. **保持语气一致**：遵循回复要求中的语气和风格指导
4. **自然真实**：避免机械化的模板回复，要有人情味

## 输出格式
请以JSON格式返回回复结果：

```json
{{
  "overall_summary": {{
    "total_comments": "评论总数",
    "analysis_type": "分析类型",
    "reply_strategy": "回复策略概述"
  }},
  "comment_replies": [
    {{
      "comment_id": 1,
      "original_comment": "原评论文本",
      "comment_type": "评论类型（询价/咨询/质疑等）",
      "reply": "生成的回复内容",
      "reasoning": "回复理由说明"
    }}
  ],
  "strategy_insights": {{
    "common_concerns": ["用户常见关注点"],
    "recommended_approaches": ["推荐的处理方法"],
    "tone_guidance": "语气指导建议"
  }}
}}
```

请直接返回JSON格式，不要使用markdown代码块包装。
"""

        # 调用LLM进行分析
        llm = create_llm(
            "openrouter",
            "meta-llama/llama-3.3-70b-instruct:free",
            temperature=0.7,
            timeout=180,
            max_retries=2
        )

        print(f"🤖 开始调用LLM...")
        result = await asyncio.to_thread(llm.invoke, prompt)
        content = result.content.strip()

        print(f"✅ LLM调用完成")

        # 尝试解析JSON
        try:
            # 移除可能的markdown包装
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()

            # 验证是否为有效JSON
            analysis_result = json.loads(content)

            final_result = {
                "success": True,
                "analysis": analysis_result,
                "raw_content": content
            }

            print(f"✅ 评论分析完成")
            return {
                "analysis_result": json.dumps(final_result, ensure_ascii=False, indent=2),
                "success": True,
                "error": None
            }

        except json.JSONDecodeError as je:
            print(f"⚠️ JSON解析失败，返回原始内容: {je}")
            # 如果解析失败，返回原始内容
            fallback_result = {
                "success": False,
                "analysis": None,
                "raw_content": content,
                "error": f"JSON解析错误: {str(je)}"
            }
            return {
                "analysis_result": json.dumps(fallback_result, ensure_ascii=False, indent=2),
                "success": False,
                "error": None
            }

    except Exception as e:
        error_msg = f"评论分析失败: {str(e)}"
        print(f"❌ {error_msg}")
        import traceback
        print(f"错误堆栈: {traceback.format_exc()}")

        return {
            "analysis_result": None,
            "success": False,
            "error": error_msg
        }


def create_output(state: CommentAnalyzerState) -> Dict[str, Any]:
    """创建最终输出"""
    return {
        "analysis_result": state.get("analysis_result", ""),
        "success": state.get("success", False)
    }


# ==================== 工作流构建 ====================

def create_comment_analyzer_workflow():
    """创建评论分析工作流 - 直接调用工具版本"""
    try:
        # 创建状态图
        builder = StateGraph(
            CommentAnalyzerState,
            input=CommentAnalyzerInput,
            output=CommentAnalyzerOutput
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
        print(f"构建评论分析工作流失败: {e}")
        import traceback
        print(f"错误堆栈: {traceback.format_exc()}")
        raise e


# ==================== 导出 ====================

# 编译工作流
comment_analyzer_direct_graph = create_comment_analyzer_workflow()

__all__ = [
    "CommentAnalyzerInput",
    "CommentAnalyzerOutput",
    "CommentAnalyzerState",
    "comment_analyzer_direct_graph"
]
