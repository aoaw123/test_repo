from datetime import datetime, timezone, timedelta
from langchain_core.messages import BaseMessage, AIMessage, HumanMessage, filter_messages, SystemMessage
from langgraph.graph import StateGraph, START, END
from langchain_core.runnables import RunnableConfig
from typing_extensions import TypedDict
from typing import List, Optional, Literal
from pydantic import BaseModel, Field
import asyncio
import json
from agents.shared.constant import OPENAI_GPT_4O_MINI_MODEL
from llm import create_llm
from agents.analysis_report.optional_fields_definitions import *
class MomentInteraction(BaseModel):
    """
    朋友圈互动数据
    
    用于记录客户在朋友圈的发布内容和助手的互动行为。
    这个模型包含时间戳、用户朋友圈内容和助手互动记录，用于分析客户的朋友圈行为模式。
    
    Attributes:
        timestamp (str): 时间戳，ISO8601格式，带毫秒精度，用于记录互动的具体时间点
        user_moment (str): 用户朋友圈文本和图片描述，包含客户发布的具体内容信息
        assistant_interaction (Optional[str]): 助手互动内容，如点赞、评论等行为记录，
            可能为空表示助手未进行互动
    """
    timestamp: str = Field(..., description="时间戳，ISO8601格式，带毫秒")
    user_moment: str = Field(..., description="用户朋友圈文本和图片描述")
    assistant_interaction: Optional[str] = Field(None, description="助手互动内容，如点赞或评论")


class UserAnalysisInput(BaseModel):
    """
    用户分析报告agent的输入模型
    包含助手ID和可选的对话历史消息
    """
    assistant_id: str = Field(..., description="助手ID")
    long_term_messages: Optional[List[BaseMessage]] = Field(None, description="对话历史消息")
    userMomentsInteractions: Optional[List[MomentInteraction]] = Field(None, description="朋友圈互动数据")

class AnalysisFieldOutput(BaseModel):
    key: str = Field(..., description="字段键名")
    label: str = Field(..., description="字段标签")
    context: str = Field(..., description="字段的详细分析结果")
    explanation: str = Field(..., description="字段说明")
    position: int = Field(..., description="字段位置")
    
class UserAnalysisOutput(BaseModel):
    # 保持原有结构，但只返回综合总结字段
    user_analysis_reports_output: List[AnalysisFieldOutput] = Field(description="用户分析报告输出内容")
    error_message: Optional[str] = Field(default=None, description="出错时的错误信息")

class UserAnalysisstate(TypedDict):
    assistant_id: Optional[str]
    long_term_messages: Optional[List[BaseMessage]]
    userMomentsInteractions: Optional[List[MomentInteraction]]
    user_analysis_reports_output: Optional[List[AnalysisFieldOutput]]
    error_message: Optional[str]

def _strip_code_fences(text: str) -> str:
    """
    去除可能包裹在响应外层的markdown代码块围栏并裁剪首尾空白。
    """
    if not isinstance(text, str):
        return ""
    s = text.strip()
    if s.startswith("```json"):
        s = s[7:]
    elif s.startswith("```"):
        s = s[3:]
    if s.endswith("```"):
        s = s[:-3]
    return s.strip()

def _extract_first_balanced_json_block(text: str) -> str:
    """
    从字符串中提取第一个平衡的大括号或中括号的JSON片段。
    若找不到，返回空字符串。
    """
    if not text:
        return ""
    # 尝试花括号对象
    for opener, closer in (("{", "}"), ("[", "]")):
        start = text.find(opener)
        if start == -1:
            continue
        depth = 0
        for idx in range(start, len(text)):
            ch = text[idx]
            if ch == opener:
                depth += 1
            elif ch == closer:
                depth -= 1
                if depth == 0:
                    candidate = text[start:idx + 1]
                    return candidate.strip()
    return ""

def _safe_parse_llm_json(raw: str) -> dict:
    """
    稳健地解析LLM返回的JSON，失败返回空字典
    """
    try:
        cleaned = _strip_code_fences(raw or "")
        import json
        if cleaned:
            try:
                return json.loads(cleaned)
            except:
                pass
        # 提取JSON片段再试
        snippet = _extract_first_balanced_json_block(cleaned or (raw or ""))
        if snippet:
            try:
                return json.loads(snippet)
            except:
                pass
        # 简单兜底：补上外层花括号
        tentative = cleaned or (raw or "")
        if ("\"" in tentative or ":" in tentative) and not tentative.strip().startswith("{"):
            try:
                return json.loads("{" + tentative.strip().strip(", ") + "}")
            except:
                pass
        return {}
    except:
        return {}

