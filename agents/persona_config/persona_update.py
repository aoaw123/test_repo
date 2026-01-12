"""人设配置更新 Agent -
定义了一个 LangGraph 图，可以通过 API 调用来安全地修改 runtime_config.json，从而实现配置的动态更新
同时提供查看人设配置的接口
"""
import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
current_dir = Path(__file__).parent
project_root = current_dir.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from typing import Dict, Any, Optional, List
from typing_extensions import TypedDict
from langchain_core.runnables import RunnableConfig
from langgraph.graph import StateGraph, START, END
from pydantic import BaseModel, Field
from dataclasses import dataclass, field
import json
import asyncio
from Configurations import Configuration

# 导入 multi_assistant_config_manager
try:
    from agents.persona_config.multi_assistant_config_manager import multi_assistant_config_manager
except ImportError:
    try:
        from .multi_assistant_config_manager import multi_assistant_config_manager
    except ImportError:
        # 如果都失败，直接导入同目录下的文件
        import importlib.util
        multi_config_manager_path = current_dir / "multi_assistant_config_manager.py"
        spec = importlib.util.spec_from_file_location("multi_assistant_config_manager", multi_config_manager_path)
        multi_config_manager_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(multi_config_manager_module)
        multi_assistant_config_manager = multi_config_manager_module.multi_assistant_config_manager


class PersonaConfigInput(TypedDict):
    """人设配置输入."""
    config: Dict[str, Any]  # 标准 LangGraph config 格式


class PersonaConfigState(TypedDict):
    """人设配置状态."""
    config: Dict[str, Any]  # 输入的 config 数据


class PersonaViewState(TypedDict):
    """人设查看状态."""
    action: str  # 查看动作: "list" 或 "get"
    assistant_id: Optional[str]  # 要查看的助手ID，为空时查看所有
    result: Optional[Dict[str, Any]]  # 处理结果





def validate_persona_config(config_data: Dict[str, Any]) -> Dict[str, Any]:
    """验证人设配置数据."""
    validation_result = {
        "valid": True,
        "errors": [],
        "warnings": []
    }
    
    # 定义必需字段和可选字段
    required_fields = []  # 没有必需字段，都是可选的
    optional_fields = [
        "assistant_id",  # 新增：支持指定要更新的 assistant_id
        "agent_name", "agent_nickname", "agent_gender", "agent_age", "agent_birthday",
        "agent_address", "agent_role", "company_name", "industry", "industry_knowledge", "agent_personality",
        "agent_goal", "agent_side_goal", "company_address", "service_time",
        "service_price", "extra_infomation", "base_context_prompt",
        "model_provider", "model_name", "agent_temperature",
        # Minimax 语音复刻字段
        "voice_id", "voice_file", "minimax_voice_file_id", "tts_emotion", "speed"
    ]
    
    # 检查未知字段
    all_valid_fields = set(required_fields + optional_fields)
    for field_name in config_data.keys():
        if field_name not in all_valid_fields:
            validation_result["warnings"].append(f"未知字段: {field_name}")
    
    # 验证特定字段的值
    if "agent_gender" in config_data:
        valid_genders = ["男", "女", "其他"]
        if config_data["agent_gender"] not in valid_genders:
            validation_result["warnings"].append(f"agent_gender 建议使用: {valid_genders}")
    
    if "agent_age" in config_data:
        age_value = config_data["agent_age"]
        if isinstance(age_value, str):
            try:
                int(age_value)
            except ValueError:
                # 检查是否是中文数字
                chinese_numbers = ["十八", "十九", "二十", "二十一", "二十二", "二十三", "二十四", "二十五", "二十六", "二十七", "二十八", "二十九", "三十"]
                if age_value not in chinese_numbers:
                    validation_result["warnings"].append(f"agent_age 格式可能不正确: {age_value}")
    
    if "agent_temperature" in config_data:
        temp = config_data["agent_temperature"]
        if not isinstance(temp, (int, float)) or temp < 0 or temp > 1:
            validation_result["errors"].append("agent_temperature 必须是 0-1 之间的数字")
            validation_result["valid"] = False
    
    if "model_provider" in config_data:
        valid_providers = ["openai", "openrouter", "dashscope", "anthropic"]
        if config_data["model_provider"] not in valid_providers:
            validation_result["warnings"].append(f"model_provider 建议使用: {valid_providers}")

    # 验证新添加的字段
    if "agent_birthday" in config_data:
        import re
        birthday = config_data["agent_birthday"]
        # 检查日期格式 YYYY-MM-DD
        if not re.match(r'^\d{4}-\d{2}-\d{2}$', str(birthday)):
            validation_result["warnings"].append("agent_birthday 建议使用 YYYY-MM-DD 格式")

    if "agent_role" in config_data:
        role = config_data["agent_role"]
        if len(str(role)) > 50:
            validation_result["warnings"].append("agent_role 长度建议不超过50个字符")

    # 验证 Minimax 语音复刻字段
    if "voice_id" in config_data:
        voice_id = config_data["voice_id"]
        if voice_id and (not isinstance(voice_id, str) or len(voice_id.strip()) == 0):
            validation_result["errors"].append("voice_id 必须是非空字符串")
            validation_result["valid"] = False

    if "voice_file" in config_data:
        voice_file = config_data["voice_file"]
        if voice_file and not isinstance(voice_file, str):
            validation_result["errors"].append("voice_file 必须是字符串URL")
            validation_result["valid"] = False
        elif voice_file and not voice_file.startswith("http"):
            validation_result["warnings"].append("voice_file 建议使用完整的HTTP(S)链接")

    if "tts_emotion" in config_data:
        emotion = config_data["tts_emotion"]
        valid_emotions = ["", "happy", "sad", "angry", "excited", "calm"]
        if emotion and emotion not in valid_emotions:
            validation_result["warnings"].append(f"tts_emotion 建议使用: {valid_emotions}")

    # 验证 speed 字段
    if "speed" in config_data:
        speed_value = config_data["speed"]
        if isinstance(speed_value, (int, float)):
            if speed_value < 0.5 or speed_value > 2.0:
                validation_result["warnings"].append("speed 建议在 0.5-2.0 范围内")
        else:
            validation_result["warnings"].append("speed 必须是数字类型")

    return validation_result


