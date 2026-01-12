# 本地测试指南

## 🎯 目标

测试自动状态加载功能是否正常工作，验证各个 agents 能否在**不接收显式传递的 `long_term_messages`** 的情况下，自动从主 agent 的 thread 中读取数据。

## 📋 前置条件

1. 已安装 LangGraph CLI：`pip install langgraph-cli`
2. 已配置环境变量（`.env` 文件）
3. 项目依赖已安装：`pip install -e .`

## 🚀 测试步骤

### Step 1: 启动本地 LangGraph Dev 服务器

```bash
# 方式 1：使用提供的脚本
bash scripts/test_local_dev.sh

# 方式 2：直接启动
langgraph dev
```

服务器将在 http://localhost:2024 运行。

访问以下地址：
- **API 文档**: http://localhost:2024/docs
- **LangGraph Studio UI**: http://localhost:2024

### Step 2: 运行自动化测试脚本

**在另一个终端窗口**运行：

```bash
python scripts/test_local_api.py
```

测试脚本会自动执行以下操作：

1. ✅ 创建一个新的 thread
2. ✅ 更新主 agent 的 state（添加用户信息）
3. ✅ 调用各个 agents **（不传递 long_term_messages）**
4. ✅ 验证 agents 是否能自动读取到数据

### Step 3: 手动测试（可选）

#### 3.1 创建 Thread

```bash
curl -X POST http://localhost:2024/threads \
  -H "x-api-key: test_api_key" \
  -H "Content-Type: application/json" \
  -d '{}'
```

保存返回的 `thread_id`。

#### 3.2 更新主 Agent State

```bash
curl -X POST http://localhost:2024/threads/{thread_id}/state \
  -H "x-api-key: test_api_key" \
  -H "Content-Type: application/json" \
  -d '{
    "values": {
      "long_term_messages": [
        {"type": "human", "content": "我想了解美容项目"},
        {"type": "ai", "content": "好的！"},
        {"type": "name", "content": "张三"},
        {"type": "job", "content": "教师"},
        {"type": "address", "content": "江西吉安"}
      ]
    }
  }'
```

#### 3.3 调用 Agent（不传递数据）

```bash
curl -X POST http://localhost:2024/threads/{thread_id}/runs \
  -H "x-api-key: test_api_key" \
  -H "Content-Type: application/json" \
  -d '{
    "assistant_id": "profile_label_agent",
    "input": {}
  }'
```

注意：`input` 是空的，没有传递 `long_term_messages`！

## 🔍 预期结果

### 成功的标志

1. ✅ 所有 agents 能正常执行（无错误）
2. ✅ Agents 能读取到用户信息（姓名、职业、地址等）
3. ✅ 日志中显示 "Loaded N messages from main thread"

### 日志示例

```
INFO - Loaded 11 messages from main thread abc123 (prefer_main)
INFO - profile_label_node从long_term_messages获取到11条历史消息
```

## 🛠️ 调试

### 查看日志

启动服务器时会输出详细日志，关注：

```
[DEBUG] profile_label_node 接收到的 config: ...
[DEBUG] profile_label_node 接收到的 state keys: ...
INFO - Loaded X messages from main thread ...
```

### 常见问题

**Q: 提示 "No LangGraph client available"**

A: 检查环境变量是否设置：
```bash
export LANGGRAPH_API_URL=http://localhost:2024
export LANGGRAPH_API_KEY=test_api_key
```

**Q: Agents 没有读取到数据**

A: 检查：
1. 是否正确更新了主 agent 的 state
2. `thread_id` 是否一致
3. 装饰器是否正确应用

**Q: 连接超时**

A: 确认：
1. LangGraph Dev 服务器正在运行
2. 端口 2024 没有被占用

## 📊 测试矩阵

| Agent | 是否添加装饰器 | 测试状态 |
|-------|---------------|---------|
| `profile_label_agent` | ✅ | 待测试 |
| `profile_agent` | ✅ | 待测试 |
| `user_analysis_reports_agent` | ✅ | 待测试 |
| `sales_advice_agent` | ⏸️ | 可选 |

## 📝 测试清单

测试前确认：

- [ ] `.env` 文件已配置
- [ ] 依赖已安装 (`pip install -e .`)
- [ ] LangGraph CLI 已安装
- [ ] `utils/state_loader.py` 存在
- [ ] 装饰器已添加到 agent 节点

测试中：

- [ ] LangGraph Dev 服务器正常启动
- [ ] 能成功创建 thread
- [ ] 能成功更新 state
- [ ] 能调用 agents（空输入）

测试后：

- [ ] 查看日志，确认数据已自动加载
- [ ] 验证 agents 输出包含用户信息
- [ ] 无错误或警告

## 🎉 成功标准

如果以下条件都满足，说明功能正常：

1. ✅ 能成功调用 agents（input 为空或不包含 long_term_messages）
2. ✅ Agents 能读取到完整的用户补充信息
3. ✅ 日志显示自动加载成功
4. ✅ 无错误或异常

这证明了：
- **无需显式传递数据**
- **Agents 自动从主 thread 读取**
- **调用方代码无需修改**

完美！🎊