def extract_moments_metrics(userMomentsInteractions: List[MomentInteraction]) -> dict:
    """
    提取朋友圈互动数据指标
    
    该函数用于分析客户在朋友圈的互动行为，计算关键指标以支持客户行为分析。
    通过分析朋友圈发布频率、互动率、内容摘要等维度，为后续的客户画像分析提供数据支撑。
    
    主要功能：
    1. 统计朋友圈总数量和互动率
    2. 计算最近7天的朋友圈活跃度
    3. 生成最近3条朋友圈的内容摘要
    4. 分析助手的互动模式（点赞、评论等）
    5. 基于关键词分析客户的情绪趋势
    
    输入参数：
        userMomentsInteractions: 朋友圈互动数据列表，支持字典和Pydantic模型两种格式
        
    返回值：
        包含以下指标的字典：
        - moments_count: 朋友圈总数量
        - interaction_rate: 互动率（助手互动过的朋友圈占比）
        - recent_moments_count: 最近7天的朋友圈数量
        - moments_content_summary: 最近3条朋友圈内容摘要
        - interaction_pattern: 主要互动方式描述
        - emotion_trend: 基于关键词的情绪趋势分析
        
    使用场景：
        - 客户行为分析
        - 朋友圈画像生成
        - 互动效果评估
        - 客户情绪状态判断
    """
    if not userMomentsInteractions:
        return {
            "moments_count": 0,
            "interaction_rate": 0,
            "recent_moments_count": 0,
            "moments_content_summary": "",
            "interaction_pattern": "",
            "emotion_trend": ""
        }

    from datetime import datetime, timedelta

    # 处理输入格式 - 支持字典和Pydantic模型
    def get_moment_info(moment):
        if isinstance(moment, dict):
            # 字典格式
            timestamp = moment.get('timestamp', '')
            user_moment = moment.get('user_moment', '')
            assistant_interaction = moment.get('assistant_interaction', '')
            return timestamp, user_moment, assistant_interaction
        else:
            # Pydantic模型格式
            timestamp = moment.timestamp
            user_moment = moment.user_moment
            assistant_interaction = moment.assistant_interaction
            return timestamp, user_moment, assistant_interaction

    # 按时间排序
    sorted_moments = sorted(userMomentsInteractions, key=lambda x: get_moment_info(x)[0])

    # 基础统计
    total_moments = len(userMomentsInteractions)
    interactions = []
    for moment in userMomentsInteractions:
        _, _, assistant_interaction = get_moment_info(moment)
        if assistant_interaction and assistant_interaction != "助手暂未互动。":
            interactions.append(moment)
    interaction_rate = len(interactions) / total_moments if total_moments > 0 else 0

    # 最近7天的朋友圈数量
    seven_days_ago = datetime.now(timezone(timedelta(hours=8))) - timedelta(days=7)
    recent_moments = 0
    for moment in userMomentsInteractions:
        try:
            timestamp, _, _ = get_moment_info(moment)
            moment_time = datetime.fromisoformat(timestamp)
            if moment_time >= seven_days_ago:
                recent_moments += 1
        except:
            pass

    # 内容摘要（取最近3条）
    recent_content = []
    for moment in sorted_moments[-3:]:
        _, user_moment, _ = get_moment_info(moment)
        content = user_moment.replace("客户发了一条朋友圈：\n1）文本内容：", "").replace("\n2）图片内容：", " | 图片：")
        recent_content.append(content)

    moments_content_summary = " | ".join(recent_content) if recent_content else ""

    # 互动模式分析
    interaction_types = []
    for moment in userMomentsInteractions:
        _, _, assistant_interaction = get_moment_info(moment)
        if assistant_interaction:
            if "点赞" in assistant_interaction and "评论" in assistant_interaction:
                interaction_types.append("点赞+评论")
            elif "点赞" in assistant_interaction:
                interaction_types.append("点赞")
            elif "评论" in assistant_interaction:
                interaction_types.append("评论")
            else:
                interaction_types.append("其他")

    if interaction_types:
        most_common = max(set(interaction_types), key=interaction_types.count)
        interaction_pattern = f"主要互动方式：{most_common}，互动率：{interaction_rate:.1%}"
    else:
        interaction_pattern = "无互动记录"

    # 情绪趋势分析（简单关键词分析）
    emotion_keywords = {
        "正面": ["开心", "棒", "好", "喜欢", "满意", "棒棒", "😄", "😊", "💪", "太棒"],
        "负面": ["烦", "累", "不想", "😵‍💫", "😔", "😭"],
        "中性": ["最近", "今天", "尝试", "感觉"]
    }

    emotion_counts = {"正面": 0, "负面": 0, "中性": 0}
    for moment in userMomentsInteractions:
        _, user_moment, _ = get_moment_info(moment)
        content = user_moment.lower()
        for emotion, keywords in emotion_keywords.items():
            if any(keyword in content for keyword in keywords):
                emotion_counts[emotion] += 1
                break

    if sum(emotion_counts.values()) > 0:
        dominant_emotion = max(emotion_counts, key=emotion_counts.get)
        emotion_trend = f"情绪基调：{dominant_emotion}为主"
    else:
        emotion_trend = "情绪基调：中性"

    return {
        "moments_count": total_moments,
        "interaction_rate": interaction_rate,
        "recent_moments_count": recent_moments,
        "moments_content_summary": moments_content_summary,
        "interaction_pattern": interaction_pattern,
        "emotion_trend": emotion_trend
    }

