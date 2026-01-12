# MAS 简化 API 使用指南

## 概述

为了减少 API 调用时的冗余字段，我们创建了一个简化的 API 包装层。它会自动填充重复的 `thread_id` 和 `main_thread_id` 字段，并支持可选的空 `input`。

## 对比：简化前 vs 简化后

### 简化前（原始 LangGraph API）

```bash
curl --location --request POST \
  'http://127.0.0.1:2024/threads/d0b9c8e7-5284-4318-ad4c-ca37c06dba21/runs/wait' \
  --header 'x-api-key: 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' \
  --header 'Content-Type: application/json' \
  --data-raw '{
    "assistant_id": "profile",
    "input": {},
    "config": {
      "configurable": {
        "thread_id": "d0b9c8e7-5284-4318-ad4c-ca37c06dba21",  ← 冗余
        "main_thread_id": "d0b9c8e7-5284-4318-ad4c-ca37c06dba21"  ← 冗余
      }
    }
  }'
```

### 简化后（新 API）

```bash
curl -X POST \
  'http://localhost:8080/run/d0b9c8e7-5284-4318-ad4c-ca37c06dba21?assistant=profile' \
  -H 'x-api-key: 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' \
  -H 'Content-Type: application/json' \
  -d '{}'
```

**减少的字段:**
- ✅ `thread_id` 从 URL 路径自动提取
- ✅ `assistant_id` 从查询参数 `assistant` 传递
- ✅ `config.configurable.thread_id` 自动填充（与 URL 中的 thread_id 相同）
- ✅ `config.configurable.main_thread_id` 自动填充（与 URL 中的 thread_id 相同）
- ✅ `input` 可选，默认为空对象 `{}`

## 快速开始

### 1. 启动服务

```bash
# 方式 1: 使用启动脚本（推荐）
bash scripts/start_api_wrapper.sh

# 方式 2: 直接运行
python api_wrapper.py

# 方式 3: 自定义端口
WRAPPER_PORT=9000 python api_wrapper.py
```

服务启动后会运行在：
- **API Wrapper**: `http://localhost:8080`
- **API 文档**: `http://localhost:8080/docs`（Swagger UI）
- **后端 LangGraph Server**: `http://localhost:2024`

### 2. 环境变量配置

```bash
# 可选：自定义 LangGraph Server 地址
export LANGGRAPH_SERVER="http://localhost:2024"

# 可选：自定义 API Key
export LANGGRAPH_API_KEY="your_api_key_here"

# 可选：自定义 Wrapper 端口
export WRAPPER_PORT="8080"
```

## API 端点

### 1. 运行 Assistant（等待完成）

**端点**: `POST /run/{thread_id}?assistant={assistant_id}`

**参数**:
- `thread_id` (路径参数): Thread ID
- `assistant` (查询参数): Assistant ID
- `wait` (查询参数，可选): 是否等待完成，默认 `true`
- **请求体**: 可选的输入数据（JSON），默认为 `{}`

**示例**:

```bash
# 1. 运行用户画像分析（空输入）
curl -X POST 'http://localhost:8080/run/THREAD_ID?assistant=profile' \
     -H 'Content-Type: application/json' \
     -d '{}'

# 2. 运行主对话代理（带输入数据）
curl -X POST 'http://localhost:8080/run/THREAD_ID?assistant=agent' \
     -H 'Content-Type: application/json' \
     -d '{
       "messages": [{"type": "human", "content": "你好"}]
     }'

# 3. 不等待完成（立即返回 run_id）
curl -X POST 'http://localhost:8080/run/THREAD_ID?assistant=profile&wait=false' \
     -H 'Content-Type: application/json' \
     -d '{}'
```

### 2. 运行 Assistant（流式响应）

**端点**: `POST /run/{thread_id}/stream?assistant={assistant_id}`

**示例**:

```bash
curl -X POST 'http://localhost:8080/run/THREAD_ID/stream?assistant=agent' \
     -H 'Content-Type: application/json' \
     -d '{"messages": [{"type": "human", "content": "你好"}]}'
```

### 3. 获取 Thread 状态

**端点**: `GET /threads/{thread_id}/state?assistant={assistant_id}`

**示例**:

```bash
curl 'http://localhost:8080/threads/THREAD_ID/state?assistant=agent' \
     -H 'x-api-key: your_key'
```

### 4. 创建新 Thread

**端点**: `POST /threads`

**示例**:

```bash
curl -X POST 'http://localhost:8080/threads' \
     -H 'x-api-key: your_key'
```

**响应**:
```json
{
  "thread_id": "d0b9c8e7-5284-4318-ad4c-ca37c06dba21"
}
```

