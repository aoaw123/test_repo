"""
自动从主 agent thread 加载 state 的工具模块

这个模块提供了一个装饰器和辅助函数，可以让各个独立的 agents
自动从主 agent 的 thread 中读取 long_term_messages，而无需调用方显式传递。

使用方法：
    from utils.state_loader import auto_load_main_thread_state

    @auto_load_main_thread_state
    async def my_agent_node(state: AgentState, config: RunnableConfig):
        # state 中已经自动包含了主 thread 的 long_term_messages
        messages = state.get("long_term_messages", [])
        ...
"""

from typing import Dict, Any, List, Optional, Callable
from langchain_core.messages import BaseMessage
from langchain_core.runnables import RunnableConfig
import os
import asyncio
from functools import wraps
import logging

# 导入字段级去重工具
from utils.context_deduplication import deduplicate_context_messages

logger = logging.getLogger(__name__)

# 缓存 client 实例
_client = None


def get_api_key_from_config(config: Optional[RunnableConfig] = None) -> Optional[str]:
    """
    从config中获取API密钥（优先）或环境变量（fallback）

    在LangGraph Cloud环境中，通过configurable_headers配置，
    request headers会自动传递到config.configurable中。

    Args:
        config: RunnableConfig对象，包含configurable配置

    Returns:
        API密钥字符串，如果获取不到则返回None
    """
    if config and "configurable" in config:
        configurable = config["configurable"]

        # 尝试从configurable中获取API key（LangGraph Cloud传递的headers）
        api_key = (
            configurable.get("x-api-key") or
            configurable.get("X-Api-Key") or
            configurable.get("authorization") or
            configurable.get("Authorization") or
            configurable.get("langgraph_api_key")  # 显式传递的密钥
        )

        if api_key:
            logger.debug("✓ API key obtained from config.configurable")
            return api_key

    # 回退到环境变量（本地开发环境 + 绕过方案）
    api_key = (
        os.getenv("LANGGRAPH_API_KEY") or
        os.getenv("MOCKY_LANGCHAIN_API_KEY")  # 绕过云端限制的替代变量
    )

    if api_key:
        if os.getenv("MOCKY_LANGCHAIN_API_KEY"):
            logger.info("✓ API key obtained from MOCKY_LANGCHAIN_API_KEY (bypass)")
        else:
            logger.debug("✓ API key obtained from LANGGRAPH_API_KEY environment variable")
    else:
        logger.warning("⚠️ No API key found in config or environment")

    return api_key


def get_langgraph_client():
    """
    获取 LangGraph client（兼容本地开发和生产环境）

    优先使用 HTTP 直接访问（适用于本地开发），
    如果配置了 SDK，则使用 SDK（适用于生产环境）
    """
    global _client
    if _client is None:
        # 从环境变量获取配置
        url = os.getenv("LANGGRAPH_API_URL", "http://127.0.0.1:2024")
        api_key = os.getenv("LANGGRAPH_API_KEY")

        # 尝试使用 SDK（生产环境）
        if api_key:
            try:
                from langgraph_sdk import get_client
                _client = get_client(url=url, api_key=api_key)
                logger.info(f"✓ LangGraph SDK client initialized with URL: {url}")
                return _client
            except ImportError:
                logger.warning("langgraph_sdk not available, will use HTTP fallback")

        # 使用 HTTP 直接访问（本地开发环境）
        logger.info(f"✓ Using HTTP client for local development: {url}")
        _client = {"type": "http", "url": url}

    return _client


