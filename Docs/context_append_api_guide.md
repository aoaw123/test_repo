# 上下文追加API使用指南

## 功能概述

上下文追加功能允许您通过API接口向指定的thread记忆**末尾**添加新的上下文信息。这些信息会作为最新的背景信息出现在对话历史的最后，影响后续的AI回复。

## 与现有功能的区别

| 功能 | API 端点 | 插入位置 | 使用场景 |
|------|----------|----------|----------|
| **上下文更新** | `context_update_agent` | 记忆开头 | 初始背景信息、系统上下文 |
| **上下文追加** *(新)* | `context_append_agent` | 记忆末尾 | 最新状态更新、实时信息 |

## 核心特性

- **末尾追加**: 上下文信息会追加到现有对话历史的最后
- **多种类型**: 支持背景信息、系统上下文、用户画像等多种追加类型
- **时间戳管理**: 自动添加时间戳，确保消息时序正确
- **标记系统**: 追加的消息会被特殊标记，便于追踪和管理
- **安全可靠**: 包含完整的错误处理和验证机制

## API 端点信息

### 新注册的图接口
```json
{
  "context_append_agent": "app:get_context_append_graph"
}
```

### 基础URL
使用您提供的LangGraph Cloud URL：
```
https://test-1bed77dd8e49563a9a13ba443f0cce46.us.langgraph.app
```

## 使用方法

### 方法一：通过LangGraph Thread State API（推荐）

**重要提示：** LangGraph的 `/threads/{thread_id}/state` API 的 `values` 字段执行的是**替换**操作，而非追加操作。要实现真正的末尾追加，需要先获取当前状态，然后合并消息再更新。

```bash
# 步骤1：获取当前状态
CURRENT_STATE=$(curl -s -X GET "https://test-1bed77dd8e49563a9a13ba443f0cce46.us.langgraph.app/threads/{thread_id}/state")

# 步骤2：使用脚本处理追加逻辑（示例为Python脚本）
# 或者使用我们提供的工具函数 inject_context_to_thread_end

# 完整的一次请求追加示例（需要包含现有消息）：
curl -X POST "https://test-1bed77dd8e49563a9a13ba443f0cce46.us.langgraph.app/threads/{thread_id}/state" \
  -H "Content-Type: application/json" \
  -d '{
    "values": {
      "long_term_messages": [
        // ... 现有的所有消息 ...
        {
          "type": "human",
          "content": "[最新背景信息] 用户刚刚完成了产品体验",
          "additional_kwargs": {
            "timestamp": "2024-01-01T10:00:00.000000+08:00",
            "context_update": true,
            "context_append": true,
            "update_type": "background_info",
            "send_style": "text"
          }
        }
      ],
      "context_updated": true,
      "context_appended": true,
      "last_context_update": "2024-01-01T10:00:00.000000+08:00",
      "context_update_type": "background_info"
    }
  }'
```

### 方法二：通过专用工作流API

使用新创建的上下文追加工作流：

```bash
curl -X POST "https://test-1bed77dd8e49563a9a13ba443f0cce46.us.langgraph.app/threads/{thread_id}/runs" \
  -H "Content-Type: application/json" \
  -d '{
    "assistant_id": "context_append_agent",
    "input": {
      "context_request": {
        "thread_id": "your_thread_id",
        "context_messages": [
          {
            "type": "human",
            "content": "用户刚刚完成了产品体验"
          }
        ],
        "update_type": "background_info",
        "metadata": {
          "source": "external_system",
          "priority": "high"
        }
      }
    }
  }'
```

### 方法三：使用便捷工具函数（Python代码中）- 推荐

**这是最简单的方法！** 工具函数会自动处理获取当前状态、合并消息和更新的复杂逻辑：

```python
from nodes import inject_context_to_thread_end

# 向thread末尾追加最新用户状态
result = inject_context_to_thread_end(
    thread_id="thread_123",
    context_messages=[
        {"type": "human", "content": "用户刚刚完成了产品体验"},
        {"type": "human", "content": "用户对价格表示满意"}
    ],
    update_type="background_info",
    metadata={"source": "customer_service"}
)

print(result)
# 输出示例:
# {
#   "success": True,
#   "thread_id": "thread_123",
#   "update_type": "background_info",
#   "messages_count": 2,
#   "total_messages_after": 15,
#   "method": "correct_state_api_append"
# }
```

## 重要说明

### 为什么需要先获取再更新？

