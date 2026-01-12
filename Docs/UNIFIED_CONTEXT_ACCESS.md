# 统一的背景信息访问机制

## 📋 目标

确保**所有 agents**（主聊天 agent、user_profile、analysis_report）都能访问通过 context_update_agent/context_append_agent 注入的背景信息。

---

## 🏗️ 系统架构

### 1. 背景信息存储位置

**所有背景信息统一存储在主 thread 的 `long_term_messages` 中。**

```
主 Thread (thread_id: "xxx")
└── state
    └── long_term_messages  ← 背景信息存储位置
        ├── [用户画像] 姓名：张三
        ├── [用户画像] 年龄：28
        ├── Human: 你好
        └── AI: 你好，有什么可以帮你的吗？
```

### 2. 三种 Agent 的访问方式

| Agent 类型 | 访问方式 | 原理 |
|-----------|---------|-----|
| **主聊天 agent** | Checkpoint 自动加载 | LangGraph 自动从 checkpoint 加载 thread state |
| **user_profile** | `@auto_load_main_thread_state` 装饰器 | 主动从主 thread API 读取 |
| **analysis_report** | `@auto_load_main_thread_state` 装饰器 | 主动从主 thread API 读取 |

---

## 🔄 完整的工作流程

### 步骤 1：注入背景信息

```bash
# 使用 context_update_agent 注入背景信息（添加到开头）
POST /threads/{thread_id}/runs
{
  "assistant_id": "context_update_agent",
  "input": {},
  "config": {
    "configurable": {
      "context_request": {
        "thread_id": "xxx",
        "update_type": "user_profile",
        "context_messages": [
          {"type": "name", "content": "张三"},
          {"type": "age", "content": "28"}
        ]
      }
    }
  }
}
```

**后端处理流程**：
1. `context_update_agent` 接收请求
2. 调用 `context_update_node`
3. `context_update_node` 通过 API 获取 thread 当前的 `long_term_messages`
4. 将新消息添加到开头：`[新消息] + [现有消息]`
5. 通过 API 更新 thread 的 state

**结果**：thread 的 `long_term_messages` 现在包含了注入的背景信息。

---

### 步骤 2：主聊天 Agent 访问背景信息

```bash
# 用户发送新消息
POST /threads/{thread_id}/runs/wait
{
  "assistant_id": "agent",
  "input": {
    "messages": [{"role": "user", "content": "你好"}]
  },
  "config": {
    "configurable": {
      "assistant_id": "my-assistant"
    }
  }
}
```

**后端处理流程**：
1. LangGraph 从 checkpoint 加载 thread 的 state
   - **关键**：state 中包含之前注入的 `long_term_messages`
2. 主 agent 开始运行
3. 第一个节点：`update_state_memory_node`
   - 读取 `state.get("long_term_messages")`（line 352）
   - 此时 `long_term_messages` 包含之前注入的背景信息
   - 将背景信息 + 新消息合并：`converted_long_term_messages + processed_messages`（line 830）
4. 后续节点使用包含背景信息的 `long_term_messages`

**结果**：主 agent 能够访问注入的背景信息。

---

### 步骤 3：user_profile Agent 访问背景信息

```bash
# 调用用户画像接口
POST /threads/{thread_id}/runs/wait
{
  "assistant_id": "profile_label_agent",
  "input": {},
  "config": {
    "configurable": {
      "thread_id": "xxx",
      "main_thread_id": "xxx"
    }
  }
}
```

**后端处理流程**：
1. `profile_label_agent` 开始运行（独立的 thread）
2. 节点 `profile_label_node` 被调用
3. **装饰器 `@auto_load_main_thread_state` 在节点执行前自动触发**：
   ```python
   # 装饰器代码
   main_thread_id = config.get("configurable", {}).get("thread_id", "agent")
   client = get_langgraph_client()
   main_state = await asyncio.to_thread(
       client.threads.get_state,
       main_thread_id
   )
   long_term_messages = main_state.values.get("long_term_messages", [])
   state["long_term_messages"] = long_term_messages
   ```
4. 节点函数执行，`state["long_term_messages"]` 已包含从主 thread 加载的背景信息

**结果**：user_profile agent 能够访问注入的背景信息。

---

### 步骤 4：analysis_report Agent 访问背景信息

```bash
# 调用用户分析接口
POST /threads/{thread_id}/runs/wait
{
  "assistant_id": "user_analysis_reports_agent",
  "input": {},
  "config": {
    "configurable": {
      "thread_id": "xxx",
      "main_thread_id": "xxx"
    }
  }
}
```

**后端处理流程**：
与 user_profile 完全相同，使用 `@auto_load_main_thread_state` 装饰器。

**结果**：analysis_report agent 能够访问注入的背景信息。

