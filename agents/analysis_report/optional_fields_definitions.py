"""客户分析报告需要的所有常量信息均在此文件中定义"""

"""
可选字段定义表

用途：
- 为“可选字段”提供 key → 默认 label / explanation / type 的定义，便于在未提供或需要兜底时使用。
- 与后端约定结构保持一致：{"field","key","label","explanation","type"}

说明：
- field 固定为 "可选字段"，type 固定为字符串 "1"。
- 若后端输入中已提供 label/explanation，则优先使用后端提供的，缺失时再用此处的默认值。
"""
import re
from typing import Dict, List, Optional

OPTIONAL_FIELDS_DEFINITIONS: List[Dict[str, str]] = [
    # 基础信息
    {"key": "name", "label": "姓名/称呼", "explanation": "客户的姓名或常用称呼"},
    {"key": "gender", "label": "性别", "explanation": "客户的性别"},
    {"key": "age", "label": "年龄", "explanation": "客户的年龄（6-90）"},
    {"key": "birthday", "label": "生日", "explanation": "客户生日（如8月2日）"},
    {"key": "city", "label": "城市/住址", "explanation": "客户所在的城市或住址"},
    {"key": "phone", "label": "手机号", "explanation": "客户的手机号码"},
    {"key": "zodiac", "label": "星座", "explanation": "客户的星座"},
    {"key": "occupation", "label": "职业", "explanation": "客户的职业"},
    {"key": "identity_label", "label": "身份标签", "explanation": "客户的社会身份标签（如白领/宝妈/学生）"},
    {"key": "spouse_job", "label": "配偶职业", "explanation": "客户配偶的职业"},
    {"key": "children_job", "label": "子女职业", "explanation": "客户子女的职业/学业状况"},
    {"key": "assets", "label": "资产状况", "explanation": "客户综合消费能力概述"},
    {"key": "health_status", "label": "客户健康状况", "explanation": "身体健康状况和注意事项"},
    {"key": "special_period", "label": "客户特殊时期", "explanation": "特殊生理/心理状态或时期"},
    {"key": "special_beliefs", "label": "客户特殊信仰事宜", "explanation": "客户的特殊信仰/习惯"},

    # 来源进度
    {"key": "source_channel", "label": "客户来源渠道", "explanation": "客户来源渠道（如小红书/朋友推荐/抖音）"},
    {"key": "customer_level", "label": "客户分级", "explanation": "客户需求明确程度（0-3）"},
    {"key": "customer_journey", "label": "客户里程", "explanation": "邀约/到店/消费进度（0-3）"},

    # 需求偏好
    {"key": "desired_products", "label": "客户想预约的产品/服务", "explanation": "客户明确想要的产品或服务"},
    {"key": "needs", "label": "客户需求", "explanation": "客户表达的需求（如改善、提升）"},
    {"key": "pain_points", "label": "客户痛点", "explanation": "客户具体问题或困扰"},
    {"key": "emotional_motivation", "label": "客户需求的情绪动机", "explanation": "客户需求背后的情绪动机"},
    {"key": "expected_effect", "label": "客户期望效果", "explanation": "客户期望达到的效果"},
    {"key": "past_experiences", "label": "客户相关历史经历", "explanation": "客户过往的相关经历"},
    {"key": "satisfaction_with_past", "label": "客户对过往经历的满意度", "explanation": "对历史经历的满意度评价"},
    {"key": "adverse_experience", "label": "客户的不良体验", "explanation": "过往的不良体验"},
    {"key": "service_providers", "label": "客户接触过的服务商", "explanation": "历史服务提供商名称"},
    {"key": "service_frequency", "label": "客户服务频率", "explanation": "历史服务的时间频率"},
    {"key": "risk_aversion", "label": "客户风险抗拒情绪", "explanation": "对风险/不确定性的抗拒情绪"},
    {"key": "risk_items", "label": "风险项", "explanation": "相关风险项评估"},

    # 消费能力
    {"key": "budget_range", "label": "客户预算区间", "explanation": "客户的预算范围"},
    {"key": "decision_deadline", "label": "客户决策时限", "explanation": "客户的决策周期（如1-2周）"},
    {"key": "willingness_to_pay", "label": "客户支付意愿", "explanation": "客户的支付意愿（高/中/低）"},
    {"key": "payment_barriers", "label": "阻碍客户支付的原因", "explanation": "客户的支付障碍（如价格/恢复期）"},
    {"key": "lead_score", "label": "综合成交可能性分数", "explanation": "0-100分的成交可能性评估"},
    {"key": "repurchase_potential_12m", "label": "十二个月复购潜力", "explanation": "未来12个月复购潜力"},
    {"key": "spending_autonomy", "label": "客户自主消费能力", "explanation": "客户的消费决策权程度"},
    {"key": "avg_spend_medical_beauty", "label": "客户业务平均消费金额", "explanation": "业务相关的平均消费水平"},
    {"key": "loyalty", "label": "客户对店忠诚度", "explanation": "客户对门店的忠诚度"},

    # 互动数据
    {"key": "wechat_added_at", "label": "客户添加微信时间", "explanation": "首次添加微信的时间（系统计算）"},
    {"key": "avg_response_time", "label": "客户平均回复时间", "explanation": "客户的平均回复延迟（系统计算）"},
    {"key": "recent_msg_count_7d", "label": "客户近7日互动消息数量", "explanation": "近7天用户消息条数（系统计算）"},
    {"key": "call_stats", "label": "客户来电通话次数与总时长", "explanation": "通话次数与总时长统计"},
    {"key": "last_interaction_at", "label": "客户最近互动时间", "explanation": "最后互动时间（系统计算）"},
    {"key": "chat_topics", "label": "客户聊天兴趣话题", "explanation": "聊天关注的话题"},
    {"key": "chat_keywords", "label": "客户聊天高频关键词", "explanation": "聊天中的高频词"},
    {"key": "moments_interaction_direction", "label": "朋友圈互动方向", "explanation": "朋友圈与助手的互动统计与方向"},
    {"key": "moments_interest_topics", "label": "朋友圈兴趣主题", "explanation": "朋友圈体现的兴趣主题"},
    {"key": "moments_summary", "label": "朋友圈画像总结", "explanation": "朋友圈内容所体现的人设/画像总结"},

    # 个性情绪
    {"key": "emotion_score", "label": "客户情绪评分", "explanation": "客户的情绪评分（1-100）"},
    {"key": "personality_brief", "label": "客户性格简评", "explanation": "基于OCEAN维度的性格简评"},
    {"key": "decision_style", "label": "客户决策风格", "explanation": "客户的决策偏好/风格"},
    {"key": "emotion_tone", "label": "客户情绪基调", "explanation": "对话/朋友圈的情绪基调"},

    # 综合总结与建议
    {"key": "overall_summary", "label": "综合总结", "explanation": "基于所有非空分析字段内容，生成一段流畅连贯的中文总结，使用标准MD格式，避免使用英文"},
    {"key": "action_1", "label": "动作一与建议时间", "explanation": "首要跟进行动与建议时间点"},
    {"key": "action_2", "label": "动作二与建议时间", "explanation": "次要跟进行动与建议时间点"},
    {"key": "alternatives", "label": "备选方案", "explanation": "可替代的策略或方案"},
]


