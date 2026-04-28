#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
记忆系统初始化脚本 v3.2
Memory System Initialization Script

创建记忆系统所需的目录结构和初始文件

作者：Memory System Team
版本：3.2.0
"""

import os
import sys

# 修复 Windows 控制台编码问题
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

import json
import yaml
import shutil
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict


class MemorySystemInitializer:
    """记忆系统初始化器"""

    def __init__(self, project_path: str, project_name: Optional[str] = None):
        self.project_path = Path(project_path)
        self.project_name = project_name or self.project_path.name
        self.memory_path = self.project_path / ".memory"

    def init(self, force: bool = False) -> bool:
        """
        初始化记忆系统

        参数:
            force: 是否强制重新初始化

        返回:
            是否成功
        """
        # 检查是否已存在
        if self.memory_path.exists() and not force:
            print(f"⚠️  记忆系统已存在于 {self.memory_path}")
            print("   使用 --force 参数强制重新初始化")
            return False

        # 创建目录结构
        self._create_directories()

        # 创建配置文件
        self._create_config()

        # 创建初始文件
        self._create_initial_files()

        # 创建示例记忆
        self._create_example_memories()

        # 输出结果
        self._print_success_message()

        return True

    def _create_directories(self):
        """创建目录结构"""
        print("\n📁 创建目录结构...")

        # 人类可读的记忆内容
        memories_dirs = [
            self.memory_path / "memories",                    # 人类可读记忆根目录
            self.memory_path / "memories" / "decisions",      # 决策记录
            self.memory_path / "memories" / "knowledge",      # 知识记忆
            self.memory_path / "memories" / "preferences",    # 偏好设置
            self.memory_path / "memories" / "patterns",       # 成功模式
            self.memory_path / "memories" / "procedural",     # 流程技能
            self.memory_path / "memories" / "episodic",       # 情景事件
            self.memory_path / "memories" / "milestones",     # 里程碑
        ]

        # 系统文件（智能体使用）
        system_dirs = [
            self.memory_path / "system",                      # 系统文件根目录
            self.memory_path / "system" / "json_memories",    # JSON存储
            self.memory_path / "system" / "indexes",          # 索引文件
            self.memory_path / "system" / "short_term",       # 短期记忆
        ]

        # 其他目录
        other_dirs = [
            self.memory_path / "archive",                     # 归档
            self.memory_path / "backups",                     # 备份
        ]

        all_directories = memories_dirs + system_dirs + other_dirs

        for directory in all_directories:
            directory.mkdir(parents=True, exist_ok=True)
            relative = directory.relative_to(self.project_path)
            print(f"   ✓ {relative}")

    def _create_config(self):
        """创建配置文件"""
        print("\n⚙️  创建配置文件...")

        config = {
            "memory_system": {
                "version": "3.2.0",
                "project": {
                    "name": self.project_name,
                    "description": "",
                    "created_at": datetime.now().strftime("%Y-%m-%d")
                },
                "storage": {
                    "base_path": ".memory",
                    "dual_storage": True,
                    "max_short_term": 50,
                    "max_long_term": 10000,
                    # 新的目录结构
                    "directories": {
                        "memories": "memories",      # 人类可读
                        "system": "system",          # 系统文件
                        "archive": "archive",
                        "backups": "backups"
                    }
                },
                "forgetting": {
                    "enabled": True,
                    "base_half_life": 7,
                    "min_retention": 0.1
                },
                "consolidation": {
                    "auto_on_session_end": True,
                    "strength_boost": 1.2,
                    "half_life_multiplier": 1.5
                },
                "auto_encoding": {
                    "enabled": True
                }
            }
        }

        config_path = self.memory_path / "system" / "config.yaml"
        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, allow_unicode=True, default_flow_style=False)

        print(f"   ✓ system/config.yaml")

    def _create_initial_files(self):
        """创建初始文件"""
        print("\n📄 创建初始文件...")

        system_path = self.memory_path / "system"

        # 主索引文件
        index_data = {
            "version": "3.2.0",
            "created_at": datetime.now().isoformat(),
            "total_memories": 0,
            "type_counts": {
                "short_term": 0,
                "preference": 0,
                "decision": 0,
                "pattern": 0,
                "knowledge": 0,
                "procedural": 0,
                "episodic": 0,
                "milestone": 0
            }
        }

        with open(system_path / "index.json", 'w', encoding='utf-8') as f:
            json.dump(index_data, f, ensure_ascii=False, indent=2)
        print("   ✓ system/index.json")

        # 关联索引
        associations = {
            "version": "3.2.0",
            "associations": []
        }
        with open(system_path / "associations.json", 'w', encoding='utf-8') as f:
            json.dump(associations, f, ensure_ascii=False, indent=2)
        print("   ✓ system/associations.json")

        # 遗忘追踪
        forgetting = {
            "version": "3.2.0",
            "last_cleanup": datetime.now().isoformat(),
            "forgotten_count": 0
        }
        with open(system_path / "forgetting.json", 'w', encoding='utf-8') as f:
            json.dump(forgetting, f, ensure_ascii=False, indent=2)
        print("   ✓ system/forgetting.json")

        # 索引文件
        indexes = {
            "keyword_index.json": {},
            "timeline_index.json": {},
            "category_index.json": {},
            "association_graph.json": {"nodes": {}, "edges": {}}
        }

        for filename, content in indexes.items():
            file_path = system_path / "indexes" / filename
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(content, f, ensure_ascii=False, indent=2)
        print("   ✓ system/indexes/")

        # 创建人类可读的记忆目录说明文件
        self._create_memory_readmes()

    def _create_memory_readmes(self):
        """创建记忆目录的说明文件"""
        memories_path = self.memory_path / "memories"

        readmes = {
            "decisions": "# 决策记录 (Decisions)\n\n记录项目中的重要决策及其原因。\n\n## 格式\n\n每条决策记录包含：\n- 决策内容\n- 决策原因\n- 影响范围\n- 替代方案（如有）\n",
            "knowledge": "# 知识记忆 (Knowledge)\n\n存储项目相关的知识和概念。\n\n## 格式\n\n每条知识记录包含：\n- 概念名称\n- 定义/描述\n- 相关属性\n",
            "preferences": "# 偏好设置 (Preferences)\n\n记录用户偏好和编码习惯。\n\n## 格式\n\n每条偏好记录包含：\n- 偏好内容\n- 适用场景\n",
            "patterns": "# 成功模式 (Patterns)\n\n记录在项目中验证有效的模式和最佳实践。\n\n## 格式\n\n每条模式记录包含：\n- 模式描述\n- 适用场景\n- 效果说明\n",
            "procedural": "# 流程技能 (Procedural)\n\n记录常用的开发流程和操作步骤。\n\n## 格式\n\n每条流程记录包含：\n- 流程名称\n- 详细步骤\n- 注意事项\n",
            "episodic": "# 情景记忆 (Episodic)\n\n记录项目开发过程中的重要事件和经历。\n\n## 格式\n\n每条事件记录包含：\n- 发生时间\n- 事件描述\n- 结果/影响\n",
            "milestones": "# 里程碑 (Milestones)\n\n记录项目的重要里程碑和进度节点。\n\n## 格式\n\n每条里程碑记录包含：\n- 里程碑名称\n- 目标日期\n- 完成状态\n- 相关成果\n"
        }

        for dirname, content in readmes.items():
            dir_path = memories_path / dirname
            dir_path.mkdir(exist_ok=True)
            readme_path = dir_path / "README.md"
            if not readme_path.exists():
                with open(readme_path, 'w', encoding='utf-8') as f:
                    f.write(content)

        print("   ✓ memories/ (各目录说明文件)")

    def _create_example_memories(self):
        """创建示例记忆"""
        print("\n📝 创建示例记忆...")

        now = datetime.now()
        date_str = now.strftime("%Y%m%d")

        # 示例知识记忆
        knowledge_memory = {
            "id": f"know-{date_str}-001",
            "type": "knowledge",
            "scope": "project",
            "content": {
                "concept": "记忆系统初始化",
                "definition": f"{self.project_name}项目的记忆系统已成功初始化",
                "attributes": {
                    "version": "3.2.0",
                    "features": ["双重存储", "自动编码", "遗忘曲线", "多维检索", "人类可读结构"]
                }
            },
            "metadata": {
                "created_at": now.isoformat(),
                "source": "system",
                "auto_encoded": False
            },
            "memory_metrics": {
                "strength": 8.0,
                "importance": 8,
                "access_count": 1,
                "last_accessed": now.isoformat(),
                "consolidation_count": 0,
                "half_life_days": 30,
                "created_strength": 8.0
            },
            "associations": {
                "tags": ["初始化", "系统"],
                "keywords": ["记忆系统", "初始化", self.project_name],
                "category_path": ["系统", "配置"]
            }
        }

        # 保存JSON
        json_path = self.memory_path / "system" / "json_memories" / f"know-{date_str}-001.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(knowledge_memory, f, ensure_ascii=False, indent=2)
        print("   ✓ 示例知识记忆 (JSON)")

        # 创建Markdown文件（人类可读）
        self._create_markdown_memory(knowledge_memory)

    def _create_markdown_memory(self, memory: Dict):
        """创建Markdown格式的记忆文件"""
        memories_path = self.memory_path / "memories"
        memory_type = memory.get("type", "knowledge")
        memory_id = memory.get("id", "")

        # 根据类型确定目录
        type_to_dir = {
            "decision": "decisions",
            "knowledge": "knowledge",
            "preference": "preferences",
            "pattern": "patterns",
            "procedural": "procedural",
            "episodic": "episodic",
            "milestone": "milestones"
        }

        dir_name = type_to_dir.get(memory_type, "knowledge")
        target_dir = memories_path / dir_name
        target_dir.mkdir(exist_ok=True)

        # 生成Markdown内容
        md_content = self._generate_markdown_content(memory)

        # 保存文件
        md_path = target_dir / f"{memory_id}.md"
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(md_content)

        print(f"   ✓ 示例知识记忆 (Markdown: memories/{dir_name}/)")

    def _generate_markdown_content(self, memory: Dict) -> str:
        """生成Markdown格式的记忆内容"""
        memory_id = memory.get("id", "")
        memory_type = memory.get("type", "")
        scope = memory.get("scope", "project")
        content = memory.get("content", {})
        metadata = memory.get("metadata", {})
        metrics = memory.get("memory_metrics", {})
        associations = memory.get("associations", {})

        lines = [
            f"# [{memory_id}] {content.get('concept', content.get('decision', '记忆条目'))}",
            "",
            f"**类型**: {memory_type} | **层级**: {scope}",
            f"**创建时间**: {metadata.get('created_at', '').split('T')[0]}",
            f"**重要性**: {metrics.get('importance', 5)} | **强度**: {metrics.get('strength', 5):.1f}",
            "",
            "---",
            "",
        ]

        # 根据类型添加内容
        if memory_type == "knowledge":
            lines.extend([
                "## 定义",
                content.get("definition", ""),
                "",
            ])
            if content.get("attributes"):
                lines.extend([
                    "## 属性",
                    "",
                ])
                for key, value in content.get("attributes", {}).items():
                    if isinstance(value, list):
                        lines.append(f"- **{key}**: {', '.join(value)}")
                    else:
                        lines.append(f"- **{key}**: {value}")
                lines.append("")

        elif memory_type == "decision":
            lines.extend([
                "## 决策",
                content.get("decision", ""),
                "",
                "## 原因",
                content.get("rationale", ""),
                "",
            ])

        # 标签
        if associations.get("tags"):
            lines.extend([
                "## 标签",
                ", ".join(f"`{tag}`" for tag in associations.get("tags", [])),
                ""
            ])

        return "\n".join(lines)

    def _print_success_message(self):
        """打印成功消息"""
        print("\n" + "=" * 60)
        print("✅ 记忆系统初始化完成!")
        print("=" * 60)
        print(f"\n📦 项目: {self.project_name}")
        print(f"📍 路径: {self.memory_path}")

        print(f"""
