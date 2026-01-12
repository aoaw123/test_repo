# 结构化上下文注入API使用指南

## 概述

为了更好地支持前后端对接，我们提供了一种结构化的上下文注入方式。前端可以通过表单控件（选择框、输入框等）收集用户信息，然后以结构化的JSON格式发送到后端API。

## 支持的数据格式

### 1. 用户信息字段

系统支持以下结构化字段：

| 字段名 | 说明 | 前端控件类型 | 示例值 |
|--------|------|-------------|--------|
| `name` | 用户姓名 | 文本输入框 | "张雨晴" |
| `sex` | 性别 | 单选按钮/下拉框 | "男", "女" |
| `age` | 年龄 | 数字输入框 | "25" |
| `phone` | 电话号码 | 文本输入框 | "13800138000" |
| `address` | 地址 | 文本输入框 | "北京市海淀区" |

### 2. API请求格式

#### 方法一：直接使用 `/threads/{thread_id}/state` API

```json
{
    "values": {
        "long_term_messages": [
            {
                "type": "name",
                "content": "张雨晴"
            },
            {
                "type": "sex",
                "content": "女"
            },
            {
                "type": "age",
                "content": "25"
            },
            {
                "type": "phone",
                "content": "13800138000"
            },
            {
                "type": "address",
                "content": "北京市海淀区"
            },
            {
                "type": "additional_kwargs",
                "content": {
                    "context_update": true,
                    "update_type": "user_profile"
                }
            }
        ]
    }
}
```

#### 方法二：使用便捷工具函数

```python
from nodes import inject_structured_context_to_thread

result = inject_structured_context_to_thread(
    thread_id="your_thread_id",
    user_profile={
        "name": "张雨晴",
        "sex": "女",
        "age": "25",
        "phone": "13800138000",
        "address": "北京市海淀区"
    }
)
```

## 前端集成示例

### 1. HTML表单示例

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>用户信息录入</title>
    <style>
        .form-group { margin-bottom: 15px; }
        label { display: block; margin-bottom: 5px; }
        input, select { width: 100%; padding: 8px; }
        button { padding: 10px 20px; background: #007bff; color: white; border: none; cursor: pointer; }
    </style>
</head>
<body>
    <h2>录入用户信息</h2>
    <form id="userProfileForm">
        <div class="form-group">
            <label for="name">姓名：</label>
            <input type="text" id="name" name="name" required>
        </div>

        <div class="form-group">
            <label for="sex">性别：</label>
            <select id="sex" name="sex" required>
                <option value="">请选择</option>
                <option value="男">男</option>
                <option value="女">女</option>
            </select>
        </div>

        <div class="form-group">
            <label for="age">年龄：</label>
            <input type="number" id="age" name="age" min="1" max="120">
        </div>

        <div class="form-group">
            <label for="phone">电话：</label>
            <input type="tel" id="phone" name="phone">
        </div>

        <div class="form-group">
            <label for="address">地址：</label>
            <input type="text" id="address" name="address">
        </div>

        <button type="submit">保存用户信息</button>
    </form>

    <script>
        document.getElementById('userProfileForm').addEventListener('submit', async function(e) {
            e.preventDefault();

            const formData = new FormData(e.target);
            const userProfile = {};

            // 收集表单数据
            for (let [key, value] of formData.entries()) {
                if (value.trim() !== '') {
                    userProfile[key] = value;
                }
            }

            console.log('收集到的用户信息:', userProfile);

            try {
                // 发送到后端API
                const response = await fetch('/api/inject-user-profile', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        thread_id: 'your_thread_id', // 从URL参数或其他地方获取
                        user_profile: userProfile
                    })
                });

                const result = await response.json();

                if (result.success) {
                    alert('用户信息保存成功！');
                    // 可以重定向或执行其他操作
                } else {
                    alert('保存失败：' + result.error);
                }
            } catch (error) {
                console.error('请求失败:', error);
                alert('网络错误，请稍后重试');
            }
        });
    </script>
</body>
</html>
```

### 2. React组件示例

```jsx
import React, { useState } from 'react';