# 便于按 key 快速取默认值
OPTIONAL_FIELDS_BY_KEY: Dict[str, Dict[str, str]] = {i["key"]: i for i in OPTIONAL_FIELDS_DEFINITIONS}

# 所有分析字段的键名字典
ANALYSIS_FIELDS = {
    # 基础信息
    "basic_info": [
        "姓名/称呼",
        "性别",
        "年龄",
        "生日",
        "城市/住址",
        "手机号",
        "星座",
        "职业",
        "身份标签",
        "配偶职业",
        "子女职业",
        "资产状况",
        "客户健康状况",
        "客户特殊时期",
        "客户特殊信仰事宜"
    ],

    # 来源进度
    "source_progress": [
        "客户来源渠道",
        "客户分级",
        "客户里程"
    ],

    # 需求偏好
    "needs_preferences": [
        "客户想预约的产品/服务",
        "客户需求",
        "客户痛点",
        "客户需求的情绪动机",
        "客户期望效果",
        "客户相关历史经历",
        "客户对过往经历的满意度",
        "客户的不良体验",
        "客户接触过的服务商",
        "客户服务频率",
        "客户风险抗拒情绪",
        "风险项"
    ],

    # 消费能力
    "consumption_ability": [
        "客户预算区间",
        "客户决策时限",
        "客户支付意愿",
        "阻碍客户支付的原因",
        "综合成交可能性分数",
        "十二个月复购潜力",
        "客户自主消费能力",
        "客户平均消费金额",
        "客户对店忠诚度"
    ],

    # 互动数据
    "interaction_data": [
        "客户添加微信时间",
        "客户平均回复时间",
        "客户近7日互动消息数量",
        "客户来电通话次数与总时长",
        "客户最近互动时间",
        "客户聊天兴趣话题",
        "客户聊天高频关键词",
        "朋友圈互动方向",
        "朋友圈兴趣主题",
        "朋友圈画像总结"
    ],

    # 个性情绪
    "personality_emotion": [
        "客户情绪评分",
        "客户性格简评",
        "客户决策风格",
        "客户情绪基调"
    ],

    # 综合总结与建议
    "summary_suggestions": [
        "综合总结",
        "动作一与建议时间",
        "动作二与建议时间",
        "备选方案"
    ]
}

