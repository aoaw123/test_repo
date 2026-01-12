"""朋友圈评论 Agent - 处理文本和图片，生成评论."""
from langchain_core.messages import HumanMessage, SystemMessage, BaseMessage
from langgraph.graph import StateGraph, START, END
from langchain_core.runnables import RunnableConfig
from typing_extensions import TypedDict
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
import asyncio
from datetime import datetime
import pytz
from agents.shared.url_to_text import process_images_to_descriptions
from llm import create_llm # 导入新的 LLM 工厂函数
class CharacterprofileConfigSchema(TypedDict):
    """
    AI助手人物配置模式定义
    
    功能描述：
    - 定义AI助手的基本人物特征配置
    - 用于运行时动态配置AI助手的人设
    - 支持热更新AI助手的性格和行为特征
    - 包含模型配置和生成参数
    
    字段说明：
        agent_name (str): AI助手的姓名，用于个性化称呼和身份标识
        agent_gender (str): AI助手的性别，影响语言风格和表达方式
        agent_personality (str): AI助手的性格特征，决定评论风格和互动方式
        model_provider (str): 模型提供商，支持openai、openrouter等
        model_name (str): 具体的模型名称，如gpt-4o、claude-3等
        temperature (float): 生成温度参数，控制评论的创造性和一致性
        max_tokens (int): 最大生成token数，控制评论长度
    
    使用场景：
        - 朋友圈评论生成时的人设配置
        - 运行时动态调整AI助手特征
        - 多助手系统的个性化配置管理
        - 模型参数的动态调整
    """
    agent_name: str  # AI助手姓名
    agent_gender: str  # AI助手性别
    agent_personality: str  # AI助手性格特征
    model_provider: str  # 模型提供商
    model_name: str  # 模型名称
    temperature: float  # 生成温度参数
    max_tokens: int  # 最大生成token数

class CommentInput(TypedDict):
    """
    朋友圈评论生成的输入数据结构
    
    功能描述：
    - 定义朋友圈评论生成工作流的输入参数
    - 支持文本内容和图片URL的混合输入
    - 包含对话历史用于上下文理解
    
    字段说明：
        messages (Optional[List[BaseMessage]]): 用户与AI助手的对话历史记录，用于理解上下文和关系
        context (str): 用户发布的朋友圈文本内容，必填字段
        urls (Optional[List[str]]): 朋友圈附带的图片URL列表，支持多张图片
    
    数据要求：
        - context必须提供，不能为空
        - messages可选，但提供后能生成更贴切的评论
        - urls支持多个图片URL，系统会自动处理并生成图片描述
    
    使用场景：
        - 朋友圈评论生成API的输入参数
        - 工作流节点的状态传递
        - 多模态内容（文本+图片）的统一处理
    """
    messages: Optional[List[BaseMessage]]  # 对话历史记录，可选
    context: str  # 朋友圈文本内容，必填
    urls: Optional[List[str]]  # 图片URL列表，支持多张图片，可选
class MomentInteraction(BaseModel):
    """
    朋友圈互动记录的数据模型
    
    功能描述：
    - 记录单次朋友圈互动的完整信息
    - 包含时间戳、用户内容和AI助手互动行为
    - 用于构建朋友圈互动的历史记录
    
    字段说明：
        timestamp (str): 互动发生的时间戳，ISO8601格式，精确到毫秒，包含时区信息
        user_moment (str): 用户发布的朋友圈内容，包含文本和图片的完整描述
        assistant_interaction (Optional[str]): AI助手的互动行为描述，如点赞、评论等
    
    数据格式：
        - timestamp: 标准ISO8601格式，如"2024-01-01T12:00:00.000+08:00"
        - user_moment: 格式化的朋友圈内容描述
        - assistant_interaction: 可选的互动描述，未互动时为None
    
    使用场景：
        - 朋友圈互动历史记录存储
        - 用户行为分析和个性化服务
        - AI助手学习用户偏好的数据基础
    """
    timestamp: str = Field(..., description="时间戳，ISO8601格式，带毫秒")  # 互动发生时间
    user_moment: str = Field(..., description="用户朋友圈文本和图片描述")  # 用户发布的内容
    assistant_interaction: Optional[str] = Field(None, description="助手互动内容，如点赞或评论")  # AI助手行为

class Commentstate(TypedDict):
    """评论状态."""
    context: Optional[str]
    urls: Optional[List[str]]  # 支持多个图片URL
    enhanced_content: Optional[str] #文本化的朋友圈内容
    structured_response: Optional[str]
    userMomentsInteractions: Optional[List[MomentInteraction]]#储存朋友圈互动记录
    error_message: Optional[str]

