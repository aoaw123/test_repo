# 图片发送功能说明

## 功能概述

新增的图片发送功能允许AI在聊天过程中智能识别用户对图片的需求，并自动查询和发送相应的图片材料。

## 功能流程

1. **关键词检测**: AI检测用户消息中是否包含图片请求关键词
2. **材料查询**: 调用后端API查询可用的图片材料
3. **智能选择**: 使用AI判断当前语境需要哪张图片
4. **回复集成**: 在AI回复中包含选中的图片信息

## 支持的关键词

系统会检测以下类型的关键词：

### 图片相关
- `来张`、`发张`、`看`、`自拍`、`照片`、`图片`、`相片`

### 业务相关
- `价格表`、`价格`、`收费`、`费用`
- `客户案例`、`案例`、`效果图`
- `地址`、`位置`、`在哪里`、`怎么走`
- `环境`、`店面`、`门店`

## API使用示例

### 请求示例
```json
{
    "assistant_id": "c0e1a611-ccdc-469f-99f9-24fcc0f5bc11",
    "input": {
        "assistant_id": "c0e1a611-ccdc-469f-99f9-24fcc0f5bc11",
        "messages": [
            {
                "content": "来张自拍？",
                "type": "human"
            }
        ],
        "thread_id": "8558e984-18cc-43e8-9b3b-c530edeba6e6"
    },
    "multitask_strategy": "enqueue"
}
```

### 响应示例
```json
{
    "last_message": "行吧，既然你这么想看",
    "messages": [
        {
            "type": "text",
            "content": "行吧，既然你这么想看"
        },
        {
            "type": "image",
            "content": "https://test.consumerclone.com:9090/tenant-1936796081084309505/chat_material/1/0/1755841039039_GWgP0iSW8AkCvyV.jpeg",
            "title": "自拍"
        }
    ],
    "custom_audio_text": "null",
    "custom_status": {
        "invitation_status": 0,
        "invitation_time": null,
        "invitation_project": null
    },
    "token_usage": {
        "current_used": null,
        "total_used": null
    }
}
```

## 技术实现

### 新增文件和功能

1. **utils.py** - 新增工具函数
   - `query_material_images()`: 查询图片材料
   - `select_relevant_meterials()`: 智能选择图片
   - `detect_image_request()`: 检测图片请求

2. **states.py** - 新增状态字段
   - `selected_image`: 选中的图片信息
   - `image_request_detected`: 是否检测到图片请求

3. **nodes.py** - 新增处理逻辑
   - `detect_and_select_image()`: 图片检测和选择节点
   - 集成到消息处理流程中

### 环境变量配置

确保设置以下环境变量：
```bash
export BACKEND_URL="https://test.consumerclone.com"
export OPENROUTER_API_KEY="your-openrouter-api-key"
```

## 后端API要求

图片材料查询API需要返回以下格式：

### 请求
```http
POST /huanmu/chat/ai/hook/queryMaterialPage
Content-Type: application/json

{
    "threadId": "thread-id",
    "page": 1,
    "limit": 50,
    "type": 2,
    "flag": 0
}
```

### 响应
```json
{
    "code": 200,
    "msg": "操作成功",
    "data": [
        {
            "name": "自拍",
            "content": "https://example.com/image.jpg"
        }
    ]
}
```

## 使用说明

1. **自动触发**: 当用户发送包含图片关键词的消息时，系统会自动触发图片查询和发送
2. **智能选择**: AI会根据用户消息内容和对话上下文选择最合适的图片
3. **无缝集成**: 图片会作为消息数组的一部分返回，保持与现有消息格式的兼容性

## 注意事项

1. 需要有效的`OPENROUTER_API_KEY`来进行图片选择判断
2. 后端API需要返回正确的图片材料数据
3. 图片URL需要是可公开访问的地址
4. 功能会自动处理网络异常和API错误，确保系统稳定性