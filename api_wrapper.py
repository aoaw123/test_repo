"""
简化 API 包装层

提供精简的 API 接口，自动填充 LangGraph Server 所需的冗余字段。

原始接口格式:
    POST /threads/{thread_id}/runs/wait
    {
        "assistant_id": "profile",
        "input": {},
        "config": {
            "configurable": {
                "thread_id": "{thread_id}",  # 冗余
                "main_thread_id": "{thread_id}"  # 冗余
            }
        }
    }

简化后接口:
    POST /run/{thread_id}?assistant=profile
    {
        # 可选的输入数据，默认为 {}
    }

使用方式:
    python api_wrapper.py
    # 默认运行在 http://localhost:8080
    # 后端 LangGraph Server: http://localhost:2024
"""

from fastapi import FastAPI, HTTPException, Query, Path, Header
from fastapi.responses import JSONResponse
from typing import Optional, Dict, Any
import requests
import os

# 配置
LANGGRAPH_SERVER = os.getenv("LANGGRAPH_SERVER", "http://localhost:2024")
LANGGRAPH_API_KEY = os.getenv("LANGGRAPH_API_KEY", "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")
WRAPPER_PORT = int(os.getenv("WRAPPER_PORT", "8080"))

app = FastAPI(
    title="MAS Simplified API",
    description="简化的 LangGraph API 包装层，自动填充冗余字段",
    version="1.0.0"
)


@app.get("/")
async def root():
    """健康检查"""
    return {
        "status": "ok",
        "service": "MAS Simplified API Wrapper",
        "langgraph_server": LANGGRAPH_SERVER
    }


@app.post("/run/{thread_id}")
async def run_assistant(
    thread_id: str = Path(..., description="Thread ID"),
    assistant: str = Query(..., description="Assistant ID (如: profile, label, report 等)"),
    input_data: Optional[Dict[str, Any]] = None,
    x_api_key: Optional[str] = Header(None, alias="x-api-key"),
    wait: bool = Query(True, description="是否等待执行完成 (True: 使用 /runs/wait, False: 使用 /runs)")
):
    """
    简化的 Agent 运行接口

    **参数:**
    - thread_id: Thread ID（URL 路径参数）
    - assistant: Assistant ID（查询参数），例如:
        - profile: 用户画像分析
        - label: 标签提取
        - report: 分析报告
        - agent: 主对话代理
    - input_data: 可选的输入数据（请求体），默认为空字典
    - wait: 是否等待执行完成

    **示例:**
    ```bash
    # 简化调用
    curl -X POST "http://localhost:8080/run/d0b9c8e7-5284-4318-ad4c-ca37c06dba21?assistant=profile" \\
         -H "Content-Type: application/json" \\
         -H "x-api-key: your_key" \\
         -d '{}'

    # 相当于原来的完整调用
    curl -X POST "http://localhost:2024/threads/d0b9c8e7.../runs/wait" \\
         -d '{
           "assistant_id": "profile",
           "input": {},
           "config": {
             "configurable": {
               "thread_id": "d0b9c8e7...",
               "main_thread_id": "d0b9c8e7..."
             }
           }
         }'
    ```
    """
    # 使用传入的 API key 或默认值
    api_key = x_api_key or LANGGRAPH_API_KEY

    # 构建完整的请求体（自动填充冗余字段）
    payload = {
        "assistant_id": assistant,
        "input": input_data or {},
        "config": {
            "configurable": {
                "thread_id": thread_id,
                "main_thread_id": thread_id
            }
        }
    }

    # 选择端点
    endpoint = "runs/wait" if wait else "runs"
    url = f"{LANGGRAPH_SERVER}/threads/{thread_id}/{endpoint}"

    # 转发请求到 LangGraph Server
    try:
        response = requests.post(
            url,
            json=payload,
            headers={
                "Content-Type": "application/json",
                "x-api-key": api_key
            },
            timeout=300  # 5分钟超时
        )

        # 返回原始响应
        return JSONResponse(
            content=response.json(),
            status_code=response.status_code
        )

    except requests.exceptions.Timeout:
        raise HTTPException(status_code=504, detail="LangGraph Server 请求超时")
    except requests.exceptions.ConnectionError:
        raise HTTPException(
            status_code=503,
            detail=f"无法连接到 LangGraph Server: {LANGGRAPH_SERVER}"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"请求失败: {str(e)}")