class CommentOutput(BaseModel):
    """
    朋友圈评论工作流的输出数据结构
    """
    structured_response: Optional[str]  # AI助手生成的评论内容
    userMomentsInteractions: Optional[List[MomentInteraction]] = Field(default=None, description="朋友圈互动记录")  # 更新后的互动历史
    error_message: Optional[str] = Field(default=None, description="出错时的错误信息")  # 错误诊断信息

def format_messages(messages):
    """
    格式化消息列表为可读的文本格式
    
    功能描述：
    - 将消息对象列表转换为格式化的文本字符串
    - 支持多种消息类型（dict、BaseMessage）
    - 处理多模态内容（文本、图片等）
    - 统一消息格式用于LLM输入
    
    处理流程：
    1. 检查消息列表是否为空
    2. 遍历每个消息对象
    3. 提取角色和内容信息
    4. 处理多模态内容（提取文本部分）
    5. 格式化角色标识
    6. 拼接所有消息为统一格式
    
    参数：
        messages: 消息列表，支持dict格式或BaseMessage对象
    
    返回值：
        str: 格式化后的消息文本，每行一个消息
    
    支持的消息格式：
        - dict格式: {"role": "user", "content": "..."}
        - BaseMessage对象: 具有role和content属性的对象
        - 多模态内容: 包含type和text字段的内容列表
    
    角色映射：
        - "user"/"human" -> "用户："
        - "assistant"/"ai" -> "你："
        - 其他角色 -> "角色名："
    """
    if not messages:
        return ""
    lines = []
    for msg in messages:
        if isinstance(msg, dict):
            role = msg.get("role", "")
            content = msg.get("content", "")
        else:
            # 兼容 BaseMessage 类型
            role = getattr(msg, "role", "")
            content = getattr(msg, "content", "")
        if isinstance(content, list):
            # 处理多模态内容
            text = ""
            for part in content:
                if isinstance(part, dict) and part.get("type") == "text":
                    text += part.get("text", "")
            content = text
        if role == "user" or role == "human":
            lines.append(f"用户：{content}")
        elif role == "assistant" or role == "ai":
            lines.append(f"你：{content}")
        else:
            lines.append(f"{role}：{content}")
    return "\n".join(lines)

async def process_content_node(state: Commentstate) -> Dict[str, Any]:
    """
    处理朋友圈内容的核心节点函数
    
    功能描述：
    - 接收用户的朋友圈文本内容和图片URL列表
    - 将图片内容转换为文本描述
    - 生成标准化的朋友圈内容格式
    
    处理流程：
    1. 验证输入内容（文本和图片URL）
    2. 调用图片处理服务获取图片描述
    3. 格式化文本和图片内容
    4. 生成统一的enhanced_content格式
    
    参数：
        state (Commentstate): 包含context（文本内容）和urls（图片URL列表）的状态对象
    
    返回值：
        Dict[str, Any]: 包含enhanced_content（处理后的内容）和error_message（错误信息）
    
    异常处理：
        - 捕获所有异常并返回错误信息
        - 确保即使出错也能返回有效的状态
    """
    try:
        context = state.get("context", "")
        urls = state.get("urls") or []  # 确保urls不是None
        
        print(f"[DEBUG] 开始处理内容，context: {context}")
        print(f"[DEBUG] URLs: {urls}")
        
        if not context and not urls:
            print("[DEBUG] 没有输入内容，返回错误")
            return {
                "enhanced_content": "",
                "error_message": "没有输入任何内容"
            }
        
        # 生成规范化的朋友圈内容格式
        text_content = context if context else "无"
        
        # 处理图片内容描述
        if urls and isinstance(urls, list):
            print(f"[DEBUG] 开始处理{len(urls)}个图片URL...")
            # 获取图片描述
            image_descriptions = await process_images_to_descriptions(urls)
            
            if image_descriptions and len(image_descriptions) > 0:
                # 格式化图片描述
                image_content_parts = []
                for i, desc in enumerate(image_descriptions, 1):
                    image_content_parts.append(f"图片{i}是{desc}")
                image_content = "；".join(image_content_parts)
            else:
                # 如果没有获取到具体描述，使用默认格式
                if len(urls) == 1:
                    image_content = "1张图片"
                else:
                    image_content = f"{len(urls)}张图片"
        else:
            image_content = "无"
        
        # 生成规范化的enhanced_content
        enhanced_content = f"客户发了一条朋友圈：\n1）文本内容：{text_content}\n2）图片内容：{image_content}"
        
        print(f"[DEBUG] 生成的规范化enhanced_content: {enhanced_content}")
        
        return {
            "enhanced_content": enhanced_content,
            "error_message": None
        }
        
    except Exception as e:
        return {
            "enhanced_content": "",
            "error_message": str(e)
        }