async def _process_voice_clone(assistant_id: str, voice_file: str, voice_id: str) -> Dict[str, Any]:
    """处理语音复刻流程
    
    Args:
        assistant_id: 助手ID
        voice_file: 语音文件URL
        voice_id: 自定义音色ID
        
    Returns:
        Dict[str, Any]: 语音复刻处理结果
    """
    try:
        # 导入 Minimax 功能
        import sys
        import os
        from pathlib import Path
        
        # 确保能导入 utils 模块
        current_dir = Path(__file__).parent
        project_root = current_dir.parent.parent
        if str(project_root) not in sys.path:
            sys.path.insert(0, str(project_root))
        
        from utils import upload_voice_file_to_minimax, clone_voice_minimax
        
        print(f"[VOICE_CLONE] 开始语音复刻流程: assistant_id={assistant_id}")
        
        # 步骤1: 上传语音文件
        print(f"[VOICE_CLONE] 步骤1: 上传语音文件 {voice_file}")
        file_id = await upload_voice_file_to_minimax(voice_file)
        
        if not file_id:
            return {
                "success": False,
                "step": "upload",
                "message": "语音文件上传失败"
            }
        
        print(f"[VOICE_CLONE] 文件上传成功，file_id: {file_id}")
        
        # 步骤2: 进行语音复刻
        print(f"[VOICE_CLONE] 步骤2: 语音复刻 voice_id={voice_id}")
        clone_success = await clone_voice_minimax(file_id, voice_id)
        
        if not clone_success:
            return {
                "success": False,
                "step": "clone",
                "file_id": file_id,
                "message": "语音复刻失败"
            }
        
        print(f"[VOICE_CLONE] 语音复刻成功")
        
        # 步骤3: 更新配置文件，保存 file_id
        try:
            config_update = {"minimax_voice_file_id": file_id}
            multi_assistant_config_manager.update_assistant_config(assistant_id, config_update)
            print(f"[VOICE_CLONE] 已保存 file_id 到配置: {file_id}")
        except Exception as e:
            print(f"[VOICE_CLONE] 保存 file_id 失败: {e}")
        
        return {
            "success": True,
            "file_id": file_id,
            "voice_id": voice_id,
            "message": "语音复刻完成"
        }
        
    except Exception as e:
        print(f"[VOICE_CLONE] 语音复刻流程异常: {e}")
        import traceback
        print(f"[VOICE_CLONE] 详细错误: {traceback.format_exc()}")
        return {
            "success": False,
            "step": "exception",
            "message": f"语音复刻异常: {str(e)}"
        }