async def load_long_term_messages_from_main_thread(
    thread_id: str,
    main_assistant_id: str = "agent",
    config: Optional[RunnableConfig] = None
) -> List[Dict[str, Any]]:
    """
    从主 agent 的 thread 中读取 long_term_messages（支持本地开发和生产环境）

    Args:
        thread_id: Thread ID
        main_assistant_id: 主 agent 的 ID，默认为 "agent"
        config: RunnableConfig对象，用于获取认证信息

    Returns:
        long_term_messages 列表，如果读取失败则返回空列表
    """
    try:
        client = get_langgraph_client()
        if not client:
            logger.warning("No LangGraph client available")
            return []

        # 判断是 SDK client 还是 HTTP client
        if isinstance(client, dict) and client.get("type") == "http":
            # HTTP 方式（本地开发）
            import aiohttp
            url = client["url"]
            state_url = f"{url}/threads/{thread_id}/state"

            # 构建请求头，优先从config获取API key
            headers = {}
            api_key = get_api_key_from_config(config)
            if api_key:
                headers["X-Api-Key"] = api_key
                logger.debug(f"Adding authentication header for HTTP request")

            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                async with session.get(state_url, headers=headers) as response:
                    if response.status == 200:
                        state_data = await response.json()
                        long_term_messages = state_data.get("values", {}).get("long_term_messages", [])
                        logger.info(f"✓ Loaded {len(long_term_messages)} messages from main thread {thread_id} (HTTP)")
                        return long_term_messages
                    else:
                        logger.error(f"Failed to load state: HTTP {response.status}")
                        return []
        else:
            # SDK 方式（生产环境）
            try:
                main_state = await asyncio.to_thread(
                    client.threads.get_state,
                    thread_id=thread_id
                )
                long_term_messages = main_state.get("values", {}).get("long_term_messages", [])
                logger.info(f"✓ Loaded {len(long_term_messages)} messages from main thread {thread_id} (SDK)")
                return long_term_messages
            except Exception as sdk_error:
                logger.error(f"SDK call failed: {sdk_error}")
                # 如果SDK调用失败，尝试HTTP方式作为fallback
                try:
                    import aiohttp
                    if hasattr(client, 'url'):
                        url = client.url
                    else:
                        url = os.getenv("LANGGRAPH_API_URL", "http://127.0.0.1:2024")

                    state_url = f"{url}/threads/{thread_id}/state"

                    # 构建请求头，优先从config获取API key
                    headers = {}
                    api_key = get_api_key_from_config(config)
                    if api_key:
                        headers["X-Api-Key"] = api_key
                        logger.debug(f"SDK fallback: Adding authentication header for HTTP request")

                    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                        async with session.get(state_url, headers=headers) as response:
                            if response.status == 200:
                                state_data = await response.json()
                                long_term_messages = state_data.get("values", {}).get("long_term_messages", [])
                                logger.info(f"✓ Loaded {len(long_term_messages)} messages from main thread {thread_id} (HTTP fallback)")
                                return long_term_messages
                            else:
                                logger.error(f"HTTP fallback failed: HTTP {response.status}")
                                return []
                except Exception as http_error:
                    logger.error(f"Both SDK and HTTP fallback failed: SDK={sdk_error}, HTTP={http_error}")
                    return []

    except Exception as e:
        logger.error(f"Failed to load long_term_messages from main thread: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return []


def auto_load_main_thread_state(
    main_assistant_id: str = "agent",
    merge_strategy: str = "prefer_main"
):
    """
    装饰器：自动从主 agent thread 加载 long_term_messages

    这个装饰器会在节点函数执行前，自动从主 agent 的 thread 中读取
    long_term_messages，并合并到当前 state 中。

    Args:
        main_assistant_id: 主 agent 的 ID，默认为 "agent"
        merge_strategy: 合并策略
            - "prefer_main": 优先使用主 thread 的数据（默认）
            - "prefer_current": 优先使用当前 state 的数据
            - "merge": 合并两者（主 thread 的数据在前）

    使用示例:
        @auto_load_main_thread_state()
        async def my_node(state: AgentState, config: RunnableConfig):
            messages = state.get("long_term_messages", [])
            # messages 已经自动包含主 thread 的数据
            ...

    配置要求:
        需要在环境变量中设置：
        - LANGGRAPH_API_URL: LangGraph API 地址
        - LANGGRAPH_API_KEY: LangGraph API 密钥

        或者在 config["configurable"] 中提供：
        - langgraph_url: LangGraph API 地址
        - langgraph_api_key: LangGraph API 密钥
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(state: Dict[str, Any], config: RunnableConfig) -> Dict[str, Any]:
            # 提取 thread_id
            thread_id = config.get("configurable", {}).get("thread_id")

            if not thread_id:
                logger.warning("No thread_id in config, skipping main thread state loading")
                return await func(state, config)

            # 检查是否已经有 long_term_messages
            current_messages = state.get("long_term_messages", [])

            # 如果策略是 prefer_current 且已有数据，跳过加载
            if merge_strategy == "prefer_current" and current_messages:
                logger.info("Using current long_term_messages (prefer_current strategy)")
                return await func(state, config)

            # 从主 thread 加载数据
            main_messages = await load_long_term_messages_from_main_thread(
                thread_id=thread_id,
                main_assistant_id=main_assistant_id,
                config=config  # 传递config用于认证
            )

            # 根据策略合并数据
            if merge_strategy == "prefer_main" or not current_messages:
                # 优先使用主 thread 的数据
                state["long_term_messages"] = main_messages
                logger.info(f"Loaded {len(main_messages)} messages from main thread (prefer_main)")

            elif merge_strategy == "merge":
                # 合并：使用字段级去重，相同 field_type 的消息，新值覆盖旧值
                # main_messages 作为已有消息，current_messages 作为新消息
                merged = deduplicate_context_messages(
                    existing_messages=main_messages,
                    new_messages=current_messages
                )
                state["long_term_messages"] = merged
                logger.info(f"Merged to {len(merged)} messages (field-level deduplication)")

            # 执行原函数
            return await func(state, config)

        return wrapper
    return decorator


async def get_shared_user_context(
    assistant_id: str,
    thread_id: str,
    main_assistant_id: str = "agent",
    config: Optional[RunnableConfig] = None
) -> Dict[str, Any]:
    """
    获取共享的用户上下文信息

    这个函数从主 agent 的 thread 中提取结构化的用户信息，
    可以在各个 agent 中使用，避免重复解析 long_term_messages。

    Args:
        assistant_id: 当前 assistant ID
        thread_id: Thread ID
        main_assistant_id: 主 agent ID
        config: RunnableConfig对象，用于获取认证信息

    Returns:
        包含用户信息的字典：
        {
            "user_profile": {...},  # 用户画像信息
            "conversation_history": [...],  # 对话历史
            "metadata": {...}  # 其他元数据
        }
    """
    messages = await load_long_term_messages_from_main_thread(
        thread_id=thread_id,
        main_assistant_id=main_assistant_id,
        config=config
    )

    # 解析消息，提取结构化信息
    user_profile = {}
    conversation_history = []
    metadata = {}

    for msg in messages:
        msg_type = msg.get("type", "")
        content = msg.get("content", "")

        # 提取用户画像字段
        if msg_type in ["name", "wx_nickname", "nickname", "address", "sex",
                        "birthday", "job", "signature", "headImg"]:
            user_profile[msg_type] = content

        # 提取对话历史
        elif msg_type in ["human", "ai"]:
            conversation_history.append(msg)

        # 提取元数据
        elif msg_type == "additional_kwargs":
            metadata.update(content if isinstance(content, dict) else {})

    return {
        "user_profile": user_profile,
        "conversation_history": conversation_history,
        "metadata": metadata,
        "raw_messages": messages  # 原始消息
    }


# 同步版本（如果需要）
def load_long_term_messages_from_main_thread_sync(
    thread_id: str,
    main_assistant_id: str = "agent"
) -> List[Dict[str, Any]]:
    """同步版本的 load_long_term_messages_from_main_thread"""
    try:
        client = get_langgraph_client()
        if not client:
            return []

        main_state = client.threads.get_state(
            thread_id=thread_id,
            assistant=main_assistant_id
        )

        return main_state.get("values", {}).get("long_term_messages", [])

    except Exception as e:
        logger.error(f"Failed to load long_term_messages: {e}")
        return []
