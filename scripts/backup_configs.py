#!/usr/bin/env python3
"""
配置备份和恢复工具
用于在部署前后备份和恢复人设配置文件，避免重新部署时丢失配置
"""

import os
import sys
import json
import shutil
from pathlib import Path
from datetime import datetime
import argparse

# 添加项目根目录到Python路径
current_dir = Path(__file__).parent.parent
if str(current_dir) not in sys.path:
    sys.path.insert(0, str(current_dir))

from agents.persona_config.multi_assistant_config_manager import multi_assistant_config_manager


class ConfigBackupManager:
    """配置备份管理器"""

    def __init__(self, backup_dir: str = "config_backups"):
        self.backup_dir = Path(current_dir) / backup_dir
        self.config_dir = Path(current_dir) / "agents" / "persona_config" / "assistants_config"
        self.backup_dir.mkdir(exist_ok=True)

    def create_backup(self, backup_name: str = None) -> str:
        """创建配置备份"""
        if backup_name is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"backup_{timestamp}"

        backup_path = self.backup_dir / backup_name

        try:
            # 复制整个配置目录
            if self.config_dir.exists():
                shutil.copytree(self.config_dir, backup_path, dirs_exist_ok=True)
                print(f"[ConfigBackup] 备份创建成功: {backup_path}")
                return str(backup_path)
            else:
                print(f"[ConfigBackup] 配置目录不存在: {self.config_dir}")
                return ""
        except Exception as e:
            print(f"[ConfigBackup] 备份创建失败: {e}")
            return ""

    def restore_backup(self, backup_name: str) -> bool:
        """从备份恢复配置"""
        backup_path = self.backup_dir / backup_name

        try:
            if not backup_path.exists():
                print(f"[ConfigBackup] 备份不存在: {backup_path}")
                return False

            # 确保配置目录存在
            self.config_dir.mkdir(parents=True, exist_ok=True)

            # 复制备份文件到配置目录
            for item in backup_path.iterdir():
                if item.is_file() and item.suffix == '.json':
                    shutil.copy2(item, self.config_dir / item.name)
                    print(f"[ConfigBackup] 恢复文件: {item.name}")

            print(f"[ConfigBackup] 配置恢复成功从: {backup_path}")
            return True
        except Exception as e:
            print(f"[ConfigBackup] 配置恢复失败: {e}")
            return False

    def list_backups(self) -> list:
        """列出所有备份"""
        backups = []
        if self.backup_dir.exists():
            for item in self.backup_dir.iterdir():
                if item.is_dir():
                    backups.append(item.name)
        return sorted(backups, reverse=True)

    def export_configs_to_json(self, output_file: str = None) -> str:
        """将所有配置导出为单个JSON文件"""
        if output_file is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"configs_export_{timestamp}.json"

        output_path = self.backup_dir / output_file

        try:
            # 获取所有助手配置
            assistant_ids = multi_assistant_config_manager.list_assistants()
            all_configs = {}

            for aid in assistant_ids:
                config_data = multi_assistant_config_manager.get_assistant_config(aid)
                if config_data:
                    all_configs[aid] = config_data

            # 写入JSON文件
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump({
                    "export_time": datetime.now().isoformat(),
                    "total_configs": len(all_configs),
                    "configs": all_configs
                }, f, ensure_ascii=False, indent=2)

            print(f"[ConfigBackup] 配置导出成功: {output_path}")
            return str(output_path)
        except Exception as e:
            print(f"[ConfigBackup] 配置导出失败: {e}")
            return ""

    def import_configs_from_json(self, input_file: str) -> bool:
        """从JSON文件导入配置"""
        input_path = self.backup_dir / input_file

        try:
            if not input_path.exists():
                print(f"[ConfigBackup] 导入文件不存在: {input_path}")
                return False

            with open(input_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            configs = data.get("configs", {})
            imported_count = 0

            for assistant_id, config_data in configs.items():
                success = multi_assistant_config_manager.update_assistant_config(assistant_id, config_data)
                if success:
                    imported_count += 1
                    print(f"[ConfigBackup] 导入配置: {assistant_id}")
                else:
                    print(f"[ConfigBackup] 导入配置失败: {assistant_id}")

            print(f"[ConfigBackup] 配置导入完成，共导入 {imported_count}/{len(configs)} 个配置")
            return True
        except Exception as e:
            print(f"[ConfigBackup] 配置导入失败: {e}")
            return False


def main():
    """主函数 - 命令行接口"""
    parser = argparse.ArgumentParser(description="配置备份和恢复工具")
    parser.add_argument("action", choices=["backup", "restore", "list", "export", "import"],
                       help="执行的动作")
    parser.add_argument("--name", help="备份名称或文件名")
    parser.add_argument("--file", help="导入/导出的文件名")

    args = parser.parse_args()

    backup_manager = ConfigBackupManager()

    if args.action == "backup":
        name = args.name or f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        result = backup_manager.create_backup(name)
        if result:
            print(f"备份创建成功: {result}")

    elif args.action == "restore":
        if not args.name:
            print("请指定要恢复的备份名称")
            return
        success = backup_manager.restore_backup(args.name)
        if success:
            print("配置恢复成功")

    elif args.action == "list":
        backups = backup_manager.list_backups()
        if backups:
            print("可用备份:")
            for backup in backups:
                print(f"  - {backup}")
        else:
            print("没有找到备份")

    elif args.action == "export":
        filename = args.file or f"configs_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        result = backup_manager.export_configs_to_json(filename)
        if result:
            print(f"配置导出成功: {result}")

    elif args.action == "import":
        if not args.file:
            print("请指定要导入的文件名")
            return
        success = backup_manager.import_configs_from_json(args.file)
        if success:
            print("配置导入成功")


if __name__ == "__main__":
    main()