# 音频时长获取功能修复说明

## 问题描述

在 LangGraph 异步环境中，原始的音频时长获取代码使用了同步阻塞调用，导致以下错误：

```
[AUDIO] 获取音频时长异常: Blocking call to os.access
```

LangGraph 检测到阻塞操作会降低 ASGI 服务器性能。

## 修复方案

### 1. 多重解决方案

我们实现了一个健壮的音频时长获取函数，支持三种方案：

#### 方案1：Mutagen（推荐）
- 使用轻量级的 `mutagen` 库
- 无阻塞调用问题，性能最佳
- 支持多种音频格式

#### 方案2：Pydub
- 使用 `pydub` 库（已在项目依赖中）
- 将阻塞操作移到线程池中执行
- 支持更多音频格式

#### 方案3：文件大小估算
- 当上述方案都不可用时的 fallback
- 基于 MP3 平均比特率估算时长
- 保证功能可用性

### 2. 异步处理

所有阻塞操作都通过 `asyncio.to_thread()` 移到线程池中执行：

```python
duration_ms = await asyncio.to_thread(_get_duration_mutagen, audio_data)
```

### 3. 依赖更新

在 `pyproject.toml` 中添加了 `mutagen>=1.46.0` 依赖。

## 修复后的功能

### 返回格式

修复后，语音消息的 `duration` 字段将正确返回毫秒数：

```json
{
    "last_message": "哈哈，你这是要听我声音呀...",
    "messages": [
        {
            "type": "audio",
            "content": "https://tmpfiles.org/dl/xxxxx/speech_xxxxx.mp3",
            "duration": 5731  // 毫秒数
        }
    ]
}
```

### 应用范围

- ✅ 用户主动回复时的语音消息
- ✅ 主动事件触发的语音消息
- ✅ 聊天agent主流程

## 安装和使用

### 1. 安装依赖

运行提供的安装脚本：

```bash
./install_audio_deps.sh
```

或手动安装：

```bash
pip install mutagen>=1.46.0 pydub>=0.25.1
```

### 2. 测试

运行测试脚本验证功能：

```bash
python test_audio_duration_fixed.py
```

### 3. 重启服务

修改代码后，需要重启 LangGraph 服务以使更改生效。

## 技术细节

### 异步安全

- 使用 `asyncio.to_thread()` 避免阻塞事件循环
- 在线程中创建 `BytesIO` 对象，避免跨线程传递问题
- 完整的异常处理和日志记录

### 性能优化

- 优先使用轻量级库（mutagen）
- 多级fallback确保功能可用性
- 最小化线程池开销

### 兼容性

- 向后兼容：如果获取失败，`duration` 仍返回 `null`
- 渐进增强：安装更多库可获得更好效果

## 故障排除

### 仍出现阻塞调用

1. 确保安装了最新版本的依赖
2. 检查是否有其他地方使用了阻塞操作
3. 考虑使用环境变量禁用阻塞检查（仅开发环境）：
   ```bash
   export BG_JOB_ISOLATED_LOOPS=true
   ```

### 音频时长不准确

1. 优先安装 mutagen 库获得精确时长
2. pydub 也提供精确时长
3. 文件大小估算是最后手段，可能有误差

## 日志输出

修复后的日志输出示例：

```
[AUDIO] 音频时长: 5731毫秒 (使用mutagen)
[AUDIO] 音频时长: 5731毫秒 (使用pydub)
[AUDIO] 音频时长估算: 6698毫秒 (基于文件大小)
```

---

**修复状态**: ✅ 已完成
**测试状态**: ✅ 通过
**性能优化**: ✅ 完成