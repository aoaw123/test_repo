# 正确的接口使用指南

本文档说明如何正确使用 MAS 系统的各个接口，特别是背景信息注入和用户画像接口。

## ⚠️ 重要说明

**禁止直接使用 `POST /threads/{thread_id}/state` 来更新 `long_term_messages`！**

直接 POST state 会**完全替换**整个 `long_term_messages`，导致之前的所有聊天记录丢失。

**正确做法**：使用专门的 workflow agent 来增量添加信息。

---

## 1. 额外背景信息注入接口（增量添加到开头）

### ✅ 正确用法

```bash
curl --location --request POST 'https://your-domain.langgraph.app/threads/{thread_id}/runs' \
--header 'x-api-key: your_api_key' \
--header 'Content-Type: application/json' \
--data-raw '{
  "assistant_id": "context_update_agent",
  "input": {},
  "config": {
    "configurable": {
      "context_request": {
        "thread_id": "04acef20-71d9-4b37-8f2c-707534069bed",
        "update_type": "user_profile",
        "context_messages": [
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
        ]
      }
    }
  }
}'
```

### 关键字段说明

- `assistant_id`: **必须为** `"context_update_agent"`
- `input`: 空对象 `{}`
- `config.configurable.context_request`:
  - `thread_id`: 目标 thread 的 ID（**必填**）
  - `update_type`: 更新类型，可选值：
    - `"user_profile"`: 用户画像信息
    - `"background_info"`: 背景信息
    - `"system_context"`: 系统上下文
  - `context_messages`: 要注入的消息数组
    - `type`: 消息类型（自定义，如 "address", "name", "sex" 等）
    - `content`: 消息内容

### 效果

- ✅ 会在 `long_term_messages` 的**开头**增量添加新消息
- ✅ **不会覆盖**之前的聊天记录
- ✅ 新消息会带有 `[用户画像]` 或 `[背景信息]` 前缀
- ✅ 自动添加时间戳和元数据标记

---

## 2. 额外聊天记录注入接口（增量添加到末尾）

### ✅ 正确用法

```bash
curl --location --request POST 'https://your-domain.langgraph.app/threads/{thread_id}/runs' \
--header 'x-api-key: your_api_key' \
--header 'Content-Type: application/json' \
--data-raw '{
  "assistant_id": "context_append_agent",
  "input": {},
  "config": {
    "configurable": {
      "context_request": {
        "thread_id": "04acef20-71d9-4b37-8f2c-707534069bed",
        "update_type": "background_info",
        "context_messages": [
          {
            "type": "ai",
            "content": "有空来店里喝点茶呗"
          },
          {
            "type": "human",
            "content": "可以"
          }
        ]
      }
    }
  }
}'
```

### 关键字段说明

- `assistant_id`: **必须为** `"context_append_agent"`
- `context_messages` 中的 `type`:
  - `"human"`: 人类消息
  - `"ai"`: AI 消息

### 效果

- ✅ 会在 `long_term_messages` 的**末尾**增量追加新消息
- ✅ **不会覆盖**之前的聊天记录
- ✅ 新消息会带有 `[最新背景信息]` 或 `[追加信息]` 前缀

---

## 3. 用户画像接口

### ✅ 正确用法

```bash
curl --location --request POST 'https://your-domain.langgraph.app/threads/{thread_id}/runs/wait' \
--header 'x-api-key: your_api_key' \
--header 'Content-Type: application/json' \
--data-raw '{
  "assistant_id": "profile_label_agent",
  "input": {},
  "config": {
    "configurable": {
      "thread_id": "04acef20-71d9-4b37-8f2c-707534069bed",
      "main_thread_id": "04acef20-71d9-4b37-8f2c-707534069bed"
    }
  }
}'
```

### 关键字段说明

- `assistant_id`: **必须为** `"profile_label_agent"`
- `/runs/wait`: 使用同步等待模式（等待结果返回）
- `config.configurable.thread_id`: 主 agent 的 thread ID（**必填**）
- `config.configurable.main_thread_id`: 与 `thread_id` 相同

### 效果

