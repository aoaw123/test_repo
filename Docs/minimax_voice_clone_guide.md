# Minimax 语音复刻功能使用指南

## 概述

本项目已集成 Minimax 语音复刻功能，可以为不同的AI助手人设配置独特的语音音色。系统支持通过人设配置接口自动进行语音复刻，并在对话中使用复刻的音色进行语音回复。

## 功能特性

- ✅ 支持通过公网URL自动上传语音文件到 Minimax
- ✅ 自动进行语音复刻并绑定到人设配置
- ✅ 在对话中根据助手ID自动选择对应的音色
- ✅ 支持多种情感语音合成（, happy, sad, angry等）
- ✅ 完全替代原有的 StepFun TTS 系统
- ✅ 返回准确的音频时长信息

## 环境配置

### 1. 设置 Minimax API Key

```bash
export MINIMAX_API_KEY=your_minimax_api_key
```

### 2. 人设配置字段

在人设配置中新增以下字段：

```json
{
  "voice_id": "custom_voice_id",           // 自定义音色ID
  "voice_file": "https://example.com/voice.mp3",  // 语音复刻源文件URL
  "tts_emotion": "",                // 语音情感（可选）
  "minimax_voice_file_id": "311030743851393"  // Minimax文件ID（自动生成）
}
```

## 使用流程

### 1. 更新人设配置并自动语音复刻

使用人设更新接口，包含 `voice_id` 和 `voice_file` 字段：

```bash
curl --location --request POST 'https://test-1bed77dd8e49563a9a13ba443f0cce46.us.langgraph.app/runs/wait' \
--header 'x-api-key: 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' \
--header 'Content-Type: application/json' \
--data-raw '{
  "assistant_id": "persona_config_agent",
  "input": {
    "config": {
      "configurable": {
        "assistant_id": "c111a611-ccdc-469f-99f9-24fcc0f5bc23",
        "agent_name": "郑帅",
        "voice_id": "qianyutest",
        "voice_file": "https://file.consumerclone.com/tenant-1958934142826160130/wechat/radio/1958934142826160130/1757485943487_speech_cd81dbde.mp3",
        "tts_emotion": ""
      }
    }
  }
}'
```

系统将自动：
1. 下载指定的语音文件
2. 上传到 Minimax 平台
3. 使用指定的 `voice_id` 进行语音复刻
4. 将生成的 `file_id` 保存到助手配置中

### 2. 对话中的语音回复

当用户在对话中触发语音回复需求时，系统会：
1. 根据 `assistant_id` 查找对应的人设配置
2. 获取该人设的 `voice_id` 和 `tts_emotion`
3. 使用 Minimax 进行语音合成
4. 返回包含音频URL和时长的响应

### 3. 响应格式

语音回复的响应格式：

```json
{
  "messages": [
    {
      "type": "text",
      "content": "语音来啦\n这么想听我声音呀\n是不是觉得我声音挺好听的"
    },
    {
      "type": "audio",
      "content": "https://minimax-algeng-chat-tts.oss-cn-wulanchabu.aliyuncs.com/audio/effect/05132b3e311bc0e9651e4ffeb591e096.mp3?Expires=1757759937&OSSAccessKeyId=LTAI5tGLnRTkBjLuYPjNcKQ8&Signature=blPTktfedp9l0bR1TXAXQY4gjMg%3D",
      "duration": 35856
    }
  ],
  "custom_audio_text": [""],
  "custom_status": {
    "invitation_status": 0,
    "invitation_time": null,
    "invitation_project": null
  },
  "token_usage": {
    "current_used": 10228,
    "total_used": 10228
  }
}
```

## 技术实现

### 核心函数

#### 1. `upload_voice_file_to_minimax(voice_file_url: str)`
- 下载公网语音文件到临时目录
- 上传到 Minimax 平台用于语音复刻
- 返回 Minimax 的 `file_id`

#### 2. `clone_voice_minimax(file_id: str, voice_id: str)`
- 使用 Minimax 快速复刻接口
- 创建自定义音色ID
- 返回复刻成功状态

#### 3. `synthesize_tts_minimax(text: str, voice_id: str, emotion: str = "", speed: int = 1)`
- 使用复刻的音色进行语音合成
- 支持多种情感设置
- 返回音频URL和时长信息

#### 4. `synthesize_audio_with_persona(text: str, state: AgentState)`
- 根据助手配置自动选择音色
- 智能获取 voice_id 和情感设置
- 统一的语音合成入口

