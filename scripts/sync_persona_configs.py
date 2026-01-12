#!/usr/bin/env python3
"""
自动配置同步工具
用于从JSON配置文件中读取并同步到对应的assistant_id文件

功能：
1. 从async_config.json读取配置
2. 自动从default_assistant.json补充缺失的配置字段
3. 同步配置到assistants_config目录
4. 清理不在async_config中的assistant_id配置文件（保留default_assistant.json）

使用方法:
python sync_persona_configs.py sync --input config_file.json
python sync_persona_configs.py sync --input config_file.json --backup
python sync_persona_configs.py sync --input config_file.json --dry-run
"""

import os
import sys
import json
import shutil
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List

# 添加项目根目录到Python路径
current_dir = Path(__file__).parent.parent
if str(current_dir) not in sys.path:
    sys.path.insert(0, str(current_dir))


class PersonaConfigSync:
    """人设配置同步工具"""

    def __init__(self, config_dir: str = None):
        self.project_root = current_dir
        if config_dir is None:
            self.config_dir = self.project_root / "agents" / "persona_config" / "assistants_config"
        else:
            self.config_dir = Path(config_dir)

        self.backup_dir = self.project_root / "scripts" / "config_backups"
        self.backup_dir.mkdir(exist_ok=True)

        # 加载默认配置模板
        self.default_config = self.load_default_config()

    def load_default_config(self) -> Dict[str, Any]:
        """加载默认配置模板"""
        default_config_path = self.config_dir / "default_assistant.json"

        if not default_config_path.exists():
            print(f"⚠️ 默认配置文件不存在: {default_config_path}")
            return {}

        try:
            with open(default_config_path, 'r', encoding='utf-8') as f:
                default_config = json.load(f)
            print(f"✅ 成功加载默认配置模板: {default_config_path}")
            return default_config
        except Exception as e:
            print(f"❌ 加载默认配置失败: {e}")
            return {}

    def load_config_from_file(self, input_file: str) -> Optional[Dict[str, Any]]:
        """从文件加载配置数据"""
        input_path = Path(input_file)

        if not input_path.exists():
            print(f"❌ 配置文件不存在: {input_file}")
            return None

        try:
            with open(input_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            print(f"✅ 成功加载配置文件: {input_file}")
            return data
        except json.JSONDecodeError as e:
            print(f"❌ JSON解析失败: {e}")
            return None
        except Exception as e:
            print(f"❌ 读取文件失败: {e}")
            return None

    def parse_configs_from_data(self, data: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """从数据中解析出所有配置"""
        configs = {}

        # 检查数据结构
        if "result" in data and "configs" in data["result"]:
            # 标准格式
            configs_data = data["result"]["configs"]
        elif "configs" in data:
            # 简化格式
            configs_data = data["configs"]
        else:
            print("❌ 无法识别的配置格式")
            return configs

        # 验证配置数据
        if not isinstance(configs_data, dict):
            print("❌ 配置数据格式错误")
            return configs

        for assistant_id, config in configs_data.items():
            if isinstance(config, dict):
                # 移除配置中的 assistant_id 字段（如果存在），因为 assistant_id 由文件名决定
                config_copy = config.copy()
                config_copy.pop("assistant_id", None)
                configs[assistant_id] = config_copy
            else:
                print(f"⚠️ 跳过无效配置: {assistant_id}")

        print(f"📋 解析到 {len(configs)} 个助手配置")
        return configs

    def create_backup(self, backup_name: Optional[str] = None) -> str:
        """创建配置备份"""
        if backup_name is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"pre_sync_{timestamp}"

        backup_path = self.backup_dir / backup_name

        try:
            if self.config_dir.exists():
                shutil.copytree(self.config_dir, backup_path, dirs_exist_ok=True)
                print(f"✅ 备份创建成功: {backup_path}")
                return str(backup_path)
            else:
                print(f"⚠️ 配置目录不存在，跳过备份: {self.config_dir}")
                return ""
        except Exception as e:
            print(f"❌ 备份创建失败: {e}")
            return ""

    def merge_with_default_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """合并配置与默认配置模板

        将输入配置与默认配置合并，缺失的字段从默认配置中补充
        注意：不会覆盖输入配置中已存在的字段
        """
        if not self.default_config:
            return config

        # 创建合并后的配置，先复制默认配置
        merged_config = self.default_config.copy()

        # 用输入配置覆盖（更新）默认配置
        merged_config.update(config)

        return merged_config

    def sync_configs(self, configs: Dict[str, Dict[str, Any]], dry_run: bool = False) -> Dict[str, Any]:
        """同步配置到文件"""
        results = {
            "total": len(configs),
            "created": 0,
            "updated": 0,
            "skipped": 0,
            "errors": 0,
            "details": []
        }

        # 确保配置目录存在
        if not dry_run:
            self.config_dir.mkdir(parents=True, exist_ok=True)

        for assistant_id, config in configs.items():
            try:
                # 合并配置：从默认配置中补充缺失的字段
                merged_config = self.merge_with_default_config(config)

                # 验证配置结构
                if not self.validate_config_structure(merged_config):
                    results["skipped"] += 1
                    results["details"].append({
                        "assistant_id": assistant_id,
                        "action": "跳过",
                        "file": "",
                        "status": "skipped",
                        "error": "配置结构无效"
                    })
                    continue

                config_file = self.config_dir / f"{assistant_id}.json"
                file_exists = config_file.exists()

                if dry_run:
                    action = "将创建" if not file_exists else "将更新"
                    results["details"].append({
                        "assistant_id": assistant_id,
                        "action": action,
                        "file": str(config_file)
                    })
                    if not file_exists:
                        results["created"] += 1
                    else:
                        results["updated"] += 1
                    continue

                # 写入配置文件
                with open(config_file, 'w', encoding='utf-8') as f:
                    json.dump(merged_config, f, ensure_ascii=False, indent=2)

                if file_exists:
                    results["updated"] += 1
                    action = "更新"
                else:
                    results["created"] += 1
                    action = "创建"

                results["details"].append({
                    "assistant_id": assistant_id,
                    "action": action,
                    "file": str(config_file),
                    "status": "success"
                })

                print(f"✅ {action}配置: {assistant_id} -> {config_file.name}")

            except Exception as e:
                results["errors"] += 1
                results["details"].append({
                    "assistant_id": assistant_id,
                    "action": "错误",
                    "file": str(config_file) if 'config_file' in locals() else "",
                    "status": "error",
                    "error": str(e)
                })
                print(f"❌ 处理配置失败: {assistant_id} - {e}")

        return results

    def cleanup_unused_configs(self, valid_assistant_ids: List[str], dry_run: bool = False) -> Dict[str, Any]:
        """清理不在有效列表中的配置文件

        Args:
            valid_assistant_ids: 有效的assistant_id列表（来自async_config）
            dry_run: 是否为干运行模式

        Returns:
            清理操作的结果字典
        """
        results = {
            "total_existing": 0,
            "kept": 0,
            "deleted": 0,
            "errors": 0,
            "details": []
        }

        if not self.config_dir.exists():
            print("⚠️ 配置目录不存在，无需清理")
            return results

        # 获取所有现有配置文件
        for file_path in self.config_dir.glob("*.json"):
            if not file_path.is_file():
                continue

            assistant_id = file_path.stem
            results["total_existing"] += 1

            # 保留 default_assistant.json
            if assistant_id == "default_assistant":
                results["kept"] += 1
                results["details"].append({
                    "assistant_id": assistant_id,
                    "action": "保留",
                    "reason": "默认配置",
                    "file": str(file_path)
                })
                continue

            # 如果在有效列表中，保留
            if assistant_id in valid_assistant_ids:
                results["kept"] += 1
                results["details"].append({
                    "assistant_id": assistant_id,
                    "action": "保留",
                    "reason": "存在于async_config",
                    "file": str(file_path)
                })
                continue

            # 否则删除
            try:
                if dry_run:
                    results["details"].append({
                        "assistant_id": assistant_id,
                        "action": "将删除",
                        "reason": "不存在于async_config",
                        "file": str(file_path)
                    })
                    results["deleted"] += 1
                    print(f"🗑️ [干运行] 将删除: {assistant_id}")
                else:
                    file_path.unlink()
                    results["details"].append({
                        "assistant_id": assistant_id,
                        "action": "已删除",
                        "reason": "不存在于async_config",
                        "file": str(file_path),
                        "status": "success"
                    })
                    results["deleted"] += 1
                    print(f"🗑️ 已删除: {assistant_id}")
            except Exception as e:
                results["errors"] += 1
                results["details"].append({
                    "assistant_id": assistant_id,
                    "action": "删除失败",
                    "reason": str(e),
                    "file": str(file_path),
                    "status": "error"
                })
                print(f"❌ 删除失败: {assistant_id} - {e}")

        return results

    def validate_config_structure(self, config: Dict[str, Any]) -> bool:
        """验证配置结构"""
        required_fields = [
            "agent_name", "agent_nickname", "agent_gender",
            "agent_role", "company_name", "base_context_prompt"
        ]

        missing_fields = []
        for field in required_fields:
            if field not in config:
                missing_fields.append(field)

        if missing_fields:
            print(f"⚠️ 配置缺少必要字段: {', '.join(missing_fields)}")
            return False

        return True

    def get_existing_configs(self) -> Dict[str, str]:
        """获取现有的配置文件列表"""
        existing = {}
        if self.config_dir.exists():
            for file_path in self.config_dir.glob("*.json"):
                if file_path.is_file():
                    assistant_id = file_path.stem
                    existing[assistant_id] = str(file_path)
        return existing

    def show_summary(self, results: Dict[str, Any], existing_configs: Dict[str, str]):
        """显示操作摘要"""
        print("\n" + "="*60)
        print("📊 操作摘要")
        print("="*60)

        print(f"总配置数: {results['total']}")
        print(f"新创建: {results['created']}")
        print(f"更新: {results['updated']}")
        print(f"跳过: {results['skipped']}")
        print(f"错误: {results['errors']}")

        print(f"\n现有配置文件: {len(existing_configs)} 个")

        if results['details']:
            print("\n📝 详细操作:")
            for detail in results['details']:
                status_emoji = "✅" if detail.get('status') == 'success' else "❌"
                print(f"  {status_emoji} {detail['action']}: {detail['assistant_id']}")
                if detail.get('error'):
                    print(f"    错误: {detail['error']}")

    def run(self, input_file: str, backup: bool = True, dry_run: bool = False,
            force: bool = False) -> bool:
        """执行同步操作"""
        print("🚀 开始人设配置同步")
        print(f"输入文件: {input_file}")
        print(f"配置目录: {self.config_dir}")
        print(f"干运行模式: {'是' if dry_run else '否'}")

        # 1. 加载配置数据
        data = self.load_config_from_file(input_file)
        if not data:
            return False

        # 2. 解析配置
        configs = self.parse_configs_from_data(data)
        if not configs:
            return False

        # 3. 获取现有配置
        existing_configs = self.get_existing_configs()

        # 4. 创建备份（如果需要）
        backup_path = ""
        if backup and not dry_run:
            print("\n💾 创建备份...")
            backup_path = self.create_backup()

        # 5. 同步配置
        print("\n🔄 同步配置...")
        results = self.sync_configs(configs, dry_run=dry_run)

        # 6. 清理不在async_config中的配置文件
        print("\n🧹 清理未使用的配置文件...")
        valid_assistant_ids = list(configs.keys())
        cleanup_results = self.cleanup_unused_configs(valid_assistant_ids, dry_run=dry_run)

        # 7. 显示摘要
        self.show_summary(results, existing_configs)

        # 显示清理摘要
        if cleanup_results["deleted"] > 0 or cleanup_results["errors"] > 0:
            print("\n" + "="*60)
            print("🧹 清理摘要")
            print("="*60)
            print(f"现有配置文件: {cleanup_results['total_existing']} 个")
            print(f"保留: {cleanup_results['kept']} 个")
            print(f"删除: {cleanup_results['deleted']} 个")
            if cleanup_results['errors'] > 0:
                print(f"错误: {cleanup_results['errors']} 个")

        if backup_path:
            print(f"\n📁 备份位置: {backup_path}")

        # 返回结果
        total_errors = results['errors'] + cleanup_results['errors']
        success = total_errors == 0
        if success:
            print("\n🎉 同步完成！")
        else:
            print(f"\n⚠️ 同步完成，但有 {total_errors} 个错误")

        return success


def create_example_config(output_file: str):
    """创建示例配置文件"""
    example_data = {
        "action": "get_all",
        "assistant_id": None,
        "result": {
            "success": True,
            "action": "get_all",
            "configs": {
                "12e7997e-9fba-41b1-a531-03bb36be5fcc": {
                    "agent_name": "十五",
                    "agent_nickname": "C哥",
                    "agent_gender": "男",
                    "agent_birthday": "1998-1-1",
                    "agent_address": "余杭区",
                    "agent_role": "环目科技创始合伙人",
                    "agent_personality": "好奇",
                    "extra_infomation": "从前在加拿大皇后大学获得人工智能与金融管理硕士学位",
                    "agent_goal": "预约通电话",
                    "agent_side_goal": "邀约客户到公司了解、收集客户反馈、和客户交朋友直到变成非常亲密的好朋友",
                    "company_name": "杭州环目科技",
                    "service_time": "周一至周日 9:00-20:00",
                    "company_address": "杭州市余杭区梦想小镇创业集市7幢106",
                    "industry_knowledge": "人工智能和智能客服行业，你会稍微严谨一些，同时你会很好奇的发问引导客户的继续交流",
                    "service_price": "特色优势：能够直接代替人类高情商高智商使用公域（例如抖音快手小红书视频号）平台，以及私域平台（主要是微信）的人工智能。整体链路是通过AI接管公司与平台，模拟人的使用行为完成公域获客，私域销售，客情维护，生态经营。同时根据不同的行业特性，可以直接代替人类进行邀约客户到访/预约上门拜访/预约通话/引导客户通过微信链接直接下单商品等营销和销售行为，\n提供的产品与价格：\n\n公域获客和私域销售根据客户体谅以及需求深度价格几千到几万元不等。",
                    "base_context_prompt": " **名字**: {agent_name}\n- **你希望别人称呼你**: {agent_nickname}\n- **性别**: {agent_gender}\n- **出生日期**: {agent_birthday}\n- **你的家庭住址**: {agent_address}\n- **你的身份**: {agent_role}\n- **你的性格**: {agent_personality}\n- **背景故事**: {extra_infomation}\n- **你的核心目标**: {agent_goal}\n- **你的次要目标**: {agent_side_goal}\n\n- **你的公司名称**: {company_name}\n-你的行业知识**: {industry_knowledge}\n- **公司的营业时间**: {service_time}\n- **公司地址**: {company_address}\n- **你的产品价格和表单**: {service_price}",
                    "model_provider": "openrouter",
                    "model_name": "deepseek/deepseek-chat-v3.1",
                    "vision_model": "z-ai/glm-4.5v",
                    "voice_id": "qianyu_test",
                    "tts_emotion": "disgusted"
                }
            },
            "count": 1,
            "message": "成功获取 1 个助手配置"
        }
    }

    output_path = Path(output_file)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(example_data, f, ensure_ascii=False, indent=2)

    print(f"✅ 示例配置文件已创建: {output_file}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="自动配置同步工具")

    # 创建子命令解析器
    subparsers = parser.add_subparsers(dest='command', help='可用命令')

    # 同步命令
    sync_parser = subparsers.add_parser('sync', help='同步配置文件')
    sync_parser.add_argument("--input", "-i", required=True,
                            help="输入的JSON配置文件路径")
    sync_parser.add_argument("--backup", "-b", action="store_true", default=True,
                            help="是否创建备份（默认开启）")
    sync_parser.add_argument("--no-backup", action="store_true",
                            help="不创建备份")
    sync_parser.add_argument("--dry-run", "-d", action="store_true",
                            help="干运行模式，只显示将要执行的操作，不实际写入文件")
    sync_parser.add_argument("--force", "-f", action="store_true",
                            help="强制覆盖现有配置")

    # 创建示例命令
    example_parser = subparsers.add_parser('create-example', help='创建示例配置文件')
    example_parser.add_argument("output_file",
                               help="输出文件名")

    args = parser.parse_args()

    # 处理创建示例命令
    if args.command == 'create-example':
        create_example_config(args.output_file)
        return

    # 处理同步命令
    if args.command == 'sync':
        if not args.input:
            print("❌ 请指定输入文件路径")
            return

        # 初始化同步工具
        syncer = PersonaConfigSync()

        # 执行同步
        backup = args.backup and not args.no_backup
        success = syncer.run(
            input_file=args.input,
            backup=backup,
            dry_run=args.dry_run,
            force=args.force
        )

        sys.exit(0 if success else 1)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()