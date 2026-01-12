# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

MAS (Multi-Agent System) is a sophisticated conversational AI system for sales scenarios, built with LangGraph. It simulates a beauty consultant persona through multi-stage dialogue strategies, emotional state tracking, and dynamic response generation.

**Core Capabilities:**
- Multi-stage sales dialogue workflows with emotional intelligence
- Parallel response generation with evaluation-based selection
- Hot-reloadable persona configurations per assistant
- Event system for proactive engagement (customer follow-ups, appointment reminders)
- Multi-modal support (voice transcription, image analysis, video processing)
- RAG and web search integration for external information

## Architecture

### Graph System

The system uses LangGraph's StateGraph pattern with multiple specialized graphs:

**Main Conversation Graph** (`app.py:get_graph`):
- Entry point with hot-config loading per `assistant_id`
- Workflow: `update_state_memory` → `multi_subgraph_parallel` → `send_or_response`
- No checkpointer (rebuilds on each request for config freshness)

**Specialized Graphs** (in `langgraph.json`):
- `agent`: Main dialogue agent (default)
- `context_update_agent`, `context_append_agent`: Memory injection workflows
- `wechat_moment_agent`, `friend_post_comment_agent`: Social media analysis
- `user_analysis_reports_agent`, `profile_label_agent`: Customer profiling
- `sales_advice_agent`: Sales strategy suggestions
- `persona_config_agent`, `persona_view_agent`: Runtime config management
- `chat_marketing_agent`: Marketing assistant

### State Management

**AgentState** (`states.py`): Central state container with:
- `messages`: Raw user input messages
- `processed_messages`: Text-converted messages (audio/image → text)
- `long_term_messages`: Persistent conversation history
- `emotional_state`: 7-dimension emotional tracking (security, familiarity, comfort, intimacy, gain, recognition, trust)
- `customer_intent_level`: "low" | "medium" | "high" | "fake_high"
- `candidate_actions`: List of potential response strategies
- `event_instance`: Current event trigger (if any)
- `audio_reply`: Whether to generate TTS response
- `selected_image`: Image selection result

**Configuration** (`Configurations.py`): Hot-reloadable persona settings
- Agent identity: `agent_name`, `agent_gender`, `agent_age`, `agent_personality`
- Business context: `company_name`, `service_price`, `company_address`
- Models: `model_provider`, `model_name`, `generation_model`, `evaluation_model`, etc.
- TTS: `tts_enabled`, `voice_id`, `tts_emotion`, `speed`
- Base prompt: `base_context_prompt` (injected into all prompts)

### Multi-Assistant Configuration

**Config Manager** (`agents/persona_config/multi_assistant_config_manager.py`):
- Per-assistant config storage in `assistants_config/<assistant_id>.json`
- Automatic fallback to `default_assistant.json` when assistant config doesn't exist
- Config updates via `persona_config_agent` graph (validates against `Configuration` schema)
- `app.py` loads assistant config via `assistant_id` from runtime config

**Config Loading Flow**:
1. Request specifies `assistant_id` (or defaults to "default")
2. `multi_assistant_config_manager.get_assistant_config(assistant_id)` loads config
3. Missing fields auto-merge with `default_assistant.json`
4. Config injected into `state.assistant_config` by `update_state_memory_node`
5. All nodes read from `state.assistant_config` for consistency

**CRITICAL**: Never use global config or runtime_config.json. All configuration must flow through `assistant_id` → `assistants_config/<assistant_id>.json` → `default_assistant.json` (fallback).

### Node Execution Flow

**Main Workflow Nodes** (`nodes.py`):

1. **update_state_memory_node**:
   - Preprocesses user input (audio → text, image → description, video → frames)
   - Extracts voice emotion metadata
   - Manages conversation memory (`long_term_messages`)

2. **multi_subgraph_parallel_node**:
   - Runs 3 parallel subgraphs:
     - **Subgraph 1**: Optional tool invocation (`outside_info_aegnt.py` - RAG, web search)
     - **Subgraph 2**: Emotion analysis + response generation (`AgentTools.py`)
     - **Subgraph 3**: Event detection & scheduling (currently `DISABLE_EVENT_SYSTEM = True`)
   - Emotion subgraph: `user_emotion_analysis_workflow` → `generate_and_evaluate_node` → `self_verification_node`

