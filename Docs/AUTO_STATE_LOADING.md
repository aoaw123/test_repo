# 自动状态加载方案 - 无需显式传递数据

## 🎯 核心优势

- ✅ **对调用方透明**：无需在 API 调用时显式传递 `long_term_messages`
- ✅ **零额外成本**：使用 LangGraph 原生 API，无需外部存储
- ✅ **自动同步**：各个 agents 自动获取主 agent 的最新数据
- ✅ **易于维护**：只需添加一个装饰器即可

## 📋 架构说明

### 传统方案的问题

```python
# ❌ 调用方需要显式传递数据（增加调用成本）
response = client.runs.create(
    assistant="profile_label_agent",
    input={
        "long_term_messages": [...],  # 需要先从主 agent 读取
        # 增加了调用的复杂度和数据传输成本
    }
)
```

### 新方案的优势

```python
# ✅ 调用方直接调用，无需传递额外数据
response = client.runs.create(
    assistant="profile_label_agent",
    input={}  # 空输入即可！
)

# Agent 内部自动从主 agent thread 读取数据
```

## 🔧 实现原理

### 核心组件

#### 1. `utils/state_loader.py`

提供装饰器和辅助函数，自动从主 agent 的 thread 中读取数据：

```python
@auto_load_main_thread_state(
    main_assistant_id="agent",  # 主 agent 的 ID
    merge_strategy="prefer_main"  # 数据合并策略
)
async def my_agent_node(state: AgentState, config: RunnableConfig):
    # state["long_term_messages"] 已自动加载
    messages = state.get("long_term_messages", [])
    ...
```

#### 2. 数据流程

```
┌─────────────────────────────────────────────────────────────┐
│ 1. 调用方发起请求                                            │
│    client.runs.create(assistant="profile_label_agent")      │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. Agent 节点执行前，装饰器自动执行                          │
│    @auto_load_main_thread_state                             │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. 装饰器从 config 中提取 thread_id                          │
│    thread_id = config["configurable"]["thread_id"]          │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. 使用 LangGraph SDK 读取主 thread state                   │
│    client.threads.get_state(                                │
│        thread_id=thread_id,                                 │
│        assistant="agent"  # 主 agent                        │
│    )                                                        │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ 5. 提取 long_term_messages 并合并到当前 state               │
│    state["long_term_messages"] = main_messages              │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ 6. 执行原始节点函数                                          │
│    await original_node_function(state, config)              │
└─────────────────────────────────────────────────────────────┘
```

## 📝 使用指南

### Step 1: 配置环境变量

在 `.env` 文件中添加：

```bash
# LangGraph API 配置
LANGGRAPH_API_URL=https://your-app.us.langgraph.app
LANGGRAPH_API_KEY=lsv2_pt_your_api_key_here
```

### Step 2: 在 Agent 节点中使用装饰器

**示例 1：基础使用**

```python
from utils.state_loader import auto_load_main_thread_state
from langchain_core.runnables import RunnableConfig
from typing import Dict, Any

@auto_load_main_thread_state()  # 使用默认配置
async def my_agent_node(state: Dict[str, Any], config: RunnableConfig):
    # state["long_term_messages"] 已自动加载
    messages = state.get("long_term_messages", [])

    # 处理消息
    for msg in messages:
        print(f"消息类型: {msg.get('type')}, 内容: {msg.get('content')}")

    return {"result": "处理完成"}
```

**示例 2：自定义主 agent ID**

```python
@auto_load_main_thread_state(
    main_assistant_id="custom_main_agent",  # 自定义主 agent ID
    merge_strategy="prefer_main"
)
async def my_agent_node(state: Dict[str, Any], config: RunnableConfig):
    messages = state.get("long_term_messages", [])
    # ...
```

**示例 3：合并策略**

```python
# 策略 1: prefer_main（默认）- 优先使用主 thread 的数据
@auto_load_main_thread_state(merge_strategy="prefer_main")

# 策略 2: prefer_current - 优先使用当前 state 的数据
@auto_load_main_thread_state(merge_strategy="prefer_current")

# 策略 3: merge - 合并主 thread 和当前 state 的数据（去重）
@auto_load_main_thread_state(merge_strategy="merge")
```

### Step 3: 调用 Agent（无需传递数据）

```python
from langgraph_sdk import get_client

client = get_client(
    url="https://your-app.us.langgraph.app",
    api_key="your_api_key"
)

# 直接调用，无需传递 long_term_messages！
response = client.runs.create(
    thread_id="your_thread_id",
    assistant="profile_label_agent",
    input={}  # 空输入即可
)
```

### Step 4: 使用 cURL 调用

```bash
curl --location --request POST \
'https://your-app.us.langgraph.app/threads/{thread_id}/runs' \
--header 'x-api-key: your_api_key' \
--header 'Content-Type: application/json' \
--data-raw '{
  "assistant_id": "profile_label_agent",
  "input": {}
}'
```

## 🛠️ 高级功能

### 1. 获取结构化的用户上下文

除了直接使用装饰器，还可以使用辅助函数获取结构化的用户信息：

```python
from utils.state_loader import get_shared_user_context

async def my_agent_node(state: Dict[str, Any], config: RunnableConfig):
    thread_id = config["configurable"]["thread_id"]
    assistant_id = config["configurable"]["assistant_id"]

    # 获取结构化的用户上下文
    user_context = await get_shared_user_context(
        assistant_id=assistant_id,
        thread_id=thread_id
    )

    # 使用结构化数据
    user_profile = user_context["user_profile"]
    print(f"用户姓名: {user_profile.get('name')}")
    print(f"用户职业: {user_profile.get('job')}")
    print(f"用户地址: {user_profile.get('address')}")

    conversation_history = user_context["conversation_history"]
    print(f"对话条数: {len(conversation_history)}")

    return {"result": "处理完成"}
```