根据[LangGraph官方文档](https://langchain-ai.github.io/langgraphjs/how-tos/manage-conversation-history/)的说明，LangGraph的Thread State API设计为**状态替换**而非**状态追加**。这意味着：

1. **错误方式**（会替换所有消息）：
```json
{
  "values": {
    "long_term_messages": [
      {"type": "human", "content": "新消息"}
    ]
  }
}
```
结果：thread中只剩下这一条新消息，所有历史消息丢失！

2. **正确方式**（真正追加到末尾）：
```json
{
  "values": {
    "long_term_messages": [
      // 现有的所有历史消息...
      {"type": "human", "content": "历史消息1"},
      {"type": "ai", "content": "历史回复1"},
      // ... 更多历史消息 ...
      {"type": "human", "content": "新追加的消息"}  // 追加到末尾
    ]
  }
}
```
结果：保留所有历史消息，新消息追加到末尾

## 追加类型说明

### 1. background_info（背景信息）
用于添加用户的最新背景信息，如最新行为、状态变化等。

```json
{
  "update_type": "background_info",
  "context_messages": [
    {"type": "human", "content": "用户刚刚浏览了产品页面"},
    {"type": "human", "content": "用户添加了商品到购物车"}
  ]
}
```

### 2. system_context（系统上下文）
用于添加系统级别的最新上下文信息，如业务规则更新、特殊说明等。

```json
{
  "update_type": "system_context",
  "context_messages": [
    {"type": "human", "content": "当前有限时优惠活动正在进行"},
    {"type": "human", "content": "优惠截止到今天晚上12点"}
  ]
}
```

### 3. user_profile（用户画像）
用于更新用户的最新画像信息，如购买意向变化、偏好更新等。

```json
{
  "update_type": "user_profile",
  "context_messages": [
    {"type": "human", "content": "用户预算范围提升到5000-8000元"},
    {"type": "human", "content": "用户更偏好高端产品"}
  ]
}
```

## 实际使用场景

### 场景1：用户行为实时追踪
```bash
# 用户刚刚完成了某个关键动作
curl -X POST "https://test-1bed77dd8e49563a9a13ba443f0cce46.us.langgraph.app/threads/thread_456/state" \
  -H "Content-Type: application/json" \
  -d '{
    "values": {
      "long_term_messages": [
        {
          "type": "human",
          "content": "[最新背景信息] 用户刚刚下载了产品手册",
          "additional_kwargs": {
            "timestamp": "2024-01-01T10:30:00+08:00",
            "context_update": true,
            "context_append": true,
            "update_type": "background_info",
            "send_style": "text"
          }
        }
      ]
    }
  }'
```

### 场景2：业务状态更新
```bash
# 优惠活动即将结束，需要通知AI
curl -X POST "https://test-1bed77dd8e49563a9a13ba443f0cce46.us.langgraph.app/threads/thread_789/state" \
  -H "Content-Type: application/json" \
  -d '{
    "values": {
      "long_term_messages": [
        {
          "type": "human",
          "content": "[系统上下文] 春节优惠活动还有2小时结束",
          "additional_kwargs": {
            "timestamp": "2024-01-01T22:00:00+08:00",
            "context_update": true,
            "context_append": true,
            "update_type": "system_context",
            "send_style": "text"
          }
        }
      ]
    }
  }'
```

### 场景3：用户偏好实时更新
```bash
# 根据用户最新行为更新偏好信息
curl -X POST "https://test-1bed77dd8e49563a9a13ba443f0cce46.us.langgraph.app/threads/thread_001/state" \
  -H "Content-Type: application/json" \
  -d '{
    "values": {
      "long_term_messages": [
        {
          "type": "human",
          "content": "[用户更新信息] 用户现在更关注产品的环保特性",
          "additional_kwargs": {
            "timestamp": "2024-01-01T15:45:00+08:00",
            "context_update": true,
            "context_append": true,
            "update_type": "user_profile",
            "send_style": "text"
          }
        }
      ]
    }
  }'
```

## 验证追加结果

### 检查thread状态
```bash
curl -X GET "https://test-1bed77dd8e49563a9a13ba443f0cce46.us.langgraph.app/threads/{thread_id}/state" \
  -H "Content-Type: application/json"
```

### 查找追加的消息
```python
import requests

# 获取thread状态
response = requests.get(f"https://test-1bed77dd8e49563a9a13ba443f0cce46.us.langgraph.app/threads/{thread_id}/state")
state = response.json()

# 查找追加的上下文消息
long_term_messages = state.get("values", {}).get("long_term_messages", [])
for i, msg in enumerate(long_term_messages):
    if isinstance(msg, dict) and msg.get("additional_kwargs", {}).get("context_append"):
        print(f"追加消息 {i}: {msg['content']}")
        print(f"  时间戳: {msg['additional_kwargs'].get('timestamp')}")
        print(f"  类型: {msg['additional_kwargs'].get('update_type')}")
```

## 注意事项

1. **时序保证**: 追加的消息会自动添加时间戳，确保在对话历史末尾
2. **标记识别**: 追加的消息包含 `context_append: true` 标记，便于识别
3. **内容前缀**: 系统会自动为不同类型的追加内容添加适当前缀
4. **数据持久化**: 追加后的上下文会持久化保存在thread状态中
5. **性能考虑**: 建议批量追加多个相关上下文，避免频繁调用

## 错误处理

常见错误及解决方案：

### 1. Thread不存在
```json
{
  "success": false,
  "error": "Thread not found"
}
```
**解决方案**: 确认thread_id正确且存在

### 2. 权限不足
```json
{
  "success": false,
  "error": "Unauthorized access"
}
```
**解决方案**: 检查API密钥和权限设置

### 3. 请求格式错误
```json
{
  "success": false,
  "error": "Invalid request format"
}
```
**解决方案**: 检查JSON格式和必需字段

## 最佳实践

1. **批量操作**: 如需追加多个相关上下文，建议在一次请求中完成
2. **内容简洁**: 上下文内容应简洁明了，避免过长影响性能
3. **类型明确**: 根据信息特性选择合适的update_type
4. **时机合适**: 在关键业务节点进行上下文追加，如用户行为变化后
5. **监控验证**: 追加后验证结果，确保信息正确更新

---

这个新的上下文追加功能为您的LangGraph应用提供了更灵活的上下文管理能力，特别适合需要实时更新最新信息的业务场景。