@app.post("/run/{thread_id}/stream")
async def run_assistant_stream(
    thread_id: str = Path(..., description="Thread ID"),
    assistant: str = Query(..., description="Assistant ID"),
    input_data: Optional[Dict[str, Any]] = None,
    x_api_key: Optional[str] = Header(None, alias="x-api-key")
):
    """
    简化的 Agent 流式运行接口

    与 /run/{thread_id} 类似，但返回流式响应
    """
    api_key = x_api_key or LANGGRAPH_API_KEY

    payload = {
        "assistant_id": assistant,
        "input": input_data or {},
        "config": {
            "configurable": {
                "thread_id": thread_id,
                "main_thread_id": thread_id
            }
        }
    }

    url = f"{LANGGRAPH_SERVER}/threads/{thread_id}/runs/stream"

    try:
        # 流式响应直接转发
        response = requests.post(
            url,
            json=payload,
            headers={
                "Content-Type": "application/json",
                "x-api-key": api_key
            },
            stream=True,
            timeout=300
        )

        # 返回流式内容
        from fastapi.responses import StreamingResponse
        return StreamingResponse(
            response.iter_content(chunk_size=1024),
            media_type=response.headers.get("content-type", "application/json")
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"流式请求失败: {str(e)}")


@app.get("/threads/{thread_id}/state")
async def get_thread_state(
    thread_id: str = Path(..., description="Thread ID"),
    assistant: str = Query("agent", description="Assistant ID"),
    x_api_key: Optional[str] = Header(None, alias="x-api-key")
):
    """
    获取 Thread 状态

    **示例:**
    ```bash
    curl "http://localhost:8080/threads/d0b9c8e7.../state?assistant=agent" \\
         -H "x-api-key: your_key"
    ```
    """
    api_key = x_api_key or LANGGRAPH_API_KEY

    url = f"{LANGGRAPH_SERVER}/threads/{thread_id}/state"

    try:
        response = requests.get(
            url,
            params={"assistant": assistant},
            headers={"x-api-key": api_key},
            timeout=30
        )

        return JSONResponse(
            content=response.json(),
            status_code=response.status_code
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取状态失败: {str(e)}")


@app.post("/threads")
async def create_thread(
    x_api_key: Optional[str] = Header(None, alias="x-api-key")
):
    """
    创建新的 Thread

    **示例:**
    ```bash
    curl -X POST "http://localhost:8080/threads" \\
         -H "x-api-key: your_key"
    ```
    """
    api_key = x_api_key or LANGGRAPH_API_KEY

    url = f"{LANGGRAPH_SERVER}/threads"

    try:
        response = requests.post(
            url,
            json={},
            headers={
                "Content-Type": "application/json",
                "x-api-key": api_key
            },
            timeout=30
        )

        return JSONResponse(
            content=response.json(),
            status_code=response.status_code
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建 Thread 失败: {str(e)}")


@app.get("/assistants")
async def list_assistants():
    """
    列出所有可用的 Assistants

    返回 langgraph.json 中定义的所有 graph
    """
    return {
        "assistants": [
            {"id": "agent", "description": "主对话代理"},
            {"id": "profile", "description": "用户画像分析 (profile_analysis_graph)"},
            {"id": "label", "description": "用户标签提取 (profile_label_graph)"},
            {"id": "report", "description": "用户分析报告 (user_analysis_graph)"},
            {"id": "context_update", "description": "上下文更新（记忆开头注入）"},
            {"id": "context_append", "description": "上下文追加（记忆末尾追加）"},
            {"id": "wechat_moment_agent", "description": "微信朋友圈分析"},
            {"id": "friend_post_comment_agent", "description": "好友动态评论分析"},
            {"id": "sales_advice_agent", "description": "销售建议"},
            {"id": "persona_config_agent", "description": "Persona 配置更新"},
            {"id": "persona_view_agent", "description": "Persona 配置查看"},
            {"id": "chat_marketing_agent", "description": "营销助手"},
            {"id": "user_analysis_reports_config_agent", "description": "用户分析报告配置"}
        ]
    }


if __name__ == "__main__":
    import uvicorn

    print(f"""
╔════════════════════════════════════════════════════════════════╗
║  MAS Simplified API Wrapper                                     ║
╠════════════════════════════════════════════════════════════════╣
║  监听地址: http://localhost:{WRAPPER_PORT}                      ║
║  后端服务: {LANGGRAPH_SERVER:<45} ║
║  API 文档: http://localhost:{WRAPPER_PORT}/docs                  ║
╚════════════════════════════════════════════════════════════════╝

示例调用:

  # 简化前（冗余字段）
  curl -X POST '{LANGGRAPH_SERVER}/threads/THREAD_ID/runs/wait' \\
       -H 'Content-Type: application/json' \\
       -d '{{
         "assistant_id": "profile",
         "input": {{}},
         "config": {{
           "configurable": {{
             "thread_id": "THREAD_ID",
             "main_thread_id": "THREAD_ID"
           }}
         }}
       }}'

  # 简化后（自动填充）
  curl -X POST 'http://localhost:{WRAPPER_PORT}/run/THREAD_ID?assistant=profile' \\
       -H 'Content-Type: application/json' \\
       -d '{{}}'

字段说明:
  - thread_id: 从 URL 路径自动提取
  - assistant: 从查询参数传递
  - input: 请求体（可选，默认为空对象）
  - config.configurable: 自动生成

""")

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=WRAPPER_PORT,
        log_level="info"
    )