def extract_interaction_metrics(messages: List[BaseMessage]) -> dict:
    """
    提取互动数据指标 - 计算五个核心指标
    
    该函数用于分析客户与AI客服的聊天互动数据，计算关键的时间和行为指标。
    通过分析消息的时间戳、类型和内容，生成客户互动行为的量化分析结果。
    
    主要功能：
    1. 计算平均响应时延：分析客户回复AI消息的平均时间间隔
    2. 统计近七天消息数量：评估客户的近期活跃度和参与度
    3. 识别通话相关信息：从对话中提取通话次数和时长信息
    4. 计算首次互动时间：记录客户开始与AI客服互动的时间点
    5. 记录最近互动时间：跟踪客户最后一次互动的时间点
    
    输入参数：
        messages: 聊天消息列表，支持BaseMessage对象和字典两种格式
        
    返回值：
        包含以下指标的字典：
        - avg_response_delay: 平均响应时延（秒/分钟/小时）
        - recent_messages: 近7天的消息数量
        - call_count: 通话次数（待分析）
        - call_duration: 通话时长（待分析）
        - first_interaction_time: 首次互动时间（YYYY-MM-DD HH:mm格式）
        - last_interaction_time: 最近互动时间（YYYY-MM-DD HH:mm格式）
        
    技术特点：
        - 支持多种消息格式（BaseMessage对象、字典）
        - 自动处理时区信息（默认+08:00）
        - 智能时间格式识别（ISO格式、带时区等）
        - 异常处理机制，确保数据完整性
        
    使用场景：
        - 客户活跃度分析
        - 响应时间评估
        - 客户生命周期管理
        - 服务质量监控
    """
    from datetime import datetime, timedelta

    # 处理消息格式 - 支持字典和BaseMessage对象
    def get_message_info(msg):
        if isinstance(msg, dict):
            # 字典格式
            content = msg.get('content', '')
            msg_type = msg.get('type', '')
            additional_kwargs = msg.get('additional_kwargs', {})
            return content, msg_type, additional_kwargs
        else:
            # BaseMessage对象格式
            content = msg.content
            msg_type = msg.type
            additional_kwargs = getattr(msg, 'additional_kwargs', {})
            return content, msg_type, additional_kwargs

    # 分离用户和AI消息
    human_messages = []
    ai_messages = []
    all_messages_info = []

    for msg in messages:
        content, msg_type, additional_kwargs = get_message_info(msg)
        all_messages_info.append((content, msg_type, additional_kwargs))

        if msg_type == 'human':
            human_messages.append((content, additional_kwargs))
        elif msg_type == 'ai':
            ai_messages.append((content, additional_kwargs))

    # 按时间排序消息
    all_messages_info.sort(key=lambda x: x[2].get('timestamp', ''))

    # 1. 计算平均响应时延
    response_delays = []
    for i in range(len(all_messages_info) - 1):
        current_content, current_type, current_kwargs = all_messages_info[i]
        next_content, next_type, next_kwargs = all_messages_info[i + 1]

        # 如果当前是AI消息，下一个是用户消息，计算响应时延
        if current_type == 'ai' and next_type == 'human':
            current_time = current_kwargs.get('timestamp')
            next_time = next_kwargs.get('timestamp')

            if current_time and next_time:
                try:
                    current_dt = datetime.fromisoformat(current_time)
                    next_dt = datetime.fromisoformat(next_time)
                    delay_seconds = (next_dt - current_dt).total_seconds()
                    if delay_seconds > 0:
                        response_delays.append(delay_seconds)
                except:
                    pass

    # 计算平均响应时延
    if response_delays:
        avg_delay_seconds = sum(response_delays) / len(response_delays)
        if avg_delay_seconds < 60:
            avg_response_delay = f"{int(avg_delay_seconds)}秒"
        elif avg_delay_seconds < 3600:
            avg_response_delay = f"{int(avg_delay_seconds // 60)}分钟"
        else:
            avg_response_delay = f"{int(avg_delay_seconds // 3600)}小时"
    else:
        avg_response_delay = "无"

    # 2. 计算近七天消息条数 - 使用timezone-aware时间 [[memory:2908544]]
    seven_days_ago = datetime.now(timezone(timedelta(hours=8))) - timedelta(days=7)
    recent_messages = 0
    for content, additional_kwargs in human_messages:
        timestamp = additional_kwargs.get('timestamp')
        if timestamp:
            try:
                # 处理ISO格式时间戳
                if timestamp.endswith('+08:00') or 'T' in timestamp:
                    msg_time = datetime.fromisoformat(timestamp)
                else:
                    msg_time = datetime.fromisoformat(timestamp + '+08:00')
                if msg_time >= seven_days_ago:
                    recent_messages += 1
            except:
                pass

    # 如果没有时间戳，使用简化计算
    if recent_messages == 0:
        recent_messages = len(human_messages)

    # 3. 通话次数与时长 - 由大模型从对话中判断提取
    call_count = "待分析"
    call_duration = "待分析"

    # 4. 计算首次互动时间和最后互动时间
    first_interaction_time = ""
    last_interaction_time = ""

    # 获取所有有效的时间戳
    valid_timestamps = []
    for _, _, kwargs in all_messages_info:
        timestamp = kwargs.get('timestamp')
        if timestamp:
            try:
                # 处理ISO格式时间戳
                if timestamp.endswith('+08:00') or 'T' in timestamp:
                    msg_time = datetime.fromisoformat(timestamp)
                else:
                    msg_time = datetime.fromisoformat(timestamp + '+08:00')
                valid_timestamps.append(msg_time)
            except:
                pass

    # 如果有有效时间戳，计算首次和最后互动时间
    if valid_timestamps:
        first_time = min(valid_timestamps)
        last_time = max(valid_timestamps)

        # 格式化时间为"YYYY-MM-DD HH:mm"格式
        first_interaction_time = first_time.strftime("%Y-%m-%d %H:%M")
        last_interaction_time = last_time.strftime("%Y-%m-%d %H:%M")

    return {
        "avg_response_delay": avg_response_delay,
        "recent_messages": recent_messages,
        "call_count": call_count,
        "call_duration": call_duration,
        "first_interaction_time": first_interaction_time,
        "last_interaction_time": last_interaction_time
    }

