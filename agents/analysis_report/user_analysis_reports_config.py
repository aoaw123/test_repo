from datetime import datetime
from langchain_core.messages import BaseMessage, SystemMessage
from langgraph.graph import StateGraph, START, END
from langchain_core.runnables import RunnableConfig
from typing_extensions import TypedDict
from typing import List, Optional
from pydantic import BaseModel, Field
import json
import os
import asyncio
from pathlib import Path
from agents.shared.constant import OPENAI_GPT_4O_MINI_MODEL

# 定义分析字段模型
class AnalysisField(BaseModel):
    """
    分析字段模型
    
    用于定义用户分析报告中的单个字段信息，包括键名、
    标签、说明、字段的顺序等。
    
    Attributes:
        key (str): 字段的唯一键名，用于程序内部标识
        label (str): 字段的显示标签，用于用户界面展示
        explanation (str): 字段的详细说明，解释该字段的用途和含义
        position (int): 字段在列表中的位置，用于排序和布局
    """
    key: str = Field(..., description="字段键名")
    label: str = Field(..., description="字段标签")
    explanation: str = Field(..., description="字段说明")
    position: int = Field(..., description="字段位置")

# 定义输入数据模型 - 匹配你的实际数据结构
class UserAnalysisConfigInput(BaseModel):
    """
    用户分析报告配置输入模型
    
    用于接收前端或API传入的配置数据，只需要助手ID即可返回全部报告字段。
    这个模型作为LangGraph工作流的输入入口，定义了工作流期望接收的数据结构。
    
    Attributes:
        assistant_id (str): 助手的唯一标识符，用于关联特定的助手配置
    """
    assistant_id: str = Field(..., description="助手ID")

# 定义状态模型
class UserAnalysisConfigState(TypedDict):
    """
    用户分析报告配置状态
    
    Attributes:
        assistant_id (Optional[str]): 当前处理的助手ID，可能为空表示未指定
        config_file_path (Optional[str]): 配置文件的完整路径，用于文件操作
        operation_result (Optional[str]): 操作执行结果描述，如"成功创建配置文件"
        error_message (Optional[str]): 错误信息，当操作失败时记录具体错误原因
    """
    assistant_id: Optional[str]
    config_file_path: Optional[str]
    operation_result: Optional[str]
    error_message: Optional[str]

# 定义输出模型
class UserAnalysisConfigOutput(BaseModel):
    """
    用户分析报告配置输出模型
    
    定义了工作流执行完成后的输出结果结构。这个模型作为工作流的最终输出，
    向调用方返回操作是否成功以及相关的文件路径信息。
    
    Attributes:
        success (bool): 操作是否成功的标志，true表示成功，false表示失败
        config_file_path (Optional[str]): 配置文件的路径，成功时提供，失败时为空
    """
    success: bool = Field(..., description="操作是否成功")
    config_file_path: Optional[str] = Field(None, description="配置文件路径")