3. **send_or_response_node**:
   - Decides whether to send response to user
   - Generates TTS audio if `audio_reply=True`
   - Formats final output (`AgentOutput` dataclass)

**Response Generation** (`AgentTools.py`):
- `generate_and_evaluate_node`: Parallel generation using ThreadPoolExecutor
  - Loads candidate actions from meta design
  - Generates multiple responses via different conversation blocks
  - Evaluates each response with independent evaluation model
  - Returns scored responses
- `self_verification_node`: Selects best response from scored candidates

### Conversation Blocks

**Block System** (`blocks/`):
- `base.py`: `BaseBlock` interface for all conversation modules
- `conversation_blocks.py`: Concrete implementations (referenced in legacy code, check if still exists)
- Block registry pattern: `create_block(block_name, sampler, model_name)`

**Common Blocks** (from legacy patterns):
- `greeting`, `rapport_building`, `needs_analysis`, `value_display`
- `pain_point_test`, `value_pitch`, `active_close`, `reverse_probe`, `stress_response`

### Prompt Management

**Prompt Loading** (`prompts/loader.py`):
- `base_context.txt` or `base_context_prompt` from config auto-injected
- Per-block prompts: `prompts/<block_name>.txt`
- Template variables: `{message_history}`, `{agent_name}`, `{company_name}`, etc.
- All prompts require JSON output format: `{"response": "..."}`

### LLM Integration

**Model Factory** (`llm.py`):
- `create_llm(model_provider, model_name, **kwargs)`:
  - `openai`: Uses `ChatOpenAI`
  - `openrouter`: Uses `ChatOpenRouter` with `OPENROUTER_API_KEY`
- Supports multiple model roles in `Configuration`:
  - `generation_model`: Main response generation
  - `evaluation_model`: Response scoring
  - `intent_model`, `planning_model`, `decision_model`, `verification_model`
  - `vision_model`: Multi-modal image understanding
  - `whisper_model`: Audio transcription

## Development Commands

### Environment Setup
```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows

# Install dependencies
pip install -e .
```

### Running Tests
```bash
# No unified test suite found in repo
# Tests likely run via LangGraph Studio/Cloud deployment
```

### Local Development
```bash
# Set API keys (choose based on model_provider)
export OPENAI_API_KEY=sk-...
export OPENROUTER_API_KEY=sk-or-...

# Optional: LangSmith tracing
export LANGSMITH_API_KEY=...
export LANGCHAIN_TRACING_V2=true
export LANGSMITH_PROJECT=mas-agents

# Run via LangGraph Studio (recommended)
# Or use langgraph-cli:
langgraph dev
```

### Deployment
```bash
# LangGraph Cloud deployment
# 1. Ensure langgraph.json is up-to-date
# 2. Push to GitHub
# 3. Deploy via LangSmith UI: https://smith.langchain.com/
# 4. Set environment variables in deployment panel
```

## Key Implementation Notes

### Adding New Conversation Blocks

1. Define block class (check existing structure first - legacy patterns may differ)
2. Register in block registry
3. Create prompt template in `prompts/<block_name>.txt`
4. Ensure JSON output: `{"response": "...", "confidence": 0.8}`

### Modifying Persona Configuration

**Preferred Method**: Update via `persona_config_agent` graph
```python
# Via API call to persona_config_agent
{
  "config": {
    "configurable": {
      "assistant_id": "test_assistant",
      "agent_name": "小文",
      "base_context_prompt": "你是一个专业的美容顾问...",
      # ... other Configuration fields
    }
  }
}
```

**Direct File Method**: Edit `agents/persona_config/assistants_config/<assistant_id>.json`

### Event System (Currently Disabled)

