# Agent 状态共享指南

## 问题描述

当通过 API 更新主 agent 的 thread state（例如通过 request.txt 中的请求添加用户补充信息）时，这些信息只存储在**主 agent (graph=agent)** 的 thread 中。

其他独立的 agents（如 `user_analysis_reports_agent`、`profile_label_agent` 等）是**独立的 graphs**，它们不会自动访问主 agent 的 thread state。

## 解决方案

### 方案1：在调用其他 agents 时显式传递 `long_term_messages`（推荐）

#### 步骤1：确保 agent 的 Input 定义包含 `long_term_messages` 字段

已修改的 agents：
- ✅ `user_analysis_reports_agent` - 已支持
- ✅ `profile_label_agent` - 已修改
- ✅ `profile_agent` - 已修改

#### 步骤2：调用 agent 时传递 `long_term_messages`

**示例：调用 `user_analysis_reports_agent`**

```python
# 1. 首先从主 agent 的 thread 中获取 long_term_messages
from langgraph_sdk import get_client

client = get_client()
thread_id = "04acef20-71d9-4b37-8f2c-707534069bed"
assistant_id = "test_assistant"

# 获取主 agent 的 thread state
main_thread_state = client.threads.get_state(
    thread_id=thread_id,
    assistant="agent"  # 主 agent
)

# 提取 long_term_messages
long_term_messages = main_thread_state["values"].get("long_term_messages", [])

# 2. 调用 user_analysis_reports_agent，传递 long_term_messages
response = client.runs.create(
    thread_id=thread_id,  # 可以是同一个或不同的 thread_id
    assistant="user_analysis_reports_agent",
    input={
        "assistant_id": assistant_id,
        "long_term_messages": long_term_messages,  # 显式传递
        "userMomentsInteractions": []  # 可选
    }
)
```

**示例：调用 `profile_label_agent`**

```python
# 1. 从主 agent 获取 long_term_messages（同上）

# 2. 调用 profile_label_agent
response = client.runs.create(
    thread_id=thread_id,
    assistant="profile_label_agent",
    input={
        "long_term_messages": long_term_messages  # 显式传递
    }
)
```

### 方案2：使用 cURL 调用（推荐用于测试）

**调用 `user_analysis_reports_agent`**

```bash
curl --location --request POST 'https://your-langgraph-app.us.langgraph.app/threads/{thread_id}/runs' \
--header 'x-api-key: your_api_key' \
--header 'Content-Type: application/json' \
--data-raw '{
  "assistant_id": "user_analysis_reports_agent",
  "input": {
    "assistant_id": "test_assistant",
    "long_term_messages": [
      {
        "type": "human",
        "content": "我叫张三"
      },
      {
        "type": "ai",
        "content": "你好张三！"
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
    ]
  }
}'
```

**调用 `profile_label_agent`**

```bash
curl --location --request POST 'https://your-langgraph-app.us.langgraph.app/threads/{thread_id}/runs' \
--header 'x-api-key: your_api_key' \
--header 'Content-Type: application/json' \
--data-raw '{
  "assistant_id": "profile_label_agent",
  "input": {
    "long_term_messages": [
      {
        "type": "human",
        "content": "我叫张三，今年25岁，是一名教师"
      },
      {
        "type": "ai",
        "content": "你好张三！很高兴认识你"
      },
      {
        "type": "additional_kwargs",
        "content": {
          "address": "江西吉安",
          "wx_nickname": "SpiderMonkey",
          "name": "刘刘",
          "sex": "1",
          "birthday": "1999-05-20",
          "job": "教师"
        }
      }
    ]
  }
}'
```

## 其他 Agents 的状态

以下 agents 需要根据业务需求决定是否需要访问 `long_term_messages`：

### `sales_advice_agent`
- **当前输入**：`messages` (当前对话)
- **是否需要修改**：如果需要基于完整历史对话生成销售建议，建议修改

### `wechat_moment_agent`
- **当前输入**：`row_moment`, `moment_number`, `edit_type`
- **是否需要修改**：通常不需要，因为它是生成朋友圈文案，与历史对话关系不大

### `friend_post_comment_agent`
- **当前输入**：需要查看代码
- **是否需要修改**：可能需要，如果需要基于用户历史信息生成评论

## 代码修改示例

### 为 `sales_advice_agent` 添加 `long_term_messages` 支持

**修改前**：
```python
class ChatReplyAgentstateInput(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
```

**修改后**：
```python
class ChatReplyAgentstateInput(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    long_term_messages: Optional[List[BaseMessage]]  # 新增：可选的完整历史对话
```

**修改 prompt 函数**（可选）：
```python
def prompt(state: AgentState, config: RunnableConfig) -> List[AnyMessage]:
    reply_number = config["configurable"].get("number", 3)
    system_msg_content = f"{REPLY_SYSTEM_PROMPT} 回复数量: {reply_number}"

    # 优先使用 long_term_messages，如果没有则使用 messages
    context_messages = state.get("long_term_messages", state.get("messages", []))

    return [{"role": "system", "content": system_msg_content}] + context_messages + [{"role": "user", "content": "根据对话记录，请帮我生成销售或客服人员的聊天回复。"}]
```

## 最佳实践

1. **主 agent 更新用户信息**：
   - 使用 `context_update_agent` 或 `context_append_agent` 更新主 agent 的 `long_term_messages`
   - 或者直接通过 API 更新 thread state

2. **调用其他 agents**：
   - 从主 agent 的 thread 中读取 `long_term_messages`
   - 将 `long_term_messages` 作为 input 传递给其他 agents

3. **避免重复数据**：
   - 不要在多个 threads 中重复存储相同的数据
   - 始终以主 agent 的 thread 为数据源

## 注意事项

1. **性能考虑**：
   - `long_term_messages` 可能包含大量数据，注意 API 请求大小限制
   - 考虑只传递最近的 N 条消息（例如最近 50 条）

2. **数据格式**：
   - 确保传递的 `long_term_messages` 格式正确（BaseMessage 对象数组）
   - 特殊字段（如 `additional_kwargs`）需要正确序列化

3. **兼容性**：
   - 所有修改都保持向后兼容，`long_term_messages` 是可选字段
   - 如果不传递 `long_term_messages`，agents 将使用默认行为

## 总结

通过显式传递 `long_term_messages`，可以让所有独立的 agents 访问到主 agent 的完整对话历史和用户补充信息，实现跨 agent 的数据共享。
