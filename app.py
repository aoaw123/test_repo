from typing import Dict, Any, Literal
from langchain_core.runnables import RunnableConfig
from langgraph.graph import StateGraph
from langgraph.graph.state import CompiledStateGraph

# 导入我们的配置模型
from Configurations import Configuration
# 导入主图
from parallel_tools_agent_workflow import create_parallel_tools_graph
# 导入上下文更新工作流
from nodes import create_context_update_workflow, create_context_append_workflow
# 导入配置管理器
from agents.persona_config.multi_assistant_config_manager import multi_assistant_config_manager

def create_graph(graph_type: Literal["agent", "context_update", "context_append"], config: RunnableConfig) -> CompiledStateGraph:
    """
    统一的LangGraph图创建入口函数。

    根据图类型动态构建对应的工作流：
    - agent: 完整的对话代理工作流（需要配置加载）
    - context_update: 上下文更新工作流（简化配置，在记忆开头添加）
    - context_append: 上下文追加工作流（简化配置，在记忆末尾追加）

    Args:
        graph_type: 图的类型 ("agent", "context_update" 或 "context_append")
        config: RunnableConfig 对象，包含运行时配置信息

    Returns:
        编译后的 LangGraph 实例
    """

    print(f"[DEBUG] 创建图类型: {graph_type}")

    # 对于上下文更新工作流，直接创建简化版本
    if graph_type == "context_update":
        print(f"[DEBUG] 创建上下文更新工作流")
        workflow = create_context_update_workflow()
        return workflow
    
    # 对于上下文追加工作流，直接创建简化版本
    if graph_type == "context_append":
        print(f"[DEBUG] 创建上下文追加工作流")
        workflow = create_context_append_workflow()
        return workflow

    # 对于主代理工作流，需要复杂的配置管理
    if graph_type == "agent":
        # 提取 assistant_id（如果存在）
        assistant_id = None
        if config and "configurable" in config:
            assistant_id = config["configurable"].get("assistant_id")

        print(f"[DEBUG] 提取到的 assistant_id: {assistant_id}")

        # 定义异步配置加载函数
        async def _load_config_async():
            if assistant_id:
                # 加载指定 assistant 的配置
                try:
                    # 优先使用异步方法
                    hot_config = await multi_assistant_config_manager.get_assistant_config_async(assistant_id)
                    print(f"[DEBUG] 异步加载 assistant {assistant_id} 的配置: {len(hot_config)} 个字段")
                except Exception as e:
                    print(f"[DEBUG] 异步加载失败，回退到同步方法: {e}")
                    # 回退到同步方法
                    hot_config = multi_assistant_config_manager.get_assistant_config(assistant_id)
                    print(f"[DEBUG] 同步加载 assistant {assistant_id} 的配置: {len(hot_config)} 个字段")

                # 如果 assistant 配置为空，尝试从默认配置创建
                if not hot_config:
                    print(f"[DEBUG] assistant {assistant_id} 配置不存在，尝试从默认配置创建")
                    multi_assistant_config_manager.create_assistant_from_default(assistant_id)
                    try:
                        hot_config = await multi_assistant_config_manager.get_assistant_config_async(assistant_id)
                    except Exception:
                        hot_config = multi_assistant_config_manager.get_assistant_config(assistant_id)
            else:
                # 没有 assistant_id，使用 "default" 作为默认 ID
                print(f"[DEBUG] 没有 assistant_id，使用 'default' 加载默认配置")
                try:
                    hot_config = await multi_assistant_config_manager.get_assistant_config_async("default_assistant")
                except Exception as e:
                    print(f"[DEBUG] 异步加载默认配置失败，回退到同步方法: {e}")
                    hot_config = multi_assistant_config_manager.get_assistant_config("default")

            return hot_config

        # 根据是否有 assistant_id 来决定配置加载策略
        try:
            # 尝试在事件循环中运行异步配置加载
            import asyncio
            try:
                # 检查是否已经在事件循环中
                loop = asyncio.get_running_loop()
                # 如果已经在事件循环中，创建一个任务并等待
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(asyncio.run, _load_config_async())
                    hot_config = future.result(timeout=10)  # 10秒超时
            except RuntimeError:
                # 如果没有运行的事件循环，创建一个新的
                hot_config = asyncio.run(_load_config_async())
        except Exception as e:
            print(f"[DEBUG] 异步配置加载完全失败，使用同步兜底: {e}")
            # 完全兜底：使用同步方法
            if assistant_id:
                hot_config = multi_assistant_config_manager.get_assistant_config(assistant_id)
                print(f"[DEBUG] 兜底：同步加载 assistant {assistant_id} 的配置: {len(hot_config)} 个字段")
            else:
                hot_config = multi_assistant_config_manager.get_assistant_config("default")
                print(f"[DEBUG] 兜底：同步加载默认配置: {len(hot_config)} 个字段")

        # 构建并编译图，传入热更新配置
        workflow = create_parallel_tools_graph(hot_config)

        # 编译并返回图实例
        # 注意：每次调用都会创建新的图实例，确保使用最新配置
        return workflow

    # 不支持的图类型
    raise ValueError(f"不支持的图类型: {graph_type}")

# 向后兼容的包装函数
def get_graph(config: RunnableConfig) -> CompiledStateGraph:
    """
    主图入口函数（向后兼容）。

    这个函数会在每次请求时被调用，根据 assistant_id 加载对应配置
    动态地构建和编译一个新的图实例，实现真正的热更新。
    """
    return create_graph("agent", config)

def get_context_update_graph(config: RunnableConfig) -> CompiledStateGraph:
    """
    上下文更新工作流入口函数（向后兼容）。

    这个函数专门用于处理向现有thread记忆开头注入上下文信息的请求。
    每次请求时动态构建上下文更新工作流实例。
    """
    return create_graph("context_update", config)

def get_context_append_graph(config: RunnableConfig) -> CompiledStateGraph:
    """
    上下文追加工作流入口函数。

    这个函数专门用于处理向现有thread记忆末尾追加上下文信息的请求。
    每次请求时动态构建上下文追加工作流实例。
    """
    return create_graph("context_append", config)