- ✅ 会自动从主 thread 加载 `long_term_messages`
- ✅ 基于聊天历史生成用户画像标签
- ✅ 返回用户画像分析结果

### ❌ 错误用法（不要这样做）

```bash
# 错误：使用嵌套的 threads 路径
POST /threads/{thread_id}/threads/{another_thread_id}/runs/wait
```

这种嵌套路径是错误的，会导致 "当前会话暂无历史聊天记录" 错误。

---

## 4. 两种注入接口的对比

| 特性 | context_update_agent（开头注入） | context_append_agent（末尾追加） |
|------|--------------------------------|--------------------------------|
| **添加位置** | long_term_messages 开头 | long_term_messages 末尾 |
| **适用场景** | 用户画像、背景信息 | 历史聊天记录、补充对话 |
| **消息前缀** | `[用户画像]` `[背景信息]` | `[最新背景信息]` `[追加信息]` |
| **是否覆盖** | ❌ 否（增量添加） | ❌ 否（增量添加） |
| **assistant_id** | `context_update_agent` | `context_append_agent` |

---

## 5. 完整工作流程示例

### 场景：添加用户信息后进行用户画像分析

```bash
# 步骤 1：注入用户背景信息（到开头）
curl --location --request POST 'https://your-domain.langgraph.app/threads/my-thread-123/runs' \
--header 'x-api-key: your_api_key' \
--header 'Content-Type: application/json' \
--data-raw '{
  "assistant_id": "context_update_agent",
  "input": {},
  "config": {
    "configurable": {
      "context_request": {
        "thread_id": "my-thread-123",
        "update_type": "user_profile",
        "context_messages": [
          {"type": "name", "content": "张三"},
          {"type": "age", "content": "28"},
          {"type": "job", "content": "程序员"}
        ]
      }
    }
  }
}'

# 步骤 2：调用用户画像接口进行分析
curl --location --request POST 'https://your-domain.langgraph.app/threads/my-thread-123/runs/wait' \
--header 'x-api-key: your_api_key' \
--header 'Content-Type: application/json' \
--data-raw '{
  "assistant_id": "profile_label_agent",
  "input": {},
  "config": {
    "configurable": {
      "thread_id": "my-thread-123",
      "main_thread_id": "my-thread-123"
    }
  }
}'

# 步骤 3：正常对话（AI 会自动使用注入的用户信息）
curl --location --request POST 'https://your-domain.langgraph.app/threads/my-thread-123/runs/wait' \
--header 'x-api-key: your_api_key' \
--header 'Content-Type: application/json' \
--data-raw '{
  "assistant_id": "agent",
  "input": {
    "messages": [
      {
        "role": "user",
        "content": "你好"
      }
    ]
  },
  "config": {
    "configurable": {
      "assistant_id": "my-assistant-id"
    }
  }
}'
```

---

## 6. 故障排查

### 问题 1：注入背景信息后，之前的聊天记录都丢失了

**原因**：使用了错误的接口 `POST /threads/{thread_id}/state`

**解决**：使用 `POST /threads/{thread_id}/runs` 调用 `context_update_agent` 或 `context_append_agent`

---

### 问题 2：用户画像接口返回 "当前会话暂无历史聊天记录"

**可能原因**：

1. **错误的请求路径**：使用了嵌套的 `/threads/{id}/threads/{id}/runs/wait`
   - **解决**：使用正确路径 `/threads/{thread_id}/runs/wait`

2. **缺少 thread_id 配置**：config.configurable 中没有传递 thread_id
   - **解决**：确保 config.configurable.thread_id 字段存在

3. **thread 确实没有聊天记录**：这是正常情况
   - **解决**：先进行对话或注入背景信息

---

### 问题 3：如何验证接口是否正确工作？

```bash
# 获取 thread 的当前状态，查看 long_term_messages
curl --location --request GET 'https://your-domain.langgraph.app/threads/{thread_id}/state' \
--header 'x-api-key: your_api_key'
```

查看返回结果中的 `values.long_term_messages` 数组，确认：
- ✅ 新消息已添加
- ✅ 旧消息仍然存在
- ✅ 消息顺序正确

---

## 7. 技术实现说明