def generate_json_template(fields: List[str]) -> str:
    """
    根据字段列表生成JSON模板
    
    该函数用于为LLM输出生成标准化的JSON模板结构，确保返回格式的一致性和完整性。
    通过预定义字段类型和默认值，为AI模型提供清晰的输出格式指导。
    
    主要功能：
    1. 根据字段名自动判断数据类型（数值型或字符串型）
    2. 为数值型字段设置默认值0（如年龄、客户分级、客户里程等）
    3. 为字符串型字段设置默认值空字符串
    4. 生成格式化的JSON字符串，包含适当的缩进和换行
    
    输入参数：
        fields: 字段名称列表，包含需要生成模板的所有字段
        
    返回值：
        格式化的JSON模板字符串，包含所有字段的默认值设置
        
    字段类型判断规则：
        - 数值型字段：年龄、客户分级、客户里程、综合成交可能性分数、客户近7日互动消息数量、客户情绪评分
        - 字符串型字段：其他所有字段
        
    使用场景：
        - LLM输出格式标准化
        - 客户分析报告模板生成
        - 数据字段初始化
        - API响应格式规范
    """
    template_parts = []
    for field in fields:
        # 根据字段名判断默认值类型
        if field in ["年龄", "客户分级", "客户里程", "综合成交可能性分数", "客户近7日互动消息数量", "客户情绪评分"]:
            template_parts.append(f'  "{field}": 0')
        else:
            template_parts.append(f'  "{field}": ""')

    return "{\n" + ",\n".join(template_parts) + "\n}"

def generate_behavior_json_template(fields: List[str], metrics: dict) -> str:
    """
    根据字段列表生成行为分析的JSON模板，包含系统计算值
    
    该函数用于为行为分析专家生成标准化的JSON输出模板，将系统计算的指标值直接填充到模板中。
    通过智能识别字段类型和来源，自动填充系统计算的数据，减少AI专家的重复计算工作。
    
    主要功能：
    1. 根据字段名自动判断数据类型（数值型、字符串型、系统计算值）
    2. 智能填充系统已计算的指标值（如互动时间、回复延迟等）
    3. 为数值型字段设置默认值0
    4. 为字符串型字段设置默认值空字符串
    5. 生成格式化的JSON字符串，确保输出结构的一致性
    
    输入参数：
        fields: 字段名称列表，包含需要生成模板的所有行为分析字段
        metrics: 系统计算的指标字典，包含互动时间、回复延迟等预计算数据
        
    返回值：
        格式化的JSON模板字符串，包含系统计算值的预填充和默认值设置
        
    字段处理规则：
        - 数值型字段：客户分级、客户里程、综合成交可能性分数、客户近7日互动消息数量
        - 系统计算字段：客户添加微信时间、客户平均回复时间、客户来电通话信息、客户最近互动时间
        - 字符串型字段：其他所有字段
        
    使用场景：
        - 行为分析专家输出模板生成
        - 系统指标与AI分析结果整合
        - 客户行为数据标准化输出
        - 减少重复计算，提高分析效率
    """
    template_parts = []
    for field in fields:
        # 根据字段名判断默认值类型
        if field in ["客户分级", "客户里程", "综合成交可能性分数", "客户近7日互动消息数量"]:
            template_parts.append(f'  "{field}": 0')
        elif field == "客户添加微信时间":
            template_parts.append(f'  "{field}": "{metrics["first_interaction_time"]}"')
        elif field == "客户平均回复时间":
            template_parts.append(f'  "{field}": "{metrics["avg_response_delay"]}"')
        elif field == "客户近7日互动消息数量":
            template_parts.append(f'  "{field}": {metrics["recent_messages"]}')
        elif field == "客户来电通话次数与总时长":
            template_parts.append(f'  "{field}": "{metrics["call_count"]} {metrics["call_duration"]}"')
        elif field == "客户最近互动时间":
            template_parts.append(f'  "{field}": "{metrics["last_interaction_time"]}"')
        else:
            template_parts.append(f'  "{field}": ""')

    return "{\n" + ",\n".join(template_parts) + "\n}"

