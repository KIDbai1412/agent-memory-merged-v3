#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能体记忆管理器 v3.2
Agent Memory Manager

支持双层记忆架构：
- 总体记忆（全局）：跨项目的通用知识、偏好、技能
- 项目记忆（局部）：项目特定的上下文、决策、事件

特性：
- 双重存储（Markdown + JSON）
- 自动编码检测记忆类型和层级
- 遗忘曲线管理
- 多维检索
- 人类可读的目录结构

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
import re
import math
import uuid
import shutil
import logging
import argparse
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, field, asdict
from enum import Enum
from collections import defaultdict

# ============================================
# 日志配置
# ============================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ============================================
# 枚举定义
# ============================================
class MemoryScope(Enum):
    """记忆层级"""
    GLOBAL = "global"       # 总体记忆
    PROJECT = "project"     # 项目记忆


class MemoryType(Enum):
    """记忆类型"""
    # 总体记忆类型
    PREFERENCE = "preference"   # 偏好
    PATTERN = "pattern"         # 模式
    KNOWLEDGE = "knowledge"     # 知识
    PROCEDURAL = "procedural"   # 程序
    # 项目记忆类型
    DECISION = "decision"       # 决策
    EPISODIC = "episodic"       # 情景
    CONFIG = "config"           # 配置
    MILESTONE = "milestone"     # 里程碑


class RecallMethod(Enum):
    """检索方法"""
    KEYWORD = "keyword"
    TIMELINE = "timeline"
    CATEGORY = "category"
    ASSOCIATION = "association"


# ============================================
# 数据类定义
# ============================================
@dataclass
class MemoryMetrics:
    """记忆指标"""
    strength: float = 5.0
    importance: int = 5
    access_count: int = 0
    last_accessed: str = ""
    consolidation_count: int = 0
    half_life_days: float = 7.0
    created_strength: float = 5.0
    easiness_factor: float = 2.5
    next_review: str = ""

    def __post_init__(self):
        if not self.last_accessed:
            self.last_accessed = datetime.now().isoformat()
        if not self.next_review:
            self.next_review = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")


@dataclass
class Memory:
    """记忆基类"""
    id: str
    scope: MemoryScope           # 新增：记忆层级
    memory_type: MemoryType
    content: Dict[str, Any]
    metadata: Dict[str, Any]
    metrics: MemoryMetrics
    associations: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        result = {
            "id": self.id,
            "scope": self.scope.value,
            "type": self.memory_type.value,
            "content": self.content,
            "metadata": self.metadata,
            "memory_metrics": asdict(self.metrics),
            "associations": self.associations
        }
        if self.memory_type == MemoryType.EPISODIC:
            result["temporal"] = self.content.get("_temporal", {})
            result["spatial"] = self.content.get("_spatial", {})
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Memory':
        """从字典创建"""
        metrics_data = data.get("memory_metrics", {})
        metrics = MemoryMetrics(
            strength=metrics_data.get("strength", 5.0),
            importance=metrics_data.get("importance", 5),
            access_count=metrics_data.get("access_count", 0),
            last_accessed=metrics_data.get("last_accessed", ""),
            consolidation_count=metrics_data.get("consolidation_count", 0),
            half_life_days=metrics_data.get("half_life_days", 7.0),
            created_strength=metrics_data.get("created_strength", 5.0),
            easiness_factor=metrics_data.get("easiness_factor", 2.5),
            next_review=metrics_data.get("next_review", "")
        )
        return cls(
            id=data["id"],
            scope=MemoryScope(data.get("scope", "project")),
            memory_type=MemoryType(data["type"]),
            content=data["content"],
            metadata=data.get("metadata", {}),
            metrics=metrics,
            associations=data.get("associations", {"tags": [], "keywords": []})
        )


# ============================================
# 层级检测器
# ============================================
class ScopeDetector:
    """记忆层级自动检测器"""

    # 总体记忆标记词
    GLOBAL_MARKERS = [
        "我喜欢", "我偏好", "习惯", "一般用", "通常", "总是",
        "标准", "最佳实践", "通用", "一般", "常用"
    ]

    # 项目记忆标记词
    PROJECT_MARKERS = [
        "今天", "昨天", "这个项目", "本项目", "当前项目",
        "修复了", "完成了", "决定使用", "选择了", "我们的"
    ]

    # 类型默认层级
    TYPE_DEFAULT_SCOPE = {
        MemoryType.PREFERENCE: MemoryScope.GLOBAL,
        MemoryType.PATTERN: MemoryScope.GLOBAL,
        MemoryType.KNOWLEDGE: MemoryScope.GLOBAL,
        MemoryType.PROCEDURAL: MemoryScope.GLOBAL,
        MemoryType.DECISION: MemoryScope.PROJECT,
        MemoryType.EPISODIC: MemoryScope.PROJECT,
        MemoryType.CONFIG: MemoryScope.PROJECT,
        MemoryType.MILESTONE: MemoryScope.PROJECT,
    }

    @classmethod
    def detect(cls, content: str, memory_type: Optional[MemoryType] = None) -> MemoryScope:
        """
        检测记忆层级

        参数:
            content: 记忆内容
            memory_type: 已检测的记忆类型

        返回:
            检测到的层级
        """
        # 计算标记词得分
        global_score = sum(1 for marker in cls.GLOBAL_MARKERS if marker in content)
        project_score = sum(1 for marker in cls.PROJECT_MARKERS if marker in content)

        # 如果有明显差异，返回得分高的
        if global_score > project_score:
            return MemoryScope.GLOBAL
        elif project_score > global_score:
            return MemoryScope.PROJECT

        # 如果没有明显差异，根据类型判断
        if memory_type:
            return cls.TYPE_DEFAULT_SCOPE.get(memory_type, MemoryScope.PROJECT)

        # 默认返回项目记忆
        return MemoryScope.PROJECT