# 所有字段的完整列表（去重）
ALL_ANALYSIS_FIELDS = list(set(
    ANALYSIS_FIELDS["basic_info"] +
    ANALYSIS_FIELDS["source_progress"] +
    ANALYSIS_FIELDS["needs_preferences"] +
    ANALYSIS_FIELDS["consumption_ability"] +
    ANALYSIS_FIELDS["interaction_data"] +
    ANALYSIS_FIELDS["personality_emotion"] +
    ANALYSIS_FIELDS["summary_suggestions"]
))

# 英文到中文字段名映射（输入为英文时映射到内部中文字段）。
# 英文字段将先规范化为 snake_case 再匹配。
EN_TO_CN_FIELD_MAP = {
    # basic_info - 基础信息
    "name": "姓名/称呼",
    "nickname": "姓名/称呼",
    "gender": "性别",
    "age": "年龄",
    "birthday": "生日",
    "city": "城市/住址",
    "address": "城市/住址",
    "phone": "手机号",
    "mobile": "手机号",
    "zodiac": "星座",
    "job": "职业",
    "occupation": "职业",
    "identity_label": "身份标签",
    "persona_label": "身份标签",
    "spouse_job": "配偶职业",
    "children_job": "子女职业",
    "assets": "资产状况",
    "asset_status": "资产状况",
    "chronic_diseases": "客户健康状况",
    "pregnancy_lactation": "客户特殊时期",
    "special_beliefs": "客户特殊信仰事宜",

    # source_progress - 来源进度
    "source_channel": "客户来源渠道",
    "acquisition_channel": "客户来源渠道",
    "customer_level": "客户分级",
    "customer_tier": "客户分级",
    "customer_journey": "客户里程",

    # needs_preferences - 需求偏好
    "desired_projects": "客户想预约的产品/服务",
    "intended_projects": "客户想预约的产品/服务",
    "needs": "客户需求",
    "pain_points": "客户痛点",
    "emotional_motivation": "客户需求的情绪动机",
    "expected_effect": "客户期望效果",
    "past_procedures": "客户相关历史经历",
    "satisfaction_with_past": "客户对过往经历的满意度",
    "adverse_experience": "客户的不良体验",
    "institutions": "客户接触过的服务商",
    "procedure_frequency": "客户服务频率",
    "trauma_aversion": "客户风险抗拒情绪",
    "risk_items": "风险项",

    # consumption_ability - 消费能力
    "budget_range": "客户预算区间",
    "decision_deadline": "客户决策时限",
    "willingness_to_pay": "客户支付意愿",
    "payment_barriers": "阻碍客户支付的原因",
    "lead_score": "综合成交可能性分数",
    "repurchase_potential_12m": "十二个月复购潜力",
    "spending_autonomy": "客户自主消费能力",
    "avg_spend_medical_beauty": "客户平均消费金额",
    "loyalty": "客户对店忠诚度",

    # interaction_data - 互动数据
    "wechat_added_at": "客户添加微信时间",
    "avg_response_time": "客户平均回复时间",
    "recent_msg_count_7d": "客户近7日互动消息数量",
    "call_stats": "客户来电通话次数与总时长",
    "last_interaction_at": "客户最近互动时间",
    "chat_topics": "客户聊天兴趣话题",
    "chat_keywords": "客户聊天高频关键词",
    "moments_interaction_direction": "朋友圈互动方向",
    "moments_interest_topics": "朋友圈兴趣主题",
    "moments_summary": "朋友圈画像总结",

    # personality_emotion - 个性情绪
    "emotion_score": "客户情绪评分",
    "personality_brief": "客户性格简评",
    "decision_style": "客户决策风格",
    "emotion_tone": "客户情绪基调",

    # summary_suggestions - 综合总结与建议
    "overall_summary": "综合总结",
    "action_1": "动作一与建议时间",
    "action_2": "动作二与建议时间",
    "alternatives": "备选方案",
}