def generate_field_descriptions(fields: List[str]) -> str:
    """
    根据字段列表生成字段描述内容，按类型分组展示
    
    该函数用于为LLM提供清晰的字段说明，将分析字段按照客观事实、系统计算和主观推断三个维度进行分类。
    通过结构化的描述格式，帮助AI专家更好地理解每个字段的含义、来源和示例，提高分析准确性。
    
    主要功能：
    1. 根据字段名从FIELD_DESCRIPTIONS字典中获取字段信息
    2. 按照字段类型（客观事实、系统计算、主观推断）进行分组
    3. 为每个字段生成格式化的描述文本，包含字段名、描述和示例
    4. 按分组生成Markdown格式的描述内容，便于阅读和理解
    
    输入参数：
        fields: 字段名称列表，包含需要生成描述的所有字段
        
    返回值：
        格式化的Markdown字符串，包含按类型分组的字段描述：
        - 🔍 客观实际信息：基于客户明确告知的事实
        - 🔧 系统计算数据：系统自动计算的结果
        - 🧠 主观推断信息：基于对话内容分析推断的结论
        
    字段分类规则：
        - 客观事实：客户直接告知的信息，如姓名、年龄、职业等
        - 系统计算：系统自动统计的数据，如互动次数、响应时间等
        - 主观推断：需要AI分析判断的信息，如客户情绪、购买意向等
        
    使用场景：
        - 为AI专家提供字段说明指导
        - 生成客户分析报告的字段说明部分
        - 提高字段分析的准确性和一致性
        - 支持多专家协作的字段理解
    """
    descriptions = []

    # 按类型分组
    objective_fields = []
    subjective_fields = []
    system_fields = []

    for field in fields:
        if field in FIELD_DESCRIPTIONS:
            field_info = FIELD_DESCRIPTIONS[field]
            field_desc = f"- **{field}**：{field_info['description']}，如\"{field_info['example']}\""

            if field_info['type'] == '客观事实':
                objective_fields.append(field_desc)
            elif field_info['type'] == '系统计算':
                system_fields.append(field_desc)
            else:
                subjective_fields.append(field_desc)

    # 生成描述内容
    if objective_fields:
        descriptions.append("#### 🔍 **客观实际信息** (基于客户明确告知的事实)")
        descriptions.extend(objective_fields)
        descriptions.append("")

    if system_fields:
        descriptions.append("#### 🔧 **系统计算数据** (系统自动计算)")
        descriptions.extend(system_fields)
        descriptions.append("")

    if subjective_fields:
        descriptions.append("#### 🧠 **主观推断信息** (基于对话内容分析推断)")
        descriptions.extend(subjective_fields)
        descriptions.append("")

    return "\n".join(descriptions)

def generate_field_examples(fields: List[str]) -> str:
    """
    根据字段列表生成示例内容，按类型分组展示
    
    该函数用于为LLM提供具体的字段分析示例，帮助AI专家理解如何从对话内容中提取和推断各种信息。
    通过展示客观事实和主观推断的实际案例，提高分析的一致性和准确性。
    
    主要功能：
    1. 根据字段名从FIELD_DESCRIPTIONS字典中获取字段信息
    2. 按照字段类型（客观事实、主观推断）进行分组
    3. 为每个字段生成格式化的示例文本，展示从客户话语到分析结果的映射
    4. 按分组生成Markdown格式的示例内容，便于理解和参考
    
    输入参数：
        fields: 字段名称列表，包含需要生成示例的所有字段
        
    返回值：
        格式化的Markdown字符串，包含按类型分组的字段示例：
        - 客观实际信息示例：基于客户明确告知的事实
        - 主观推断信息示例：基于对话内容分析推断的结论
        
    示例格式：
        客户说："具体内容" → 字段名：分析结果
        
    字段分类规则：
        - 客观事实：客户直接告知的信息，如姓名、年龄、职业等
        - 主观推断：需要AI分析判断的信息，如客户情绪、购买意向等
        
    使用场景：
        - 为AI专家提供分析示例指导
        - 生成客户分析报告的示例说明部分
        - 提高字段分析的准确性和一致性
        - 支持多专家协作的示例理解
    """
    examples = []

    # 按类型分组
    objective_examples = []
    subjective_examples = []

    for field in fields:
        if field in FIELD_DESCRIPTIONS:
            field_info = FIELD_DESCRIPTIONS[field]
            example = f"- 客户说：\"{field_info['example']}\" → {field}：{field_info['example']}"

            if field_info['type'] == '客观事实':
                objective_examples.append(example)
            else:
                subjective_examples.append(example)

    # 生成示例内容
    if objective_examples:
        examples.append("### 客观实际信息示例：")
        examples.extend(objective_examples)
        examples.append("")

    if subjective_examples:
        examples.append("### 主观推断信息示例：")
        examples.extend(subjective_examples)
        examples.append("")

    return "\n".join(examples)