# ============================================
# 自动编码器
# ============================================
class MemoryEncoder:
    """记忆自动编码器"""

    # 类型检测关键词
    TYPE_MARKERS = {
        MemoryType.EPISODIC: ["修复", "解决", "完成", "实现", "发现", "遇到",
                             "今天", "昨天", "上周", "刚刚"],
        MemoryType.PROCEDURAL: ["步骤", "流程", "方法", "过程", "先", "然后",
                               "最后", "第一步", "第二步"],
        MemoryType.PREFERENCE: ["喜欢", "偏好", "习惯", "倾向", "更喜欢", "一般用"],
        MemoryType.DECISION: ["决定", "选择", "采用", "因为", "原因是", "考虑到"],
        MemoryType.PATTERN: ["经验", "发现...效果", "通常", "规律"],
        MemoryType.CONFIG: ["配置", "设置", "地址", "URL", "API", "端口"],
        MemoryType.KNOWLEDGE: ["是", "定义", "表示", "称为", "叫做", "概念"],
    }

    # 重要性标记
    IMPORTANCE_MARKERS = {
        "high": {"markers": ["重要", "关键", "必须", "记住", "切记", "核心"], "importance": 9},
        "medium": {"markers": ["注意", "需要", "建议", "推荐", "最好"], "importance": 6},
        "low": {"markers": ["顺便", "可能", "也许", "大概"], "importance": 3}
    }

    STOPWORDS = {"这是", "一个", "这个", "那个", "可以", "就是", "我们",
                "什么", "怎么", "这样", "如果", "但是", "因为", "所以"}

    @classmethod
    def encode(cls, content: str, scope: Optional[MemoryScope] = None,
               context: Optional[Dict] = None) -> Memory:
        """
        自动编码记忆

        参数:
            content: 记忆内容
            scope: 指定层级（可选，不指定则自动检测）
            context: 额外上下文

        返回:
            Memory对象
        """
        # 检测记忆类型
        memory_type = cls._detect_type(content)

        # 检测层级
        if scope is None:
            scope = ScopeDetector.detect(content, memory_type)

        # 检测重要性
        importance = cls._detect_importance(content)

        # 提取关键词
        keywords = cls._extract_keywords(content)

        # 生成ID
        memory_id = cls._generate_id(memory_type, scope)

        # 计算初始强度
        strength = cls._calculate_initial_strength(importance, scope)

        # 构建内容
        encoded_content = cls._build_content(memory_type, content, context)

        # 构建元数据
        metadata = {
            "created_at": datetime.now().isoformat(),
            "source": context.get("source", "conversation") if context else "conversation",
            "auto_encoded": True
        }

        # 构建关联
        associations = {
            "tags": cls._extract_tags(content),
            "keywords": keywords,
            "category_path": context.get("category_path", []) if context else []
        }

        return Memory(
            id=memory_id,
            scope=scope,
            memory_type=memory_type,
            content=encoded_content,
            metadata=metadata,
            metrics=MemoryMetrics(
                strength=strength,
                importance=importance,
                created_strength=strength
            ),
            associations=associations
        )

    @classmethod
    def _detect_type(cls, content: str) -> MemoryType:
        """检测记忆类型"""
        scores = defaultdict(int)

        for mem_type, markers in cls.TYPE_MARKERS.items():
            for marker in markers:
                if marker in content:
                    scores[mem_type] += 1

        if not scores:
            return MemoryType.KNOWLEDGE

        return max(scores, key=scores.get)

    @classmethod
    def _detect_importance(cls, content: str) -> int:
        """检测重要性"""
        for level, config in cls.IMPORTANCE_MARKERS.items():
            for marker in config["markers"]:
                if marker in content:
                    return config["importance"]
        return 5

    @classmethod
    def _extract_keywords(cls, content: str) -> List[str]:
        """提取关键词"""
        chinese = re.findall(r'[一-龥]{2,4}', content)
        english = re.findall(r'\b[A-Za-z]{3,}\b', content)
        keywords = list(set(chinese + english))
        keywords = [k for k in keywords if k not in cls.STOPWORDS]
        return keywords[:10]

    @classmethod
    def _extract_tags(cls, content: str) -> List[str]:
        """提取标签"""
        tags = re.findall(r'#(\w+)', content)
        return tags[:5]

    @classmethod
    def _generate_id(cls, memory_type: MemoryType, scope: MemoryScope) -> str:
        """生成记忆ID"""
        prefixes = {
            MemoryType.PREFERENCE: "pref",
            MemoryType.PATTERN: "pat",
            MemoryType.KNOWLEDGE: "know",
            MemoryType.PROCEDURAL: "proc",
            MemoryType.DECISION: "dec",
            MemoryType.EPISODIC: "epi",
            MemoryType.CONFIG: "cfg",
            MemoryType.MILESTONE: "ms"
        }
        prefix = prefixes.get(memory_type, "mem")
        scope_prefix = "g" if scope == MemoryScope.GLOBAL else "p"
        date_str = datetime.now().strftime("%Y%m%d")
        unique = uuid.uuid4().hex[:3].upper()
        return f"{scope_prefix}-{prefix}-{date_str}-{unique}"

    @classmethod
    def _calculate_initial_strength(cls, importance: int, scope: MemoryScope) -> float:
        """计算初始强度"""
        base = 2.0 + (importance - 1) * 0.888
        # 总体记忆初始强度略高
        if scope == MemoryScope.GLOBAL:
            base *= 1.1
        return min(10.0, base)

    @classmethod
    def _build_content(cls, memory_type: MemoryType, content: str,
                       context: Optional[Dict]) -> Dict[str, Any]:
        """构建内容"""
        if memory_type == MemoryType.EPISODIC:
            return {
                "event": content[:30] + "..." if len(content) > 30 else content,
                "description": content,
                "_temporal": {
                    "event_date": datetime.now().strftime("%Y-%m-%d"),
                    "period": cls._get_time_period()
                }
            }
        elif memory_type == MemoryType.PROCEDURAL:
            return {
                "skill": content[:20],
                "description": content,
                "steps": cls._extract_steps(content)
            }
        elif memory_type == MemoryType.PREFERENCE:
            return {"preference": content, "category": "other"}
        elif memory_type == MemoryType.DECISION:
            parts = content.split("因为", 1) if "因为" in content else [content, ""]
            return {"decision": parts[0].strip(), "rationale": parts[1].strip() if len(parts) > 1 else ""}
        elif memory_type == MemoryType.CONFIG:
            return {"config": content}
        else:
            return {"concept": content[:30], "definition": content}

    @classmethod
    def _extract_steps(cls, content: str) -> List[Dict]:
        """提取步骤"""
        steps = []
        numbered = re.findall(r'(\d+)[.、]\s*(.+)', content)
        if numbered:
            for order, action in numbered:
                steps.append({"order": int(order), "action": action.strip()})
            return steps
        return [{"order": 1, "action": content}]

    @classmethod
    def _get_time_period(cls) -> str:
        """获取时间段"""
        hour = datetime.now().hour
        if 6 <= hour < 12: return "morning"
        elif 12 <= hour < 18: return "afternoon"
        elif 18 <= hour < 22: return "evening"
        else: return "night"