Set `DISABLE_EVENT_SYSTEM = False` in `nodes.py` to enable:
- Event types: `opening_greeting`, `customer_followup`, `appointment_reminder`, `pending_activation`, `connection_attempt`
- Event prompts: `prompts/prompts_event.py`
- Event logic: `nodes.py` event subgraph

### Multi-modal Processing

**Audio** (`utils.py:transcribe_audio_urls_with_emotion`):
- Downloads audio from URL
- Transcribes via Whisper API
- Extracts emotion metadata (if supported by provider)

**Images** (`utils.py:describe_image_urls`):
- Uses `vision_model` from config
- Returns text descriptions injected into conversation

**Video** (`utils.py:describe_video_urls`):
- Extracts frames via OpenCV/moviepy
- Processes frames as images

### TTS Integration

**Minimax TTS** (`utils.py:synthesize_tts_minimax`):
- Requires `voice_id` in assistant config
- Optional: `tts_emotion`, `speed` parameters
- Returns public audio URL + duration (ms)

### RAG System

**Milvus Integration** (`rag/`):
- `embedding.py`: Embedding model wrapper
- `milvus_wrapper.py`: Vector database operations
- Tool: `tools/web_search.py` (if RAG not sufficient)

## Runtime Configuration System

**Architecture**: Single-source configuration with per-assistant isolation

**Config Flow**:
```
Request with assistant_id
    ↓
multi_assistant_config_manager.get_assistant_config(assistant_id)
    ↓
Load assistants_config/<assistant_id>.json
    ↓
Missing fields? → Auto-merge with default_assistant.json
    ↓
Inject into state.assistant_config
    ↓
All nodes read from state.assistant_config
```

**Critical Rules**:
- Main graph rebuilds on every request to load latest config
- `app.py:create_graph()` → loads `hot_config` from `multi_assistant_config_manager`
- No checkpointer in main workflow to ensure config freshness
- ALL nodes must read config from `state.assistant_config`, never from external files
- Missing `assistant_id`? Default to "default" (loads `default_assistant.json`)

**Config Priority**:
1. `assistants_config/<assistant_id>.json` (highest priority)
2. `default_assistant.json` (auto-fallback for missing fields)
3. `Configuration` class defaults (Pydantic defaults)

**Modifying Config**:
- **Preferred**: Call `persona_config_agent` graph with new config values
- **Direct**: Edit `assistants_config/<assistant_id>.json` (requires restart)
- **Never**: Create global config files or use runtime_config.json (removed)

## Code Style & Safety

- Follow PEP 8; use type annotations for public APIs
- Early return pattern; max nesting depth ≤ 3
- Minimal diffs: avoid reformatting unrelated code
- Never commit secrets (`.env`, API keys); respect `.gitignore`
- Concurrency: ThreadPoolExecutor with `max_workers ≤ 3` (in `AgentTools.py`)
- JSON parsing: Always use robust parsing with fallbacks (`json_parser_utils.py`)
- Compliance: Prompts forbid exaggerated medical claims (see `base_context_prompt`)

## Important Constraints

**From .cursorrules**:
- Prompt modifications must match output format expectations (JSON with `{"response": "..."}`)
- When changing event timing/frequency, sync prompt + parsing logic
- Base context changes: Edit `base_context_prompt` in config, NOT `prompts/base_context.txt` (config takes precedence)
- Tool additions: Use `@tool` decorator, return text, results injected as `SystemMessage`
- Never modify `AgentState` fields without checking all consumers in `nodes.py`

## Troubleshooting

**Model Call Failures**: Check API key env vars match `model_provider` setting
**Prompt Load Failures**: Ensure `prompts/<block_name>.txt` exists
**JSON Parse Errors**: Check model's `response_format` param; add fallback in robust_json_parse
**Config Not Updating**: Verify `assistant_id` in request matches filename in `assistants_config/`
**TTS Failures**: Confirm `voice_id` is set in assistant config and Minimax API key is valid

## Git Modified Files (Current Session)

Based on git status:
- `AgentTools.py`: Modified (response generation logic)
- `nodes.py`: Modified (node execution flow)
- `scripts/async_config.json`: Modified (async config settings)