def generate_comprehensive_summary_prompt(messages: List[BaseMessage], metrics: dict, moments_metrics: dict, userMomentsInteractions: List[MomentInteraction] = None, required_fields: List[str] = None) -> List[SystemMessage]:
    """
    生成综合分析专家的系统提示词

    该函数用于构建通用的客户分析专家提示词，将所有分析维度整合到一个专家中。
    """
    # 如果没有指定字段，使用所有字段
    if required_fields is None:
        required_fields = ALL_ANALYSIS_FIELDS

    # 提取对话内容，明确标注角色
    dialogue_content = []
    for msg in messages:
        if isinstance(msg, BaseMessage):
            content = msg.content
            msg_type = msg.type
        else:
            content = msg.get('content', '')
            msg_type = msg.get('type', '')

        # 明确标注角色
        if msg_type == 'human':
            dialogue_content.append(f"【客户】{content}")
        elif msg_type == 'ai':
            dialogue_content.append(f"【客服】{content}")
        else:
            dialogue_content.append(content)

    # 处理朋友圈数据
    moments_content = ""
    if userMomentsInteractions and len(userMomentsInteractions) > 0:
        moments_content = "### 社交媒体互动数据\n"
        moments_content += f"- **总动态数量**：{moments_metrics['moments_count']}条\n"
        moments_content += f"- **互动率**：{moments_metrics['interaction_rate']:.1%}\n"
        moments_content += f"- **最近7天动态**：{moments_metrics['recent_moments_count']}条\n"
        moments_content += f"- **互动模式**：{moments_metrics['interaction_pattern']}\n"
        moments_content += f"- **情绪趋势**：{moments_metrics['emotion_trend']}\n\n"

        # 显示最近3条动态用于分析
        moments_content += "### 最近动态内容\n"
        for i, moment in enumerate(userMomentsInteractions[-3:], 1):
            # 处理输入格式 - 支持字典和Pydantic模型
            if isinstance(moment, dict):
                user_moment = moment.get('user_moment', '')
                assistant_interaction = moment.get('assistant_interaction', '')
            else:
                user_moment = moment.user_moment
                assistant_interaction = moment.assistant_interaction

            moments_content += f"**动态{i}**：{user_moment}\n"
            moments_content += f"互动情况：{assistant_interaction}\n\n"

    system_msg = f"""
# 🎯 **客户综合分析专家**

你是一名刑侦专家级别的专业客户分析专家，擅长全方位分析客户画像和心理测写。请基于对话内容、系统指标和社交媒体数据，对客户进行综合分析。

## 📋 **输入数据**

### 对话内容
```
{chr(10).join(dialogue_content)}
```

### 系统计算的互动指标（⚠️ 请直接使用）
- **客户平均回复时间**：{metrics['avg_response_delay']}
- **客户近7日互动消息数量**：{metrics['recent_messages']}
- **客户添加联系时间**：{metrics['first_interaction_time']}
- **客户最近互动时间**：{metrics['last_interaction_time']}

{moments_content}

## 🎯 **分析维度**

请分析以下所有字段，重点关注整合所有信息生成**综合总结**：

{generate_field_descriptions(required_fields)}

## 📝 **分析原则**

### 🔍 **客观事实提取规则**
- **必须基于客户明确表达的信息**
- 如果客户没有明确提及，填写空字符串""
- **严禁猜测或推断**客观事实信息

### 🧠 **主观推断规则**
- 只能基于客户明确表达的内容进行合理推断
- 如果推断依据不足，填写空字符串""
- 不要对未提及的信息进行猜测

### 🚨 **角色识别规则**
- **客户**：标记为【客户】的消息才是客户说的话
- **客服**：标记为【客服】的消息是客服说的话，不要分析
- **只分析客户说的话**，不要分析客服说的话

### 📋 **字段填写要求**
- 系统计算的指标必须直接使用，不要修改
- 数值型字段必须是数字类型（年龄、分级、评分等）
- 所有字段都必须填写
- 客观事实无法获取时填写空字符串""
- 主观推断无法进行时填写空字符串""

### 🎯 **综合总结特别要求**
- **综合总结**字段是最重要的输出，必须基于所有非空分析字段内容生成
- 必须写成**一段流畅连贯的中文**，不要使用英文
- 使用标准MD格式，分行加粗标点等格式语法
- 内容要涵盖客户画像、需求分析、行为特征、跟进建议等关键信息
- 语言要自然流畅，避免生硬的分点罗列
- 长度要充实，至少200字以上，全面反映客户特征

请直接返回JSON格式：
```json
{generate_json_template(required_fields)}
```
"""
    return [SystemMessage(content=system_msg)]