def _to_snake_case(key: str) -> str:
    """将可能的 camelCase/空格/符号 英文key 规范化为 snake_case 小写，便于映射。"""
    if not isinstance(key, str):
        return ""
    s = re.sub(r"[\s\-\/]+", "_", key)
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
    return s.lower()


def map_optional_fields_to_chinese(optional_fields: Optional[List[str]]) -> List[str]:
    """将英文可选字段列表映射为内部中文字段名。保留原始合法中文，忽略无法识别的英文。"""
    if not optional_fields:
        return []
    mapped: List[str] = []
    seen = set()
    for f in optional_fields:
        if not isinstance(f, str):
            continue
        if f in ALL_ANALYSIS_FIELDS:
            if f not in seen:
                seen.add(f)
                mapped.append(f)
            continue
        norm = _to_snake_case(f)
        cn = EN_TO_CN_FIELD_MAP.get(norm)
        if cn and cn not in seen:
            seen.add(cn)
            mapped.append(cn)
    return mapped

DEFAULT_ANALYSIS_FIELDS = [
    # 基础信息
    "姓名/称呼",
    "性别",
    "年龄",
    "生日",
    "城市/住址",
    "手机号",
    "星座",
    "职业",
    "身份标签",
    "配偶职业",
    "子女职业",
    "资产状况",
    "客户健康状况",
    "客户特殊时期",
    "客户特殊信仰事宜",

    # 来源进度
    "客户来源渠道",
    "客户分级",
    "客户里程",

    # 需求偏好
    "客户想预约的产品/服务",
    "客户需求",
    "客户痛点",
    "客户需求的情绪动机",
    "客户期望效果",
    "客户相关历史经历",
    "客户对过往经历的满意度",
    "客户的不良体验",
    "客户接触过的服务商",
    "客户服务频率",
    "客户风险抗拒情绪",
    "风险项",

    # 消费能力
    "客户预算区间",
    "客户决策时限",
    "客户支付意愿",
    "阻碍客户支付的原因",
    "综合成交可能性分数",
    "十二个月复购潜力",
    "客户自主消费能力",
    "客户平均消费金额",
    "客户对店忠诚度",

    # 互动数据
    "客户添加微信时间",
    "客户平均回复时间",
    "客户近7日互动消息数量",
    "客户来电通话次数与总时长",
    "客户最近互动时间",
    "客户聊天兴趣话题",
    "客户聊天高频关键词",
    "朋友圈互动方向",
    "朋友圈兴趣主题",
    "朋友圈画像总结",

    # 个性情绪
    "客户情绪评分",
    "客户性格简评",
    "客户决策风格",
    "客户情绪基调",

    # 综合总结与建议
    "综合总结",
    "动作一与建议时间",
    "动作二与建议时间",
    "备选方案"
]