返回的数据结构：

```python
{
    "user_profile": {
        "name": "刘刘",
        "job": "教师",
        "address": "江西吉安",
        "birthday": "1999-05-20",
        "sex": "1",
        # ... 其他字段
    },
    "conversation_history": [
        {"type": "human", "content": "..."},
        {"type": "ai", "content": "..."},
        # ...
    ],
    "metadata": {
        "context_update": True,
        "update_type": "user_profile"
    },
    "raw_messages": [...]  # 原始消息列表
}
```

### 2. 同步版本（如果需要）

```python
from utils.state_loader import load_long_term_messages_from_main_thread_sync

def my_sync_node(state: Dict[str, Any], config: RunnableConfig):
    thread_id = config["configurable"]["thread_id"]

    # 同步加载
    messages = load_long_term_messages_from_main_thread_sync(
        thread_id=thread_id,
        main_assistant_id="agent"
    )

    # 处理消息
    # ...
```

## 📊 已应用的 Agents

| Agent | 状态 | 说明 |
|-------|------|------|
| `profile_label_agent` | ✅ 已应用 | 自动加载主 thread 的对话历史 |
| `profile_agent` | ⏸️ 待应用 | 可参考 profile_label_agent |
| `user_analysis_reports_agent` | ⏸️ 待应用 | 可参考 profile_label_agent |
| `sales_advice_agent` | ⏸️ 待应用 | 可参考 profile_label_agent |

## 🔍 调试和日志

装饰器会自动记录日志：

```python
# 成功加载
INFO - Loaded 15 messages from main thread abc123 (prefer_main)

# 失败场景
WARNING - No thread_id in config, skipping main thread state loading
ERROR - Failed to load long_term_messages from main thread: ...
```

## ⚡ 性能考虑

### 1. API 调用开销

- 每次执行节点时会调用一次 LangGraph API 读取主 thread state
- 建议在高频调用场景下考虑缓存策略

### 2. 优化建议

**场景 1：同一次请求中多个节点**

如果一个 graph 中有多个节点都需要加载数据，可以在第一个节点加载后存入 state：

```python
@auto_load_main_thread_state()
async def node1(state, config):
    # 第一个节点自动加载
    messages = state["long_term_messages"]
    # ... 处理
    return state

async def node2(state, config):
    # 第二个节点直接使用，无需重新加载
    messages = state.get("long_term_messages", [])
    # ...
```

**场景 2：数据量大时的优化**

```python
# 只加载最近的 N 条消息
@auto_load_main_thread_state()
async def my_node(state, config):
    messages = state.get("long_term_messages", [])

    # 只使用最近 50 条
    recent_messages = messages[-50:]
    # ...
```

## ❓ 常见问题

### Q1: 为什么需要配置 LANGGRAPH_API_URL 和 LANGGRAPH_API_KEY？

A: 因为各个 agents 是独立的 graphs，需要通过 LangGraph API 访问主 agent 的 thread state。这些配置让装饰器知道如何连接到 LangGraph Cloud。

### Q2: 本地开发时如何配置？

A: 在 `.env` 文件中设置环境变量，或者在部署配置中添加。如果你的应用已经部署在 LangGraph Cloud 上，这些变量通常已经可用。

### Q3: 如果读取失败会怎样？

A: 装饰器会捕获异常并记录日志，然后返回空列表。节点函数会继续执行，但 `long_term_messages` 为空。

### Q4: 是否会增加延迟？

A: 会有少量网络请求延迟（通常 < 100ms）。如果对性能要求极高，可以考虑在 graph 层面添加缓存。

### Q5: 能否读取其他 assistant 的 thread state？

A: 可以！通过设置 `main_assistant_id` 参数：

```python
@auto_load_main_thread_state(main_assistant_id="other_assistant")
```

## 🚀 部署注意事项

### LangGraph Cloud 部署

1. 确保环境变量已配置
2. 确认 API Key 有足够权限访问 threads
3. 首次部署后测试装饰器是否正常工作

### 本地测试

```bash
# 设置环境变量
export LANGGRAPH_API_URL=https://your-app.us.langgraph.app
export LANGGRAPH_API_KEY=your_api_key

# 运行测试
python -m pytest tests/test_state_loader.py
```

## 📚 相关文档

- [LangGraph Store API](https://langchain-ai.github.io/langgraph/cloud/reference/api/)
- [LangGraph Threads](https://langchain-ai.github.io/langgraph/concepts/#threads)
- [项目架构说明](../CLAUDE.md)

## 💡 最佳实践

1. **统一数据源**：始终以主 agent 的 thread 为唯一数据源
2. **日志监控**：关注装饰器的日志输出，及时发现问题
3. **错误处理**：在节点函数中检查 `long_term_messages` 是否为空
4. **版本控制**：在更新装饰器逻辑时，确保向后兼容

## 🎯 下一步

现在你可以：

1. 为其他 agents 添加 `@auto_load_main_thread_state` 装饰器
2. 测试 agents 是否能正确读取主 thread 的数据
3. 移除之前的显式传递逻辑（如果有）

完全无需修改调用方代码！