async def analyze_comprehensive_summary(llm, messages: List[BaseMessage], metrics: dict, moments_metrics: dict, userMomentsInteractions: List[MomentInteraction] = None, required_fields: List[str] = None) -> dict:
    """
    综合分析函数：分析所有字段并生成综合总结

    该函数替代原有的5专家并行分析系统，使用单一专家进行全面分析。
    """
    try:
        # 如果没有指定字段，使用所有字段
        if required_fields is None:
            required_fields = ALL_ANALYSIS_FIELDS

        if not required_fields or not messages:
            return {}

        prompt_messages = generate_comprehensive_summary_prompt(messages, metrics, moments_metrics, userMomentsInteractions, required_fields)
        response = await llm.ainvoke(prompt_messages)
        content = getattr(response, "content", "")
        result = _safe_parse_llm_json(content)

        # 确保数字字段类型正确
        numeric_fields = ["年龄", "客户分级", "客户里程", "综合成交可能性分数", "客户近7日互动消息数量", "客户情绪评分"]
        for field in numeric_fields:
            if field in result:
                if not isinstance(result.get(field), (int, float)):
                    if field == "年龄":
                        # 年龄特殊处理：无法获取时为空字符串
                        age_value = result.get(field)
                        if isinstance(age_value, str) and age_value.strip() == "":
                            result[field] = ""
                        else:
                            result[field] = ""
                    else:
                        result[field] = 0

        return {k: v for k, v in result.items() if k in required_fields}
    except Exception as e:
        print(f"[ERROR] 综合分析失败: {e}")
        return {}

from utils.state_loader import auto_load_main_thread_state