async def process_persona_config(state: PersonaConfigState, config: RunnableConfig) -> Dict[str, Any]:
    """处理人设配置 - 提取、验证和更新配置."""
    try:
        # 调试信息：打印接收到的数据
        print(f"[DEBUG] 接收到的 state: {state}")
        print(f"[DEBUG] 接收到的 config: {config}")
        
        # 步骤1: 提取配置数据 - 支持多种输入格式
        print(f"[DEBUG] 完整的 state: {state}")
        
        configurable = {}
        
        # 格式1: 直接的 configurable 字段
        if "configurable" in state:
            configurable = state["configurable"]
            print(f"[DEBUG] 使用格式1 - 直接 configurable: {configurable}")
        
        # 格式2: config.configurable 结构
        elif "config" in state and isinstance(state["config"], dict):
            input_config = state["config"]
            if "configurable" in input_config:
                configurable = input_config["configurable"]
                print(f"[DEBUG] 使用格式2 - config.configurable: {configurable}")
            # 格式3: config.config.configurable 结构（LangGraph Studio嵌套）
            elif "config" in input_config and "configurable" in input_config["config"]:
                configurable = input_config["config"]["configurable"]
                print(f"[DEBUG] 使用格式3 - config.config.configurable: {configurable}")
        
        # 如果都没找到，返回错误
        if not configurable:
            return {
                "success": False,
                "message": "没有找到配置数据。请使用 'configurable' 字段或 'config.configurable' 格式"
            }
        
        # 步骤2: 验证配置数据
        validation_result = validate_persona_config(configurable)
        
        if not validation_result["valid"]:
            return {
                "validation_result": validation_result,
                "success": False,
                "message": "配置验证失败"
            }
        
        # 步骤3: 提取 assistant_id（如果存在）
        assistant_id = configurable.get("assistant_id")
        print(f"[DEBUG] 提取到的 assistant_id: {assistant_id}")
        
        # 步骤4: 处理和标准化配置
        # 创建默认配置实例用于验证字段
        default_config = Configuration()
        
        # 更新配置，只更新有效字段（排除 assistant_id）
        processed_config = {}
        for field_name, field_value in configurable.items():
            if field_name == "assistant_id":
                continue  # assistant_id 不保存到配置文件中
            if hasattr(default_config, field_name):
                processed_config[field_name] = field_value
        
        # 添加一些处理逻辑
        if "agent_age" in processed_config and isinstance(processed_config["agent_age"], str):
            # 处理中文数字转换
            chinese_to_num = {
                "十八": 18, "十九": 19, "二十": 20, "二十一": 21, "二十二": 22,
                "二十三": 23, "二十四": 24, "二十五": 25, "二十六": 26, "二十七": 27,
                "二十八": 28, "二十九": 29, "三十": 30
            }
            if processed_config["agent_age"] in chinese_to_num:
                processed_config["agent_age"] = chinese_to_num[processed_config["agent_age"]]
        
        # 步骤5: 检查是否需要语音复刻（在保存配置之前检查）
        voice_clone_result = None
        if assistant_id and "voice_file" in processed_config and "voice_id" in processed_config:
            voice_file = processed_config.get("voice_file")
            voice_id = processed_config.get("voice_id")

            if voice_file and voice_id:
                # 检查是否需要重新复刻
                # 如果是新assistant（配置文件不存在或为空），直接进行复刻
                config_file_path = multi_assistant_config_manager._get_config_file_path(assistant_id)
                is_new_or_empty = not os.path.exists(config_file_path) or os.path.getsize(config_file_path) == 0

                if is_new_or_empty:
                    print(f"[DEBUG] 新assistant {assistant_id}，需要语音复刻: voice_file={voice_file}, voice_id={voice_id}")
                    voice_clone_result = await _process_voice_clone(assistant_id, voice_file, voice_id)
                else:
                    # 现有assistant，比较配置是否变化
                    current_config = await asyncio.to_thread(multi_assistant_config_manager.get_assistant_config, assistant_id)
                    current_voice_file = current_config.get("voice_file")
                    current_voice_id = current_config.get("voice_id")

                    # 只有当 voice_file 或 voice_id 发生变化时才进行复刻
                    if current_voice_file != voice_file or current_voice_id != voice_id:
                        print(f"[DEBUG] 检测到语音复刻需求: voice_file={voice_file}, voice_id={voice_id}")
                        voice_clone_result = await _process_voice_clone(assistant_id, voice_file, voice_id)
                    else:
                        print(f"[DEBUG] 语音配置未变化，跳过复刻: voice_id={voice_id}")
                        voice_clone_result = {
                            "success": True,
                            "message": "语音配置未变化，跳过复刻",
                            "skipped": True
                        }
        
        # 步骤6: 保存配置（总是执行，无论是否有语音配置）
        if assistant_id:
            # 保存到指定 assistant 的配置文件（使用异步包装避免阻塞）
            config_saved = await asyncio.to_thread(multi_assistant_config_manager.update_assistant_config, assistant_id, processed_config)
            save_target = f"assistant {assistant_id}"
        else:
            # 如果没有指定 assistant_id，使用 default assistant
            config_saved = await asyncio.to_thread(multi_assistant_config_manager.update_assistant_config, "default", processed_config)
            save_target = "default assistant"
        
        if not config_saved:
            return {
                "updated_config": processed_config,
                "validation_result": validation_result,
                "success": False,
                "message": f"配置验证成功但保存到{save_target}失败，处理了 {len(processed_config)} 个配置项"
            }
        
        # 获取完整的更新后配置用于返回
        if assistant_id:
            updated_config = await asyncio.to_thread(multi_assistant_config_manager.get_assistant_config, assistant_id)
        else:
            current_configurable = config.get("configurable", {})
            updated_config = current_configurable.copy()
            updated_config.update(processed_config)
        
        result = {
            "updated_config": updated_config,  # 返回完整的更新后配置
            "validation_result": validation_result,
            "success": True,
            "message": f"成功更新并保存 {len(processed_config)} 个配置项到{save_target}",
            "assistant_id": assistant_id,  # 返回处理的 assistant_id
            "save_target": save_target
        }
        
        # 如果有语音复刻结果，添加到返回值中
        if voice_clone_result:
            result["voice_clone_result"] = voice_clone_result
        
        return result
        
    except Exception as e:
        return {
            "success": False,
            "message": f"处理配置时出错: {str(e)}"
        }


