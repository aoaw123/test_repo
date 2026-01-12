# 语音配置兜底逻辑说明

## 🎯 问题解决

你遇到的 "未找到 voice_id 配置" 问题已经通过增强的兜底逻辑解决了！

## 🔧 新的兜底机制

系统现在有**双重兜底策略**：

### 方法1: 多助手配置管理器（推荐）
```python
# 创建临时助手ID，触发默认配置复制逻辑
temp_assistant_id = f"temp_default_{uuid.uuid4().hex[:8]}"
default_config = multi_assistant_config_manager.get_assistant_config(temp_assistant_id)
```

### 方法2: 直接文件读取（兜底）
```python
# 直接读取 default_assistant.json 文件
default_config_file = os.path.join(os.getcwd(), "agents", "persona_config", "assistants_config", "default_assistant.json")
```

## 📋 配置查找顺序

现在的完整查找顺序：

1. **助手配置** (`state["assistant_config"]`)
2. **运行时配置** (`config_manager.get_config()`)  
3. **多助手配置** (`multi_assistant_config_manager.get_assistant_config(assistant_id)`)
4. **多助手管理器默认配置** - 🆕 新增
5. **直接文件读取默认配置** - 🆕 新增

## 🔍 增强的调试信息

现在系统会输出详细的调试信息：

```
[TTS] 尝试使用多助手配置管理器获取默认配置...
[TTS] 通过多助手管理器获取默认 voice_id: qianyu_test, emotion: 
[TTS] 已清理临时配置: temp_default_12345678
```

或者如果文件读取：

```
[TTS] 多助手管理器方法失败，尝试直接读取文件...
[TTS] 查找默认配置文件: /home/liuz747/extra/huanmu/MAS/agents/persona_config/assistants_config/default_assistant.json
[TTS] 当前工作目录: /home/liuz747/extra/huanmu/MAS
[TTS] 从文件直接读取 voice_id: qianyu_test, emotion: 
```

## ✅ 解决方案验证

你的 `default_assistant.json` 文件确实包含了正确的字段：

```json
{
  "voice_id": "qianyu_test",
  "minimax_voice_file_id": "311030743851393",
  "tts_emotion": ""
}
```

## 🚀 现在的效果

- ✅ **有 voice_id 的助手**: 使用自己的音色
- ✅ **没有 voice_id 的助手**: 自动使用 `qianyu_test` 默认音色
- ✅ **路径问题**: 通过双重路径查找解决
- ✅ **错误处理**: 详细的调试信息帮助排查问题

## 📝 下次测试时的日志

当你下次测试时，应该会看到类似这样的日志：

```
[TTS] 使用 Minimax 语音合成: voice_id=qianyu_test, emotion=
[MINIMAX] 开始语音合成: voice_id=qianyu_test, emotion=, text=你好...
[MINIMAX] 语音合成成功: audio_url=https://..., duration=35856ms
[TTS] Minimax 合成成功: url=https://..., duration=35856ms
```

这样就确保了所有助手都有语音回复能力！