# 人设配置同步工具

## 简介

`sync_persona_configs.py` 是一个自动配置同步工具，用于从JSON配置文件中读取人设配置信息，并自动同步到对应的assistant_id文件中。

## 功能特性

- ✅ 从JSON配置文件中自动解析配置
- ✅ 支持批量同步多个助手配置
- ✅ 自动创建备份，避免配置丢失
- ✅ 干运行模式，预览操作结果
- ✅ 详细的操作报告和错误处理
- ✅ 支持多种配置格式

## 使用方法

### 基本用法

```bash
# 同步配置文件（自动创建备份）
python sync_persona_configs.py sync --input async_config.json

# 同步配置文件（不创建备份）
python sync_persona_configs.py sync --input your_config.json --no-backup

# 干运行模式（只显示将要执行的操作，不实际写入）
python sync_persona_configs.py sync --input your_config.json --dry-run

# 强制覆盖（如果需要）
python sync_persona_configs.py sync --input your_config.json --force
```

### 创建示例配置文件

```bash
# 创建示例配置文件用于测试
python sync_persona_configs.py create-example example_configs.json
```

## 配置格式

脚本支持以下JSON格式：

### 标准格式（推荐）

```json
{
    "action": "get_all",
    "assistant_id": null,
    "result": {
        "success": true,
        "action": "get_all",
        "configs": {
            "assistant-id-1": {
                "agent_name": "助手名称",
                "agent_nickname": "昵称",
                "agent_gender": "性别",
                "agent_birthday": "生日",
                "agent_address": "地址",
                "agent_role": "角色",
                "agent_personality": "性格",
                "extra_infomation": "背景信息",
                "agent_goal": "主要目标",
                "agent_side_goal": "次要目标",
                "company_name": "公司名称",
                "service_time": "服务时间",
                "company_address": "公司地址",
                "industry_knowledge": "行业知识",
                "service_price": "服务价格",
                "base_context_prompt": "基础提示词",
                "model_provider": "模型提供商",
                "model_name": "模型名称"
            }
        },
        "count": 1,
        "message": "成功获取 1 个助手配置"
    }
}
```

**注意**: `assistant_id` 是通过配置对象的key决定的，不需要在配置内容中包含此字段。

### 简化格式

```json
{
    "configs": {
        "assistant-id-1": {
            "agent_name": "助手名称",
            // ... 其他配置字段（不包含 assistant_id）
        }
    }
}
```

## 输出示例

```
🚀 开始人设配置同步
输入文件: example_persona_configs.json
配置目录: /home/user/MAS/agents/persona_config/assistants_config
干运行模式: 否

✅ 成功加载配置文件: example_persona_configs.json
📋 解析到 3 个助手配置

💾 创建备份...
✅ 备份创建成功: /home/user/MAS/scripts/config_backups/pre_sync_20241229_143052

🔄 同步配置...
✅ 创建配置: new-assistant-123 -> new-assistant-123.json
✅ 更新配置: 12e7997e-9fba-41b1-a531-03bb36be5fcc -> 12e7997e-9fba-41b1-a531-03bb36be5fcc.json
✅ 更新配置: 1998f008-684f-4422-9dcb-54fd04f230f3 -> 1998f008-684f-4422-9dcb-54fd04f230f3.json

============================================================
📊 操作摘要
============================================================
总配置数: 3
新创建: 1
更新: 2
跳过: 0
错误: 0

现有配置文件: 6 个

📝 详细操作:
  ✅ 创建: new-assistant-123
  ✅ 更新: 12e7997e-9fba-41b1-a531-03bb36be5fcc
  ✅ 更新: 1998f008-684f-4422-9dcb-54fd04f230f3

📁 备份位置: /home/user/MAS/scripts/config_backups/pre_sync_20241229_143052

🎉 同步完成！
```

## 备份机制

脚本会在同步前自动创建备份，备份文件保存在 `scripts/config_backups/` 目录中。备份文件名格式为 `pre_sync_YYYYMMDD_HHMMSS`。

如果同步过程中出现错误，可以使用备份恢复工具：

```bash
# 查看可用备份
python scripts/backup_configs.py list

# 从备份恢复
python scripts/backup_configs.py restore --name backup_name
```

## 注意事项

1. **备份重要性**: 建议始终开启备份功能，以防配置丢失
2. **文件覆盖**: 脚本会覆盖同名的配置文件，请确保备份重要数据
3. **配置验证**: 脚本会验证必要字段的存在性，缺少必要字段的配置会被跳过
4. **错误处理**: 脚本包含完善的错误处理，单个配置失败不会影响其他配置的同步

## 故障排除

### 配置格式错误

如果遇到"无法识别的配置格式"错误，请检查：
- JSON格式是否正确
- 是否包含 `result.configs` 或直接的 `configs` 字段
- 配置文件编码是否为UTF-8

### 权限错误

如果遇到文件写入权限错误，请检查：
- 配置目录是否存在
- 当前用户是否有写入权限
- 配置文件是否被其他程序锁定

### 备份失败

如果备份创建失败：
- 检查备份目录是否存在
- 确保有足够的磁盘空间
- 检查文件权限设置

## 技术支持

如遇到问题，请：
1. 检查错误信息和日志输出
2. 验证输入文件的格式和内容
3. 确认文件路径和权限设置
4. 查看备份目录中的备份文件