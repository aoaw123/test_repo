# 模型配置完整指南

本文档说明MAS系统中所有模型配置字段的用途、配置位置和优先级。

## 📋 配置优先级

```
assistants_config/<assistant_id>.json  (最高优先级)
    ↓ (字段缺失时)
assistants_config/default_assistant.json  (中等优先级)
    ↓ (字段缺失时)
Configurations.py 类默认值  (最低优先级，兜底)
```

## 🎯 所有模型配置字段

### 1. 基础配置
| 字段名 | 类型 | 默认值 (兜底) | 说明 |
|--------|------|---------------|------|
| `model_provider` | string | `"openrouter"` | 模型提供商：`openrouter` 或 `openai` |
| `model_name` | string | `"deepseek/deepseek-chat-v3.1"` | 基础模型名称（当其他模型字段缺失时的兜底） |
| `agent_temperature` | float | `0.6` | 模型温度参数（0.0-1.0） |

### 2. 核心对话模型

| 字段名 | 调用位置 | 默认值 (兜底) | 说明 |
|--------|---------|---------------|------|
| `generation_model` | `AgentTools.py:187` | `deepseek/deepseek-chat-v3.1` | **核心对话响应生成**（并行生成3个候选回复） |
| `evaluation_model` | `blocks/state_evaluator.py:73` | `deepseek/deepseek-chat-v3.1` | **用户情感状态和意向评估** |
| `intent_model` | `blocks/intent_analyzer.py:46` | `deepseek/deepseek-chat-v3.1` | **用户行为意图识别**（预约、咨询、表达顾虑等） |
| `planning_model` | `outside_info_aegnt.py:49` | `deepseek/deepseek-chat-v3.1` | **工具调用决策规划**（是否需要搜索） |
| `decision_model` | `nodes.py:1972, 2139` | `deepseek/deepseek-chat-v3.1` | **事件生成和调度决策** |
| `verification_model` | `AgentTools.py:459` | `deepseek/deepseek-chat-v3.1` | **响应质量评估和验证**（对生成的回复评分） |

### 3. 细微功能模型

| 字段名 | 调用位置 | 默认值 (兜底) | 说明 |
|--------|---------|---------------|------|
| `audio_detection_model` | `nodes.py:1045` | `deepseek/deepseek-chat-v3.1` | **语音回复需求判断**（判断用户是否需要语音回复） |
| `material_detection_model` | `utils.py:2758` | `deepseek/deepseek-chat-v3.1` | **附件请求检测**（判断是否需要发送图片/视频/附件） |
| `video_frame_model` | `utils.py:1348, 1910` | `o4-mini` | **视频关键帧分析**（支持AIHubMix服务） |

### 4. 多模态模型

| 字段名 | 调用位置 | 默认值 (兜底) | 说明 |
|--------|---------|---------------|------|
| `vision_model` | `utils.py:435` | `z-ai/glm-4.5v` | **图片和视频理解**的视觉模型 |
| `whisper_model` | `utils.py:538` | `whisper-1` | **音频转文字**的语音识别模型 |

### 5. 向量和嵌入模型

| 字段名 | 调用位置 | 默认值 (兜底) | 说明 |
|--------|---------|---------------|------|
| `embedding_model` | `rag/embedding.py:38` | `text-embedding-v4` | **文本向量化**嵌入模型 |
| `embedding_dimension` | `rag/embedding.py` | `768` | 嵌入向量维度 |

### 6. 用户分析类模型

| 字段名 | 调用位置 | 默认值 (兜底) | 说明 |
|--------|---------|---------------|------|
| `analysis_model` | `agents/analysis_report/user_analysis_reports.py:1507` | `deepseek/deepseek-chat-v3.1` | **用户分析报告生成** |
| `profile_analysis_model` | `agents/user_profile/label_agent_v2.py:477` | `deepseek/deepseek-chat-v3.1` | **用户画像分析** |
| `profile_label_model` | `agents/user_profile/label_agent_v2.py:530` | `deepseek/deepseek-chat-v3.1` | **用户画像标签生成** |
| `sales_model` | `agents/sales_advice/agent.py:89` | `deepseek/deepseek-chat-v3.1` | **销售策略建议生成** |

### 6. TTS语音配置

| 字段名 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `tts_enabled` | boolean | `false` | 是否启用语音回复 |
| `tts_provider` | string | `"minimax"` | TTS提供商 |
| `voice_id` | string | `null` | Minimax 自定义音色ID |
| `minimax_voice_file_id` | string | `null` | Minimax 文件ID（用于语音复刻） |
| `tts_emotion` | string | `""` | 语音情感（如 happy, sad, angry） |
| `speed` | float | `1.0` | 语音语速（0.5-2.0） |

