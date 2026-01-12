#!/usr/bin/env python3
"""
带配置备份的部署脚本
在部署前后自动备份和恢复人设配置，避免配置丢失
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path
from datetime import datetime

# 添加项目根目录到Python路径
current_dir = Path(__file__).parent.parent
if str(current_dir) not in sys.path:
    sys.path.insert(0, str(current_dir))

from scripts.backup_configs import ConfigBackupManager


def run_command(command: str, cwd: str = None) -> bool:
    """执行命令"""
    try:
        print(f"[Deploy] 执行命令: {command}")
        result = subprocess.run(
            command,
            shell=True,
            cwd=cwd or str(current_dir),
            capture_output=True,
            text=True
        )

        if result.stdout:
            print(f"[Deploy] 输出: {result.stdout}")
        if result.stderr:
            print(f"[Deploy] 错误: {result.stderr}")

        return result.returncode == 0
    except Exception as e:
        print(f"[Deploy] 命令执行失败: {e}")
        return False


def deploy_with_backup():
    """带配置备份的部署流程"""
    print("=" * 50)
    print("开始带配置备份的部署流程")
    print("=" * 50)

    backup_manager = ConfigBackupManager()

    # 步骤1: 创建部署前备份
    print("\n步骤1: 创建部署前配置备份...")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_name = f"pre_deploy_{timestamp}"
    backup_path = backup_manager.create_backup(backup_name)

    if not backup_path:
        print("警告: 配置备份创建失败，继续部署...")
    else:
        print(f"配置备份创建成功: {backup_name}")

    # 步骤2: 导出配置为JSON（额外保险）
    print("\n步骤2: 导出配置为JSON文件...")
    export_name = f"configs_export_{timestamp}.json"
    export_path = backup_manager.export_configs_to_json(export_name)

    if export_path:
        print(f"配置导出成功: {export_name}")

    # 步骤3: 执行部署命令
    print("\n步骤3: 执行部署...")

    # 这里需要根据你的实际部署命令进行修改
    # 例如: git push, 或其他部署命令
    deploy_commands = [
        # 示例部署命令，请根据实际情况修改
        # "git add .",
        # "git commit -m '部署更新'",
        # "git push origin main",
        "echo '模拟部署命令 - 请替换为实际部署命令'"
    ]

    deploy_success = True
    for cmd in deploy_commands:
        if not run_command(cmd):
            print(f"部署命令失败: {cmd}")
            deploy_success = False
            break

    if not deploy_success:
        print("部署失败，尝试恢复配置...")
        if backup_path:
            backup_manager.restore_backup(backup_name)
        return False

    # 步骤4: 验证部署结果
    print("\n步骤4: 验证部署结果...")

    # 这里可以添加部署验证逻辑
    # 例如: 检查服务是否正常运行

    # 步骤5: 如果需要，从备份恢复配置
    print("\n步骤5: 恢复配置...")

    # 检查配置是否还存在
    config_dir = current_dir / "agents" / "persona_config" / "assistants_config"
    if not config_dir.exists() or not any(config_dir.glob("*.json")):
        print("检测到配置丢失，尝试恢复...")

        # 优先从文件备份恢复
        if backup_path and backup_manager.restore_backup(backup_name):
            print("从文件备份恢复配置成功")
        # 如果文件备份失败，尝试从JSON导出恢复
        elif export_path and backup_manager.import_configs_from_json(export_name):
            print("从JSON导出恢复配置成功")
        else:
            print("配置恢复失败！请手动恢复配置")
            return False
    else:
        print("配置已存在，无需恢复")

    print("\n" + "=" * 50)
    print("部署完成！")
    print("=" * 50)
    print(f"备份位置: {backup_path}")
    print(f"导出文件: {export_path}")

    return True


def quick_restore(backup_name: str = None):
    """快速恢复配置"""
    backup_manager = ConfigBackupManager()

    if backup_name is None:
        # 使用最新的备份
        backups = backup_manager.list_backups()
        if not backups:
            print("没有找到备份文件")
            return False
        backup_name = backups[0]
        print(f"使用最新备份: {backup_name}")

    success = backup_manager.restore_backup(backup_name)
    if success:
        print(f"配置恢复成功从备份: {backup_name}")
    else:
        print(f"配置恢复失败从备份: {backup_name}")

    return success


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "restore":
        # 快速恢复模式
        backup_name = sys.argv[2] if len(sys.argv) > 2 else None
        quick_restore(backup_name)
    else:
        # 完整部署流程
        deploy_with_backup()