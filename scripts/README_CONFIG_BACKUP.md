# 配置备份和恢复解决方案

## 问题描述

每次更新代码并上传到LangSmith服务器重新部署时，`assistants_config` 文件夹下的配置文件会被删除，需要重新通过API请求创建配置。

## 解决方案概览

### 方案A：自动化备份和恢复（推荐）

#### 使用备份脚本

1. **创建备份**：
```bash
cd /home/liuz747/extra/huanmu/MAS
python scripts/backup_configs.py backup --name my_backup
```

2. **恢复配置**：
```bash
python scripts/backup_configs.py restore --name my_backup
```

3. **查看可用备份**：
```bash
python scripts/backup_configs.py list
```

#### 自动化部署脚本

使用带配置备份的部署脚本：
```bash
python scripts/deploy_with_config_backup.py
```

快速恢复最新备份：
```bash
python scripts/deploy_with_config_backup.py restore
```

### 方案B：嵌入配置到代码中

#### 更新嵌入配置
1. 确保当前配置是最新的
2. 更新嵌入配置：
```bash
cd /home/liuz747/extra/huanmu/MAS
python agents/persona_config/embedded_configs.py update
```

3. 手动复制生成的配置到 `EMBEDDED_CONFIGS` 字典中

#### 从嵌入配置恢复
```bash
python agents/persona_config/embedded_configs.py restore
```

### 方案C：修改部署流程

#### 在部署脚本中添加配置保护

在你的部署脚本中添加：
```bash
# 部署前备份
python scripts/backup_configs.py backup --name pre_deploy_backup

# 执行你的部署命令
# ... 部署命令 ...

# 部署后恢复
python scripts/backup_configs.py restore --name pre_deploy_backup
```

## 查看人设配置接口使用方法

### 1. 列出所有助手
```bash
curl --location --request POST 'http://127.0.0.1:2024/runs/wait' \
--header 'x-api-key: lsv2_pt_xxx' \
--header 'Content-Type: application/json' \
--data-raw '{
  "assistant_id": "persona_view_agent",
  "input": {
    "action": "list"
  }
}'
```

### 2. 查看单个助手配置
```bash
curl --location --request POST 'http://127.0.0.1:2024/runs/wait' \
--header 'x-api-key: lsv2_pt_xxx' \
--header 'Content-Type: application/json' \
--data-raw '{
  "assistant_id": "persona_view_agent",
  "input": {
    "action": "get",
    "assistant_id": "1998f008-684f-4422-9dcb-54fd04f230f3"
  }
}'
```

### 3. 查看所有助手配置
```bash
curl --location --request POST 'http://127.0.0.1:2024/runs/wait' \
--header 'x-api-key: lsv2_pt_xxx' \
--header 'Content-Type: application/json' \
--data-raw '{
  "assistant_id": "persona_view_agent",
  "input": {
    "action": "get_all"
  }
}'
```

## 推荐的工作流程

### 开发环境
1. 本地开发和测试
2. 更新配置后，运行备份脚本创建备份
3. 提交代码和备份文件到版本控制

### 生产部署
1. 使用自动化部署脚本（包含备份和恢复）
2. 或者在部署前后手动备份和恢复配置

### 配置更新流程
1. 通过API更新配置
2. 创建新的备份
3. 更新嵌入配置（可选，作为最后一道保险）

## 文件说明

- `scripts/backup_configs.py` - 配置备份和恢复工具
- `scripts/deploy_with_config_backup.py` - 带配置备份的部署脚本
- `agents/persona_config/embedded_configs.py` - 嵌入式配置
- `agents/persona_config/persona_update.py` - 包含查看人设接口的更新模块

## 注意事项

1. **备份文件安全**：备份文件包含敏感配置信息，请妥善保管
2. **版本控制**：考虑是否将备份文件纳入版本控制
3. **定期更新**：定期更新嵌入配置，确保有最新的备份
4. **测试恢复**：在生产环境部署前，测试备份恢复功能

## 故障排除

### 配置恢复失败
1. 检查备份文件是否存在
2. 检查文件权限
3. 检查配置文件格式是否正确

### 查看接口无响应
1. 确认 `persona_view_agent` 已正确配置在 `langgraph.json` 中
2. 检查输入参数格式是否正确
3. 查看服务器日志

## 技术支持

如果遇到问题，请检查：
1. Python 环境和依赖
2. 文件权限设置
3. 网络连接（如果是远程部署）
4. LangSmith API 配置