@auto_load_main_thread_state(main_assistant_id="agent", merge_strategy="prefer_main")
async def customer_analysis_node(state: UserAnalysisstate, config: RunnableConfig) -> UserAnalysisstate:
    """
    客户分析节点 - 并行执行五个专业化agent

    注意：此节点使用 @auto_load_main_thread_state 装饰器，会自动从主 agent 的
    thread 中加载 long_term_messages，无需调用方显式传递。

    该函数是用户分析报告系统的核心节点，负责协调和执行五个专业化的AI分析专家。
    通过动态配置加载、并行执行和结果整合，实现全面的客户画像分析。
    
    主要功能：
    1. 动态加载配置文件：根据assistant_id加载对应的字段配置
    2. 智能字段分类：将配置字段按类型分类（基础信息、行为、性格、医美、自定义）
    3. 并行执行分析：同时调用五个专业AI专家进行并行分析
    4. 数据提取和预处理：计算互动指标和朋友圈指标
    5. 结果整合和验证：合并所有专家的分析结果
    6. 异常处理和兜底策略：确保系统稳定性和数据完整性
    
    输入参数：
        state: 用户分析状态，包含assistant_id、对话消息、朋友圈数据等
        config: LangGraph运行时配置，用于控制执行流程
        
    返回值：
        更新后的UserAnalysisstate，包含所有AI专家的分析结果
        
    处理流程：
        1. 配置加载：根据assistant_id动态加载字段配置文件
        2. 字段分类：将配置字段按分析类型进行分类和映射
        3. 数据提取：计算客户互动指标和朋友圈指标
        4. 并行分析：同时调用五个AI专家进行分析
        5. 结果整合：合并所有专家的分析结果
        6. 状态更新：更新分析状态并返回结果
        
    字段分类逻辑：
        - 基础信息字段：客户基本信息、来源渠道等
        - 行为分析字段：客户行为、转化潜力、互动特征等
        - 性格画像字段：性格特征、情绪状态、社交行为等
        - 医美专业字段：医美项目历史、合规提醒、跟进建议等
        - 自定义字段：业务扩展和定制化分析需求
        
    并行执行策略：
        - 五个AI专家同时执行，提高分析效率
        - 支持异步调用，避免阻塞主流程
        - 异常隔离，单个专家失败不影响其他专家
        
    配置管理：
        - 支持动态配置文件加载
        - 提供默认配置兜底
        - 配置文件格式验证和错误处理
        
    异常处理：
        - 配置文件加载失败：使用默认配置
        - 字段配置缺失：使用标准字段集
        - 单个专家失败：记录错误并继续执行
        - 数据验证失败：使用默认值或空值
        
    使用场景：
        - 客户全面画像分析
        - 多维度客户数据收集
        - 客户行为模式识别
        - 客户转化潜力评估
        - 医美专业咨询分析
        - 业务扩展和定制化分析
    """
    try:
        # 1. 加载配置文件
        assistant_id = state.get("assistant_id")
        if not assistant_id:
            return {
                "long_term_messages": state.get("long_term_messages", []) or [],
                "user_analysis_reports_output": [],
                "userMomentsInteractions": state.get("userMomentsInteractions", []),
                "error_message": "缺少assistant_id"
            }

        import os
        import json
        import asyncio

        current_dir = os.path.dirname(os.path.abspath(__file__))
        config_file_path = os.path.join(current_dir, "report_tokens_config", f"{assistant_id}.json")

        # 默认使用全部字段配置
        user_analysis_reports_input = DEFAULT_ANALYSIS_FIELDS_INPUT

        # 尝试加载配置文件
        if os.path.exists(config_file_path):
            try:
                config_data = await asyncio.to_thread(
                    lambda: json.load(open(config_file_path, 'r', encoding='utf-8'))
                )

                if "config" in config_data and "user_analysis_reports_input" in config_data["config"]:
                    config_fields = config_data["config"]["user_analysis_reports_input"]
                    if config_fields and len(config_fields) > 0:
                        user_analysis_reports_input = config_fields
                        print(f"[INFO] 加载配置: {assistant_id}.json, 字段数: {len(config_fields)}")
            except Exception as e:
                print(f"[WARN] 配置文件加载失败，使用默认配置: {e}")

        userMomentsInteractions = state.get("userMomentsInteractions", [])

        # 2. 提取字段信息（简化版）
        all_input_fields = []  # 预定义字段
        custom_fields = []     # 自定义字段
        field_mapping = {}     # key -> label 映射

        for field in user_analysis_reports_input:
            if isinstance(field, dict):
                key = field.get("key", "")
                label = field.get("label", "")
            else:
                key = getattr(field, "key", "")
                label = getattr(field, "label", "")

            if not label:
                continue

            field_mapping[key] = label

            # 预定义字段 vs 自定义字段
            if key in OPTIONAL_FIELDS_BY_KEY:
                all_input_fields.append(label)
            else:
                custom_fields.append(label)

        print(f"[INFO] 字段统计 - 预定义:{len(all_input_fields)}, 自定义:{len(custom_fields)}, 总计:{len(all_input_fields)+len(custom_fields)}")

        # 3. 获取对话消息和计算指标
        messages = state.get("long_term_messages", []) or []
        if not messages:
            print("[WARN] 没有对话历史，将基于空数据分析")

        metrics = extract_interaction_metrics(messages)
        moments_metrics = extract_moments_metrics(userMomentsInteractions)

        # 创建LLM实例 - 从 config.configurable 读取（已由 multi_assistant_config_manager 合并默认值）
        model_provider = config.get("configurable", {}).get("model_provider", "openrouter")
        model_name = config.get("configurable", {}).get("analysis_model", "google/gemini-2.5-flash-preview-09-2025")

        print(f"[INFO] Report Agent 使用模型: {model_provider}/{model_name}")

        llm = create_llm(
            model_provider=model_provider,
            model_name=model_name,
            temperature=0.7,
        )

        # 如果没有任务，返回空结果
        if not all_input_fields and not custom_fields:
            print("[WARN] 没有需要分析的字段")
            return {
                "assistant_id": assistant_id,
                "long_term_messages": messages,
                "user_analysis_reports_output": [],
                "userMomentsInteractions": state.get("userMomentsInteractions", []),
                "error_message": None
            }

        # 4. 执行综合分析
        all_analysis_fields = all_input_fields + custom_fields
        analysis_data = await analyze_comprehensive_summary(
            llm, messages, metrics, moments_metrics, userMomentsInteractions, all_analysis_fields
        )

        print(f"[INFO] 分析完成，获得 {len(analysis_data)} 个字段结果")

        # 5. 构建输出 - 只返回综合总结字段
        overall_summary = analysis_data.get("综合总结", "")

        if not overall_summary:
            print("[WARN] 没有生成综合总结，尝试基于其他字段生成")
            # 如果没有直接的综合总结，基于其他非空字段生成简单总结
            non_empty_fields = {k: v for k, v in analysis_data.items() if v and str(v).strip()}
            if non_empty_fields:
                summary_parts = []
                for field, value in non_empty_fields.items():
                    if field != "综合总结" and value:
                        summary_parts.append(f"{field}：{value}")
                overall_summary = "基于客户信息分析：" + "；".join(summary_parts[:10])  # 限制长度
            else:
                overall_summary = "暂时无法获取充分的客户信息进行分析。"

        print(f"[INFO] 综合总结生成完成，长度: {len(overall_summary)} 字符")

        # 构建单一字段输出
        user_analysis_reports_output = [
            AnalysisFieldOutput(
                key="overall_summary",
                label="综合总结",
                context=overall_summary,
                explanation="基于所有非空分析字段内容，生成一段流畅连贯的中文总结，使用标准MD格式，避免使用英文",
                position=54
            )
        ]

        return {
            "assistant_id": assistant_id,
            "long_term_messages": messages,
            "user_analysis_reports_output": user_analysis_reports_output,
            "userMomentsInteractions": state.get("userMomentsInteractions", []),
            "error_message": None
        }
        
    except Exception as e:
        return {
            "assistant_id": state.get("assistant_id"),
            "long_term_messages": state.get("long_term_messages", []) or [],
            "user_analysis_reports_output": [],
            "userMomentsInteractions": state.get("userMomentsInteractions", []),
            "error_message": f"客户分析失败: {str(e)}"
        }

# 构建图 - 单一节点完成所有任务
user_analysis_graph = (
    StateGraph(input=UserAnalysisInput,
               state_schema=UserAnalysisstate,
               output=UserAnalysisOutput)
    .add_node("customer_analysis", customer_analysis_node)
    .add_edge(START, "customer_analysis")
    .add_edge("customer_analysis", END)
    .compile()
)