## 📝 配置文件示例

### `assistants_config/<assistant_id>.json`
```json
{
  "agent_name": "小美",
  "model_provider": "openrouter",
  "model_name": "deepseek/deepseek-chat-v3.1",

  "generation_model": "anthropic/claude-3.5-sonnet",
  "evaluation_model": "google/gemini-2.5-flash-preview-09-2025",
  "intent_model": "google/gemini-2.5-flash-preview-09-2025",
  "planning_model": "google/gemini-2.5-flash-preview-09-2025",
  "decision_model": "google/gemini-2.5-flash-preview-09-2025",
  "verification_model": "google/gemini-2.5-flash-preview-09-2025",

  "audio_detection_model": "google/gemini-2.5-flash-preview-09-2025",
  "material_detection_model": "google/gemini-2.5-flash-preview-09-2025",
  "video_frame_model": "o4-mini",

  "vision_model": "z-ai/glm-4.5v",
  "whisper_model": "whisper-1",

  "tts_enabled": false,
  "voice_id": "no_voice"
}
```

## 🔧 如何修改配置

### 方法1：修改个人assistant配置（推荐）
编辑 `agents/persona_config/assistants_config/<your_assistant_id>.json`

### 方法2：修改默认配置
编辑 `agents/persona_config/assistants_config/default_assistant.json`

### 方法3：修改兜底配置
编辑 `Configurations.py`（仅作为最后的安全兜底）

## ⚠️ 重要说明

1. **无需配置所有字段**：只需配置你想自定义的模型，未配置的字段会自动从上一级读取。

2. **配置生效时机**：每次请求时重新加载配置，修改后立即生效（无需重启）。

3. **模型名称格式**：
   - OpenRouter模型：`provider/model-name`（如 `anthropic/claude-3.5-sonnet`）
   - OpenAI模型：需要加前缀 `openai/`（如 `openai/gpt-4o`）

4. **成本优化建议**：
   - 核心生成模型（`generation_model`）使用高质量模型（如Claude/GPT-4）
   - 评估类模型（`evaluation_model`, `intent_model`等）可使用快速便宜的模型（如Gemini Flash/DeepSeek）

5. **并行调用**：响应生成阶段会为每个`candidate_action`调用1次生成+1次评估，通常3个action = 6次模型调用。

## 🐛 常见问题

### Q: 修改了配置但没有生效？
A: 检查配置文件的JSON格式是否正确，确保`assistant_id`匹配。

### Q: 报错"模型不存在"？
A: 检查模型名称是否正确，OpenRouter模型需要`provider/model-name`格式。

### Q: 如何查看当前使用的模型？
A: 查看日志输出，所有模型调用都会打印`[LLM] request -> provider: xxx, model: xxx`。

### Q: 某个模型特别慢怎么办？
A: 在配置中将该字段改为更快的模型（如`google/gemini-2.5-flash-preview-09-2025`或`deepseek/deepseek-chat-v3.1`）。

## 📊 完整模型调用流程图

```
用户消息
    ↓
[预处理] 语音转文字 (whisper_model)
    ↓
[预处理] 图片/视频描述 (vision_model / video_frame_model)
    ↓
[判断1] 是否需要语音回复 (audio_detection_model)
    ↓
[判断2] 是否需要发送附件 (material_detection_model)
    ↓
[1] 工具规划 (planning_model) - 判断是否搜索
    ↓
[2] 状态评估 (evaluation_model) - 分析情感
    ↓
[3] 意图分析 (intent_model) - 识别行为意图
    ↓
[4] 响应生成 (generation_model x3) - 生成3个候选回复
    ↓
[5] 响应评估 (verification_model x3) - 对每个回复评分
    ↓
[6] 选择最佳回复
    ↓
[可选] 语音合成 (TTS)
    ↓
AI回复
```

## 📈 完整模型字段总结

**共17个模型配置字段：**

1. **核心对话模型** (6个)：generation, evaluation, intent, planning, decision, verification
2. **细微功能模型** (3个)：audio_detection, material_detection, video_frame
3. **多模态模型** (2个)：vision, whisper
4. **向量模型** (1个)：embedding
5. **用户分析模型** (4个)：analysis, profile_analysis, profile_label, sales
6. **基础配置** (1个)：model_name (兜底)

## 📚 相关文档

- [CLAUDE.md](./CLAUDE.md) - 项目整体架构说明
- [agents/persona_config/](./agents/persona_config/) - 配置管理代码
- [Configurations.py](./Configurations.py) - 配置类定义
