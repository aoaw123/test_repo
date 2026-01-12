# 🚀 立即开始测试

## ✅ 环境已就绪

- ✅ LangGraph CLI 版本: 0.3.6
- ✅ 项目路径: `/home/liuz747/extra/huanmu/MAS`
- ✅ Python 虚拟环境: `.venv`

## 🎯 快速测试步骤

### 环境准备

```bash
# 设置 PATH（确保能找到 langgraph CLI）
export PATH="$HOME/.local/bin:$PATH"

# 激活虚拟环境
cd /home/liuz747/extra/huanmu/MAS
source .venv/bin/activate
```

### 方式 1：一键测试（推荐）

```bash
# 在项目根目录下执行（脚本会自动设置环境）
cd /home/liuz747/extra/huanmu/MAS

# 启动 LangGraph Dev 服务器
bash scripts/test_local_dev.sh
```

服务器将在 http://localhost:2024 运行。

### 方式 2：手动测试

#### Step 1: 启动开发服务器

```bash
cd /home/liuz747/extra/huanmu/MAS

# 设置 PATH
export PATH="$HOME/.local/bin:$PATH"

# 激活虚拟环境
source .venv/bin/activate

# 设置本地环境变量
export LANGGRAPH_API_URL="http://localhost:2024"
export LANGGRAPH_API_KEY="test_api_key"

# 启动服务器
langgraph dev
```

服务器启动后，你会看到：

```
Starting LangGraph API server...
Ready!
- API: http://localhost:2024
- Docs: http://localhost:2024/docs
- LangGraph Studio Web UI: http://localhost:2024
```

#### Step 2: 在新终端窗口运行测试

**打开新的终端窗口**，然后：

```bash
cd /home/liuz747/extra/huanmu/MAS
source .venv/bin/activate

# 运行自动化测试
python scripts/test_local_api.py
```

## 📊 预期测试输出

如果一切正常，你会看到：

```
================================================================
LangGraph Dev 本地测试
================================================================

1. 检查环境变量
✓ LANGGRAPH_API_URL: http://localhost:2024
✓ LANGGRAPH_API_KEY: test_api_k...

============================================================
1. 创建新的 Thread
============================================================
✓ 成功创建 thread: abc123...

============================================================
2. 更新主 Agent 的 Thread State
============================================================
✓ 成功更新 thread state
  添加了 11 条用户信息

============================================================
3. 验证主 Agent State
============================================================
✓ 主 agent 有 11 条消息

============================================================
4. 测试各个 Agents（无需传递数据）
============================================================

============================================================
测试 profile_label_agent
============================================================
发送请求:
  Input: {}...
✓ 请求成功，run_id: xxx
  等待执行完成............ 完成！（用时 3s）

============================================================
测试 user_analysis_reports_agent
============================================================
✓ 请求成功
...

============================================================
测试完成！
============================================================

关键点：
✓ 所有 agents 调用时都没有传递 long_term_messages
✓ 但 agents 内部通过装饰器自动加载了主 agent 的数据
✓ 这验证了自动状态加载功能正常工作
```

## 🔍 验证要点

### 1. 查看服务器日志

在运行 `langgraph dev` 的终端窗口，你会看到类似的日志：

```
INFO - Loaded 11 messages from main thread abc123 (prefer_main)
INFO - profile_label_node从long_term_messages获取到11条历史消息
```

这证明装饰器正在工作！

### 2. 检查 API 响应

agents 的响应中应该包含用户信息，例如：

```json
{
  "user_profile_label": {
    "occupation": "教师",
    "age": "25-30岁",
    "region": "江西",
    ...
  }
}
```

### 3. 无错误日志

不应该看到这些错误：

- ❌ "缺少会话线程ID"
- ❌ "当前会话暂无历史聊天记录"
- ❌ "Failed to load long_term_messages"

## 🎨 可视化测试（LangGraph Studio）

访问 http://localhost:2024 使用 LangGraph Studio UI：

1. 选择一个 agent（如 `profile_label_agent`）
2. 创建新的 thread
3. 在 "Input" 中输入空对象 `{}`
4. 点击 "Run"
5. 查看输出和日志

## 🐛 常见问题排查

### 问题 1: 端口已被占用

```
Error: Address already in use
```

**解决**：
```bash
# 查找占用端口的进程
lsof -ti:2024 | xargs kill -9

# 或使用其他端口
langgraph dev --port 2025
```

### 问题 2: 模块导入错误

```
ModuleNotFoundError: No module named 'utils.state_loader'
```

**解决**：
```bash
# 确保在项目根目录
cd /home/liuz747/extra/huanmu/MAS

# 重新安装项目
pip install -e .
```

### 问题 3: 装饰器没有生效

**检查**：
1. 环境变量是否设置
2. import 语句是否正确
3. 装饰器是否在函数定义之前

### 问题 4: API Key 错误

```
ERROR - Failed to load long_term_messages: Unauthorized
```

**解决**：
```bash
# 本地测试使用测试密钥
export LANGGRAPH_API_KEY="test_api_key"
```

## 📝 测试检查清单

测试前：
- [ ] LangGraph CLI 已安装
- [ ] 虚拟环境已激活
- [ ] 环境变量已设置
- [ ] 在项目根目录

测试中：
- [ ] LangGraph Dev 服务器成功启动
- [ ] 能访问 http://localhost:2024/docs
- [ ] 测试脚本正常运行

测试后：
- [ ] 查看服务器日志，确认自动加载成功
- [ ] 验证 agents 输出包含用户信息
- [ ] 无错误或警告

## 🎯 成功标准

如果看到以下内容，说明功能完全正常：

1. ✅ 测试脚本顺利完成
2. ✅ 服务器日志显示 "Loaded N messages from main thread"
3. ✅ Agents 返回的数据包含用户信息（姓名、职业、地址等）
4. ✅ 调用时没有传递 `long_term_messages`，但 agents 仍能访问数据

## 🎊 下一步

测试通过后，你可以：

1. 部署到 LangGraph Cloud
2. 为其他 agents 添加装饰器
3. 移除旧的显式传递代码（如果有）

完美！🚀