class ConfigFileManager:
    """
    配置文件管理器
    
    负责管理用户分析报告的配置文件，包括创建、读取、更新和保存配置文件。
    支持异步操作，使用JSON格式存储配置数据，每个助手ID对应一个独立的配置文件。
    配置文件存储在report_tokens_config目录下，文件名格式为{assistant_id}.json。
    
    主要功能：
    1. 配置文件路径管理：根据assistant_id生成对应的配置文件路径
    2. 配置加载：异步读取指定助手的配置文件内容
    3. 配置保存：异步保存配置数据到文件，包含元数据信息
    4. 配置更新：异步更新现有配置，保持其他配置项不变
    
    文件结构：
    {
        "assistant_id": "xxx",
        "created_at": "2024-01-01T00:00:00",
        "updated_at": "2024-01-01T00:00:00", 
        "version": "1.0",
        "config": {
            "user_analysis_reports_input": [...]
        }
    }
    """
    
    def __init__(self):
        """
        初始化配置文件管理器
        
        创建配置文件目录，确保目录存在。配置文件将存储在
        agents/analysis_report/report_tokens_config/目录下。
        """
        # 配置文件目录
        current_dir = Path(__file__).parent
        self.config_dir = current_dir / "report_tokens_config"
        self.config_dir.mkdir(exist_ok=True)
    
    def _get_config_file_path(self, assistant_id: str) -> str:
        """
        获取指定assistant_id的配置文件路径
        
        根据助手ID生成对应的配置文件完整路径。文件将保存在
        report_tokens_config目录下，文件名格式为{assistant_id}.json。
        
        Args:
            assistant_id (str): 助手的唯一标识符
            
        Returns:
            str: 配置文件的完整路径，包含目录和文件名
        """
        return str(self.config_dir / f"{assistant_id}.json")
    
    async def load_config(self, assistant_id: str) -> Optional[dict]:
        """
        异步加载指定assistant_id的配置
        
        从配置文件中读取配置数据，支持异步操作。如果配置文件不存在或为空，
        返回None。如果文件存在但内容为空，返回空字典{}。
        
        Args:
            assistant_id (str): 要加载配置的助手ID
            
        Returns:
            Optional[dict]: 配置数据字典，如果加载失败返回None
            
        Note:
            使用asyncio.to_thread将同步的文件读取操作包装为异步操作，
            避免阻塞事件循环。如果文件为空或格式错误，会返回空字典。
        """
        config_file = self._get_config_file_path(assistant_id)
        try:
            if os.path.exists(config_file):
                # 使用异步文件读取
                config = await asyncio.to_thread(self._sync_load_config, config_file)
                print(f"[ConfigFileManager] 加载配置 {assistant_id}: {len(config)} 个字段")
                return config
            else:
                print(f"[ConfigFileManager] 配置文件不存在: {assistant_id}")
                return None
        except Exception as e:
            print(f"[ConfigFileManager] 加载配置失败 {assistant_id}: {e}")
            return None
    
    def _sync_load_config(self, config_file: str) -> dict:
        """
        同步加载配置文件
        
        内部方法，用于同步读取配置文件内容。处理文件为空、JSON格式错误等异常情况，
        确保即使文件损坏也能返回空字典而不是抛出异常。
        
        Args:
            config_file (str): 配置文件的完整路径
            
        Returns:
            dict: 解析后的配置数据，异常情况下返回空字典
            
        Note:
            这是一个同步方法，主要用于内部调用。外部调用应使用异步的load_config方法。
        """
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if not content:  # 文件为空
                    return {}
                return json.loads(content)
        except (json.JSONDecodeError, FileNotFoundError):
            # JSON格式错误或文件不存在，返回空字典
            return {}
    
    async def save_config(self, assistant_id: str, config_data: dict) -> bool:
        """
        异步保存配置到指定assistant_id的文件
        
        将配置数据保存到文件中，自动添加元数据信息（创建时间、更新时间、版本等）。
        使用异步操作避免阻塞，支持中文内容保存。
        
        Args:
            assistant_id (str): 要保存配置的助手ID
            config_data (dict): 要保存的配置数据字典
            
        Returns:
            bool: 保存是否成功，true表示成功，false表示失败
            
        Note:
            配置文件会包含以下元数据：
            - assistant_id: 助手标识符
            - created_at: 创建时间（ISO格式）
            - updated_at: 更新时间（ISO格式）
            - version: 配置文件版本
            - config: 实际的配置数据
        """
        try:
            config_file = self._get_config_file_path(assistant_id)
            
            # 添加元数据
            config_with_metadata = {
                "assistant_id": assistant_id,
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "version": "1.0",
                "config": config_data
            }
            
            # 异步保存配置
            await asyncio.to_thread(self._sync_save_config, config_file, config_with_metadata)
            
            print(f"[ConfigFileManager] 保存配置 {assistant_id}: {len(config_data)} 个字段")
            return True
            
        except Exception as e:
            print(f"[ConfigFileManager] 保存配置失败 {assistant_id}: {e}")
            return False
    
    def _sync_save_config(self, config_file: str, config_data: dict):
        """
        同步保存配置文件
        
        内部方法，用于同步写入配置文件。使用JSON格式保存，支持中文内容，
        保持可读性（indent=2）。
        
        Args:
            config_file (str): 配置文件的完整路径
            config_data (dict): 要保存的配置数据
            
        Note:
            这是一个同步方法，主要用于内部调用。外部调用应使用异步的save_config方法。
            文件保存使用UTF-8编码，确保中文内容正确显示。
        """
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, ensure_ascii=False, indent=2)
    
    async def update_config(self, assistant_id: str, config_updates: dict) -> bool:
        """
        异步更新指定assistant_id的配置
        
        更新现有配置文件，保持其他配置项不变。如果配置文件不存在，
        则创建新的配置文件。自动更新元数据中的updated_at时间戳。
        
        Args:
            assistant_id (str): 要更新配置的助手ID
            config_updates (dict): 要更新的配置数据，会与现有配置合并
            
        Returns:
            bool: 更新是否成功，true表示成功，false表示失败
            
        Note:
            更新操作会：
            1. 加载现有配置（如果存在）
            2. 合并新的配置数据
            3. 更新updated_at时间戳
            4. 保存更新后的配置
            
            如果配置文件不存在，会创建新的配置文件。
        """
        try:
            # 加载现有配置
            existing_config = await self.load_config(assistant_id)
            
            if existing_config:
                # 更新配置
                if "config" in existing_config:
                    existing_config["config"].update(config_updates)
                else:
                    existing_config.update(config_updates)
                
                # 更新元数据
                existing_config["updated_at"] = datetime.now().isoformat()
                
                # 保存更新后的配置
                return await self.save_config(assistant_id, existing_config["config"] if "config" in existing_config else existing_config)
            else:
                # 如果配置不存在，创建新配置
                return await self.save_config(assistant_id, config_updates)
                
        except Exception as e:
            print(f"[ConfigFileManager] 更新配置失败 {assistant_id}: {e}")
            return False