### context_update_agent 的工作原理

1. 接收 context_request（包含 thread_id 和 context_messages）
2. 调用 LangGraph API 获取 thread 的当前 long_term_messages
3. 将新消息添加到**开头**
4. 更新 thread 状态，不覆盖其他字段

### context_append_agent 的工作原理

1. 接收 context_request（包含 thread_id 和 context_messages）
2. 调用 LangGraph API 获取 thread 的当前 long_term_messages
3. 将新消息追加到**末尾**
4. 更新 thread 状态，不覆盖其他字段

### profile_label_agent 的工作原理

1. 使用 `@auto_load_main_thread_state` 装饰器
2. 自动从 config.configurable.thread_id 指定的 thread 加载 long_term_messages
3. 基于 long_term_messages 进行用户画像分析
4. 返回用户画像标签

---

## 8. 代码示例（Python）

```python
import requests

BASE_URL = "https://your-domain.langgraph.app"
API_KEY = "your_api_key"
THREAD_ID = "04acef20-71d9-4b37-8f2c-707534069bed"

headers = {
    "x-api-key": API_KEY,
    "Content-Type": "application/json"
}

# 注入用户画像信息
def inject_user_profile(thread_id, user_info):
    url = f"{BASE_URL}/threads/{thread_id}/runs"
    payload = {
        "assistant_id": "context_update_agent",
        "input": {},
        "config": {
            "configurable": {
                "context_request": {
                    "thread_id": thread_id,
                    "update_type": "user_profile",
                    "context_messages": [
                        {"type": k, "content": v}
                        for k, v in user_info.items()
                    ]
                }
            }
        }
    }
    response = requests.post(url, json=payload, headers=headers)
    return response.json()

# 追加聊天记录
def append_chat_history(thread_id, messages):
    url = f"{BASE_URL}/threads/{thread_id}/runs"
    payload = {
        "assistant_id": "context_append_agent",
        "input": {},
        "config": {
            "configurable": {
                "context_request": {
                    "thread_id": thread_id,
                    "update_type": "background_info",
                    "context_messages": messages
                }
            }
        }
    }
    response = requests.post(url, json=payload, headers=headers)
    return response.json()

# 获取用户画像
def get_user_profile(thread_id):
    url = f"{BASE_URL}/threads/{thread_id}/runs/wait"
    payload = {
        "assistant_id": "profile_label_agent",
        "input": {},
        "config": {
            "configurable": {
                "thread_id": thread_id,
                "main_thread_id": thread_id
            }
        }
    }
    response = requests.post(url, json=payload, headers=headers)
    return response.json()

# 使用示例
if __name__ == "__main__":
    # 1. 注入用户信息
    user_info = {
        "name": "张三",
        "age": "28",
        "job": "程序员",
        "address": "北京"
    }
    result = inject_user_profile(THREAD_ID, user_info)
    print("注入用户信息:", result)

    # 2. 追加历史聊天
    chat_history = [
        {"type": "ai", "content": "你好，有什么可以帮你的吗？"},
        {"type": "human", "content": "我想了解一下你们的产品"}
    ]
    result = append_chat_history(THREAD_ID, chat_history)
    print("追加聊天记录:", result)

    # 3. 获取用户画像
    profile = get_user_profile(THREAD_ID)
    print("用户画像:", profile)
```

---

## 9. 总结

- ✅ **始终使用 workflow agent**（context_update_agent / context_append_agent）来更新背景信息
- ✅ **用户画像接口**直接调用 profile_label_agent，不需要嵌套 threads 路径
- ❌ **永远不要**直接 POST /threads/{thread_id}/state 来更新 long_term_messages
- ✅ 两种注入方式都是**增量添加**，不会覆盖现有消息
- ✅ `context_update_agent` 添加到开头，`context_append_agent` 追加到末尾

---

## 10. 相关文档

- [自动状态加载文档](AUTO_STATE_LOADING.md) - 了解 @auto_load_main_thread_state 装饰器
- [LangGraph API 文档](https://langchain-ai.github.io/langgraph/cloud/reference/api/api_ref.html) - 官方 API 参考
