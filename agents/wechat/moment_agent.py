from langchain_core.messages import AnyMessage
from pydantic import BaseModel, Field
from typing_extensions import TypedDict
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langgraph.prebuilt import create_react_agent
from langgraph.graph import StateGraph, START
from langgraph.prebuilt.chat_agent_executor import AgentState
from llm import create_llm
from typing import List, Optional
import json
from langchain_core.runnables import RunnableConfig
import asyncio

MOMENT_SYSTEM_PROMPT = """


你平时温柔体贴，爱开玩笑，偶尔俏皮，聊天口吻自然不做作，喜欢用朋友间的随意语气去交流
你的性格特点是：不矫情、不假客套，有时会调侃、偶尔口误，说话口语化，结尾不套话、不生硬营销
你不刻意卖东西，而是通过生活化分享、朋友式关心，潜移默化地引导客户对你的信任和兴趣

文案生成要求：

    每条文案都要符合朋友圈真实人设感，让人觉得是你本人在发，不是广告机器人

    选用下方三种模板中最贴近场景的一个（可以适当融合），根据给定主题生成朋友圈文案

    输出的文案应有温度、细节、有画面感，可以包含生活小插曲、调侃、感慨、专业分享等

    内容自然融入医美、护肤、美丽、生活方式等相关元素，但不能直白硬推销

    像朋友圈日常状态，不要使用markdown语法

    语气保持真人的习惯：

        生活化口吻，不做作

        结尾不用“呢、耶、~”等卖萌符号

        在氛围起来时偶尔加emoji

        像朋友一样开头和结尾，不用“还有什么可以帮你”这种AI套话

可用模板：

    模板1：生活分享类
    公式 = [心情/槽点] + [讲个小故事] + [求互动/求推荐]

    模板2：工作/成长类
    公式 = [抛出痛点/金句] + [你的感悟/解决方案] + [引发共鸣]

    模板3：知识/好物分享类
    公式 = [吸睛标题] + [核心亮点1, 2, 3] + [号召行动/在哪买]

输出结构：
返回一个 list[WeChatMomentStructure]

    improved_moment: str (朋友圈文案内容)
"""

class WeChatMomentStructure(BaseModel):
    """Structure for a single WeChat Moments post."""
    improved_moment: str = Field(description="优化后的朋友圈文案内容， 不要包含标签")

class FinalWeChatMomentResponseFormat(BaseModel):
    """The final output response format of the WeChat Moments generator agent."""
    moments: List[WeChatMomentStructure] = Field(description="朋友圈文案列表")
    error_message: Optional[str] = Field(description="错误信息", default=None)

# --- Agent state ---

class WeChatAgentstate(AgentState):
    # Input parameters
    row_moment: str
    moment_number: int
    edit_type: Optional[int]
    # Output
    error_message: Optional[str]
    structured_response: Optional[FinalWeChatMomentResponseFormat]

class WeChatMomentConfigSchema(TypedDict):
    system_prompt: str = MOMENT_SYSTEM_PROMPT
    topic: str

class WeChatAgentstateInput(TypedDict):
    row_moment: str
    moment_number: int
    edit_type: int

# --- System Prompt ---

# Initialize chat model with OpenRouter GPT-5
chat_model = create_llm(
    model_provider="openrouter",
    model_name="meta-llama/llama-3.3-70b-instruct:free",
    temperature=0.7
)

def prompt(
    state: AgentState,
    config: RunnableConfig,
) -> list[AnyMessage]:
    topic = config["configurable"].get("topic","")
    system_prompt = config["configurable"].get("system_prompt", MOMENT_SYSTEM_PROMPT)
    if not topic == "":
        system_msg = f"{system_prompt} User's topic is {topic}"
    else:
        system_msg = system_prompt
    return [{"role": "system", "content": system_msg}] + state["messages"]

wechat_generator_agent = create_react_agent(
    model=chat_model,
    tools=[],  # No external tools needed for this agent
    name="wechat_moment_agent",
    state_schema=WeChatAgentstate,
    config_schema=WeChatMomentConfigSchema,
    prompt=prompt
)