# 全局配置文件管理器实例
config_manager = ConfigFileManager()

async def config_management_node(state: UserAnalysisConfigState, config: RunnableConfig) -> UserAnalysisConfigState:
    """
    配置管理节点 - 根据助手ID返回全部报告字段
    
    这个函数是配置管理工作流的核心节点，负责根据助手ID加载并返回
    该助手的全部分析报告字段配置。如果配置文件不存在，则返回默认配置。
    
    主要功能：
    1. 验证输入数据：检查assistant_id是否存在
    2. 加载配置：从配置文件中读取字段配置
    3. 返回结果：返回全部报告字段配置
    
    工作流程：
    1. 从状态中提取assistant_id
    2. 验证assistant_id的有效性
    3. 加载配置文件中的字段配置
    4. 返回配置结果和状态
    
    Args:
        state (UserAnalysisConfigState): 当前工作流状态，包含助手ID
        config (RunnableConfig): LangGraph运行时配置，包含执行上下文信息
        
    Returns:
        UserAnalysisConfigState: 更新后的状态，包含配置结果和错误信息
        
    Note:
        - 只需要assistant_id即可返回全部报告字段
        - 如果配置文件不存在，返回默认配置
        - 提供详细的调试日志，便于问题排查
    """
    try:
        # 获取assistant_id
        assistant_id = state.get("assistant_id")
        
        # 添加调试信息
        print(f"[DEBUG] state类型: {type(state)}")
        print(f"[DEBUG] state内容: {state}")
        print(f"[DEBUG] assistant_id类型: {type(assistant_id)}, 值: {assistant_id}")
        
        if not assistant_id:
            return {
                "assistant_id": None,
                "config_file_path": None,
                "operation_result": "失败：缺少assistant_id",
                "error_message": "assistant_id不能为空"
            }
        
        # 获取配置文件路径
        config_file_path = config_manager._get_config_file_path(assistant_id)
        
        # 加载现有配置
        existing_config = await config_manager.load_config(assistant_id)
        
        if existing_config and "config" in existing_config:
            # 配置文件存在，返回配置数据
            print(f"[ConfigManagement] 加载现有配置: {assistant_id}")
            user_analysis_reports_input = existing_config["config"].get("user_analysis_reports_input", [])
            operation_result = f"成功加载配置文件: {assistant_id}.json"
            error_message = None
        else:
            # 配置文件不存在，返回默认配置
            print(f"[ConfigManagement] 配置文件不存在，返回默认配置: {assistant_id}")
            user_analysis_reports_input = []
            operation_result = f"配置文件不存在，返回默认配置: {assistant_id}.json"
            error_message = None
        
        return {
            "assistant_id": assistant_id,
            "config_file_path": config_file_path,
            "operation_result": operation_result,
            "error_message": error_message
        }
        
    except Exception as e:
        error_msg = f"配置管理操作异常: {str(e)}"
        print(f"[ConfigManagement] {error_msg}")
        import traceback
        print(f"[DEBUG] 完整错误堆栈: {traceback.format_exc()}")
        return {
            "assistant_id": state.get("assistant_id"),
            "config_file_path": None,
            "operation_result": "操作失败",
            "error_message": error_msg
        }

# 构建图 - 配置管理工作流
user_analysis_config_graph = (
    StateGraph(input=UserAnalysisConfigInput,
               state_schema=UserAnalysisConfigState,
               output=UserAnalysisConfigOutput)
    .add_node("config_management", config_management_node)
    .add_edge(START, "config_management")
    .add_edge("config_management", END)
    .compile()
)