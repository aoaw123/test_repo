# OpenRouter Rate Limit 测试工具

用于测试 OpenRouter API 的 `openai/gpt-oss-120b` 模型速率限制的工具集。

## 文件说明

- `test_openrouter_rate_limit.py` - Python 脚本（推荐，支持并发测试）
- `test_openrouter_curl.sh` - Bash 脚本（轻量级，无依赖）
- `README_rate_limit_test.md` - 使用说明

## 快速开始

### 1. 设置环境变量

```bash
export OPENROUTER_API_KEY="your-api-key-here"
```

### 2. 单个请求测试（Curl命令）

```bash
curl -X POST "https://openrouter.ai/api/v1/chat/completions" \
  -H "Authorization: Bearer $OPENROUTER_API_KEY" \
  -H "Content-Type: application/json" \
  -H "HTTP-Referer: https://github.com/huanmu-tech/MAS" \
  -H "X-Title: MAS-Rate-Limit-Test" \
  -d '{
    "model": "openai/gpt-oss-120b",
    "messages": [
      {
        "role": "user",
        "content": "请简单回复: OK"
      }
    ],
    "max_tokens": 10,
    "temperature": 0.1
  }'
```

### 3. 批量测试（Bash脚本）

```bash
# 基本测试：10个请求，无间隔
chmod +x test_openrouter_curl.sh
./test_openrouter_curl.sh

# 自定义参数测试
NUM_REQUESTS=20 DELAY=1 ./test_openrouter_curl.sh
```

### 4. 高级测试（Python脚本）

```bash
# 安装依赖（如果需要）
pip install requests

# 基本测试
python test_openrouter_rate_limit.py

# 并发测试：20个请求，5个并发，无间隔
python test_openrouter_rate_limit.py --requests 20 --concurrent 5

# 间隔测试：10个请求，每隔0.5秒发送一个
python test_openrouter_rate_limit.py --requests 10 --delay 0.5

# 指定模型
python test_openrouter_rate_limit.py --model openai/gpt-4o --requests 5
```

## 参数说明

### Python脚本参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--model` | `openai/gpt-oss-120b` | 要测试的模型名称 |
| `--requests` | `10` | 总请求数量 |
| `--concurrent` | `1` | 并发请求数 |
| `--delay` | `0.0` | 请求间延迟（秒） |
| `--api-key` | 从环境变量 | OpenRouter API Key |

### Bash脚本环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `OPENROUTER_API_KEY` | 必填 | OpenRouter API Key |
| `MODEL` | `openai/gpt-oss-120b` | 要测试的模型名称 |
| `NUM_REQUESTS` | `10` | 总请求数量 |
| `DELAY` | `0` | 请求间延迟（秒） |

## 输出说明

### Rate Limit 信息

脚本会显示以下Rate Limit相关信息：

- **请求限制**: `x-ratelimit-requests-limit`
- **请求剩余**: `x-ratelimit-requests-remaining`
- **请求重置时间**: `x-ratelimit-requests-reset`
- **Token限制**: `x-ratelimit-tokens-limit`
- **Token剩余**: `x-ratelimit-tokens-remaining`
- **Token重置时间**: `x-ratelimit-tokens-reset`

### 测试报告示例

```
=================================================================================
📊 OpenRouter Rate Limit 测试报告
=================================================================================
🤖 模型: openai/gpt-oss-120b
📈 总请求数: 10
✅ 成功请求: 8
❌ 失败请求: 1
🚫 被限速: 1
📊 成功率: 80.0%
⏱️  总用时: 15.23s
🚀 请求/秒: 0.66
📏 平均响应: 1.523s

⏱️  响应时间统计:
   平均: 1.234s
   最快: 0.987s
   最慢: 2.456s

🔢 Rate Limit 信息:
   请求限制: 100
   请求剩余: 89
   请求重置: 3600
   Token限制: 100000
   Token剩余: 98750
   Token重置: 3600
=================================================================================
```

## 使用建议

### 1. 渐进式测试

- 从少量请求开始（5-10个）
- 逐步增加并发数
- 观察Rate Limit触发点

### 2. 常见Rate Limit场景

```bash
# 测试每秒1个请求
python test_openrouter_rate_limit.py --requests 60 --delay 1

# 测试并发请求
python test_openrouter_rate_limit.py --requests 20 --concurrent 5

# 测试突发请求
python test_openrouter_rate_limit.py --requests 50 --concurrent 10 --delay 0
```

### 3. 监控建议

- 关注 `x-ratelimit-requests-remaining` 降到0时的情况
- 注意 `retry-after` 头部的重试等待时间
- 记录不同时间段的可用额度

## 故障排除

### 认证错误
```
❌ 错误: 请设置 OPENROUTER_API_KEY 环境变量
```
**解决**: 确保正确设置了API Key

### 网络超时
```
❌ 请求失败: Request timeout
```
**解决**: 检查网络连接，增加超时时间

### 模型不存在
```
❌ HTTP 404: Model not found
```
**解决**: 检查模型名称是否正确

### 余额不足
```
❌ HTTP 402: Insufficient balance
```
**解决**: 检查OpenRouter账户余额

## 注意事项

1. **合理使用**: 请勿过度测试，避免影响其他用户
2. **成本控制**: 每个请求都会产生费用，请注意预算
3. **速率限制**: 生产环境应遵守API的rate limit限制
4. **数据记录**: 重要测试建议记录详细日志

## 技术细节

- 使用OpenRouter标准的REST API
- 支持异步并发请求（Python版本）
- 自动解析Rate Limit头部信息
- 详细的错误处理和统计信息