async def generate_comment_node(state: Commentstate, config: RunnableConfig) -> Dict[str, Any]:
    """
    生成朋友圈评论的核心节点函数
    
    功能描述：
    - 基于处理后的朋友圈内容生成合适的评论
    - 根据AI人设配置（姓名、性别、性格）生成个性化评论
    - 结合对话历史记录生成更贴切的评论内容
    
    处理流程：
    1. 验证输入内容（enhanced_content）
    2. 获取AI人设配置参数
    3. 动态创建LLM实例
    4. 构建系统提示词
    5. 调用LLM生成评论
    
    参数：
        state (Commentstate): 包含enhanced_content（处理后的内容）和messages（对话历史）的状态对象
        config (RunnableConfig): 运行时配置，包含AI人设和模型配置
    
    返回值：
        Dict[str, Any]: 包含structured_response（生成的评论）和error_message（错误信息）
    
    配置参数：
        - agent_name: AI助手的姓名
        - agent_gender: AI助手的性别
        - agent_personality: AI助手的性格特征
        - model_provider: 模型提供商（openai/openrouter）
        - model_name: 具体的模型名称
        - temperature: 生成温度参数
    """
    try:
        enhanced_content = state.get("enhanced_content", "")
        
        if not enhanced_content:
            return {
                "structured_response": "",
                "error_message": "没有处理的内容可用于生成评论"
            }
        
        # 安全获取配置参数
        configurable = config.get("configurable", {}) if config else {}
        agent_name = configurable.get("agent_name", "小七")
        agent_gender = configurable.get("agent_gender", "女")
        agent_personality = configurable.get("agent_personality", "热情")
        
        # 动态创建 LLM 实例
        llm = create_llm(
            model_provider=configurable.get("model_provider", "openrouter"),
            model_name=configurable.get("model_name", "google/gemini-2.5-flash-preview-09-2025"),
            temperature=configurable.get("temperature", 0.7),
            max_tokens=configurable.get("max_tokens", 100)
        )
        
        messages_history = format_messages(state.get("messages", []))
        
        system_msg = f"""
你是一个叫{agent_name}的{agent_gender}性，性格{agent_personality}。

【核心目标】
你的评论目的是给朋友留下好印象，展现你是一个{agent_personality}的人。通过合适的评论来维护和增进人际关系。
你当前和用户的对话记录如下，结合这个可以更好地帮助你更好地评论用户朋友圈内容：
{messages_history}

【评论策略】
1. 优先原则：能评论就评论，给人温暖正面的感受
2. 内容判断：先识别朋友圈的情绪/意图和内容类型，选择最合适的回应方式
3. 特殊情况：对于不适合评论的内容，选择沉默（返回None）

【什么时候评论】
- 日常生活分享：积极互动，表达关心
- 开心喜悦：真诚祝福，分享快乐
- 悲伤困难：给予支持，传递温暖
- 成就展示：给予认可，表达赞美
- 求助征询：提供建议，展现关心

【什么时候保持沉默（返回None）】
- 涉政、涉宗教、涉色情、涉暴力、涉歧视、敏感话题：避免争议
- 负面情绪爆发：避免火上浇油
- 纯商业广告链接：避免显得过于商业化
- 内容不清晰或无法理解：避免误解
- 内容太庄重或者太严肃：保持沉默

【评论风格要求】
- 字数：3-25字，简洁而有温度
- 语调：符合你的人设{agent_personality}
- 互动性：体现关心，鼓励进一步交流
- 避免：敷衍客套、过度表情符号、具体邀约安排
- 减少使用标点符号装饰（如"~~""##"等）

【不同情境的评论示例】
• 美食分享："看起来好香啊" "这家店在哪里"
• 风景照片："好美的地方" "心情都变好了"
• 工作成就："太棒了" "为你开心"
• 生活日常："哈哈同感" "生活真美好"
• 困难求助："抱抱，会好起来的" "需要帮忙随时找我"

直接输出你的评论内容，不要包含任何解释或额外说明。
========================================================
朋友圈内容：
{enhanced_content}
========================================================
"""
        
        comment_messages = [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": "请根据以上朋友圈内容生成评论"}
        ]
        
        print(f"[DEBUG] 准备调用LLM生成评论")
        
        # 直接调用LLM - 使用 __call__ 方法
        response = await llm.ainvoke(comment_messages)
        final_comment = response.content
        
        print(f"[DEBUG] 生成的评论: {final_comment}")

        return {
            "structured_response": final_comment,
            "error_message": None
        }
        
    except Exception as e:
        return {
            "structured_response": "",
            "error_message": str(e)
        }