const UserProfileForm = ({ threadId, onSuccess }) => {
    const [formData, setFormData] = useState({
        name: '',
        sex: '',
        age: '',
        phone: '',
        address: ''
    });
    const [loading, setLoading] = useState(false);

    const handleChange = (e) => {
        const { name, value } = e.target;
        setFormData(prev => ({
            ...prev,
            [name]: value
        }));
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);

        try {
            // 只包含非空字段
            const userProfile = {};
            Object.entries(formData).forEach(([key, value]) => {
                if (value && value.toString().trim() !== '') {
                    userProfile[key] = value;
                }
            });

            const response = await fetch('/api/inject-user-profile', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    thread_id: threadId,
                    user_profile: userProfile
                })
            });

            const result = await response.json();

            if (result.success) {
                alert('用户信息保存成功！');
                onSuccess && onSuccess(result);
            } else {
                alert('保存失败：' + result.error);
            }
        } catch (error) {
            console.error('请求失败:', error);
            alert('网络错误，请稍后重试');
        } finally {
            setLoading(false);
        }
    };

    return (
        <form onSubmit={handleSubmit}>
            <div>
                <label>姓名：</label>
                <input
                    type="text"
                    name="name"
                    value={formData.name}
                    onChange={handleChange}
                    required
                />
            </div>

            <div>
                <label>性别：</label>
                <select
                    name="sex"
                    value={formData.sex}
                    onChange={handleChange}
                    required
                >
                    <option value="">请选择</option>
                    <option value="男">男</option>
                    <option value="女">女</option>
                </select>
            </div>

            <div>
                <label>年龄：</label>
                <input
                    type="number"
                    name="age"
                    value={formData.age}
                    onChange={handleChange}
                    min="1"
                    max="120"
                />
            </div>

            <div>
                <label>电话：</label>
                <input
                    type="tel"
                    name="phone"
                    value={formData.phone}
                    onChange={handleChange}
                />
            </div>

            <div>
                <label>地址：</label>
                <input
                    type="text"
                    name="address"
                    value={formData.address}
                    onChange={handleChange}
                />
            </div>

            <button type="submit" disabled={loading}>
                {loading ? '保存中...' : '保存用户信息'}
            </button>
        </form>
    );
};

export default UserProfileForm;
```

### 3. Vue组件示例

```vue
<template>
  <form @submit.prevent="handleSubmit">
    <div>
      <label>姓名：</label>
      <input v-model="formData.name" type="text" required>
    </div>

    <div>
      <label>性别：</label>
      <select v-model="formData.sex" required>
        <option value="">请选择</option>
        <option value="男">男</option>
        <option value="女">女</option>
      </select>
    </div>

    <div>
      <label>年龄：</label>
      <input v-model="formData.age" type="number" min="1" max="120">
    </div>

    <div>
      <label>电话：</label>
      <input v-model="formData.phone" type="tel">
    </div>

    <div>
      <label>地址：</label>
      <input v-model="formData.address" type="text">
    </div>

    <button type="submit" :disabled="loading">
      {{ loading ? '保存中...' : '保存用户信息' }}
    </button>
  </form>
</template>

<script>
export default {
  name: 'UserProfileForm',
  props: {
    threadId: {
      type: String,
      required: true
    }
  },
  data() {
    return {
      loading: false,
      formData: {
        name: '',
        sex: '',
        age: '',
        phone: '',
        address: ''
      }
    };
  },
  methods: {
    async handleSubmit() {
      this.loading = true;

      try {
        // 只包含非空字段
        const userProfile = {};
        Object.entries(this.formData).forEach(([key, value]) => {
          if (value && value.toString().trim() !== '') {
            userProfile[key] = value;
          }
        });

        const response = await fetch('/api/inject-user-profile', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            thread_id: this.threadId,
            user_profile: userProfile
          })
        });

        const result = await response.json();

        if (result.success) {
          alert('用户信息保存成功！');
          this.$emit('success', result);
        } else {
          alert('保存失败：' + result.error);
        }
      } catch (error) {
        console.error('请求失败:', error);
        alert('网络错误，请稍后重试');
      } finally {
        this.loading = false;
      }
    }
  }
};
</script>
```

## 后端API示例

### 1. Node.js/Express后端

```javascript
const express = require('express');
const axios = require('axios');

const app = express();
app.use(express.json());