# ============================================
# 双层存储管理器
# ============================================
class DualLayerStorage:
    """双层存储管理器 - 管理总体记忆和项目记忆"""

    def __init__(self, project_path: Path, global_path: Optional[Path] = None):
        """
        初始化存储

        参数:
            project_path: 项目路径
            global_path: 总体记忆路径（可选，默认~/.agent_memory）
        """
        self.project_path = project_path
        self.project_memory_path = project_path / ".memory"

        # 总体记忆路径（支持配置）
        if global_path:
            self.global_memory_path = Path(global_path)
        else:
            # 检查环境变量
            env_path = os.environ.get("AGENT_MEMORY_GLOBAL_PATH")
            if env_path:
                self.global_memory_path = Path(env_path)
            else:
                self.global_memory_path = Path.home() / ".agent_memory"

        self._ensure_directories()

    def _ensure_directories(self):
        """确保目录存在"""
        # 总体记忆目录 - 新结构
        global_dirs = [
            self.global_memory_path,
            # 人类可读记忆
            self.global_memory_path / "memories",
            self.global_memory_path / "memories" / "preferences",
            self.global_memory_path / "memories" / "patterns",
            self.global_memory_path / "memories" / "knowledge",
            self.global_memory_path / "memories" / "procedural",
            # 系统文件
            self.global_memory_path / "system",
            self.global_memory_path / "system" / "json_memories",
            self.global_memory_path / "system" / "indexes",
            self.global_memory_path / "system" / "short_term",
            # 其他
            self.global_memory_path / "archive",
            self.global_memory_path / "backups",
        ]

        # 项目记忆目录 - 新结构
        project_dirs = [
            self.project_memory_path,
            # 人类可读记忆
            self.project_memory_path / "memories",
            self.project_memory_path / "memories" / "decisions",
            self.project_memory_path / "memories" / "knowledge",
            self.project_memory_path / "memories" / "preferences",
            self.project_memory_path / "memories" / "patterns",
            self.project_memory_path / "memories" / "procedural",
            self.project_memory_path / "memories" / "episodic",
            self.project_memory_path / "memories" / "milestones",
            # 系统文件
            self.project_memory_path / "system",
            self.project_memory_path / "system" / "json_memories",
            self.project_memory_path / "system" / "indexes",
            self.project_memory_path / "system" / "short_term",
            # 其他
            self.project_memory_path / "archive",
            self.project_memory_path / "backups",
        ]

        for d in global_dirs + project_dirs:
            d.mkdir(parents=True, exist_ok=True)

    def get_storage_path(self, scope: MemoryScope) -> Path:
        """获取存储路径"""
        if scope == MemoryScope.GLOBAL:
            return self.global_memory_path
        else:
            return self.project_memory_path

    def save(self, memory: Memory) -> Tuple[str, str]:
        """保存记忆（双重存储）"""
        md_path = self._save_markdown(memory)
        json_path = self._save_json(memory)
        # 更新概述文件
        self._update_overview(memory.scope)
        return md_path, json_path

    def _save_markdown(self, memory: Memory) -> str:
        """保存Markdown格式（人类可读）"""
        base_path = self.get_storage_path(memory.scope)
        md_content = self._to_markdown(memory)

        # 根据类型确定文件路径 - 新结构使用 memories/ 目录
        type_to_dir = {
            MemoryType.PREFERENCE: "preferences",
            MemoryType.PATTERN: "patterns",
            MemoryType.KNOWLEDGE: "knowledge",
            MemoryType.PROCEDURAL: "procedural",
            MemoryType.DECISION: "decisions",
            MemoryType.EPISODIC: "episodic",
            MemoryType.CONFIG: "config",
            MemoryType.MILESTONE: "milestones"
        }

        dir_name = type_to_dir.get(memory.memory_type, "knowledge")
        # 新结构: memories/{type}/{id}.md
        file_path = base_path / "memories" / dir_name / f"{memory.id}.md"

        file_path.parent.mkdir(parents=True, exist_ok=True)

        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(md_content)

        return str(file_path)

    def _save_json(self, memory: Memory) -> str:
        """保存JSON格式（系统使用）"""
        base_path = self.get_storage_path(memory.scope)
        # 新结构: system/json_memories/{id}.json
        file_path = base_path / "system" / "json_memories" / f"{memory.id}.json"

        file_path.parent.mkdir(parents=True, exist_ok=True)

        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(memory.to_dict(), f, ensure_ascii=False, indent=2)

        return str(file_path)

    def _to_markdown(self, memory: Memory) -> str:
        """转换为Markdown"""
        lines = [
            f"### [{memory.id}] {self._get_title(memory)}",
            f"- **层级**: {memory.scope.value}",
            f"- **类型**: {memory.memory_type.value}",
            f"- **创建时间**: {memory.metadata.get('created_at', '')}",
            f"- **重要性**: {memory.metrics.importance}",
            f"- **强度**: {memory.metrics.strength:.1f}",
            f"- **标签**: {', '.join(memory.associations.get('tags', []))}",
            "",
            self._format_content(memory),
            ""
        ]
        return "\n".join(lines)

    def _get_title(self, memory: Memory) -> str:
        """获取标题"""
        content = memory.content
        for field in ["preference", "pattern", "decision", "event", "config", "concept"]:
            if field in content:
                return str(content[field])[:40]
        return "记忆"

    def _format_content(self, memory: Memory) -> str:
        """格式化内容"""
        content = memory.content
        lines = []

        for key, value in content.items():
            if key.startswith("_"):
                continue
            if isinstance(value, str):
                lines.append(f"**{key}**: {value}")
            elif isinstance(value, list) and value and isinstance(value[0], dict):
                lines.append(f"**{key}**:")
                for item in value:
                    if "order" in item and "action" in item:
                        lines.append(f"  {item['order']}. {item['action']}")
            elif isinstance(value, list):
                lines.append(f"**{key}**: {', '.join(map(str, value))}")

        return "\n".join(lines)

    def _update_overview(self, scope: MemoryScope) -> None:
        """更新记忆概述文件"""
        base_path = self.get_storage_path(scope)
        memories_path = base_path / "memories"

        if not memories_path.exists():
            return

        # 收集所有记忆信息
        memories_by_type = {
            "decisions": [],
            "knowledge": [],
            "preferences": [],
            "patterns": [],
            "procedural": [],
            "episodic": [],
            "milestones": []
        }

        total_count = 0
        for type_name in memories_by_type.keys():
            type_dir = memories_path / type_name
            if type_dir.exists():
                for md_file in type_dir.glob("*.md"):
                    if md_file.name == "README.md":
                        continue
                    # 从文件名提取ID
                    memory_id = md_file.stem
                    # 尝试读取标题
                    title = self._extract_title_from_md(md_file)
                    memories_by_type[type_name].append({
                        "id": memory_id,
                        "title": title
                    })
                    total_count += 1

        # 生成概述内容
        now = datetime.now().strftime("%Y-%m-%d")
        lines = [
            "# 📚 项目记忆概述",
            "",
            f"> 最后更新：{now}",
            "",
            "## 统计",
            "",
            f"- **总记忆数**：{total_count} 条",
            "",
            "---",
            "",
            "## 记忆列表",
            ""
        ]

        # 添加各类记忆
        type_names = {
            "decisions": "决策记录",
            "knowledge": "知识记忆",
            "preferences": "偏好设置",
            "patterns": "成功模式",
            "procedural": "流程技能",
            "episodic": "情景事件",
            "milestones": "里程碑"
        }

        for type_name, display_name in type_names.items():
            memories = memories_by_type[type_name]
            if memories:
                lines.append(f"### {display_name} ({type_name}/)")
                for mem in memories:
                    lines.append(f"- `{mem['id']}` - {mem['title']}")
                lines.append("")

        # 添加快速导航
        lines.extend([
            "---",
            "",
            "## 快速导航",
            "",
            "| 目录 | 说明 | 数量 |",
            "|------|------|------|"
        ])

        for type_name, display_name in type_names.items():
            count = len(memories_by_type[type_name])
            lines.append(f"| [{type_name}/]({type_name}/) | {display_name} | {count} |")

        lines.extend([
            "",
            "---",
            "",
            "*此文件由记忆系统自动维护，请勿手动编辑*"
        ])

        # 写入文件
        overview_path = memories_path / "OVERVIEW.md"
        with open(overview_path, 'w', encoding='utf-8') as f:
            f.write("\n".join(lines))

    def _extract_title_from_md(self, md_path: Path) -> str:
        """从Markdown文件提取标题"""
        try:
            with open(md_path, 'r', encoding='utf-8') as f:
                content = f.read()
            # 查找第一个 ### 标题
            for line in content.split('\n'):
                if line.startswith('### '):
                    # 提取标题，去掉ID部分
                    title = line[4:].strip()
                    if ']' in title and '[' in title:
                        # 格式: [id] title
                        parts = title.split(']', 1)
                        if len(parts) > 1:
                            return parts[1].strip()
                    return title
            return md_path.stem
        except Exception:
            return md_path.stem

    def load_json(self, memory_id: str, scope: MemoryScope) -> Optional[Dict]:
        """加载JSON记忆"""
        base_path = self.get_storage_path(scope)
        # 新结构: system/json_memories/{id}.json
        file_path = base_path / "system" / "json_memories" / f"{memory_id}.json"

        # 兼容旧结构
        if not file_path.exists():
            file_path = base_path / "json_memories" / f"{memory_id}.json"

        if not file_path.exists():
            return None

        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def load_all_json(self, scope: MemoryScope) -> List[Dict]:
        """加载指定层级的所有JSON记忆"""
        base_path = self.get_storage_path(scope)

        # 新结构路径
        json_dir = base_path / "system" / "json_memories"
        # 兼容旧结构
        old_json_dir = base_path / "json_memories"

        memories = []

        # 优先使用新结构
        if json_dir.exists():
            for file_path in json_dir.glob("*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        memories.append(json.load(f))
                except Exception as e:
                    logger.warning(f"加载记忆失败 {file_path}: {e}")

        # 兼容旧结构
        if old_json_dir.exists() and not memories:
            for file_path in old_json_dir.glob("*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        memories.append(json.load(f))
                except Exception as e:
                    logger.warning(f"加载记忆失败 {file_path}: {e}")

        return memories

    def load_all_scopes(self) -> Tuple[List[Dict], List[Dict]]:
        """加载所有层级的记忆"""
        global_memories = self.load_all_json(MemoryScope.GLOBAL)
        project_memories = self.load_all_json(MemoryScope.PROJECT)
        return global_memories, project_memories


# ============================================
# 遗忘曲线计算器
# ============================================
class ForgettingCurve:
    """遗忘曲线计算器"""

    @staticmethod
    def calculate_retention(days: float, strength: float, importance: int,
                           access_count: int, consolidation_count: int,
                           scope: MemoryScope = MemoryScope.PROJECT) -> float:
        """计算记忆保留率"""
        # 基础衰减
        coefficient = 0.5
        base_retention = strength * math.pow(1 + coefficient * max(0, days), -1)
        retention = base_retention / 10.0

        # 加成因子
        access_bonus = 1.0 + min(0.02 * access_count, 0.5)
        consolidation_bonus = 1.0 + min(0.1 * consolidation_count, 1.0)
        importance_bonus = 0.8 + (importance / 50.0)

        # 层级因子（总体记忆衰减更慢）
        scope_bonus = 1.1 if scope == MemoryScope.GLOBAL else 1.0

        retention = retention * access_bonus * consolidation_bonus * importance_bonus * scope_bonus
        return max(0.0, min(1.0, retention))


# ============================================
# 记忆管理器主类
# ============================================
class MemoryManager:
    """记忆管理器主类 - 支持双层记忆"""

    def __init__(self, project_path: str, global_path: Optional[str] = None,
                 config: Optional[Dict] = None):
        """
        初始化记忆管理器

        参数:
            project_path: 项目路径
            global_path: 总体记忆路径（可选）
            config: 配置字典
        """
        self.project_path = Path(project_path)

        # 加载配置
        self.config = config or self._load_config()

        # 总体记忆路径（可配置）
        if global_path:
            self.global_path = Path(global_path)
        elif self.config:
            config_global = self.config.get("architecture", {}).get("global", {}).get("path", {})
            if config_global.get("override"):
                self.global_path = Path(config_global["override"])
            else:
                self.global_path = None  # 使用默认
        else:
            self.global_path = None

        # 初始化存储
        self.storage = DualLayerStorage(self.project_path, self.global_path)

        # 缓存
        self._global_cache: Dict[str, Memory] = {}
        self._project_cache: Dict[str, Memory] = {}
        self._initialized = False

    def _load_config(self) -> Dict:
        """加载配置"""
        # 先检查项目配置 - 新结构
        project_config = self.project_path / ".memory" / "system" / "config.yaml"
        if project_config.exists():
            with open(project_config, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)

        # 兼容旧结构
        old_project_config = self.project_path / ".memory" / "config.yaml"
        if old_project_config.exists():
            with open(old_project_config, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)

        # 再检查全局配置 - 新结构
        global_config = Path.home() / ".agent_memory" / "system" / "config.yaml"
        if global_config.exists():
            with open(global_config, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)

        # 兼容旧结构
        old_global_config = Path.home() / ".agent_memory" / "config.yaml"
        if old_global_config.exists():
            with open(old_global_config, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)

        return {}

    def initialize(self) -> bool:
        """初始化记忆系统"""
        if self._initialized:
            return True

        # 加载所有记忆
        global_memories, project_memories = self.storage.load_all_scopes()

        for mem_data in global_memories:
            memory = Memory.from_dict(mem_data)
            self._global_cache[memory.id] = memory

        for mem_data in project_memories:
            memory = Memory.from_dict(mem_data)
            self._project_cache[memory.id] = memory

        self._initialized = True
        logger.info(f"记忆系统初始化完成")
        logger.info(f"  总体记忆: {len(self._global_cache)} 条")
        logger.info(f"  项目记忆: {len(self._project_cache)} 条")
        return True

    def config_global_path(self, path: str) -> None:
        """
        配置总体记忆路径

        参数:
            path: 新的总体记忆路径
        """
        self.global_path = Path(path)
        self.storage = DualLayerStorage(self.project_path, self.global_path)

        # 保存配置到新路径
        config_path = self.project_path / ".memory" / "system" / "config.yaml"
        # 兼容旧结构
        if not config_path.exists():
            old_config_path = self.project_path / ".memory" / "config.yaml"
            if old_config_path.exists():
                with open(old_config_path, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f) or {}
            else:
                config = {"memory_system": {"version": "3.2.0"}}
        else:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f) or {}

        if "architecture" not in config:
            config["architecture"] = {"global": {"path": {}}}
        if "global" not in config["architecture"]:
            config["architecture"]["global"] = {"path": {}}
        if "path" not in config["architecture"]["global"]:
            config["architecture"]["global"]["path"] = {}

        config["architecture"]["global"]["path"]["override"] = path

        config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, allow_unicode=True, default_flow_style=False)

        logger.info(f"总体记忆路径已配置: {path}")

    def save(self, content: str, scope: Optional[MemoryScope] = None,
             context: Optional[Dict] = None) -> Memory:
        """
        保存记忆

        参数:
            content: 记忆内容
            scope: 指定层级（可选，自动检测）
            context: 额外上下文

        返回:
            Memory对象
        """
        # 自动编码
        memory = MemoryEncoder.encode(content, scope, context)

        # 保存
        self.storage.save(memory)

        # 更新缓存
        if memory.scope == MemoryScope.GLOBAL:
            self._global_cache[memory.id] = memory
        else:
            self._project_cache[memory.id] = memory

        logger.info(f"保存记忆: {memory.id} ({memory.scope.value}/{memory.memory_type.value})")
        return memory

    def add_preference(self, preference: str) -> Memory:
        """添加偏好（保存到总体记忆）"""
        return self.save(preference, MemoryScope.GLOBAL)

    def add_decision(self, decision: str, rationale: str = "") -> Memory:
        """添加决策（保存到项目记忆）"""
        content = f"{decision}"
        if rationale:
            content += f" 因为 {rationale}"
        return self.save(content, MemoryScope.PROJECT)

    def add_pattern(self, pattern: str) -> Memory:
        """添加模式（保存到总体记忆）"""
        return self.save(pattern, MemoryScope.GLOBAL)

    def recall(self, query: str, scope: MemoryScope = None,
               method: RecallMethod = RecallMethod.KEYWORD,
               limit: int = 10) -> List[Memory]:
        """
        检索记忆

        参数:
            query: 查询内容
            scope: 搜索范围（None表示搜索所有）
            method: 检索方法
            limit: 结果数量限制

        返回:
            匹配的记忆列表
        """
        if not self._initialized:
            self.initialize()

        results = []

        # 确定搜索范围
        search_scopes = []
        if scope is None or scope == MemoryScope.PROJECT:
            search_scopes.append((MemoryScope.PROJECT, self._project_cache))
        if scope is None or scope == MemoryScope.GLOBAL:
            search_scopes.append((MemoryScope.GLOBAL, self._global_cache))

        # 简单关键词匹配
        query_lower = query.lower()

        for search_scope, cache in search_scopes:
            for memory in cache.values():
                score = self._calculate_match_score(memory, query_lower)
                if score > 0:
                    results.append((memory, score))

        # 排序
        results.sort(key=lambda x: x[1], reverse=True)

        # 更新访问计数
        for memory, _ in results[:limit]:
            memory.metrics.access_count += 1
            memory.metrics.last_accessed = datetime.now().isoformat()

        return [m for m, _ in results[:limit]]

    def _calculate_match_score(self, memory: Memory, query: str) -> float:
        """计算匹配分数"""
        score = 0.0

        # 关键词匹配
        keywords = memory.associations.get("keywords", [])
        for keyword in keywords:
            if query in keyword.lower() or keyword.lower() in query:
                score += 1.0

        # 内容匹配
        content = memory.content
        for value in content.values():
            if isinstance(value, str) and query in value.lower():
                score += 0.5

        # 强度加成
        score *= (1 + memory.metrics.strength / 20)

        return score

    def sync_global_to_project(self) -> int:
        """同步总体记忆到项目"""
        if not self._initialized:
            self.initialize()

        sync_types = ["preference", "pattern", "procedural"]
        synced = 0

        for memory in self._global_cache.values():
            if memory.memory_type.value in sync_types:
                # 创建项目副本
                project_copy = Memory(
                    id=f"p-{memory.id[2:]}",  # 替换前缀
                    scope=MemoryScope.PROJECT,
                    memory_type=memory.memory_type,
                    content=memory.content.copy(),
                    metadata={**memory.metadata, "synced_from": memory.id},
                    metrics=MemoryMetrics(**asdict(memory.metrics)),
                    associations=memory.associations.copy()
                )

                if project_copy.id not in self._project_cache:
                    self.storage.save(project_copy)
                    self._project_cache[project_copy.id] = project_copy
                    synced += 1

        logger.info(f"同步了 {synced} 条总体记忆到项目")
        return synced

    def consolidate(self, scope: MemoryScope = None) -> int:
        """巩固记忆"""
        if not self._initialized:
            self.initialize()

        consolidated = 0

        caches = []
        if scope is None or scope == MemoryScope.PROJECT:
            caches.append(self._project_cache)
        if scope is None or scope == MemoryScope.GLOBAL:
            caches.append(self._global_cache)

        for cache in caches:
            for memory in cache.values():
                memory.metrics.strength = min(10.0, memory.metrics.strength * 1.2)
                memory.metrics.half_life_days *= 1.5
                memory.metrics.consolidation_count += 1
                self.storage.save(memory)
                consolidated += 1

        logger.info(f"巩固了 {consolidated} 条记忆")
        return consolidated

    def forget(self, scope: MemoryScope = None, dry_run: bool = True,
               threshold: float = 0.1) -> List[Memory]:
        """执行遗忘机制"""
        if not self._initialized:
            self.initialize()

        to_forget = []

        caches = []
        if scope is None or scope == MemoryScope.PROJECT:
            caches.append((MemoryScope.PROJECT, self._project_cache))
        if scope is None or scope == MemoryScope.GLOBAL:
            caches.append((MemoryScope.GLOBAL, self._global_cache))

        for cache_scope, cache in caches:
            for memory in list(cache.values()):
                days = 0
                if memory.metrics.last_accessed:
                    try:
                        last = datetime.fromisoformat(memory.metrics.last_accessed.replace('Z', '+00:00'))
                        days = (datetime.now() - last.replace(tzinfo=None)).days
                    except:
                        pass

                retention = ForgettingCurve.calculate_retention(
                    days, memory.metrics.strength, memory.metrics.importance,
                    memory.metrics.access_count, memory.metrics.consolidation_count,
                    cache_scope
                )

                if retention < threshold:
                    to_forget.append(memory)

        if not dry_run:
            for memory in to_forget:
                # 归档
                base_path = self.storage.get_storage_path(memory.scope)
                archive_path = base_path / "archive"
                archive_path.mkdir(exist_ok=True)

                # 新结构路径
                json_src = base_path / "system" / "json_memories" / f"{memory.id}.json"
                # 兼容旧结构
                if not json_src.exists():
                    json_src = base_path / "json_memories" / f"{memory.id}.json"

                if json_src.exists():
                    shutil.move(str(json_src), str(archive_path / f"{memory.id}.json"))

                # 归档Markdown文件
                md_src = base_path / "memories" / f"{memory.id}.md"
                if md_src.exists():
                    shutil.move(str(md_src), str(archive_path / f"{memory.id}.md"))

                if memory.scope == MemoryScope.GLOBAL:
                    del self._global_cache[memory.id]
                else:
                    del self._project_cache[memory.id]

            logger.info(f"遗忘了 {len(to_forget)} 条记忆")

        return to_forget

    def get_status(self, scope: MemoryScope = None) -> Dict:
        """获取状态"""
        if not self._initialized:
            self.initialize()

        result = {
            "global_path": str(self.storage.global_memory_path),
            "project_path": str(self.storage.project_memory_path),
            "global": {},
            "project": {}
        }

        # 总体记忆统计
        global_type_counts = defaultdict(int)
        global_strength = 0
        for memory in self._global_cache.values():
            global_type_counts[memory.memory_type.value] += 1
            global_strength += memory.metrics.strength

        result["global"] = {
            "total": len(self._global_cache),
            "type_distribution": dict(global_type_counts),
            "average_strength": round(global_strength / len(self._global_cache), 2) if self._global_cache else 0
        }

        # 项目记忆统计
        project_type_counts = defaultdict(int)
        project_strength = 0
        for memory in self._project_cache.values():
            project_type_counts[memory.memory_type.value] += 1
            project_strength += memory.metrics.strength

        result["project"] = {
            "total": len(self._project_cache),
            "type_distribution": dict(project_type_counts),
            "average_strength": round(project_strength / len(self._project_cache), 2) if self._project_cache else 0
        }

        return result

    def export_memories(self, output_path: str, scope: MemoryScope = None) -> str:
        """导出记忆"""
        if not self._initialized:
            self.initialize()

        memories = []

        if scope is None or scope == MemoryScope.GLOBAL:
            memories.extend([m.to_dict() for m in self._global_cache.values()])
        if scope is None or scope == MemoryScope.PROJECT:
            memories.extend([m.to_dict() for m in self._project_cache.values()])

        export_data = {
            "exported_at": datetime.now().isoformat(),
            "project": self.project_path.name,
            "total_memories": len(memories),
            "memories": memories
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, ensure_ascii=False, indent=2)

        logger.info(f"导出 {len(memories)} 条记忆到 {output_path}")
        return output_path


