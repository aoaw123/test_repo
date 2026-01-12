# 🚀 快速开始 - 自动状态加载

## 问题回顾

你遇到的问题：当通过 API 更新主 agent 的 thread state（如 request.txt 中的用户补充信息）时，其他独立的 agents（如 `profile_label_agent`、`user_analysis_reports_agent`）无法访问这些数据。

## ✨ 解决方案

我提供了一个**基于 LangGraph 原生功能**的自动状态加载方案，**无需显式传递数据，无需外部存储**。

## 📦 已完成的工作

### 1. 核心工具 - `utils/state_loader.py`

提供了自动加载装饰器和辅助函数：

- `@auto_load_main_thread_state` - 装饰器，自动加载主 thread 的 state
- `load_long_term_messages_from_main_thread()` - 手动加载函数
- `get_shared_user_context()` - 获取结构化的用户上下文

### 2. 示例应用 - `agents/user_profile/label_agent_v2.py`

已将 `profile_label_agent` 更新为使用自动加载：

```python
@auto_load_main_thread_state(main_assistant_id="agent", merge_strategy="prefer_main")
async def profile_label_node(state: AgentState, config: RunnableConfig):
    # state["long_term_messages"] 已自动加载
    messages = state.get("long_term_messages", [])
    # ... 处理逻辑
```

### 3. 配置文件

- `.env.example` - 环境变量配置示例
- 需要设置 `LANGGRAPH_API_URL` 和 `LANGGRAPH_API_KEY`

### 4. 完整文档

- `docs/AUTO_STATE_LOADING.md` - 详细使用指南
- `tests/test_state_loader.py` - 测试脚本

## 🎯 使用步骤

### Step 1: 配置环境变量

在 `.env` 文件中添加（或在部署配置中添加）：

```bash
# LangGraph API 配置
LANGGRAPH_API_URL=https://your-app.us.langgraph.app
LANGGRAPH_API_KEY=lsv2_pt_your_api_key_here
```

### Step 2: 更新你的 Agents

在需要访问主 thread 数据的 agent 节点函数中，添加装饰器：

```python
from utils.state_loader import auto_load_main_thread_state

@auto_load_main_thread_state()
async def my_agent_node(state: AgentState, config: RunnableConfig):
    # state["long_term_messages"] 已自动加载，包含主 thread 的所有数据
    messages = state.get("long_term_messages", [])

    # 你的处理逻辑
    ...
```

### Step 3: 调用 Agent（无需改动）

**不需要修改任何调用代码！**直接像以前一样调用即可：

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

Agent 会自动从主 thread 读取数据！

## 📊 对比

### 之前的方案（显式传递）

```python
# ❌ 调用方需要先读取数据
main_state = client.threads.get_state(thread_id, "agent")
long_term_messages = main_state["values"]["long_term_messages"]

# ❌ 然后显式传递
response = client.runs.create(
    assistant="profile_label_agent",
    input={"long_term_messages": long_term_messages}  # 增加调用成本
)
```

### 新方案（自动加载）

```python
# ✅ 直接调用即可
response = client.runs.create(
    assistant="profile_label_agent",
    input={}  # 无需传递任何数据！
)

# Agent 内部自动读取主 thread 的数据
```

## 🔧 需要更新的 Agents

建议为以下 agents 添加装饰器：

- [ ] `profile_agent` - 用户画像分析
- [ ] `user_analysis_reports_agent` - 用户分析报告
- [ ] `sales_advice_agent` - 销售建议
- [ ] 其他需要访问用户信息的 agents

## 🧪 测试

运行测试脚本验证功能：

```bash
# 设置测试环境变量
export TEST_THREAD_ID=your_test_thread_id
export TEST_ASSISTANT_ID=your_test_assistant_id

# 运行测试
python tests/test_state_loader.py
```

## 🎨 工作原理

```
调用 Agent
    ↓
装饰器拦截
    ↓
从 config 提取 thread_id
    ↓
调用 LangGraph API 读取主 thread state
    ↓
提取 long_term_messages
    ↓
合并到当前 state
    ↓
执行原始节点函数
```

**关键点**：使用 LangGraph SDK 的 `client.threads.get_state()` API，这是 LangGraph 原生功能，无需额外存储。

## ⚡ 性能说明

- **额外开销**：每次执行节点时会有一次 API 调用（通常 < 100ms）
- **优化建议**：如果一个 graph 中有多个节点，可以在第一个节点加载后传递给后续节点
- **适用场景**：中低频调用场景，如用户画像分析、报告生成等

## 📚 详细文档

- [完整使用指南](docs/AUTO_STATE_LOADING.md) - 包含高级功能、最佳实践等
- [环境配置](..env.example) - 环境变量配置示例

## 💡 优势总结

1. ✅ **零调用成本**：调用方无需修改代码
2. ✅ **无需外部存储**：使用 LangGraph 原生 API
3. ✅ **自动同步**：始终获取最新的主 thread 数据
4. ✅ **易于维护**：只需添加一个装饰器
5. ✅ **部署友好**：适合 LangGraph Cloud/LangSmith 部署

## 🚨 注意事项

1. **必须设置环境变量**：`LANGGRAPH_API_URL` 和 `LANGGRAPH_API_KEY`
2. **API Key 权限**：确保有访问 threads 的权限
3. **错误处理**：装饰器会捕获异常，失败时返回空列表

## 🎯 下一步

1. 配置环境变量
2. 为其他 agents 添加装饰器
3. 测试功能是否正常
4. 部署到 LangGraph Cloud

**完全无需修改调用方代码！**
