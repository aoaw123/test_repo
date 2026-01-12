#!/usr/bin/env python3
"""
人设查看接口使用示例
演示如何使用 persona_view_agent 来查看和管理人设配置
"""

import requests
import json

# LangSmith API 配置
API_BASE_URL = "http://127.0.0.1:2024"
API_KEY = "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"

HEADERS = {
    "x-api-key": API_KEY,
    "Content-Type": "application/json",
    "Accept": "application/json"
}

def call_persona_view_agent(action: str, assistant_id: str = None):
    """调用人设查看接口"""
    url = f"{API_BASE_URL}/runs/wait"

    input_data = {
        "assistant_id": "persona_view_agent",
        "input": {
            "action": action
        }
    }

    if assistant_id:
        input_data["input"]["assistant_id"] = assistant_id

    response = requests.post(url, headers=HEADERS, json=input_data)

    if response.status_code == 200:
        result = response.json()
        return result
    else:
        print(f"请求失败: {response.status_code}")
        print(f"错误信息: {response.text}")
        return None

def example_list_assistants():
    """示例1: 列出所有助手"""
    print("=" * 50)
    print("示例1: 列出所有助手")
    print("=" * 50)

    result = call_persona_view_agent("list")

    if result and "result" in result:
        view_result = result["result"]
        if view_result.get("success"):
            print("✅ 成功获取助手列表:"            for i, assistant_id in enumerate(view_result["assistants"], 1):
                print(f"  {i}. {assistant_id}")
            print(f"\n总计: {view_result['count']} 个助手")
        else:
            print(f"❌ 获取失败: {view_result.get('message')}")
    else:
        print("❌ 请求失败")

def example_get_single_assistant(assistant_id: str):
    """示例2: 查看单个助手配置"""
    print("\n" + "=" * 50)
    print(f"示例2: 查看助手 {assistant_id} 的配置")
    print("=" * 50)

    result = call_persona_view_agent("get", assistant_id)

    if result and "result" in result:
        view_result = result["result"]
        if view_result.get("success"):
            print("✅ 成功获取助手配置:"            config = view_result["config"]
            print(f"  助手ID: {view_result['assistant_id']}")
            print(f"  助手姓名: {config.get('agent_name', 'N/A')}")
            print(f"  昵称: {config.get('agent_nickname', 'N/A')}")
            print(f"  性别: {config.get('agent_gender', 'N/A')}")
            print(f"  角色: {config.get('agent_role', 'N/A')}")
            print(f"  公司: {config.get('company_name', 'N/A')}")
            print(f"  模型提供商: {config.get('model_provider', 'N/A')}")
            print(f"  模型名称: {config.get('model_name', 'N/A')}")
        else:
            print(f"❌ 获取失败: {view_result.get('message')}")
    else:
        print("❌ 请求失败")

def example_get_all_assistants():
    """示例3: 获取所有助手的配置"""
    print("\n" + "=" * 50)
    print("示例3: 获取所有助手的配置")
    print("=" * 50)

    result = call_persona_view_agent("get_all")

    if result and "result" in result:
        view_result = result["result"]
        if view_result.get("success"):
            print("✅ 成功获取所有助手配置:"            configs = view_result["configs"]
            for assistant_id, config in configs.items():
                print(f"\n📋 助手: {assistant_id}")
                print(f"   姓名: {config.get('agent_name', 'N/A')}")
                print(f"   昵称: {config.get('agent_nickname', 'N/A')}")
                print(f"   公司: {config.get('company_name', 'N/A')}")
                print(f"   模型: {config.get('model_name', 'N/A')}")
        else:
            print(f"❌ 获取失败: {view_result.get('message')}")
    else:
        print("❌ 请求失败")

def example_invalid_action():
    """示例4: 无效操作演示"""
    print("\n" + "=" * 50)
    print("示例4: 无效操作演示")
    print("=" * 50)

    # 模拟无效的 action
    url = f"{API_BASE_URL}/runs/wait"
    input_data = {
        "assistant_id": "persona_view_agent",
        "input": {
            "action": "invalid_action"
        }
    }

    response = requests.post(url, headers=HEADERS, json=input_data)

    if response.status_code == 200:
        result = response.json()
        if result and "result" in result:
            view_result = result["result"]
            if not view_result.get("success"):
                print("✅ 正确处理了无效操作:"                print(f"   错误信息: {view_result.get('message')}")
            else:
                print("❌ 应该返回错误但没有")
    else:
        print(f"❌ 请求失败: {response.status_code}")

def example_curl_commands():
    """显示等效的 curl 命令"""
    print("\n" + "=" * 50)
    print("等效的 curl 命令示例")
    print("=" * 50)

    print("1. 列出所有助手:")
    print('''curl --location --request POST 'http://127.0.0.1:2024/runs/wait' \\
--header 'x-api-key: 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' \\
--header 'Content-Type: application/json' \\
--data-raw '{
  "assistant_id": "persona_view_agent",
  "input": {
    "action": "list"
  }
}' ''')

    print("\n2. 查看单个助手:")
    print('''curl --location --request POST 'http://127.0.0.1:2024/runs/wait' \\
--header 'x-api-key: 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' \\
--header 'Content-Type: application/json' \\
--data-raw '{
  "assistant_id": "persona_view_agent",
  "input": {
    "action": "get",
    "assistant_id": "1998f008-684f-4422-9dcb-54fd04f230f3"
  }
}' ''')

    print("\n3. 查看所有助手配置:")
    print('''curl --location --request POST 'http://127.0.0.1:2024/runs/wait' \\
--header 'x-api-key: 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' \\
--header 'Content-Type: application/json' \\
--data-raw '{
  "assistant_id": "persona_view_agent",
  "input": {
    "action": "get_all"
  }
}' ''')

if __name__ == "__main__":
    print("人设查看接口使用示例")
    print("请确保 LangSmith 服务正在运行...")

    # 运行示例
    try:
        example_list_assistants()

        # 如果有助手，查看第一个
        result = call_persona_view_agent("list")
        if result and "result" in result:
            view_result = result["result"]
            if view_result.get("success") and view_result["assistants"]:
                example_get_single_assistant(view_result["assistants"][0])

        example_get_all_assistants()
        example_invalid_action()
        example_curl_commands()

    except Exception as e:
        print(f"运行示例时出错: {e}")
        print("请检查网络连接和 API 配置")