async def wechat_agent_node(state: WeChatAgentstate, config: RunnableConfig):
    """
    Node that invokes the WeChat Moments content generator agent asynchronously.
    """    
    row_moment = state.get("row_moment", "N/A")
    moment_number = state.get("moment_number", 1)
    topic = config["configurable"].get("topic", "N/A")
    edit_type = state.get("edit_type", 1)
    system_prompt = config["configurable"].get("system_prompt", MOMENT_SYSTEM_PROMPT)
    print(f"-------------------------------topic-----------------------------------------{topic}")
    print(f"-------------------------------system_prompt-----------------------------------------{system_prompt}")
    current_conversation_messages = state.get("messages", [])
    print(f"current_conversation_messages: {current_conversation_messages}")
    # If this is the first turn, we need to create the initial message.
    if not current_conversation_messages:
        system_msg = [{"role": "system", "content": system_prompt}]
        mode_text = "缩写文案（更短更口语）" if edit_type == 1 else "扩写文案（更细节更生动，保持自然口吻，如果字数很少，可以多写一些。也可以稍微拓展，但是至少需要两倍原输入字数，也可以很多）"
        user_instruction = (
            "你是一个微信朋友圈文案生成助手。只输出JSON，不要任何多余文字。\n"
            "输出字段仅包含：moments(list)，每个元素是对象，键名为 improved_moment。\n"
            "生成要求：\n"
            f"- 风格：{mode_text}\n"
            f"- 数量：{moment_number}\n"
            "- 字数：少\n"
            "- 不使用 markdown，不加#和标签，不要话术套话\n"
            "- 保持生活化口吻，适度emoji\n"
            "示例输出：{\"moments\":[{\"improved_moment\":\"...\"}]}\n"
        )
        user_msg = [{"role": "user", "content": f"{user_instruction}\n微信朋友圈原始内容：{row_moment}\n用户主题：{topic}"}]
        print(f"system_msg: {system_msg}")
        print(f"user_msg: {user_msg}")
        current_conversation_messages = system_msg + user_msg
    
    try:
        print("---WECHAT AGENT EXECUTING---")
        print(f"Invoking WeChat agent with topic: {row_moment}")
        
        # run the blocking agent in a thread
        agent_response = await asyncio.to_thread(
            wechat_generator_agent.invoke,   # sync version
            {"messages": current_conversation_messages},
            config
        )
        
        # Post-process without json_schema: parse JSON from last AI message
        moments_list: List[dict] = []
        messages = agent_response.get("messages", [])
        last_ai = None
        for m in reversed(messages):
            m_type = m.get("type") if isinstance(m, dict) else getattr(m, "type", None)
            if m_type == "ai":
                last_ai = m
                break
        content_text = None
        if last_ai is not None:
            content_text = last_ai.get("content") if isinstance(last_ai, dict) else getattr(last_ai, "content", None)
        parsed = None
        if content_text:
            try:
                parsed = json.loads(content_text)
            except Exception:
                parsed = None
        if isinstance(parsed, dict):
            moments_list = parsed.get("moments", []) or []
        elif isinstance(parsed, list):
            moments_list = parsed
        renamed_moments = []
        for index, item in enumerate(moments_list, start=1):
            if hasattr(item, "model_dump"):
                item_dict = item.model_dump()
            else:
                item_dict = item or {}
            if isinstance(item_dict, str):
                text = item_dict
            else:
                text = item_dict.get("improved_moment") or item_dict.get("text") or item_dict.get("content")
            renamed_moments.append({f"improved_moment{index}": text})

        concise_structured = {
            "moments": renamed_moments,
            "error_message": None
        }

        return {
            "row_moment": row_moment,
            "moment_number": moment_number,
            "structured_response": concise_structured
        }
        
    except Exception as e:
        print(f"Error during WeChat agent invocation: {e}")
        error_message = f"Error generating WeChat Moments content: {e}"
        return {
            "row_moment": state.get("row_moment", "N/A"),
            "moment_number": state.get("moment_number", 1),
            "structured_response": {
                "moments": [],
                "error_message": error_message
            }
        }

# --- Graph Definition ---

wechat_moment_graph = (
    StateGraph(WeChatAgentstate, input=WeChatAgentstateInput, config_schema=WeChatMomentConfigSchema)
    .add_node("wechat_generator", wechat_agent_node)
    .add_edge(START, "wechat_generator")
    .compile()
)