### 配置层级

系统按以下优先级获取语音配置：

1. **助手配置** (`assistant_config`) - 最高优先级
2. **运行时配置** (`config_manager`) - 中等优先级  
3. **多助手配置管理器** (`multi_assistant_config_manager`) - 第三优先级
4. **默认配置** (`default_assistant.json`) - 兜底策略

当前面所有配置都没有找到 `voice_id` 时，系统会自动从 `default_assistant.json` 中读取默认的语音配置，确保所有助手都有语音回复能力。

### 错误处理

- 网络异常：自动重试和超时处理
- 文件处理：临时文件自动清理
- API错误：详细的错误日志和状态码输出
- 配置缺失：优雅降级，不影响文本回复

## 迁移说明

### 从 StepFun 迁移

原有的 StepFun TTS 相关代码已被完全移除：

- ❌ `synthesize_tts_stepfun()` - 已删除
- ❌ `_upload_bytes_public()` - 已删除  
- ❌ StepFun 相关配置字段 - 已简化
- ✅ 新增 Minimax 语音复刻功能

### 配置字段变更

**移除的字段：**
- `tts_model` (step-tts-vivid)
- `tts_voice` (huolinvsheng) 
- `tts_format` (mp3)
- `tts_speed` (1.0)
- `tts_pitch` (0.0)

**新增的字段：**
- `voice_id` - Minimax 自定义音色ID
- `voice_file` - 语音复刻源文件URL
- `minimax_voice_file_id` - Minimax 平台文件ID
- `tts_emotion` - 语音情感设置

## 故障排除

### 常见问题

1. **语音复刻失败**
   - 检查 `MINIMAX_API_KEY` 是否正确设置
   - 确认语音文件URL可以正常访问
   - 检查 `voice_id` 是否唯一且符合命名规范

2. **语音合成失败**
   - 确认语音复刻已成功完成
   - 检查助手配置中是否有 `voice_id`
   - 验证文本内容不为空
   - **兜底检查**: 确保 `default_assistant.json` 中有有效的 `voice_id`

3. **找不到 voice_id 配置**
   - 系统会按优先级查找：助手配置 → 运行时配置 → 多助手配置 → 默认配置
   - 确保 `default_assistant.json` 中配置了 `voice_id` 和 `minimax_voice_file_id`
   - 这样即使某个助手没有配置语音，也能使用默认音色

4. **配置更新失败**
   - 检查 `assistant_id` 是否有效
   - 确认字段格式符合验证规则
   - 查看详细的错误日志

### 调试信息

系统提供详细的调试日志：

```
[MINIMAX] 开始上传语音文件: https://example.com/voice.mp3
[MINIMAX] 语音文件已下载到临时文件: /tmp/tmpxxx.mp3
[MINIMAX] 文件上传响应状态: 200
[MINIMAX] 文件上传成功，file_id: 311425528164877
[MINIMAX] 开始语音复刻: file_id=311425528164877, voice_id=qianyutest
[MINIMAX] 语音复刻成功: voice_id=qianyutest
[TTS] 使用 Minimax 语音合成: voice_id=qianyutest, emotion=
[TTS] Minimax 合成成功: url=https://..., duration=35856ms
```

## API 参考

### Minimax 接口文档

- [语音文件上传](https://platform.minimaxi.com/document/voice_clone_upload_file?key=68adaef16fe587e3fbfe9aa5)
- [快速复刻接口](https://platform.minimaxi.com/document/voice_clone?key=68adaf2f6fe587e3fbfe9b89)
- [语音合成接口](https://platform.minimaxi.com/document/t2a_http?key=68ad78146fe587e3fbfe8e03)

### 错误代码

- `status_code: 0` - 成功
- `status_code: 2013` - 文件ID不存在
- 其他错误码请参考 Minimax 官方文档

## 示例配置

### 完整的助手配置示例

```json
{
  "agent_name": "小七",
  "agent_nickname": "小七", 
  "agent_gender": "女",
  "voice_id": "xiaoqi_voice",
  "voice_file": "https://example.com/xiaoqi_voice.mp3",
  "tts_emotion": "happy",
  "minimax_voice_file_id": "311030743851393",
  "model_provider": "openrouter",
  "model_name": "deepseek/deepseek-chat-v3.1"
}
```

这样配置后，该助手在语音回复时将使用 "xiaoqi_voice" 音色，并带有愉快的情感。