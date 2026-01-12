from langchain_core.messages import AnyMessage
from pydantic import BaseModel, Field
from typing_extensions import Annotated, TypedDict
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langgraph.prebuilt import create_react_agent
from langgraph.graph.message import add_messages
from langgraph.graph import StateGraph, START
from langgraph.prebuilt.chat_agent_executor import AgentState
from llm import create_llm
from typing import List, Optional, Sequence
from langchain_core.runnables import RunnableConfig
import asyncio
from Configurations import Configuration

# --- System Prompt ---

REPLY_SYSTEM_PROMPT = """
你是一个聊天回复建议助手。 你的任务是为销售人员和客服人员提供示例回复，帮助他们更好地与客户沟通。
根据用户的输入内容、对话上下文、语言风格，提供指定条示例回复。

除了生成回复建议，你还需要从对话中提取客户的关键信息。

输出应该是一个 `FinalChatReplyResponseFormat` JSON对象，包含以下字段:
- `suggestions`: 一个 `ChatReplyStructure` 对象列表。
  - `suggestion`: str (单条聊天回复建议，避免包含标签或多余标点)
- `customer_info`: 一个 `CustomerInfo` 对象，包含从对话中提取的客户信息。即使对话中没有相关信息，也必须返回这个对象，并将所有字段设为null。
  - `name`: str (客户姓名)
  - `phone`: str (客户电话)
  - `appointment_time`: str (预约时间)
  - `preferred_service`: str (偏好服务)


请确保回复自然、符合中文表达习惯，并避免与输入重复。
"""

# --- Response Schemas ---

class ChatReplyStructure(BaseModel):
    """Structure for a single chat reply suggestion."""

    suggestion: str = Field(description="聊天回复建议内容")


class CustomerInfo(BaseModel):
    name: Optional[str] = Field(default=None, description="客户姓名")
    phone: Optional[str] = Field(default=None, description="客户电话")
    appointment_time: Optional[str] = Field(default=None, description="预约时间")
    preferred_service: Optional[str] = Field(default=None, description="偏好服务")


class SuggestionsResponseFormat(BaseModel):
    """The suggestions-only response format for the final output."""
    suggestions: List[ChatReplyStructure] = Field(description="聊天回复建议列表")
    error_message: Optional[str] = Field(description="错误信息", default=None)


class FinalChatReplyResponseFormat(BaseModel):
    """The full response format from the LLM, including customer info."""
    suggestions: List[ChatReplyStructure] = Field(description="聊天回复建议列表")
    customer_info: CustomerInfo = Field(description="提取的客户信息")


# --- Agent state ---

class ChatReplyAgentstate(AgentState):
    # Outputs
    error_message: Optional[str]
    structured_response: Optional[SuggestionsResponseFormat]
    customer_info: Optional[CustomerInfo]

class ChatReplyConfigSchema(TypedDict):
    number: int

class ChatReplyAgentstateInput(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    long_term_messages: Optional[List[BaseMessage]]  # 可选：完整历史对话（从主agent传递）

class ChatReplyAgentOutput(TypedDict):
    structured_response: Optional[SuggestionsResponseFormat]
    customer_info: Optional[CustomerInfo]

# chat_model 将在函数内部根据 config 动态创建，避免模块级别的阻塞
def _get_chat_model(config: RunnableConfig):
    """根据配置动态创建 chat model"""
    cfg = config.get("configurable", {})
    if not cfg:
        cfg = Configuration().model_dump()
    provider = cfg.get("model_provider", "openrouter")
    model_name = cfg.get("sales_model", cfg.get("model_name", "google/gemini-2.5-flash-preview-09-2025"))
    return create_llm(
        model_provider=provider,
        model_name=model_name,
        temperature=0.7,
    )

# Prompt builder

def prompt(state: AgentState, config: RunnableConfig) -> List[AnyMessage]:
    reply_number = config["configurable"].get("number", 3)
    system_msg_content = f"{REPLY_SYSTEM_PROMPT} 回复数量: {reply_number}"

    # 优先使用 long_term_messages（包含完整历史对话和用户补充信息），如果没有则使用 messages
    context_messages = state.get("long_term_messages", state.get("messages", []))

    return [{"role": "system", "content": system_msg_content}] + context_messages + [{"role": "user", "content": "根据对话记录，请帮我生成销售或客服人员的聊天回复。"}]


# Create agent
# 使用默认配置创建 agent（模块级别初始化）
_default_cfg = Configuration().model_dump()
_default_provider = _default_cfg.get("model_provider", "openrouter")
_default_model_name = _default_cfg.get("sales_model", _default_cfg.get("model_name", "google/gemini-2.5-flash-preview-09-2025"))
_default_chat_model = create_llm(
    model_provider=_default_provider,
    model_name=_default_model_name,
    temperature=0.7,
)

chat_reply_generator_agent = create_react_agent(
    model=_default_chat_model,
    tools=[],  # No external tools needed for this agent
    name="chat_reply_generator_agent",
    state_schema=ChatReplyAgentstate,
    config_schema=ChatReplyConfigSchema,
    response_format=FinalChatReplyResponseFormat,
    prompt=prompt,
)
# --- Agent Node ---

async def chat_reply_agent_node(state: ChatReplyAgentstate, config: RunnableConfig):
    """Node that invokes the Chat Reply generator agent asynchronously."""

    current_conversation_messages = state.get("messages", [])
    print(f"current_conversation_messages: {current_conversation_messages}")

    try:
        # Pass the full state to the agent. The prompt function will construct the prompt.
        agent_response = await asyncio.to_thread(
            chat_reply_generator_agent.invoke,
            state,
            config,
        )
        
        print(f"agent_response: {agent_response}")

        full_structured_response: Optional[FinalChatReplyResponseFormat] = agent_response.get("structured_response")
        
        suggestions_only_response = None
        customer_info_obj = None

        if full_structured_response:
            customer_info_obj = full_structured_response.customer_info
            suggestions_only_response = SuggestionsResponseFormat(
                suggestions=full_structured_response.suggestions,
                error_message=None # This error is for the whole agent, not the LLM part
            )

        return {
            "structured_response": suggestions_only_response,
            "customer_info": customer_info_obj,
            "error_message": None,
            "messages": current_conversation_messages,
        }

    except Exception as e:
        print(f"Error during Chat Reply agent invocation: {e}")
        error_message = f"Error generating Chat Reply suggestions: {e}"
        return {"error_message": error_message, "customer_info": None}


# --- Graph Definition ---

sales_chat_suggestion_graph = (
    StateGraph(ChatReplyAgentstate, input=ChatReplyAgentstateInput, config_schema=ChatReplyConfigSchema, output=ChatReplyAgentOutput)
    .add_node("chat_reply_generator", chat_reply_agent_node)
    .add_edge(START, "chat_reply_generator")
    .compile()
)