---

## 🔍 关键技术细节

### 1. 主 Agent 的 Checkpoint 机制

**问题**：主 agent 如何确保读取到最新的背景信息？

**答案**：LangGraph 的 checkpoint 机制。

```python
# parallel_tools_agent_workflow.py
checkpointer = MemorySaver()  # 本地开发
# 生产环境使用 PostgreSQL checkpointer

workflow.compile(checkpointer=checkpointer)
```

**工作原理**：
1. 每次 run 结束后，LangGraph 保存 thread 的 state 到 checkpointer
2. 下次 run 开始前，LangGraph 从 checkpointer 加载 thread 的最新 state
3. **因此，context_update_agent 更新的 state 会被自动保存到 checkpoint**
4. 主 agent 下次运行时会读取到更新后的 state

### 2. update_state_memory_node 的合并逻辑

**关键代码** (`nodes.py` line 352, 830)：

```python
async def update_state_memory_node(state: AgentState, config=None):
    # 从 state 获取已有的 long_term_messages（包含注入的背景信息）
    long_term_messages = state.get("long_term_messages") or []  # line 352

    # ... 处理新消息 ...

    # 合并：背景信息 + 新消息
    state["long_term_messages"] = converted_long_term_messages + processed_messages  # line 830
```

**重要**：
- `long_term_messages` 从 state 中获取，state 来自 checkpoint
- checkpoint 中的 state 包含了 context_update_agent 注入的背景信息
- 因此合并后的 `long_term_messages` 包含背景信息

### 3. @auto_load_main_thread_state 装饰器

**代码位置**：`utils/state_loader.py`

```python
@auto_load_main_thread_state(main_assistant_id="agent", merge_strategy="prefer_main")
async def profile_label_node(state: AgentState, config: RunnableConfig):
    # 此时 state["long_term_messages"] 已经包含从主 thread 加载的数据
    messages = state.get("long_term_messages", [])
    # ...
```

**工作原理**：
1. 从 `config.configurable.thread_id` 获取主 thread ID
2. 使用 LangGraph SDK 调用 `client.threads.get_state(main_thread_id)`
3. 提取 `main_state.values["long_term_messages"]`
4. 合并到当前 agent 的 state 中

---

## 🧪 验证方法

### 完整的测试流程

```python
import requests

BASE_URL = "https://your-domain.langgraph.app"
API_KEY = "your_api_key"
THREAD_ID = "test-thread-123"

headers = {
    "x-api-key": API_KEY,
    "Content-Type": "application/json"
}

# 1. 注入背景信息
print("步骤 1：注入背景信息")
response = requests.post(
    f"{BASE_URL}/threads/{THREAD_ID}/runs",
    headers=headers,
    json={
        "assistant_id": "context_update_agent",
        "input": {},
        "config": {
            "configurable": {
                "context_request": {
                    "thread_id": THREAD_ID,
                    "update_type": "user_profile",
                    "context_messages": [
                        {"type": "name", "content": "张三"},
                        {"type": "age", "content": "28"},
                        {"type": "job", "content": "程序员"}
                    ]
                }
            }
        }
    }
)
print(f"注入结果: {response.status_code}")

# 2. 查看 thread 状态
print("\n步骤 2：查看 thread 状态")
response = requests.get(
    f"{BASE_URL}/threads/{THREAD_ID}/state",
    headers=headers
)
state = response.json()
long_term_messages = state.get("values", {}).get("long_term_messages", [])
print(f"long_term_messages 数量: {len(long_term_messages)}")
for i, msg in enumerate(long_term_messages[:5]):  # 只显示前5条
    print(f"  {i+1}. {msg.get('content', str(msg))[:100]}")

# 3. 主 agent 对话
print("\n步骤 3：主 agent 对话")
response = requests.post(
    f"{BASE_URL}/threads/{THREAD_ID}/runs/wait",
    headers=headers,
    json={
        "assistant_id": "agent",
        "input": {
            "messages": [{"role": "user", "content": "你知道我的名字吗？"}]
        },
        "config": {
            "configurable": {
                "assistant_id": "my-assistant"
            }
        }
    }
)
result = response.json()
# 期望：AI 回复中提到 "张三"
print(f"AI 回复: {result}")

# 4. user_profile agent
print("\n步骤 4：user_profile agent")
response = requests.post(
    f"{BASE_URL}/threads/{THREAD_ID}/runs/wait",
    headers=headers,
    json={
        "assistant_id": "profile_label_agent",
        "input": {},
        "config": {
            "configurable": {
                "thread_id": THREAD_ID,
                "main_thread_id": THREAD_ID
            }
        }
    }
)
result = response.json()
# 期望：返回用户画像，包含 "张三"、"28岁"、"程序员"
print(f"用户画像: {result}")

# 5. analysis_report agent
print("\n步骤 5：analysis_report agent")
response = requests.post(
    f"{BASE_URL}/threads/{THREAD_ID}/runs/wait",
    headers=headers,
    json={
        "assistant_id": "user_analysis_reports_agent",
        "input": {},
        "config": {
            "configurable": {
                "thread_id": THREAD_ID,
                "main_thread_id": THREAD_ID
            }
        }
    }
)
result = response.json()
# 期望：返回分析报告，基于注入的背景信息
print(f"分析报告: {result}")
```