# ============================================
# 命令行入口
# ============================================
def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description="智能体记忆管理器 v3.1")
    parser.add_argument("--project", "-p", default=".", help="项目路径")
    parser.add_argument("--global-path", "-g", help="总体记忆路径")
    parser.add_argument("--init", action="store_true", help="初始化记忆系统")
    parser.add_argument("--config-global", metavar="PATH", help="配置总体记忆路径")
    parser.add_argument("--save", "-s", type=str, help="保存记忆")
    parser.add_argument("--scope", choices=["global", "project"], help="指定层级")
    parser.add_argument("--add-preference", type=str, help="添加偏好")
    parser.add_argument("--add-decision", nargs=2, metavar=("DECISION", "RATIONALE"), help="添加决策")
    parser.add_argument("--add-pattern", type=str, help="添加模式")
    parser.add_argument("--recall", "-r", type=str, help="检索记忆")
    parser.add_argument("--sync", action="store_true", help="同步总体记忆到项目")
    parser.add_argument("--consolidate", "-c", action="store_true", help="巩固记忆")
    parser.add_argument("--forget", "-f", action="store_true", help="执行遗忘")
    parser.add_argument("--dry-run", action="store_true", help="仅预览")
    parser.add_argument("--status", action="store_true", help="查看状态")
    parser.add_argument("--export", "-e", type=str, help="导出记忆")

    args = parser.parse_args()

    # 解析scope
    scope = MemoryScope(args.scope) if args.scope else None

    manager = MemoryManager(args.project, args.global_path)

    if args.init:
        manager.initialize()
        print("✅ 记忆系统初始化完成")
        print(f"   总体记忆路径: {manager.storage.global_memory_path}")
        print(f"   项目记忆路径: {manager.storage.project_memory_path}")

    if args.config_global:
        manager.config_global_path(args.config_global)
        print(f"✅ 总体记忆路径已配置: {args.config_global}")

    if args.save:
        memory = manager.save(args.save, scope)
        print(f"✅ 记忆已保存: {memory.id}")
        print(f"   层级: {memory.scope.value}")
        print(f"   类型: {memory.memory_type.value}")
        print(f"   强度: {memory.metrics.strength:.1f}")

    if args.add_preference:
        memory = manager.add_preference(args.add_preference)
        print(f"✅ 偏好已保存到总体记忆: {memory.id}")

    if args.add_decision:
        memory = manager.add_decision(args.add_decision[0], args.add_decision[1])
        print(f"✅ 决策已保存到项目记忆: {memory.id}")

    if args.add_pattern:
        memory = manager.add_pattern(args.add_pattern)
        print(f"✅ 模式已保存到总体记忆: {memory.id}")

    if args.recall:
        manager.initialize()
        results = manager.recall(args.recall, scope)
        print(f"\n📝 找到 {len(results)} 条相关记忆:\n")
        for i, mem in enumerate(results, 1):
            print(f"[{i}] {mem.id} ({mem.scope.value}/{mem.memory_type.value})")
            print(f"    强度: {mem.metrics.strength:.1f}\n")

    if args.sync:
        count = manager.sync_global_to_project()
        print(f"✅ 同步了 {count} 条总体记忆到项目")

    if args.consolidate:
        count = manager.consolidate(scope)
        print(f"✅ 巩固了 {count} 条记忆")

    if args.forget:
        to_forget = manager.forget(scope, dry_run=args.dry_run)
        action = "将遗忘" if args.dry_run else "已遗忘"
        print(f"🗑️ {action} {len(to_forget)} 条记忆")

    if args.status:
        manager.initialize()
        status = manager.get_status()
        print("\n📊 记忆系统状态\n")
        print(f"🌐 总体记忆 ({status['global_path']})")
        print(f"   总计: {status['global']['total']} 条")
        print(f"   平均强度: {status['global']['average_strength']:.2f}")
        print(f"\n📁 项目记忆 ({status['project_path']})")
        print(f"   总计: {status['project']['total']} 条")
        print(f"   平均强度: {status['project']['average_strength']:.2f}")

    if args.export:
        manager.export_memories(args.export, scope)
        print(f"✅ 记忆已导出到 {args.export}")


if __name__ == "__main__":
    main()
