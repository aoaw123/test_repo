"""
演示如何调用各个 agents 并传递完整的对话历史和用户补充信息

这个脚本展示了如何：
1. 从主 agent 的 thread 中获取 long_term_messages
2. 将这些信息传递给其他独立的 agents
3. 确保所有 agents 都能访问到用户的补充信息
"""

from langgraph_sdk import get_client
from typing import List, Dict, Any


def get_long_term_messages_from_main_thread(
    client,
    thread_id: str,
    assistant_id: str = "agent"
) -> List[Dict[str, Any]]:
    """
    从主 agent 的 thread 中获取 long_term_messages

    Args:
        client: LangGraph SDK client
        thread_id: Thread ID
        assistant_id: 主 agent 的 ID，默认为 "agent"

    Returns:
        long_term_messages 列表
    """
    try:
        # 获取主 agent 的 thread state
        main_thread_state = client.threads.get_state(
            thread_id=thread_id,
            assistant=assistant_id
        )

        # 提取 long_term_messages
        long_term_messages = main_thread_state["values"].get("long_term_messages", [])

        print(f"从主 agent thread 中获取到 {len(long_term_messages)} 条消息")
        return long_term_messages

    except Exception as e:
        print(f"获取 long_term_messages 失败: {e}")
        return []


def call_user_analysis_reports_agent(
    client,
    thread_id: str,
    assistant_id: str,
    long_term_messages: List[Dict[str, Any]],
    user_moments_interactions: List[Dict[str, Any]] = None
):
    """
    调用用户分析报告 agent

    Args:
        client: LangGraph SDK client
        thread_id: Thread ID
        assistant_id: Assistant ID
        long_term_messages: 完整的对话历史
        user_moments_interactions: 朋友圈互动数据（可选）
    """
    print("\n=== 调用 user_analysis_reports_agent ===")

    response = client.runs.create(
        thread_id=thread_id,
        assistant="user_analysis_reports_agent",
        input={
            "assistant_id": assistant_id,
            "long_term_messages": long_term_messages,
            "userMomentsInteractions": user_moments_interactions or []
        }
    )

    print(f"响应: {response}")
    return response


def call_profile_label_agent(
    client,
    thread_id: str,
    long_term_messages: List[Dict[str, Any]]
):
    """
    调用用户画像标签生成 agent

    Args:
        client: LangGraph SDK client
        thread_id: Thread ID
        long_term_messages: 完整的对话历史
    """
    print("\n=== 调用 profile_label_agent ===")

    response = client.runs.create(
        thread_id=thread_id,
        assistant="profile_label_agent",
        input={
            "long_term_messages": long_term_messages
        }
    )

    print(f"响应: {response}")
    return response


def call_sales_advice_agent(
    client,
    thread_id: str,
    long_term_messages: List[Dict[str, Any]],
    current_messages: List[Dict[str, Any]] = None,
    reply_number: int = 3
):
    """
    调用销售建议 agent

    Args:
        client: LangGraph SDK client
        thread_id: Thread ID
        long_term_messages: 完整的对话历史（包含用户补充信息）
        current_messages: 当前对话消息（可选，如果不提供则使用 long_term_messages）
        reply_number: 生成的回复建议数量
    """
    print("\n=== 调用 sales_advice_agent ===")

    response = client.runs.create(
        thread_id=thread_id,
        assistant="sales_advice_agent",
        input={
            "messages": current_messages or [],
            "long_term_messages": long_term_messages
        },
        config={
            "configurable": {
                "number": reply_number
            }
        }
    )

    print(f"响应: {response}")
    return response


def main():
    """
    主函数：演示如何调用各个 agents
    """
    # 初始化客户端
    client = get_client(
        url="https://your-langgraph-app.us.langgraph.app",
        api_key="your_api_key"
    )

    # 配置参数
    thread_id = "04acef20-71d9-4b37-8f2c-707534069bed"
    assistant_id = "test_assistant"

    # 1. 从主 agent 的 thread 中获取 long_term_messages
    long_term_messages = get_long_term_messages_from_main_thread(
        client=client,
        thread_id=thread_id
    )

    # 2. 调用 user_analysis_reports_agent
    call_user_analysis_reports_agent(
        client=client,
        thread_id=thread_id,
        assistant_id=assistant_id,
        long_term_messages=long_term_messages
    )

    # 3. 调用 profile_label_agent
    call_profile_label_agent(
        client=client,
        thread_id=thread_id,
        long_term_messages=long_term_messages
    )

    # 4. 调用 sales_advice_agent
    call_sales_advice_agent(
        client=client,
        thread_id=thread_id,
        long_term_messages=long_term_messages,
        reply_number=5
    )


def example_update_main_thread_state():
    """
    示例：如何更新主 agent 的 thread state（添加用户补充信息）
    """
    client = get_client(
        url="https://your-langgraph-app.us.langgraph.app",
        api_key="your_api_key"
    )

    thread_id = "04acef20-71d9-4b37-8f2c-707534069bed"

    # 用户补充信息（来自 request.txt 的示例）
    user_info_messages = [
        {"type": "address", "content": "江西吉安"},
        {"type": "headImg", "content": "https://wx.qlogo.cn/mmhead/..."},
        {"type": "signature", "content": "动静有时，大音希声"},
        {"type": "wx_nickname", "content": "SpiderMonkey"},
        {"type": "name", "content": "刘刘"},
        {"type": "nickname", "content": "SpiderMonkey"},
        {"type": "sex", "content": "1"},
        {"type": "birthday", "content": "1999-05-20"},
        {"type": "job", "content": "教师"},
        {
            "type": "additional_kwargs",
            "content": {
                "context_update": True,
                "update_type": "user_profile"
            }
        }
    ]

    # 更新 thread state
    client.threads.update_state(
        thread_id=thread_id,
        assistant="agent",  # 主 agent
        values={
            "long_term_messages": user_info_messages
        }
    )

    print(f"已更新主 agent thread {thread_id} 的状态")


if __name__ == "__main__":
    # 运行主函数
    main()

    # 如果需要先更新主 thread 的状态，取消注释以下行
    # example_update_main_thread_state()
