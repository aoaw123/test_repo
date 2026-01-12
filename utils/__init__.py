"""
Utils 工具模块

包含项目通用的工具函数和类
"""

# 导入 state_loader 模块的内容
from utils.state_loader import (
    auto_load_main_thread_state,
    load_long_term_messages_from_main_thread,
    load_long_term_messages_from_main_thread_sync,
    get_shared_user_context,
    get_langgraph_client
)

# 导入根目录 utils.py 的函数
# 由于 utils/ 目录和 utils.py 文件同名，我们需要特殊处理
import sys
import os

# 临时添加父目录到 path，以便导入 utils.py
_parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

# 导入 utils.py 中的函数（作为模块导入）
import importlib.util
_utils_file = os.path.join(_parent_dir, 'utils.py')
_spec = importlib.util.spec_from_file_location("_utils_module", _utils_file)
_utils_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_utils_module)

# 导出 utils.py 中的函数
describe_image_urls = _utils_module.describe_image_urls
transcribe_audio_urls = _utils_module.transcribe_audio_urls
describe_video_urls = _utils_module.describe_video_urls
describe_webpage_urls = _utils_module.describe_webpage_urls
parse_event_decision = _utils_module.parse_event_decision
transcribe_audio_urls_with_emotion = _utils_module.transcribe_audio_urls_with_emotion

# 导出所有其他可能需要的函数（如果有的话）
# 动态导出 utils.py 中所有的公共函数
for _name in dir(_utils_module):
    if not _name.startswith('_') and callable(getattr(_utils_module, _name)):
        globals()[_name] = getattr(_utils_module, _name)

__all__ = [
    # state_loader 的导出
    "auto_load_main_thread_state",
    "load_long_term_messages_from_main_thread",
    "load_long_term_messages_from_main_thread_sync",
    "get_shared_user_context",
    "get_langgraph_client",
    # utils.py 的导出
    "describe_image_urls",
    "transcribe_audio_urls",
    "describe_video_urls",
    "describe_webpage_urls",
    "parse_event_decision",
    "transcribe_audio_urls_with_emotion",
]