# 字段描述字典 - 包含每个字段的详细说明和示例
FIELD_DESCRIPTIONS = {
    # 基础信息
    "姓名/称呼": {
        "description": "客户真实姓名或常用称呼",
        "example": "张女士、李总",
        "type": "客观事实"
    },
    "性别": {
        "description": "男/女，基于称呼和对话内容获取",
        "example": "男、女",
        "type": "客观事实"
    },
    "年龄": {
        "description": "6-90的数字，基于生日或对话内容获取",
        "example": "28",
        "type": "客观事实"
    },
    "生日": {
        "description": "格式X月X日",
        "example": "8月2日",
        "type": "客观事实"
    },
    "城市/住址": {
        "description": "具体位置",
        "example": "成都春熙路、北京朝阳区",
        "type": "客观事实"
    },
    "手机号": {
        "description": "11位手机号码",
        "example": "137 2344 6712",
        "type": "客观事实"
    },
    "星座": {
        "description": "根据生日计算或对话推测",
        "example": "水瓶座",
        "type": "主观推断"
    },
    "职业": {
        "description": "具体职业",
        "example": "互联网产品经理、医生",
        "type": "客观事实"
    },
    "身份标签": {
        "description": "社会角色",
        "example": "白领、宝妈、学生",
        "type": "主观推断"
    },
    "配偶职业": {
        "description": "配偶的职业",
        "example": "工程师、教师",
        "type": "客观事实"
    },
    "子女职业": {
        "description": "子女情况",
        "example": "大学生、高中生",
        "type": "客观事实"
    },
    "资产状况": {
        "description": "综合消费能力",
        "example": "有房有车、小康家庭",
        "type": "主观推断"
    },
    "客户健康状况": {
        "description": "身体健康状况和相关注意事项",
        "example": "高血压、糖尿病、无",
        "type": "客观事实"
    },
    "客户特殊时期": {
        "description": "特殊生理/心理状态或时期",
        "example": "孕期、哺乳期、康复期、无",
        "type": "客观事实"
    },
    "客户特殊信仰事宜": {
        "description": "客户的特殊信仰/习惯",
        "example": "素食主义、宗教信仰、无",
        "type": "客观事实"
    },

    # 来源进度
    "客户来源渠道": {
        "description": "获客渠道",
        "example": "小红书、朋友推荐、抖音",
        "type": "客观事实"
    },
    "客户分级": {
        "description": "0-3数字，0=尚未明确需求，1=已邀约成功到店，2=邀约成功但未到店，3=明确提出需求",
        "example": "3",
        "type": "主观推断"
    },
    "客户里程": {
        "description": "0-3数字，0=尚未邀约，1=首次邀约，2=二次到店，3=已消费",
        "example": "1",
        "type": "主观推断"
    },

    # 需求偏好
    "客户想预约的产品/服务": {
        "description": "明确的产品或服务需求",
        "example": "咨询服务、体验课程",
        "type": "客观事实"
    },
    "客户需求": {
        "description": "客户表达的需求",
        "example": "想改善、想提升",
        "type": "客观事实"
    },
    "客户痛点": {
        "description": "具体问题或困扰",
        "example": "效率低、体验差",
        "type": "客观事实"
    },
    "客户需求的情绪动机": {
        "description": "情绪驱动",
        "example": "自卑、焦虑、追求完美",
        "type": "主观推断"
    },
    "客户期望效果": {
        "description": "预期效果",
        "example": "看起来更好、感觉更佳",
        "type": "客观事实"
    },
    "客户相关历史经历": {
        "description": "客户明确提到的历史经历",
        "example": "之前用过类似服务、有相关经验",
        "type": "客观事实"
    },
    "客户对过往经历的满意度": {
        "description": "客户明确表达的评价",
        "example": "很满意、一般、不满意",
        "type": "客观事实"
    },
    "客户的不良体验": {
        "description": "过往的不良体验",
        "example": "服务差、效果不佳、沟通不畅",
        "type": "客观事实"
    },
    "客户接触过的服务商": {
        "description": "历史服务提供商名称",
        "example": "某某公司、某某机构",
        "type": "客观事实"
    },
    "客户服务频率": {
        "description": "历史服务的时间频率",
        "example": "每年2次、半年一次",
        "type": "客观事实"
    },
    "客户风险抗拒情绪": {
        "description": "对风险/不确定性的抗拒情绪",
        "example": "害怕失败、担心损失",
        "type": "主观推断"
    },
    "风险项": {
        "description": "相关风险项评估",
        "example": "预算风险、时间风险",
        "type": "客观事实"
    },

    # 消费能力
    "客户预算区间": {
        "description": "消费范围",
        "example": "5k-1w、2w以上",
        "type": "客观事实"
    },
    "客户决策时限": {
        "description": "决策周期",
        "example": "1-2周、本月内",
        "type": "主观推断"
    },
    "客户支付意愿": {
        "description": "高/中/低",
        "example": "高、中、低",
        "type": "主观推断"
    },
    "阻碍客户支付的原因": {
        "description": "消费阻力",
        "example": "价格、恢复时间长、担心效果",
        "type": "主观推断"
    },
    "综合成交可能性分数": {
        "description": "0-100分数字",
        "example": "85",
        "type": "主观推断"
    },
    "十二个月复购潜力": {
        "description": "复购可能性评估",
        "example": "高潜、中潜、低潜",
        "type": "主观推断"
    },
    "客户自主消费能力": {
        "description": "决策权评估",
        "example": "完全自主、需要家人同意",
        "type": "主观推断"
    },
    "客户平均消费金额": {
        "description": "相关服务的平均消费水平",
        "example": "每次5k-1w、每次2w以上",
        "type": "主观推断"
    },
    "客户对店忠诚度": {
        "description": "忠诚度等级",
        "example": "高、中、低",
        "type": "主观推断"
    },

    # 互动数据
    "客户添加微信时间": {
        "description": "首次接触时间",
        "example": "2024-01-15 14:30",
        "type": "系统计算"
    },
    "客户平均回复时间": {
        "description": "响应速度",
        "example": "3分钟",
        "type": "系统计算"
    },
    "客户近7日互动消息数量": {
        "description": "活跃度指标",
        "example": "9",
        "type": "系统计算"
    },
    "客户来电通话次数与总时长": {
        "description": "通话统计",
        "example": "2次，总计25分钟",
        "type": "客观事实"
    },
    "客户最近互动时间": {
        "description": "最后活跃时间",
        "example": "2024-01-20 16:45",
        "type": "系统计算"
    },
    "客户聊天兴趣话题": {
        "description": "关注话题",
        "example": "护肤、减肥、抗衰",
        "type": "主观推断"
    },
    "客户聊天高频关键词": {
        "description": "多次提到的词",
        "example": "效果、价格、安全",
        "type": "主观推断"
    },
    "朋友圈互动方向": {
        "description": "基于助手互动记录的详细统计，包括点赞数量、评论数量、点赞+评论数量、未互动数量，以及相应的点赞率、评论率等，如'互动详情：点赞4条, 评论4条, 点赞+评论4条, 未互动1条 | 点赞率：80.0% | 评论率：80.0% | 综合互动率：80.0%'",
        "example": "互动详情：点赞2条, 评论1条, 点赞+评论2条, 未互动1条 | 点赞率：80.0% | 评论率：80.0% | 综合互动率：80.0%",
        "type": "客观事实"
    },
    "朋友圈兴趣主题": {
        "description": "基于生活方式推断",
        "example": "健身、旅游、美食、宠物、母婴",
        "type": "主观推断"
    },
    "朋友圈画像总结": {
        "description": "性格与生活方式特征",
        "example": "积极向上、注重生活品质",
        "type": "主观推断"
    },

    # 个性情绪
    "客户情绪评分": {
        "description": "1-100数字，基于整体情绪状态评估",
        "example": "85",
        "type": "主观推断"
    },
    "客户性格简评": {
        "description": "基于OCEAN五大维度分析",
        "example": "外向开放型、谨慎尽责型",
        "type": "主观推断"
    },
    "客户决策风格": {
        "description": "基于决策模式分析",
        "example": "对比型、冲动型、理性型",
        "type": "主观推断"
    },
    "客户情绪基调": {
        "description": "客户明确表达的情绪状态",
        "example": "放松、焦虑、兴奋、平静",
        "type": "客观事实"
    },

    # 综合总结与建议
    "综合总结": {
        "description": "基于所有非空分析字段内容，生成一段流畅连贯的中文总结，使用标准MD格式，避免使用英文",
        "example": "该客户为55岁男性程序员，长期熬夜工作导致皮肤老化暗沉问题明显，具备充足预算且注重效果。建议重点推荐光子嫩肤等非侵入式抗衰项目，强调便捷性和恢复期短的优势适合忙碌职业人群。沟通时应从职业特性切入建立共鸣，提供同龄人成功案例佐证效果，重点关注其对效果自然度和恢复时间的顾虑，制定个性化方案。",
        "type": "主观推断"
    },
    "动作一与建议时间": {
        "description": "首要跟进行动与建议时间点",
        "example": "明天下午电话跟进",
        "type": "主观推断"
    },
    "动作二与建议时间": {
        "description": "次要跟进行动与建议时间点",
        "example": "本周末发送项目介绍",
        "type": "主观推断"
    },
    "备选方案": {
        "description": "可替代的策略或方案",
        "example": "如预算不足可推荐基础项目",
        "type": "主观推断"
    }
}


