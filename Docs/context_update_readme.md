# 上下文更新功能使用指南

## 功能概述

上下文更新功能允许你通过发送接口请求向一个独立的、含有聊天记录的thread传入一些字段信息。这些信息会被无缝集成到对话历史中，影响后续的AI回复。

## 核心特性

- **无缝集成**: 上下文信息会自动集成到现有对话历史中
- **多种类型**: 支持背景信息、系统上下文、用户画像等多种更新类型
- **时间戳管理**: 自动添加时间戳，确保消息时序正确
- **标记系统**: 上下文消息会被特殊标记，便于追踪和管理
- **安全可靠**: 包含完整的错误处理和验证机制

## 架构设计

### 1. 核心组件

- **ContextUpdateRequest**: 上下文更新请求的数据结构
- **context_update_node**: 处理上下文更新的核心节点
- **create_context_update_workflow**: 专门的上下文更新工作流
- **inject_context_to_thread**: 便捷的工具函数

### 2. API端点

新的API端点已在 `langgraph.json` 中注册：
```
"context_update_agent": "app:get_context_update_graph"
```

## 使用方法

### 方法一：使用专用工具函数（推荐）

```python
from nodes import inject_context_to_thread

# 注入用户背景信息
result = inject_context_to_thread(
    thread_id="your_thread_id",
    context_messages=[
        {"type": "human", "content": "小文是一位大学生"}
    ],
    update_type="background_info"
)

print(result)
```

### 方法二：直接调用LangGraph API

#### 1. 获取thread状态
```bash
curl -X GET "https://your-langgraph-cloud-url/threads/{thread_id}" \
  -H "Content-Type: application/json"
```

#### 2. 更新thread状态
```bash
curl -X POST "https://your-langgraph-cloud-url/threads/{thread_id}/state" \
  -H "Content-Type: application/json" \
  -d '{
    "values": {
      "long_term_messages": [
        {
          "type": "human",
          "content": "[背景信息] 小文是一位大学生",
          "additional_kwargs": {
            "timestamp": "2024-01-01T10:00:00.000000+08:00",
            "context_update": true,
            "update_type": "background_info"
          }
        }
      ],
      "context_updated": true,
      "last_context_update": "2024-01-01T10:00:00.000000+08:00",
      "context_update_type": "background_info"
    }
  }'
```

#### 3. 使用新的上下文更新API
```bash
curl -X POST "https://your-langgraph-cloud-url/threads/{thread_id}/runs" \
  -H "Content-Type: application/json" \
  -d '{
    "configurable": {
      "context_request": {
        "thread_id": "your_thread_id",
        "context_messages": [
          {
            "type": "human",
            "content": "小文是一位大学生"
          }
        ],
        "update_type": "background_info",
        "metadata": {
          "source": "external_api",
          "priority": "high"
        }
      }
    }
  }'
```

## 更新类型说明

### 1. background_info（背景信息）
用于添加用户的背景信息，如职业、年龄、兴趣爱好等。

```python
context_messages = [
    {"type": "human", "content": "小文是一位大学生"},
    {"type": "human", "content": "小文喜欢阅读和旅行"}
]
```

### 2. system_context（系统上下文）
用于添加系统级别的上下文信息，如业务规则、特殊说明等。

```python
context_messages = [
    {"type": "human", "content": "本次对话需要特别关注用户的预算限制"}
]
```

### 3. user_profile（用户画像）
用于更新用户的画像信息，如购买意向、使用偏好等。

```python
context_messages = [
    {"type": "human", "content": "用户对价格敏感，需要提供性价比高的方案"}
]
```

## 环境配置

在使用前，请确保设置以下环境变量：

```bash
# LangGraph Cloud的基础URL
export LANGGRAPH_BASE_URL="https://your-langgraph-cloud-url"

# 其他相关环境变量
export OPENAI_API_KEY="your_openai_api_key"
# 或
export OPENROUTER_API_KEY="your_openrouter_api_key"
```

## 示例场景

### 场景1：客户信息更新
```python
# 客户刚刚完成注册，现在需要更新客户信息到对话中
result = inject_context_to_thread(
    thread_id="thread_123",
    context_messages=[
        {"type": "human", "content": "客户姓名：张三"},
        {"type": "human", "content": "客户手机号：13800138000"},
        {"type": "human", "content": "客户注册时间：2024年1月1日"}
    ],
    update_type="user_profile",
    metadata={"source": "registration_system"}
)
```

### 场景2：业务规则更新
```python
# 业务部门临时调整了销售策略
result = inject_context_to_thread(
    thread_id="thread_456",
    context_messages=[
        {"type": "human", "content": "当前重点推广春节特惠活动"},
        {"type": "human", "content": "春节期间所有产品8折起"}
    ],
    update_type="system_context",
    metadata={"source": "sales_department", "priority": "urgent"}
)
```

## 注意事项

1. **权限控制**: 确保只有授权用户才能调用上下文更新接口
2. **数据验证**: 上下文消息内容应该简洁明了，避免过长
3. **时序保证**: 系统会自动管理消息的时间戳，确保对话时序正确
4. **性能影响**: 频繁的上下文更新可能会影响对话性能，建议批量更新
5. **数据持久化**: 更新后的上下文会持久化保存在thread状态中

## 错误处理

函数包含完整的错误处理机制：

- **网络异常**: 自动重试机制，超时处理
- **参数验证**: 严格的参数格式验证
- **状态一致性**: 确保更新操作的原子性
- **日志记录**: 详细的操作日志便于问题排查

## 监控和调试

### 查看上下文更新状态
```python
# 检查thread的当前状态
response = requests.get(f"https://your-langgraph-cloud-url/threads/{thread_id}")
state = response.json()

print("上下文更新状态:", state.get("values", {}).get("context_updated"))
print("最后更新时间:", state.get("values", {}).get("last_context_update"))
print("更新类型:", state.get("values", {}).get("context_update_type"))
```

### 查看对话历史
```python
# 获取完整的对话历史
response = requests.get(f"https://your-langgraph-cloud-url/threads/{thread_id}/history")
history = response.json()

# 查找上下文更新相关的消息
for message in history:
    if message.get("additional_kwargs", {}).get("context_update"):
        print(f"上下文消息: {message['content']}")
```

## 扩展使用

### 批量更新多个threads
```python
thread_ids = ["thread_1", "thread_2", "thread_3"]
context_info = {"type": "human", "content": "系统维护通知：今晚8点进行系统升级"}

for thread_id in thread_ids:
    inject_context_to_thread(
        thread_id=thread_id,
        context_messages=[context_info],
        update_type="system_context"
    )
```

### 定时自动更新
```python
import schedule
import time

def daily_context_update():
    # 每天早上8点更新当天天气信息
    weather_info = get_weather_info()  # 获取天气API
    inject_context_to_thread(
        thread_id="main_thread",
        context_messages=[{"type": "human", "content": f"今天天气：{weather_info}"}],
        update_type="background_info"
    )

schedule.every().day.at("08:00").do(daily_context_update)

while True:
    schedule.run_pending()
    time.sleep(60)
```

## 技术支持

如果在使用过程中遇到问题，请：

1. 检查环境变量配置是否正确
2. 查看LangGraph Cloud的日志输出
3. 验证thread_id是否存在且有效
4. 确认API密钥权限是否充足

---

本文档描述的上下文更新功能为LangGraph Cloud提供了强大的上下文管理能力，能够满足各种复杂的业务场景需求。