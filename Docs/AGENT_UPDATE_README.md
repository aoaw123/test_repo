# Agent 状态共享更新

## 概述

此次更新解决了各个独立 agents 无法访问主 agent 的 thread state 的问题。现在所有 agents 都可以接收 `long_term_messages` 作为输入参数，从而访问完整的对话历史和用户补充信息。

## 修改的文件

### 1. 核心 Agents

#### ✅ `agents/user_profile/label_agent_v2.py`
- **修改内容**：
  - `ProfileLabelInput` 添加 `long_term_messages` 字段
  - `ProfileAnalysisInput` 添加 `long_term_messages` 字段
- **影响的 agents**：
  - `profile_label_agent`
  - `profile_agent`

#### ✅ `agents/sales_advice/agent.py`
- **修改内容**：
  - `ChatReplyAgentstateInput` 添加 `long_term_messages` 字段
  - `prompt` 函数优先使用 `long_term_messages`
- **影响的 agents**：
  - `sales_advice_agent`

#### ℹ️ `agents/analysis_report/user_analysis_reports.py`
- **状态**：已支持 `long_term_messages`（无需修改）
- **影响的 agents**：
  - `user_analysis_reports_agent`

### 2. 文档和示例

#### 📄 `docs/AGENT_STATE_SHARING.md`
详细的状态共享指南，包括：
- 问题描述
- 解决方案
- 使用示例
- 最佳实践

#### 🐍 `examples/call_agents_with_context.py`
Python SDK 调用示例，演示如何：
- 从主 agent 获取 `long_term_messages`
- 调用各个 agents 并传递上下文信息
- 更新主 agent 的 thread state

#### 🔧 `examples/call_agents_curl.sh`
cURL 调用示例脚本，提供完整的 API 调用示例

## 使用方法

### 方法1：Python SDK

```python
from langgraph_sdk import get_client

client = get_client(url="...", api_key="...")

# 1. 从主 agent 获取 long_term_messages
main_state = client.threads.get_state(
    thread_id="your_thread_id",
    assistant="agent"
)
long_term_messages = main_state["values"]["long_term_messages"]

# 2. 调用其他 agents
response = client.runs.create(
    thread_id="your_thread_id",
    assistant="user_analysis_reports_agent",
    input={
        "assistant_id": "your_assistant_id",
        "long_term_messages": long_term_messages
    }
)
```

### 方法2：cURL

```bash
# 1. 更新主 agent 的 state
curl POST '/threads/{thread_id}/state' \
  -H 'x-api-key: your_key' \
  --data '{"values": {"long_term_messages": [...]}}'

# 2. 调用 agent
curl POST '/threads/{thread_id}/runs' \
  -H 'x-api-key: your_key' \
  --data '{
    "assistant_id": "profile_label_agent",
    "input": {"long_term_messages": [...]}
  }'
```

## 支持的 Agents

| Agent | 是否支持 | 输入字段 | 备注 |
|-------|---------|---------|------|
| `user_analysis_reports_agent` | ✅ | `long_term_messages` | 已原生支持 |
| `profile_label_agent` | ✅ | `long_term_messages` | 已更新 |
| `profile_agent` | ✅ | `long_term_messages` | 已更新 |
| `sales_advice_agent` | ✅ | `long_term_messages` | 已更新 |
| `wechat_moment_agent` | ⏸️ | - | 暂不需要 |
| `friend_post_comment_agent` | ⏸️ | - | 待评估 |

## 数据流程

```
┌─────────────────┐
│   主 Agent      │
│  (thread state) │
│                 │
│ long_term_      │
│ messages        │
└────────┬────────┘
         │
         │ 1. 从主 thread 读取
         │
         ▼
┌─────────────────┐
│   调用方        │
│  (API/SDK)      │
└────────┬────────┘
         │
         │ 2. 传递给子 agents
         │
         ▼
┌─────────────────────────────────────┐
│         独立 Agents                  │
├─────────────────────────────────────┤
│ • user_analysis_reports_agent       │
│ • profile_label_agent               │
│ • profile_agent                     │
│ • sales_advice_agent                │
└─────────────────────────────────────┘
```

## 重要提示

1. **向后兼容**：所有修改都保持向后兼容，`long_term_messages` 是可选字段

2. **性能考虑**：
   - `long_term_messages` 可能包含大量数据
   - 建议只传递必要的消息（如最近 50-100 条）

3. **数据格式**：
   - 确保传递的是 BaseMessage 格式的数组
   - 特殊字段需要正确序列化

4. **最佳实践**：
   - 始终以主 agent 的 thread 为数据源
   - 避免在多个 threads 中重复存储数据
   - 定期清理过期的 thread state

## 测试

运行示例脚本进行测试：

```bash
# Python SDK 示例
python examples/call_agents_with_context.py

# cURL 示例
bash examples/call_agents_curl.sh
```

## 常见问题

**Q: 为什么其他 agents 看不到我在 request.txt 中更新的用户信息？**

A: 因为每个 agent 都是独立的 graph，有独立的 state。需要显式传递 `long_term_messages`。

**Q: 我是否需要在每次调用时都传递完整的 `long_term_messages`？**

A: 是的，如果你希望 agent 能访问完整的上下文信息。你也可以只传递最近的消息以提高性能。

**Q: 如果我不传递 `long_term_messages` 会怎样？**

A: Agent 将使用默认行为（通常是使用空的或当前的 messages），不会影响基本功能。

## 相关文档

- [Agent 状态共享指南](docs/AGENT_STATE_SHARING.md)
- [LangGraph 官方文档](https://langchain-ai.github.io/langgraph/)
- [项目架构说明](CLAUDE.md)

## 贡献

如果你发现其他 agents 也需要支持 `long_term_messages`，请参考本次修改的模式进行更新。