// 注入用户信息的API端点
app.post('/api/inject-user-profile', async (req, res) => {
    try {
        const { thread_id, user_profile } = req.body;

        // 构建结构化的上下文消息数组
        const contextMessages = [];

        // 字段映射
        const fieldMappings = {
            name: '姓名',
            sex: '性别',
            age: '年龄',
            phone: '电话',
            address: '地址'
        };

        // 将用户信息转换为标准格式
        for (const [field, value] of Object.entries(user_profile)) {
            if (value && value.toString().trim()) {
                contextMessages.push({
                    type: field,
                    content: value.toString().trim()
                });
            }
        }

        // 添加上下文标记
        contextMessages.push({
            type: 'additional_kwargs',
            content: {
                context_update: true,
                update_type: 'user_profile'
            }
        });

        // 发送到LangGraph API
        const langGraphUrl = `http://127.0.0.1:2024/threads/${thread_id}/state`;
        const response = await axios.post(langGraphUrl, {
            values: {
                long_term_messages: contextMessages
            }
        });

        res.json({
            success: true,
            thread_id: thread_id,
            profile_fields: Object.keys(user_profile),
            total_fields: Object.values(user_profile).filter(v => v && v.toString().trim()).length,
            timestamp: new Date().toISOString()
        });

    } catch (error) {
        console.error('注入用户信息失败:', error);
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

app.listen(3000, () => {
    console.log('服务器运行在端口 3000');
});
```

### 2. Python/FastAPI后端

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
import httpx
import os
from datetime import datetime

app = FastAPI()

class UserProfileRequest(BaseModel):
    thread_id: str
    user_profile: Dict[str, Any]

@app.post("/api/inject-user-profile")
async def inject_user_profile(request: UserProfileRequest):
    try:
        # 构建结构化的上下文消息数组
        context_messages = []

        # 字段映射
        field_mappings = {
            "name": "姓名",
            "sex": "性别",
            "age": "年龄",
            "phone": "电话",
            "address": "地址"
        }

        # 将用户信息转换为标准格式
        for field, value in request.user_profile.items():
            if value and str(value).strip():
                context_messages.append({
                    "type": field,
                    "content": str(value).strip()
                })

        # 添加上下文标记
        context_messages.append({
            "type": "additional_kwargs",
            "content": {
                "context_update": True,
                "update_type": "user_profile"
            }
        })

        # 发送到LangGraph API
        langgraph_url = f"http://127.0.0.1:2024/threads/{request.thread_id}/state"

        async with httpx.AsyncClient() as client:
            response = await client.post(
                langgraph_url,
                json={"values": {"long_term_messages": context_messages}},
                timeout=30.0
            )

            if response.status_code == 200:
                return {
                    "success": True,
                    "thread_id": request.thread_id,
                    "profile_fields": list(request.user_profile.keys()),
                    "total_fields": len([v for v in request.user_profile.values() if v and str(v).strip()]),
                    "timestamp": datetime.now().isoformat()
                }
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"LangGraph API error: {response.text}"
                )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

## 扩展字段

如果需要添加更多字段，可以：

1. 在字段映射中添加新的字段定义
2. 更新前端表单控件
3. 后端会自动处理新的字段

```javascript
// 添加新字段的示例
const additionalFields = {
    email: '邮箱',
    company: '公司',
    position: '职位'
};
```

## 测试验证

### 验证上下文是否正确注入

```bash
# 1. 注入用户信息
curl -X POST "http://127.0.0.1:2024/threads/your_thread_id/state" \
  -H "Content-Type: application/json" \
  -d '{
    "values": {
      "long_term_messages": [
        {"type": "name", "content": "张雨晴"},
        {"type": "sex", "content": "女"},
        {"type": "age", "content": "25"},
        {"type": "phone", "content": "13800138000"},
        {"type": "address", "content": "北京市海淀区"},
        {"type": "additional_kwargs", "content": {"context_update": true, "update_type": "user_profile"}}
      ]
    }
  }'

# 2. 发送测试消息
curl -X POST "http://127.0.0.1:2024/threads/your_thread_id/runs/wait" \
  -H "Content-Type: application/json" \
  -d '{
    "assistant_id": "your_assistant_id",
    "input": {
      "messages": [
        {"type": "Human", "content": "你好，请问你知道我的信息吗？"}
      ]
    }
  }'
```

## 注意事项

1. **字段验证**: 前端应进行适当的字段验证
2. **数据清理**: 自动过滤空值字段
3. **错误处理**: 完善的错误处理和用户反馈
4. **安全性**: 考虑数据加密和隐私保护
5. **扩展性**: 支持动态添加新字段

这种结构化的方式让前后端对接更加清晰和高效，前端可以通过友好的表单界面收集信息，后端能够准确地处理和存储这些结构化数据。