---

## ⚠️ 常见问题

### Q1: 主 agent 没有读取到注入的背景信息

**可能原因**：
1. checkpoint 没有正确保存
2. context_update_agent 更新失败

**调试方法**：
```bash
# 注入背景信息后，立即查看 thread 状态
GET /threads/{thread_id}/state

# 检查 long_term_messages 中是否包含注入的信息
```

**解决方案**：
- 确保使用了 checkpoint（MemorySaver 或 PostgreSQL）
- 查看 context_update_agent 的日志，确认更新成功

---

### Q2: user_profile 或 analysis_report 返回"当前会话暂无历史聊天记录"

**可能原因**：
1. 没有在 `config.configurable` 中传递 `thread_id`
2. `main_thread_id` 不正确
3. 使用了错误的请求路径（嵌套 threads）

**解决方案**：
```json
// 正确
{
  "assistant_id": "profile_label_agent",
  "config": {
    "configurable": {
      "thread_id": "xxx",      // 主 thread ID
      "main_thread_id": "xxx"  // 与 thread_id 相同
    }
  }
}

// 错误：路径
POST /threads/{id}/threads/{id}/runs/wait  ❌

// 正确：路径
POST /threads/{id}/runs/wait  ✅
```

---

### Q3: 注入背景信息后，再对话时背景信息丢失

**可能原因**：
- 并发问题：在 context_update_agent 更新 state 的同时，主 agent 也在运行

**解决方案**：
- 确保注入背景信息的操作完成后，再发送新消息
- 使用 `/runs/wait` 等待 context_update_agent 完成
- 或者检查返回状态，确认更新成功后再继续

---

## 📊 架构图

```
┌─────────────────────────────────────────────────────────┐
│                    主 Thread State                       │
│  thread_id: "xxx"                                       │
│                                                          │
│  └── long_term_messages: [                              │
│       ├── [用户画像] 姓名：张三                          │
│       ├── [用户画像] 年龄：28                            │
│       ├── Human: 你好                                    │
│       └── AI: 你好！                                     │
│     ]                                                    │
└─────────────────────────────────────────────────────────┘
            ↑                ↑                ↑
            │                │                │
    ┌───────┴───────┐  ┌────┴────┐  ┌────────┴────────┐
    │ context_update │  │  主 agent │  │  user_profile  │
    │    _agent      │  │          │  │     agent       │
    │                │  │  从 checkpoint  │  使用装饰器   │
    │  更新 state    │  │  自动加载 state  │  主动加载 state│
    └────────────────┘  └───────────┘  └─────────────────┘
                              │                │
                              │                │
                        ┌─────┴────────────────┴──────┐
                        │    所有 agents 都能访问       │
                        │    注入的背景信息             │
                        └───────────────────────────────┘
```

---

## ✅ 总结

### 设计原则

1. **单一数据源**：所有背景信息存储在主 thread 的 `long_term_messages`
2. **两种访问方式**：
   - 主 agent：Checkpoint 自动加载
   - 子 agents：装饰器主动加载
3. **增量更新**：context_update_agent 增量添加，不覆盖现有消息

### 关键代码位置

| 功能 | 文件 | 行号 |
|-----|------|-----|
| 主 agent checkpoint | `parallel_tools_agent_workflow.py` | 54-59 |
| 主 agent 合并逻辑 | `nodes.py` | 352, 830 |
| context_update 增量添加 | `nodes.py` | 1471-1667 |
| 装饰器定义 | `utils/state_loader.py` | 全文 |
| user_profile 使用装饰器 | `agents/user_profile/label_agent_v2.py` | 513 |
| analysis_report 使用装饰器 | `agents/analysis_report/user_analysis_reports.py` | 1487 |

### 验证清单

- [ ] context_update_agent 成功注入背景信息
- [ ] GET /threads/{id}/state 能看到注入的信息
- [ ] 主 agent 对话时能使用背景信息
- [ ] user_profile agent 能访问背景信息
- [ ] analysis_report agent 能访问背景信息
- [ ] 多次注入不会覆盖之前的消息

---

**文档版本**：v1.0
**更新时间**：2025-10-08
**作者**：Claude Code
