# 🔧 修复 ModuleNotFoundError 错误

## ❌ 错误信息

```
ModuleNotFoundError: No module named 'utils.state_loader'; 'utils' is not a package
```

## ✅ 已修复

### 1. 创建 `utils/__init__.py`

已创建 `utils/__init__.py` 文件，使 Python 能够识别 `utils` 为包。

### 2. 重新安装项目

**在项目根目录执行以下命令：**

```bash
cd /home/liuz747/extra/huanmu/MAS

# 激活虚拟环境
export PATH="$HOME/.local/bin:$PATH"
source .venv/bin/activate

# 重新安装项目（以编辑模式）
pip install -e .
```

这会确保 Python 能够找到 `utils` 模块。

### 3. 验证修复

安装完成后，测试导入：

```bash
python -c "from utils.state_loader import auto_load_main_thread_state; print('✓ 导入成功')"
```

如果看到 `✓ 导入成功`，说明修复成功。

### 4. 重新启动 LangGraph Dev

```bash
# 停止当前的服务器（Ctrl+C）

# 重新启动
langgraph dev
```

## 🎯 完整修复步骤

复制粘贴以下命令：

```bash
# 1. 进入项目目录
cd /home/liuz747/extra/huanmu/MAS

# 2. 设置环境
export PATH="$HOME/.local/bin:$PATH"
source .venv/bin/activate

# 3. 重新安装项目
pip install -e .

# 4. 验证修复
python -c "from utils.state_loader import auto_load_main_thread_state; print('✓ 导入成功')"

# 5. 启动服务器
langgraph dev
```

## 📋 原因分析

### 为什么会出现这个错误？

1. **缺少 `__init__.py`**：Python 需要 `__init__.py` 文件来识别目录为包
2. **项目未安装**：需要运行 `pip install -e .` 将项目添加到 Python 路径

### 什么是 `__init__.py`？

- Python 包的标识文件
- 使目录可以被 `import`
- 可以包含包级别的初始化代码

### 什么是 `pip install -e .`？

- `-e` = editable mode（可编辑模式）
- 将当前目录作为包安装
- 修改代码后无需重新安装
- `.` = 当前目录

## ✅ 修复后应该看到

启动 `langgraph dev` 时，应该正常启动，不再报错：

```
Starting LangGraph API server...
Ready!
- API: http://localhost:2024
- Docs: http://localhost:2024/docs
- LangGraph Studio Web UI: http://localhost:2024
```

## 🔍 其他可能的问题

如果仍然有错误，检查：

1. **虚拟环境是否激活**：
   ```bash
   which python  # 应该显示 .venv/bin/python
   ```

2. **项目是否正确安装**：
   ```bash
   pip list | grep -i mas  # 查看项目是否在列表中
   ```

3. **Python 版本是否正确**：
   ```bash
   python --version  # 应该是 3.10+
   ```

## 💡 预防措施

为了避免类似问题，确保：

- ✅ 所有目录都有 `__init__.py`（如果要作为包导入）
- ✅ 项目在虚拟环境中正确安装（`pip install -e .`）
- ✅ 使用相对导入时路径正确

## 🎊 修复完成

按照上述步骤操作后，错误应该解决了！
