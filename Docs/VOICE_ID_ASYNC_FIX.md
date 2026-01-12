# Voice ID 异步加载修复文档

## 问题描述

当使用特定 `assistant_id` 请求语音合成时，系统使用了错误的 `voice_id`（全局配置中的 `qianyu_test`）而不是对应助手配置文件中的 `voice_id`（如 `maonuo_xiaowen`）。

### 根本原因

1. **异步环境阻塞检测**: 在异步环境中使用同步文件读取方法（`get_assistant_config()`），触发了阻塞检测机制，导致配置加载失败
2. **配置传递链断裂**: `state["assistant_config"]` 未正确设置，导致 TTS 函数回退到全局配置

### 错误日志示例
```
[TTS] assistant_config keys: None
[TTS] assistant_config为空或缺少voice_id，尝试从文件加载: e2e717c8-b068-4f04-9ddc-b303a3f9a55f
[MultiAssistantConfigManager] 检测到异步环境阻塞，跳过同步文件读取: .../e2e717c8-b068-4f04-9ddc-b303a3f9a55f.json
[TTS] 从文件重新加载配置: None
[TTS] 获取运行时配置: voice_id=qianyu_test  # 错误：使用了全局配置
```

## 修复方案

### 1. TTS 函数异步加载 (`nodes.py:112-123`)

**修改前**:
```python
assistant_config = multi_assistant_config_manager.get_assistant_config(assistant_id) or {}
```

**修改后**:
```python
# 使用异步方法加载配置，避免阻塞检测
assistant_config = await multi_assistant_config_manager.get_assistant_config_async(assistant_id) or {}
```

### 2. 状态更新节点异步加载 (`nodes.py:311-326`)

**修改前**:
```python
assistant_cfg = multi_assistant_config_manager.get_assistant_config(assistant_id) or {}
```

**修改后**:
```python
# 使用异步方法加载配置，避免阻塞检测
assistant_cfg = await multi_assistant_config_manager.get_assistant_config_async(assistant_id) or {}
```

### 3. 运行时配置异步加载 (`nodes.py:137-143`)

**修改前**:
```python
runtime_config = await asyncio.to_thread(config_manager.get_config)
```

**修改后**:
```python
# 使用异步方法获取配置，避免阻塞检测
runtime_config = await config_manager.get_config_async()
```

### 4. 默认配置异步加载 (`nodes.py:161-162`)

**修改前**:
```python
default_config = await asyncio.to_thread(multi_assistant_config_manager.get_assistant_config, temp_assistant_id)
```

**修改后**:
```python
# 使用异步方法而非to_thread包装同步方法
default_config = await multi_assistant_config_manager.get_assistant_config_async(temp_assistant_id)
```

### 5. 增强的回退逻辑 (`nodes.py:276-293`)

新增从 `state` 中恢复 `assistant_id` 和保留已有 `assistant_config` 的逻辑：

```python
# 新增回退逻辑：如果config无法提供assistant_id，尝试从state中获取
if not assistant_id:
    assistant_id = state.get("assistant_id")
    if assistant_id:
        print(f"[DEBUG] 从state中获取已存在的assistant_id: {assistant_id}")

# 如果state中已有配置，保持不变，避免覆盖
if "assistant_config" in state and state["assistant_config"]:
    print(f"[DEBUG] state中已存在assistant_config，保持不变")
```

## 修复效果

修复后的配置加载优先级：

1. **首选**: `state["assistant_config"]`（如果已设置且有 `voice_id`）
2. **从文件加载**: 使用 `assistant_id` 异步加载对应配置文件
3. **运行时配置**: 全局 `runtime_config.json`（仅作为最后兜底）
4. **默认配置**: `default_assistant.json`

所有加载路径均使用异步方法，避免触发异步环境阻塞检测。

## 预期日志（修复后）

```
[TTS] 开始语音合成，assistant_id: e2e717c8-b068-4f04-9ddc-b303a3f9a55f
[TTS] assistant_config keys: None
[TTS] assistant_config为空或缺少voice_id，尝试从文件加载: e2e717c8-b068-4f04-9ddc-b303a3f9a55f
[MultiAssistantConfigManager] 异步加载配置: .../e2e717c8-b068-4f04-9ddc-b303a3f9a55f.json, 24 个字段
[TTS] 从文件异步加载配置: ['agent_name', 'voice_id', ...]
[TTS] 从assistant_config获取 voice_id: maonuo_xiaowen  # 正确！
[TTS] 使用 Minimax 语音合成: voice_id=maonuo_xiaowen
```

## 相关文件

- `nodes.py`: 主要修复位置（TTS 函数 + 状态更新节点）
- `agents/persona_config/multi_assistant_config_manager.py`: 提供异步加载方法
- `agents/persona_config/config_manager.py`: 提供异步全局配置加载

## 注意事项

⚠️ **所有在异步环境中的配置加载都应使用异步方法**：
- 使用 `get_assistant_config_async()` 而非 `get_assistant_config()`
- 使用 `get_config_async()` 而非 `get_config()`
- 避免使用 `asyncio.to_thread()` 包装已有异步方法

## 测试建议

1. 使用特定 `assistant_id` 发起语音回复请求
2. 检查日志确认使用了正确的 `voice_id`
3. 验证 TTS 音频与配置的音色一致
