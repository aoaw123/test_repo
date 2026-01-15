"""产品分析工具模块

提供短视频内容表现分析的工具函数
"""

import json
from langchain_core.tools import tool
from typing import Dict, Any, List, Optional
from llm import create_llm


@tool
def product_content_analyzer(
    goal_prompt: str,
    product_comment_prompt: str,
    product_task_list: List[Dict[str, Any]],
    product_comment_type: int = 0
) -> str:
    """分析产品内容表现数据的工具函数。

    Args:
        goal_prompt: 产品背景和目标描述（公司介绍、服务特点等）
        product_comment_prompt: 分析要求或展示重点
        product_task_list: 产品任务列表，包含多个内容项的数据
            - like_num: 点赞数
            - comment_num: 评论数
            - collect_num: 收藏数
            - forward_num: 转发数
            - product_content: 内容描述
        product_comment_type: 分析类型
            - 0: 展示产品广度
            - 1: 展示产品深度
            - 2: 展示产品亮点

    Returns:
        str: JSON格式的分析结果，包含整体分析和单个内容分析
    """
    print(f"📊 开始产品内容分析")
    print(f"🎯 分析类型: {product_comment_type}")
    print(f"📝 任务数量: {len(product_task_list)}")

    try:
        # 构建分析提示词
        type_descriptions = {
            0: "展示产品广度 - 分析内容覆盖面和多样性",
            1: "展示产品深度 - 分析内容专业性和深度",
            2: "展示产品亮点 - 分析内容的突出优势和特色"
        }

        analysis_type = type_descriptions.get(product_comment_type, "综合分析")

        # 格式化任务列表数据
        task_data = []
        for idx, task in enumerate(product_task_list, 1):
            task_info = {
                "序号": idx,
                "内容": task.get("product_content", ""),
                "点赞数": task.get("like_num", 0),
                "评论数": task.get("comment_num", 0),
                "收藏数": task.get("collect_num", 0),
                "转发数": task.get("forward_num", 0),
                "总互动": sum([
                    task.get("like_num", 0),
                    task.get("comment_num", 0),
                    task.get("collect_num", 0),
                    task.get("forward_num", 0)
                ])
            }
            task_data.append(task_info)

        # 构建提示词
        prompt = f"""你是一位专业的内容策略分析师，擅长分析社交媒体内容的表现数据。

## 产品背景
{goal_prompt}

## 分析任务
{product_comment_prompt}

## 分析类型
{analysis_type}

## 内容数据
以下是{len(task_data)}个内容的互动数据：

{json.dumps(task_data, ensure_ascii=False, indent=2)}

## 分析要求
请对以上数据进行深度分析，包括：

1. **整体表现概览**
   - 总互动量统计
   - 表现最好的内容TOP 3
   - 表现较差的内容（如果有）
   - 数据分布特征

2. **内容效果分析**
   - 点赞率分析（点赞数/总互动）
   - 评论率分析（评论数/总互动）
   - 收藏率分析（收藏数/总互动）
   - 转发率分析（转发数/总互动）

3. **内容特征分析**
   - 高表现内容的共同特征
   - 内容标题/话题的吸引力分析
   - 用户参与度类型偏好

4. **优化建议**
   - 内容策略优化建议
   - 话题选择建议
   - 发布时间建议（如适用）

## 输出格式
请以JSON格式返回分析结果：

```json
{{
  "overall_summary": {{
    "total_interactions": "总互动量",
    "best_performing": ["表现最好的内容序号列表"],
    "worst_performing": ["表现较差的内容序号列表"],
    "data_characteristics": "数据分布特征描述"
  }},
  "effectiveness_analysis": {{
    "avg_like_rate": "平均点赞率",
    "avg_comment_rate": "平均评论率",
    "avg_collect_rate": "平均收藏率",
    "avg_forward_rate": "平均转发率"
  }},
  "content_insights": {{
    "high_performance_features": ["高表现内容的特征"],
    "title_attractiveness": "标题吸引力分析",
    "engagement_preferences": "用户参与度偏好"
  }},
  "recommendations": {{
    "content_strategy": ["内容策略建议"],
    "topic_selection": ["话题选择建议"],
    "posting_strategy": ["发布策略建议"]
  }},
  "detailed_analysis": [
    {{
      "content_id": 1,
      "content_text": "内容文本",
      "performance_score": "表现评分",
      "strengths": ["优势"],
      "improvements": ["改进点"]
    }}
  ]
}}
```

请直接返回JSON格式，不要使用markdown代码块包装。
"""

        # 调用LLM进行分析 - 增加超时时间以适应免费模型
        llm = create_llm("openrouter", "meta-llama/llama-3.3-70b-instruct:free", temperature=0.3, timeout=180, max_retries=2)
        response = llm.invoke(prompt)

        # 解析响应
        content = response.content.strip()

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

            result = {
                "success": True,
                "analysis": analysis_result,
                "raw_content": content
            }

            print(f"✅ 产品内容分析完成")
            return json.dumps(result, ensure_ascii=False, indent=2)

        except json.JSONDecodeError as je:
            print(f"⚠️ JSON解析失败，返回原始内容: {je}")
            # 如果解析失败，返回原始内容
            result = {
                "success": False,
                "analysis": None,
                "raw_content": content,
                "error": f"JSON解析错误: {str(je)}"
            }
            return json.dumps(result, ensure_ascii=False, indent=2)

    except Exception as e:
        error_msg = f"产品内容分析出现错误：{str(e)}"
        print(f"❌ {error_msg}")

        # 返回错误结果
        error_result = {
            "success": False,
            "analysis": None,
            "error": error_msg
        }
        return json.dumps(error_result, ensure_ascii=False, indent=2)