### 5. 列出所有 Assistants

**端点**: `GET /assistants`

**示例**:

```bash
curl 'http://localhost:8080/assistants'
```

**响应**:
```json
{
  "assistants": [
    {"id": "agent", "description": "主对话代理"},
    {"id": "profile", "description": "用户画像分析"},
    {"id": "label", "description": "用户标签提取"},
    {"id": "report", "description": "用户分析报告"},
    ...
  ]
}
```

## 可用的 Assistants

| Assistant ID | 描述 | Graph |
|-------------|------|-------|
| `agent` | 主对话代理 | `app:get_graph` |
| `profile` | 用户画像分析 | `profile_analysis_graph` |
| `label` | 用户标签提取 | `profile_label_graph` |
| `report` | 用户分析报告 | `user_analysis_graph` |
| `context_update` | 上下文更新（记忆开头注入） | `get_context_update_graph` |
| `context_append` | 上下文追加（记忆末尾追加） | `get_context_append_graph` |
| `wechat_moment_agent` | 微信朋友圈分析 | `wechat_moment_graph` |
| `friend_post_comment_agent` | 好友动态评论分析 | `comment_analysis_graph` |
| `sales_advice_agent` | 销售建议 | `sales_chat_suggestion_graph` |
| `persona_config_agent` | Persona 配置更新 | `persona_config_graph` |
| `persona_view_agent` | Persona 配置查看 | `persona_view_graph` |
| `chat_marketing_agent` | 营销助手 | `chat_marketing_graph` |

## 完整工作流示例

```bash
# 1. 创建新 Thread
THREAD_ID=$(curl -X POST 'http://localhost:8080/threads' \
  -H 'x-api-key: your_key' \
  | jq -r '.thread_id')

echo "Created thread: $THREAD_ID"

# 2. 运行用户画像分析
curl -X POST "http://localhost:8080/run/$THREAD_ID?assistant=profile" \
  -H 'Content-Type: application/json' \
  -d '{}'

# 3. 运行标签提取
curl -X POST "http://localhost:8080/run/$THREAD_ID?assistant=label" \
  -H 'Content-Type: application/json' \
  -d '{}'

# 4. 生成分析报告
curl -X POST "http://localhost:8080/run/$THREAD_ID?assistant=report" \
  -H 'Content-Type: application/json' \
  -d '{
    "assistant_id": "test_assistant"
  }'

# 5. 查看 Thread 状态
curl "http://localhost:8080/threads/$THREAD_ID/state?assistant=agent"
```

## 错误处理

API Wrapper 会自动处理以下错误：

| 错误代码 | 描述 | 原因 |
|---------|------|------|
| `503` | Service Unavailable | 无法连接到 LangGraph Server |
| `504` | Gateway Timeout | LangGraph Server 请求超时（>5分钟）|
| `500` | Internal Server Error | 其他请求错误 |

**示例错误响应**:
```json
{
  "detail": "无法连接到 LangGraph Server: http://localhost:2024"
}
```

## API 文档

访问 `http://localhost:8080/docs` 查看交互式 Swagger UI 文档。

## 架构说明

```
客户端请求
    ↓
API Wrapper (port 8080)
    ├── 接收简化请求
    ├── 自动填充冗余字段
    │   - config.configurable.thread_id
    │   - config.configurable.main_thread_id
    │   - 默认空 input: {}
    └── 转发到 LangGraph Server
           ↓
    LangGraph Server (port 2024)
           ↓
    执行 Agent
           ↓
    返回结果
```

## 向后兼容

- ✅ 原始 LangGraph API 仍然可用（`http://localhost:2024`）
- ✅ 新 API 不会影响现有代码
- ✅ 可以同时使用两种 API

## 常见问题

### 1. API Wrapper 无法启动？

确保 LangGraph Server 正在运行：
```bash
langgraph dev
```

### 2. 如何自定义端口？

```bash
WRAPPER_PORT=9000 python api_wrapper.py
```

### 3. 如何在生产环境部署？

使用 Gunicorn 或 Uvicorn：
```bash
uvicorn api_wrapper:app --host 0.0.0.0 --port 8080 --workers 4
```

### 4. 是否支持身份验证？

API Wrapper 会转发 `x-api-key` header 到 LangGraph Server。你可以在 LangGraph Server 层面配置身份验证。

## 下一步

- [ ] 添加请求缓存
- [ ] 添加速率限制
- [ ] 添加请求日志记录
- [ ] 支持批量请求
- [ ] 添加健康检查端点

## 反馈

如有问题或建议，请在项目中提交 Issue。