def process_persona_view(state: PersonaViewState, config: RunnableConfig) -> Dict[str, Any]:
    """处理人设查看请求."""
    try:
        action = state.get("action", "")
        assistant_id = state.get("assistant_id")

        print(f"[DEBUG] 查看请求 - action: {action}, assistant_id: {assistant_id}")

        if action == "list":
            # 列出所有助手
            assistant_ids = multi_assistant_config_manager.list_assistants()
            return {
                "success": True,
                "action": "list",
                "assistants": assistant_ids,
                "count": len(assistant_ids),
                "message": f"找到 {len(assistant_ids)} 个助手配置"
            }

        elif action == "get":
            if not assistant_id:
                return {
                    "success": False,
                    "message": "查看单个助手配置时必须提供 assistant_id"
                }

            # 获取指定助手的配置
            config_data = multi_assistant_config_manager.get_assistant_config(assistant_id)

            if config_data:
                return {
                    "success": True,
                    "action": "get",
                    "assistant_id": assistant_id,
                    "config": config_data,
                    "message": f"成功获取助手 {assistant_id} 的配置"
                }
            else:
                return {
                    "success": False,
                    "message": f"助手 {assistant_id} 的配置不存在"
                }

        elif action == "get_all":
            # 获取所有助手的配置
            assistant_ids = multi_assistant_config_manager.list_assistants()
            all_configs = {}

            for aid in assistant_ids:
                config_data = multi_assistant_config_manager.get_assistant_config(aid)
                if config_data:
                    all_configs[aid] = config_data

            return {
                "success": True,
                "action": "get_all",
                "configs": all_configs,
                "count": len(all_configs),
                "message": f"成功获取 {len(all_configs)} 个助手配置"
            }

        else:
            return {
                "success": False,
                "message": f"不支持的查看动作: {action}。支持的动作: list, get, get_all"
            }

    except Exception as e:
        return {
            "success": False,
            "message": f"查看配置时出错: {str(e)}"
        }


def create_persona_config_graph():
    """创建人设配置更新工作流."""
    graph = StateGraph(PersonaConfigState)

    # 添加单个处理节点（LangGraph 支持异步函数）
    graph.add_node("process_config", process_persona_config)

    # 添加边
    graph.add_edge(START, "process_config")
    graph.add_edge("process_config", END)

    return graph.compile()


def process_persona_view_node(state: PersonaViewState, config: RunnableConfig) -> PersonaViewState:
    """处理人设查看请求的节点函数."""
    result = process_persona_view(state, config)

    # 返回更新后的状态，包含结果
    return {
        "action": state.get("action", ""),
        "assistant_id": state.get("assistant_id"),
        "result": result
    }


def create_persona_view_graph():
    """创建人设查看工作流."""
    graph = StateGraph(PersonaViewState)

    # 添加处理节点
    graph.add_node("process_view", process_persona_view_node)

    # 添加边
    graph.add_edge(START, "process_view")
    graph.add_edge("process_view", END)

    return graph.compile()


# 导出主要接口
persona_config_graph = create_persona_config_graph()
persona_view_graph = create_persona_view_graph()


if __name__ == "__main__":
    print("人设配置更新模块加载完成")
    
    # 测试示例
    test_config = {
        "config": {
            "configurable": {
                "agent_name": "小七",
                "company_name": "灿研医美",
                "agent_gender": "女",
                "agent_age": "25",
                "agent_personality": "温柔"
            }
        }
    }
    
    print(f"测试配置: {test_config}")
    # 测试配置提取
    configurable = test_config["config"]["configurable"]
    validation = validate_persona_config(configurable)
    print(f"验证结果: {validation}")