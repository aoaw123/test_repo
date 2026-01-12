"""
MAS 简化客户端 SDK

用于简化调用 LangGraph Cloud 部署的 MAS agents。
自动填充冗余字段，提供清晰的 API。

使用方法:
    from mas_client import MASClient

    # 初始化客户端
    client = MASClient(
        url="https://your-deployment.langsmith.com",  # 或 http://localhost:2024
        api_key="your_api_key"
    )

    # 创建 thread
    thread_id = client.create_thread()

    # 运行 agent（自动填充冗余字段）
    result = client.run(
        thread_id=thread_id,
        assistant="profile",  # 只需要指定 assistant ID
        input_data={}  # 可选，默认为空
    )
"""

from typing import Dict, Any, Optional, List
import requests
from dataclasses import dataclass
import time


@dataclass
class MASClient:
    """MAS 简化客户端"""

    url: str
    api_key: str
    timeout: int = 300  # 默认 5 分钟超时

    def __post_init__(self):
        """初始化时移除 URL 尾部的斜杠"""
        self.url = self.url.rstrip("/")

    def _headers(self) -> Dict[str, str]:
        """构建请求头"""
        return {
            "Content-Type": "application/json",
            "x-api-key": self.api_key
        }

    def _build_payload(
        self,
        thread_id: str,
        assistant_id: str,
        input_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        构建请求体（自动填充冗余字段）

        Args:
            thread_id: Thread ID
            assistant_id: Assistant ID
            input_data: 输入数据（可选）

        Returns:
            完整的请求体
        """
        return {
            "assistant_id": assistant_id,
            "input": input_data or {},
            "config": {
                "configurable": {
                    "thread_id": thread_id,
                    "main_thread_id": thread_id
                }
            }
        }

    def create_thread(self) -> str:
        """
        创建新的 Thread

        Returns:
            Thread ID

        Example:
            >>> client = MASClient(url="http://localhost:2024", api_key="test")
            >>> thread_id = client.create_thread()
            >>> print(thread_id)
            'd0b9c8e7-5284-4318-ad4c-ca37c06dba21'
        """
        response = requests.post(
            f"{self.url}/threads",
            headers=self._headers(),
            json={},
            timeout=30
        )
        response.raise_for_status()
        return response.json()["thread_id"]

    def run(
        self,
        thread_id: str,
        assistant: str,
        input_data: Optional[Dict[str, Any]] = None,
        wait: bool = True,
        stream: bool = False
    ) -> Dict[str, Any]:
        """
        运行 Assistant（简化接口）

        Args:
            thread_id: Thread ID
            assistant: Assistant ID（如 "profile", "label", "report" 等）
            input_data: 输入数据（可选，默认为空字典）
            wait: 是否等待执行完成（默认 True）
            stream: 是否使用流式响应（默认 False）

        Returns:
            执行结果

        Example:
            >>> # 简化调用（无需手动填充 config）
            >>> result = client.run(
            ...     thread_id="d0b9c8e7-5284-4318-ad4c-ca37c06dba21",
            ...     assistant="profile"
            ... )

            >>> # 等价于原始调用：
            >>> # requests.post(
            >>> #     f"{url}/threads/{thread_id}/runs/wait",
            >>> #     json={
            >>> #         "assistant_id": "profile",
            >>> #         "input": {},
            >>> #         "config": {
            >>> #             "configurable": {
            >>> #                 "thread_id": thread_id,
            >>> #                 "main_thread_id": thread_id
            >>> #             }
            >>> #         }
            >>> #     }
            >>> # )
        """
        payload = self._build_payload(thread_id, assistant, input_data)

        # 选择端点
        if stream:
            endpoint = f"{self.url}/threads/{thread_id}/runs/stream"
        else:
            endpoint = f"{self.url}/threads/{thread_id}/runs"
            if wait:
                endpoint += "/wait"

        response = requests.post(
            endpoint,
            headers=self._headers(),
            json=payload,
            timeout=self.timeout,
            stream=stream
        )
        response.raise_for_status()

        if stream:
            return response  # 返回流式响应对象
        else:
            return response.json()

    def get_state(
        self,
        thread_id: str,
        assistant: str = "agent"
    ) -> Dict[str, Any]:
        """
        获取 Thread 状态

        Args:
            thread_id: Thread ID
            assistant: Assistant ID（默认 "agent"）

        Returns:
            Thread 状态

        Example:
            >>> state = client.get_state(thread_id="thread_123")
            >>> messages = state["values"]["long_term_messages"]
        """
        response = requests.get(
            f"{self.url}/threads/{thread_id}/state",
            headers=self._headers(),
            params={"assistant": assistant},
            timeout=30
        )
        response.raise_for_status()
        return response.json()

    def update_state(
        self,
        thread_id: str,
        values: Dict[str, Any],
        assistant: str = "agent"
    ) -> Dict[str, Any]:
        """
        更新 Thread 状态

        Args:
            thread_id: Thread ID
            values: 要更新的状态值
            assistant: Assistant ID（默认 "agent"）

        Returns:
            更新结果

        Example:
            >>> client.update_state(
            ...     thread_id="thread_123",
            ...     values={"long_term_messages": [...]}
            ... )
        """
        response = requests.post(
            f"{self.url}/threads/{thread_id}/state",
            headers=self._headers(),
            params={"assistant": assistant},
            json={"values": values},
            timeout=30
        )
        response.raise_for_status()
        return response.json()

    def run_async(
        self,
        thread_id: str,
        assistant: str,
        input_data: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        异步运行 Assistant（立即返回 run_id）

        Args:
            thread_id: Thread ID
            assistant: Assistant ID
            input_data: 输入数据（可选）

        Returns:
            Run ID

        Example:
            >>> run_id = client.run_async(
            ...     thread_id="thread_123",
            ...     assistant="profile"
            ... )
            >>> # 稍后检查状态
            >>> result = client.get_run(thread_id, run_id)
        """
        result = self.run(
            thread_id=thread_id,
            assistant=assistant,
            input_data=input_data,
            wait=False
        )
        return result["run_id"]

    def get_run(
        self,
        thread_id: str,
        run_id: str
    ) -> Dict[str, Any]:
        """
        获取运行状态

        Args:
            thread_id: Thread ID
            run_id: Run ID

        Returns:
            运行状态

        Example:
            >>> status = client.get_run(thread_id, run_id)
            >>> print(status["status"])  # "success", "pending", "error"
        """
        response = requests.get(
            f"{self.url}/threads/{thread_id}/runs/{run_id}",
            headers=self._headers(),
            timeout=30
        )
        response.raise_for_status()
        return response.json()

    def wait_for_run(
        self,
        thread_id: str,
        run_id: str,
        poll_interval: float = 1.0,
        max_wait: int = 300
    ) -> Dict[str, Any]:
        """
        等待运行完成

        Args:
            thread_id: Thread ID
            run_id: Run ID
            poll_interval: 轮询间隔（秒）
            max_wait: 最大等待时间（秒）

        Returns:
            最终运行结果

        Example:
            >>> run_id = client.run_async(thread_id, "profile")
            >>> result = client.wait_for_run(thread_id, run_id)
        """
        start_time = time.time()
        while time.time() - start_time < max_wait:
            status = self.get_run(thread_id, run_id)
            if status["status"] in ["success", "error", "failed"]:
                return status
            time.sleep(poll_interval)

        raise TimeoutError(f"Run {run_id} did not complete within {max_wait}s")


# 便捷函数
def create_client(
    url: Optional[str] = None,
    api_key: Optional[str] = None
) -> MASClient:
    """
    创建客户端（自动从环境变量读取配置）

    Args:
        url: LangGraph Server URL（默认从 LANGGRAPH_API_URL 读取）
        api_key: API Key（默认从 LANGGRAPH_API_KEY 读取）

    Returns:
        MASClient 实例

    Example:
        >>> import os
        >>> os.environ["LANGGRAPH_API_URL"] = "http://localhost:2024"
        >>> os.environ["LANGGRAPH_API_KEY"] = "test_key"
        >>> client = create_client()
    """
    import os

    url = url or os.getenv("LANGGRAPH_API_URL", "http://localhost:2024")
    api_key = api_key or os.getenv("LANGGRAPH_API_KEY", "")

    return MASClient(url=url, api_key=api_key)


if __name__ == "__main__":
    # 示例用法
    print("""
MAS Client SDK 使用示例
=======================

1. 基本用法:

    from mas_client import MASClient

    client = MASClient(
        url="http://localhost:2024",
        api_key="your_api_key"
    )

    # 创建 thread
    thread_id = client.create_thread()

    # 运行 agent（自动填充冗余字段）
    result = client.run(
        thread_id=thread_id,
        assistant="profile"
    )

2. 对比原始调用:

    # ❌ 原始调用（冗余）
    requests.post(
        f"{url}/threads/{thread_id}/runs/wait",
        json={
            "assistant_id": "profile",
            "input": {},
            "config": {
                "configurable": {
                    "thread_id": thread_id,  # 冗余！
                    "main_thread_id": thread_id  # 冗余！
                }
            }
        }
    )

    # ✅ SDK 调用（简化）
    client.run(thread_id=thread_id, assistant="profile")

3. 高级用法:

    # 异步运行
    run_id = client.run_async(thread_id, "profile")
    result = client.wait_for_run(thread_id, run_id)

    # 获取状态
    state = client.get_state(thread_id)

    # 更新状态
    client.update_state(thread_id, {"long_term_messages": [...]})
    """)
