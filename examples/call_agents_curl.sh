#!/bin/bash

# ===================================================================
# Agent 调用示例 - 使用 cURL
# ===================================================================
#
# 这个脚本展示了如何通过 cURL 调用各个 agents，并传递完整的对话历史
# 确保所有 agents 都能访问到用户的补充信息
#
# ===================================================================

# 配置变量
BASE_URL="https://your-langgraph-app.us.langgraph.app"
API_KEY="your_api_key"
THREAD_ID="04acef20-71d9-4b37-8f2c-707534069bed"
ASSISTANT_ID="test_assistant"

# ===================================================================
# 1. 更新主 agent 的 thread state（添加用户补充信息）
# ===================================================================
echo "=== 1. 更新主 agent 的 thread state ==="

curl --location --request POST "${BASE_URL}/threads/${THREAD_ID}/state" \
--header "x-api-key: ${API_KEY}" \
--header "Content-Type: application/json" \
--data-raw '{
  "values": {
    "long_term_messages": [
      {
        "type": "address",
        "content": "江西吉安"
      },
      {
        "type": "headImg",
        "content": "https://wx.qlogo.cn/mmhead/ver_1/4jPP6vM1cCYzZJLxLRrt2h4lqj1KfTMfTQNayQdK0LQqO8EjNaStsOgWe7D4iaWGKxIGItctRa8XWe5P6Q9teNXk6ajDicsicvS706iaqZeib0uQ/0"
      },
      {
        "type": "signature",
        "content": "动静有时，大音希声"
      },
      {
        "type": "wx_nickname",
        "content": "SpiderMonkey"
      },
      {
        "type": "name",
        "content": "刘刘"
      },
      {
        "type": "nickname",
        "content": "SpiderMonkey"
      },
      {
        "type": "sex",
        "content": "1"
      },
      {
        "type": "birthday",
        "content": "1999-05-20"
      },
      {
        "type": "job",
        "content": "教师"
      },
      {
        "type": "additional_kwargs",
        "content": {
          "context_update": true,
          "update_type": "user_profile"
        }
      }
    ]
  }
}'

echo -e "\n\n"

# ===================================================================
# 2. 从主 agent 获取 long_term_messages
# ===================================================================
echo "=== 2. 从主 agent 获取 long_term_messages ==="

# 注意：这个响应需要保存到变量中，然后在后续调用中使用
# 这里仅作演示，实际使用时需要解析 JSON 响应
curl --location --request GET "${BASE_URL}/threads/${THREAD_ID}/state?assistant=agent" \
--header "x-api-key: ${API_KEY}"

echo -e "\n\n"

# ===================================================================
# 3. 调用 user_analysis_reports_agent
# ===================================================================
echo "=== 3. 调用 user_analysis_reports_agent ==="

curl --location --request POST "${BASE_URL}/threads/${THREAD_ID}/runs" \
--header "x-api-key: ${API_KEY}" \
--header "Content-Type: application/json" \
--data-raw '{
  "assistant_id": "user_analysis_reports_agent",
  "input": {
    "assistant_id": "test_assistant",
    "long_term_messages": [
      {
        "type": "human",
        "content": "我想了解一下你们的美容项目"
      },
      {
        "type": "ai",
        "content": "你好！我们有多种美容项目，请问您对哪方面感兴趣呢？"
      },
      {
        "type": "address",
        "content": "江西吉安"
      },
      {
        "type": "wx_nickname",
        "content": "SpiderMonkey"
      },
      {
        "type": "name",
        "content": "刘刘"
      },
      {
        "type": "sex",
        "content": "1"
      },
      {
        "type": "birthday",
        "content": "1999-05-20"
      },
      {
        "type": "job",
        "content": "教师"
      }
    ],
    "userMomentsInteractions": []
  }
}'

echo -e "\n\n"

# ===================================================================
# 4. 调用 profile_label_agent
# ===================================================================
echo "=== 4. 调用 profile_label_agent ==="

curl --location --request POST "${BASE_URL}/threads/${THREAD_ID}/runs" \
--header "x-api-key: ${API_KEY}" \
--header "Content-Type: application/json" \
--data-raw '{
  "assistant_id": "profile_label_agent",
  "input": {
    "long_term_messages": [
      {
        "type": "human",
        "content": "我是一名老师，平时工作比较忙，想找些护肤方法"
      },
      {
        "type": "ai",
        "content": "了解！老师工作确实辛苦。我可以根据您的情况推荐一些适合的护肤方案"
      },
      {
        "type": "name",
        "content": "刘刘"
      },
      {
        "type": "sex",
        "content": "1"
      },
      {
        "type": "birthday",
        "content": "1999-05-20"
      },
      {
        "type": "job",
        "content": "教师"
      },
      {
        "type": "address",
        "content": "江西吉安"
      }
    ]
  }
}'

echo -e "\n\n"

# ===================================================================
# 5. 调用 sales_advice_agent
# ===================================================================
echo "=== 5. 调用 sales_advice_agent ==="

curl --location --request POST "${BASE_URL}/threads/${THREAD_ID}/runs" \
--header "x-api-key: ${API_KEY}" \
--header "Content-Type: application/json" \
--data-raw '{
  "assistant_id": "sales_advice_agent",
  "input": {
    "messages": [
      {
        "type": "human",
        "content": "你们的价格怎么样？"
      }
    ],
    "long_term_messages": [
      {
        "type": "human",
        "content": "我想了解一下美容项目"
      },
      {
        "type": "ai",
        "content": "好的！我们有多种项目可供选择"
      },
      {
        "type": "human",
        "content": "我是老师，平时比较忙"
      },
      {
        "type": "ai",
        "content": "理解！我们有适合您的快速护理方案"
      },
      {
        "type": "name",
        "content": "刘刘"
      },
      {
        "type": "job",
        "content": "教师"
      },
      {
        "type": "address",
        "content": "江西吉安"
      }
    ]
  },
  "config": {
    "configurable": {
      "number": 5
    }
  }
}'

echo -e "\n\n"

# ===================================================================
# 6. 调用 profile_agent（第一步分析）
# ===================================================================
echo "=== 6. 调用 profile_agent ==="

curl --location --request POST "${BASE_URL}/threads/${THREAD_ID}/runs" \
--header "x-api-key: ${API_KEY}" \
--header "Content-Type: application/json" \
--data-raw '{
  "assistant_id": "profile_agent",
  "input": {
    "long_term_messages": [
      {
        "type": "human",
        "content": "我25岁，是老师，想做皮肤护理"
      },
      {
        "type": "ai",
        "content": "好的！针对您的年龄和职业，我推荐..."
      },
      {
        "type": "name",
        "content": "刘刘"
      },
      {
        "type": "birthday",
        "content": "1999-05-20"
      },
      {
        "type": "job",
        "content": "教师"
      }
    ]
  }
}'

echo -e "\n\n完成所有调用"