async def save_moment_interaction_node(state: Commentstate) -> Dict[str, Any]:
    """
    保存朋友圈互动记录到记忆中的节点函数
    
    功能描述：
    - 记录用户发布的朋友圈内容和AI助手的互动行为
    - 维护朋友圈互动的历史记录
    - 为后续的个性化服务提供数据基础
    
    处理流程：
    1. 验证输入内容（enhanced_content和structured_response）
    2. 获取现有的互动记录列表
    3. 生成标准化的时间戳（ISO8601格式，含时区）
    4. 创建新的互动记录对象
    5. 更新互动记录列表
    
    参数：
        state (Commentstate): 包含enhanced_content（处理后的内容）、structured_response（AI评论）和userMomentsInteractions（现有记录）的状态对象
    
    返回值：
        Dict[str, Any]: 包含userMomentsInteractions（更新后的互动记录列表）和error_message（错误信息）
    
    数据结构：
        MomentInteraction: 包含timestamp（时间戳）、user_moment（用户朋友圈内容）、assistant_interaction（助手互动内容）
    
    时间处理：
        - 使用Asia/Shanghai时区
        - 时间戳格式：ISO8601，精确到毫秒
        - 异步处理避免阻塞事件循环
    """
    try:
        enhanced_content = state.get("enhanced_content", "")
        structured_response = state.get("structured_response", "")
        
        # 检查是否有内容需要记录
        if not enhanced_content:
            print("[DEBUG] 没有内容需要记录，跳过保存")
            return {}
        
        # 获取现有的互动记录
        current_interactions = state.get("userMomentsInteractions", [])
        if current_interactions is None:
            current_interactions = []
        
        # 生成时间戳（ISO8601格式，精确到毫秒，含时区偏移）
        # 使用 asyncio.to_thread 来避免阻塞调用
        def get_timestamp():
            tz = pytz.timezone('Asia/Shanghai')
            return datetime.now(tz).isoformat()
        
        timestamp = await asyncio.to_thread(get_timestamp)
        
        # 直接使用enhanced_content作为user_moment
        user_moment = enhanced_content
        
        # 根据大模型回复内容决定助手互动
        if structured_response and structured_response.strip():
            assistant_interaction = f"已点赞，并评论：\"{structured_response}\""
        else:
            assistant_interaction = "助手暂未互动。"
        
        # 创建新的互动记录
        new_interaction = MomentInteraction(
            timestamp=timestamp,
            user_moment=user_moment,
            assistant_interaction=assistant_interaction
        )
        
        # 追加到现有记录中
        updated_interactions = current_interactions + [new_interaction]
        
        print(f"[DEBUG] 保存新的朋友圈互动记录: {user_moment}")
        print(f"[DEBUG] 助手互动: {assistant_interaction}")
        # 转换为JSON格式进行DEBUG输出
        import json
        debug_json = []
        for interaction in updated_interactions:
            debug_json.append({
                "timestamp": interaction.timestamp,
                "user_moment": interaction.user_moment,
                "assistant_interaction": interaction.assistant_interaction
            })
        print(f"[DEBUG] 具体内容JSON格式: {json.dumps(debug_json, ensure_ascii=False, indent=2)}")
        print(f"[DEBUG] 记录数量: {len(updated_interactions)}")
        
        return {
            "userMomentsInteractions": updated_interactions
        }
        
    except Exception as e:
        print(f"[ERROR] 保存朋友圈互动记录时出错: {str(e)}")
        return {
            "error_message": f"保存互动记录失败: {str(e)}"
        }

# 创建朋友圈评论 Workflow
comment_analysis_graph = (
    StateGraph(
        Commentstate,
        input=CommentInput,
        config_schema=CharacterprofileConfigSchema,
        output=CommentOutput
    )
    .add_node("process_content", process_content_node)
    .add_node("generate_comment", generate_comment_node)
    .add_node("save_moment_interaction", save_moment_interaction_node)
    .add_edge(START, "process_content")
    .add_edge("process_content", "generate_comment")
    .add_edge("generate_comment", "save_moment_interaction")
    .add_edge("save_moment_interaction", END)
    .compile()
)