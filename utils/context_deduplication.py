"""
上下文消息去重工具模块

提供字段级去重功能，用于背景信息注入和状态加载
"""
from typing import List, Dict
from langchain_core.messages import BaseMessage, HumanMessage


# 统一的字段名映射（用于背景信息注入和状态更新）
FIELD_NAME_MAP = {
    "name": "姓名",
    "sex": "性别",
    "age": "年龄",
    "phone": "电话",
    "birthday": "生日",
    "address": "住址",
    "job": "职业",
    "doctor": "面诊咨询师",
    "project": "项目",
    "is_deal": "已成交",
    "is_deal_price": "项目价格",
    "not_deal": "未成交",
    "not_deal_reason": "未成交原因",
    "intent_project": "感兴趣项目",
    "extra_info": "补充说明信息",
    "report_update_time": "上次到店面诊日期",
    "area": "微信显示地区",
    "city": "微信显示城市",
    "headImg": "头像url",
    "nickname": "微信昵称",
    "wx_nickname": "微信昵称",
    "wx_phone": "电话",
    "wx_sex": "性别：1为男，2为女",
    "signature": "朋友圈签名",
}

# 支持的结构化字段类型
STRUCTURED_FIELD_TYPES = set(FIELD_NAME_MAP.keys())


def deduplicate_context_messages(
    existing_messages: List[BaseMessage],
    new_messages: List[BaseMessage]
) -> List[BaseMessage]:
    """
    去重背景信息消息：相同 field_type 的消息，新值覆盖旧值

    Args:
        existing_messages: 现有的消息列表
        new_messages: 新的消息列表

    Returns:
        去重后的消息列表（背景信息在前，普通消息在后）
    """
    # 1. 分离背景信息和普通消息
    existing_context_fields: Dict[str, BaseMessage] = {}
    non_context_messages: List[BaseMessage] = []

    for msg in existing_messages:
        additional_kwargs = getattr(msg, 'additional_kwargs', {})
        is_context = additional_kwargs.get("context_update", False)
        field_type = additional_kwargs.get("field_type")

        if is_context and field_type:
            # 保留旧的背景信息
            existing_context_fields[field_type] = msg
        else:
            # 普通消息
            non_context_messages.append(msg)

    # 2. 用新消息覆盖旧消息（相同 field_type）
    for msg in new_messages:
        additional_kwargs = getattr(msg, 'additional_kwargs', {})
        field_type = additional_kwargs.get("field_type")

        if field_type:
            # 覆盖旧值
            existing_context_fields[field_type] = msg

    # 3. 重新组合：背景信息 + 普通消息
    # 按字段类型排序，保持一致的顺序
    sorted_context_messages = [
        existing_context_fields[field_type]
        for field_type in sorted(existing_context_fields.keys())
    ]

    return sorted_context_messages + non_context_messages