def _to_snake_case(name: str) -> str:
    """Convert a string to snake_case."""
    # Replace spaces and special characters with underscores
    s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    s2 = re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1)
    # Replace Chinese characters and special symbols with underscores
    s3 = re.sub(r'[^a-zA-Z0-9_]', '_', s2)
    # Remove multiple consecutive underscores
    s4 = re.sub(r'_+', '_', s3)
    # Remove leading and trailing underscores
    return s4.strip('_').lower()
from pydantic import BaseModel, Field
class AnalysisField(BaseModel):
    key: str = Field(..., description="字段键名")
    label: str = Field(..., description="字段标签")
    explanation: str = Field(..., description="字段说明")
    position: int = Field(..., description="字段位置")

# 默认分析字段输入配置
DEFAULT_ANALYSIS_FIELDS_INPUT = [
    # 基础信息
    AnalysisField(
        key="name",
        label="姓名/称呼",
        explanation="客户的姓名或常用称呼",
        position=1
    ),
    AnalysisField(
        key="gender",
        label="性别",
        explanation="客户的性别",
        position=2
    ),
    AnalysisField(
        key="age",
        label="年龄",
        explanation="客户的年龄（6-90）",
        position=3
    ),
    AnalysisField(
        key="birthday",
        label="生日",
        explanation="客户生日（如8月2日）",
        position=4
    ),
    AnalysisField(
        key="city",
        label="城市/住址",
        explanation="客户所在的城市或住址",
        position=5
    ),
    AnalysisField(
        key="phone",
        label="手机号",
        explanation="客户的手机号码",
        position=6
    ),
    AnalysisField(
        key="zodiac",
        label="星座",
        explanation="客户的星座",
        position=7
    ),
    AnalysisField(
        key="occupation",
        label="职业",
        explanation="客户的职业",
        position=8
    ),
    AnalysisField(
        key="identity_label",
        label="身份标签",
        explanation="客户的社会身份标签（如白领/宝妈/学生）",
        position=9
    ),
    AnalysisField(
        key="spouse_job",
        label="配偶职业",
        explanation="客户配偶的职业",
        position=10
    ),
    AnalysisField(
        key="children_job",
        label="子女职业",
        explanation="客户子女的职业/学业状况",
        position=11
    ),
    AnalysisField(
        key="assets",
        label="资产状况",
        explanation="客户综合消费能力概述",
        position=12
    ),
    AnalysisField(
        key="health_status",
        label="客户健康状况",
        explanation="身体健康状况和相关注意事项",
        position=13
    ),
    AnalysisField(
        key="special_period",
        label="客户特殊时期",
        explanation="特殊生理/心理状态或时期",
        position=14
    ),
    AnalysisField(
        key="special_beliefs",
        label="客户特殊信仰事宜",
        explanation="客户的特殊信仰/习惯",
        position=15
    ),
    
    # 来源进度
    AnalysisField(
        key="source_channel",
        label="客户来源渠道",
        explanation="客户来源渠道（如小红书/朋友推荐/抖音）",
        position=16
    ),
    AnalysisField(
        key="customer_level",
        label="客户分级",
        explanation="客户需求明确程度（0-3）",
        position=17
    ),
    AnalysisField(
        key="customer_journey",
        label="客户里程",
        explanation="邀约/到店/消费进度（0-3）",
        position=18
    ),
    
    # 需求偏好
    AnalysisField(
        key="desired_products",
        label="客户想预约的产品/服务",
        explanation="客户明确想要的产品或服务",
        position=19
    ),
    AnalysisField(
        key="needs",
        label="客户需求",
        explanation="客户表达的需求（如改善、提升）",
        position=20
    ),
    AnalysisField(
        key="pain_points",
        label="客户痛点",
        explanation="客户具体问题或困扰",
        position=21
    ),
    AnalysisField(
        key="emotional_motivation",
        label="客户需求的情绪动机",
        explanation="客户需求背后的情绪动机",
        position=22
    ),
    AnalysisField(
        key="expected_effect",
        label="客户期望效果",
        explanation="客户期望达到的效果",
        position=23
    ),
    AnalysisField(
        key="past_experiences",
        label="客户相关历史经历",
        explanation="客户过往的相关经历",
        position=24
    ),
    AnalysisField(
        key="satisfaction_with_past",
        label="客户对过往经历的满意度",
        explanation="对历史经历的满意度评价",
        position=25
    ),
    AnalysisField(
        key="adverse_experience",
        label="客户的不良体验",
        explanation="过往的不良体验",
        position=26
    ),
    AnalysisField(
        key="service_providers",
        label="客户接触过的服务商",
        explanation="历史服务提供商名称",
        position=27
    ),
    AnalysisField(
        key="service_frequency",
        label="客户服务频率",
        explanation="历史服务的时间频率",
        position=28
    ),
    AnalysisField(
        key="risk_aversion",
        label="客户风险抗拒情绪",
        explanation="对风险/不确定性的抗拒情绪",
        position=29
    ),
     AnalysisField(
        key="risk_items",
        label="风险项",
        explanation="相关风险项评估",
        position=30
     ),
     
     # 消费能力
     AnalysisField(
        key="budget_range",
        label="客户预算区间",
        explanation="客户的预算范围",
        position=31
     ),
     AnalysisField(
        key="decision_deadline",
        label="客户决策时限",
        explanation="客户的决策周期（如1-2周）",
        position=32
     ),
     AnalysisField(
        key="willingness_to_pay",
        label="客户支付意愿",
        explanation="客户的支付意愿（高/中/低）",
        position=33
     ),
     AnalysisField(
        key="payment_barriers",
        label="阻碍客户支付的原因",
        explanation="客户的支付障碍（如价格/恢复期）",
        position=34
     ),
     AnalysisField(
        key="lead_score",
        label="综合成交可能性分数",
        explanation="0-100分的成交可能性评估",
        position=35
     ),
     AnalysisField(
        key="repurchase_potential_12m",
        label="十二个月复购潜力",
        explanation="未来12个月复购潜力",
        position=36
     ),
     AnalysisField(
        key="spending_autonomy",
        label="客户自主消费能力",
        explanation="客户的消费决策权程度",
        position=37
     ),
     AnalysisField(
        key="avg_spend",
        label="客户平均消费金额",
        explanation="相关服务的平均消费水平",
        position=38
     ),
     AnalysisField(
        key="loyalty",
        label="客户对店忠诚度",
        explanation="客户对门店的忠诚度",
        position=39
     ),
     
     # 互动数据
     AnalysisField(
        key="wechat_added_at",
        label="客户添加微信时间",
        explanation="首次添加微信的时间（系统计算）",
        position=40
     ),
     AnalysisField(
        key="avg_response_time",
        label="客户平均回复时间",
        explanation="客户的平均回复延迟（系统计算）",
        position=41
     ),
     AnalysisField(
        key="recent_msg_count_7d",
        label="客户近7日互动消息数量",
        explanation="近7天用户消息条数（系统计算）",
        position=42
     ),
     AnalysisField(
        key="call_stats",
        label="客户来电通话次数与总时长",
        explanation="通话次数与总时长统计",
        position=43
     ),
     AnalysisField(
        key="last_interaction_at",
        label="客户最近互动时间",
        explanation="最后互动时间（系统计算）",
        position=44
     ),
     AnalysisField(
        key="chat_topics",
        label="客户聊天兴趣话题",
        explanation="聊天关注的话题",
        position=45
     ),
     AnalysisField(
        key="chat_keywords",
        label="客户聊天高频关键词",
        explanation="聊天中的高频词",
        position=46
     ),
     AnalysisField(
        key="moments_interaction_direction",
        label="朋友圈互动方向",
        explanation="朋友圈与助手的互动统计与方向",
        position=47
     ),
     AnalysisField(
        key="moments_interest_topics",
        label="朋友圈兴趣主题",
        explanation="朋友圈体现的兴趣主题",
        position=48
     ),
     AnalysisField(
        key="moments_summary",
        label="朋友圈画像总结",
        explanation="朋友圈内容所体现的人设/画像总结",
        position=49
     ),
     
     # 个性情绪
     AnalysisField(
        key="emotion_score",
        label="客户情绪评分",
        explanation="客户的情绪评分（1-100）",
        position=50
     ),
     AnalysisField(
        key="personality_brief",
        label="客户性格简评",
        explanation="基于OCEAN维度的性格简评",
        position=51
     ),
     AnalysisField(
        key="decision_style",
        label="客户决策风格",
        explanation="客户的决策偏好/风格",
        position=52
     ),
     AnalysisField(
        key="emotion_tone",
        label="客户情绪基调",
        explanation="对话/朋友圈的情绪基调",
        position=53
     ),
     
     # 综合总结与建议
     AnalysisField(
           key="overall_summary",
           label="综合总结",
           explanation="基于所有非空分析字段内容，生成一段流畅连贯的中文总结，使用标准MD格式，避免使用英文",
           position=54
        ),
     AnalysisField(
        key="action_1",
        label="动作一与建议时间",
        explanation="首要跟进行动与建议时间点",
        position=55
     ),
     AnalysisField(
        key="action_2",
        label="动作二与建议时间",
        explanation="次要跟进行动与建议时间点",
        position=56
     ),
     AnalysisField(
        key="alternatives",
        label="备选方案",
        explanation="可替代的策略或方案",
        position=57
     )
]