📊 目录结构:
   .memory/
   ├── 📂 memories/              # 人类可读的记忆内容
   │   ├── decisions/            # 决策记录
   │   ├── knowledge/            # 知识记忆
   │   ├── preferences/          # 偏好设置
   │   ├── patterns/             # 成功模式
   │   ├── procedural/           # 流程技能
   │   ├── episodic/             # 情景事件
   │   └── milestones/           # 里程碑
   │
   ├── 📂 system/                # 系统文件（智能体使用）
   │   ├── config.yaml           # 配置文件
   │   ├── index.json            # 主索引
   │   ├── json_memories/        # JSON存储
   │   └── indexes/              # 索引文件
   │
   ├── archive/                  # 归档
   └── backups/                  # 备份""")

        print(f"""
📚 快速开始:
   /memory save <内容>      保存记忆
   /memory recall <查询>    检索记忆
   /memory status           查看状态
   /memory consolidate      巩固记忆

💡 示例:
   /memory save API地址是 https://api.example.com
   /memory save 今天修复了登录Bug
   /memory recall 认证

📖 查看记忆:
   打开 .memory/memories/ 目录查看人类可读的记忆文件
""")


def main():
    """命令行入口"""
    import argparse

    parser = argparse.ArgumentParser(
        description="记忆系统初始化脚本 v3.2",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python init_memory.py                    # 在当前目录初始化
  python init_memory.py -p /path/to/project  # 指定项目路径
  python init_memory.py -n "我的项目"       # 指定项目名称
  python init_memory.py --force            # 强制重新初始化
        """
    )

    parser.add_argument(
        "--project", "-p",
        default=".",
        help="项目路径 (默认: 当前目录)"
    )
    parser.add_argument(
        "--name", "-n",
        help="项目名称 (默认: 目录名)"
    )
    parser.add_argument(
        "--force", "-f",
        action="store_true",
        help="强制重新初始化"
    )

    args = parser.parse_args()

    initializer = MemorySystemInitializer(args.project, args.name)
    success = initializer.init(force=args.force)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
