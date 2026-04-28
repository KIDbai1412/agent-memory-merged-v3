#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
记忆检索工具 v3.2
Memory Retrieval Tool

实现多种检索方式：
- 关键词检索（TF-IDF）
- 时间线检索
- 分类检索
- 关联检索
- 模糊检索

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
import re
import math
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
from collections import defaultdict
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================
# 枚举定义
# ============================================
class SearchMethod(Enum):
    """检索方法"""
    KEYWORD = "keyword"
    TIMELINE = "timeline"
    CATEGORY = "category"
    ASSOCIATION = "association"
    FUZZY = "fuzzy"


# ============================================
# 数据类
# ============================================
@dataclass
class SearchResult:
    """检索结果"""
    memory_id: str
    memory_type: str
    content: Dict[str, Any]
    score: float
    match_reason: str
    highlights: List[str]
    metadata: Dict[str, Any]


# ============================================
# 关键词索引
# ============================================
class KeywordIndex:
    """关键词索引（TF-IDF）"""

    def __init__(self):
        self.index: Dict[str, List[Dict]] = defaultdict(list)
        self.idf_scores: Dict[str, float] = {}
        self.total_documents = 0

    def build(self, memories: List[Dict]) -> None:
        """构建关键词索引"""
        self.total_documents = len(memories)
        doc_freq: Dict[str, int] = defaultdict(int)

        for memory in memories:
            mem_id = memory["id"]
            mem_type = memory.get("type", "knowledge")
            strength = memory.get("memory_metrics", {}).get("strength", 5.0)

            # 提取关键词
            keywords = memory.get("associations", {}).get("keywords", [])
            tags = memory.get("associations", {}).get("tags", [])

            # 从内容中提取词
            content_words = self._extract_content_words(memory.get("content", {}))

            # 合并所有词
            all_words = set(keywords + tags + content_words)

            for word in all_words:
                self.index[word].append({
                    "id": mem_id,
                    "type": mem_type,
                    "strength": strength,
                    "tf": 1
                })
                doc_freq[word] += 1

        # 计算IDF
        for word, freq in doc_freq.items():
            self.idf_scores[word] = math.log(self.total_documents / (1 + freq))

    def _extract_content_words(self, content: Dict) -> List[str]:
        """从内容中提取词"""
        words = []
        text_fields = ["concept", "definition", "description", "event",
                      "skill", "decision", "preference", "pattern"]

        for field in text_fields:
            if field in content and isinstance(content[field], str):
                # 中文词组
                chinese = re.findall(r'[一-龥]{2,4}', content[field])
                # 英文单词
                english = re.findall(r'\b[A-Za-z]{3,}\b', content[field])
                words.extend(chinese + english)

        return words

    def search(self, query: str, limit: int = 10) -> List[Tuple[str, float, str]]:
        """
        搜索关键词

        返回:
            [(memory_id, score, match_reason)]
        """
        query_words = self._tokenize(query)
        scores: Dict[str, float] = defaultdict(float)
        match_reasons: Dict[str, List[str]] = defaultdict(list)

        for word in query_words:
            # 精确匹配
            if word in self.index:
                idf = self.idf_scores.get(word, 1.0)
                for entry in self.index[word]:
                    tfidf = entry["tf"] * idf
                    strength_bonus = entry["strength"] / 10.0
                    scores[entry["id"]] += tfidf * (1 + strength_bonus)
                    match_reasons[entry["id"]].append(f"关键词: {word}")

            # 模糊匹配
            for indexed_word in self.index:
                if word.lower() in indexed_word.lower() or indexed_word.lower() in word.lower():
                    if word.lower() != indexed_word.lower():
                        idf = self.idf_scores.get(indexed_word, 1.0)
                        fuzzy_penalty = 0.7  # 模糊匹配惩罚
                        for entry in self.index[indexed_word]:
                            scores[entry["id"]] += entry["tf"] * idf * fuzzy_penalty
                            match_reasons[entry["id"]].append(f"相关词: {indexed_word}")

        # 排序
        sorted_results = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        results = []
        for mem_id, score in sorted_results[:limit]:
            reasons = list(set(match_reasons[mem_id]))
            results.append((mem_id, score, "; ".join(reasons[:3])))

        return results

    def _tokenize(self, text: str) -> List[str]:
        """分词"""
        # 中文分词（简化版）
        chinese = re.findall(r'[一-龥]{2,4}', text)
        # 英文单词
        english = re.findall(r'\b[A-Za-z]{3,}\b', text)
        return list(set(chinese + english))

    def save(self, path: Path) -> None:
        """保存索引"""
        data = {
            "index": dict(self.index),
            "idf_scores": self.idf_scores,
            "total_documents": self.total_documents
        }
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load(self, path: Path) -> None:
        """加载索引"""
        if not path.exists():
            return
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        self.index = defaultdict(list, data.get("index", {}))
        self.idf_scores = data.get("idf_scores", {})
        self.total_documents = data.get("total_documents", 0)


# ============================================
# 时间线索引
# ============================================
class TimelineIndex:
    """时间线索引"""

    def __init__(self):
        self.date_index: Dict[str, List[str]] = defaultdict(list)
        self.month_index: Dict[str, List[str]] = defaultdict(list)
        self.year_index: Dict[str, List[str]] = defaultdict(list)

    def build(self, memories: List[Dict]) -> None:
        """构建时间线索引"""
        for memory in memories:
            mem_id = memory["id"]
            mem_type = memory.get("type", "knowledge")

            # 获取日期
            if mem_type == "episodic":
                date_str = memory.get("temporal", {}).get("event_date", "")
            else:
                created_at = memory.get("metadata", {}).get("created_at", "")
                date_str = created_at.split("T")[0] if created_at else ""

            if date_str:
                # 日索引
                self.date_index[date_str].append(mem_id)

                # 月索引
                month_str = date_str[:7]
                self.month_index[month_str].append(mem_id)

                # 年索引
                year_str = date_str[:4]
                self.year_index[year_str].append(mem_id)

    def search_by_date(self, date: str) -> List[str]:
        """按日期搜索"""
        return self.date_index.get(date, [])

    def search_by_range(self, start_date: str, end_date: str) -> List[str]:
        """按日期范围搜索"""
        results = []
        try:
            start = datetime.strptime(start_date, "%Y-%m-%d")
            end = datetime.strptime(end_date, "%Y-%m-%d")

            current = start
            while current <= end:
                date_str = current.strftime("%Y-%m-%d")
                results.extend(self.date_index.get(date_str, []))
                current += timedelta(days=1)
        except ValueError as e:
            logger.error(f"日期格式错误: {e}")

        return list(set(results))

    def search_by_relative(self, relative: str) -> List[str]:
        """
        按相对时间搜索

        支持: 今天, 昨天, 本周, 本月, 上周, 上月
        """
        today = datetime.now()

        if relative in ["今天", "today"]:
            date_str = today.strftime("%Y-%m-%d")
            return self.date_index.get(date_str, [])

        elif relative in ["昨天", "yesterday"]:
            yesterday = today - timedelta(days=1)
            date_str = yesterday.strftime("%Y-%m-%d")
            return self.date_index.get(date_str, [])

        elif relative in ["本周", "week"]:
            results = []
            for i in range(7):
                date = today - timedelta(days=i)
                date_str = date.strftime("%Y-%m-%d")
                results.extend(self.date_index.get(date_str, []))
            return results

        elif relative in ["本月", "month"]:
            month_str = today.strftime("%Y-%m")
            return self.month_index.get(month_str, [])

        elif relative in ["上周", "last_week"]:
            results = []
            week_start = today - timedelta(days=today.weekday() + 7)
            for i in range(7):
                date = week_start + timedelta(days=i)
                date_str = date.strftime("%Y-%m-%d")
                results.extend(self.date_index.get(date_str, []))
            return results

        elif relative in ["上月", "last_month"]:
            last_month = today.replace(day=1) - timedelta(days=1)
            month_str = last_month.strftime("%Y-%m")
            return self.month_index.get(month_str, [])

        return []

    def get_recent(self, days: int = 7) -> List[str]:
        """获取最近N天的记忆"""
        results = []
        today = datetime.now()

        for i in range(days):
            date = today - timedelta(days=i)
            date_str = date.strftime("%Y-%m-%d")
            results.extend(self.date_index.get(date_str, []))

        return results

    def save(self, path: Path) -> None:
        """保存索引"""
        data = {
            "date_index": dict(self.date_index),
            "month_index": dict(self.month_index),
            "year_index": dict(self.year_index)
        }
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load(self, path: Path) -> None:
        """加载索引"""
        if not path.exists():
            return
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        self.date_index = defaultdict(list, data.get("date_index", {}))
        self.month_index = defaultdict(list, data.get("month_index", {}))
        self.year_index = defaultdict(list, data.get("year_index", {}))


# ============================================
# 分类索引
# ============================================
class CategoryIndex:
    """分类索引"""

    def __init__(self):
        self.tree: Dict = {}
        self.flat_index: Dict[str, List[str]] = defaultdict(list)

    def build(self, memories: List[Dict]) -> None:
        """构建分类索引"""
        for memory in memories:
            mem_id = memory["id"]
            mem_type = memory.get("type", "knowledge")

            # 按类型分类
            self.flat_index[mem_type].append(mem_id)

            # 按标签分类
            tags = memory.get("associations", {}).get("tags", [])
            for tag in tags:
                self.flat_index[tag].append(mem_id)

            # 按分类路径分类
            category_path = memory.get("associations", {}).get("category_path", [])
            if category_path:
                full_path = "/".join(category_path)
                self.flat_index[full_path].append(mem_id)

                # 构建树形结构
                current = self.tree
                for category in category_path:
                    if category not in current:
                        current[category] = {"_ids": [], "_children": {}}
                    current[category]["_ids"].append(mem_id)
                    current = current[category]["_children"]

    def search_by_category(self, category: str) -> List[str]:
        """按分类搜索"""
        results = []

        # 精确匹配
        if category in self.flat_index:
            results.extend(self.flat_index[category])

        # 模糊匹配
        for path, ids in self.flat_index.items():
            if category.lower() in path.lower():
                results.extend(ids)

        return list(set(results))

    def get_categories(self) -> List[str]:
        """获取所有分类"""
        return list(self.flat_index.keys())

    def save(self, path: Path) -> None:
        """保存索引"""
        data = {
            "tree": self.tree,
            "flat_index": dict(self.flat_index)
        }
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load(self, path: Path) -> None:
        """加载索引"""
        if not path.exists():
            return
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        self.tree = data.get("tree", {})
        self.flat_index = defaultdict(list, data.get("flat_index", {}))


# ============================================
# 关联图
# ============================================
class AssociationGraph:
    """关联图"""

    def __init__(self):
        self.nodes: Dict[str, Dict] = {}
        self.edges: Dict[str, List[Tuple[str, str, float]]] = defaultdict(list)

    def build(self, memories: List[Dict]) -> None:
        """构建关联图"""
        # 添加节点
        for memory in memories:
            mem_id = memory["id"]
            self.nodes[mem_id] = {
                "type": memory.get("type", "knowledge"),
                "keywords": set(memory.get("associations", {}).get("keywords", [])),
                "tags": set(memory.get("associations", {}).get("tags", [])),
                "strength": memory.get("memory_metrics", {}).get("strength", 5.0)
            }

        # 构建边（基于关键词相似度）
        mem_ids = list(self.nodes.keys())
        for i, id1 in enumerate(mem_ids):
            for id2 in mem_ids[i+1:]:
                # 计算关键词交集
                common_keywords = self.nodes[id1]["keywords"] & self.nodes[id2]["keywords"]
                common_tags = self.nodes[id1]["tags"] & self.nodes[id2]["tags"]

                if common_keywords or common_tags:
                    weight = (len(common_keywords) + len(common_tags) * 2) * (
                        self.nodes[id1]["strength"] + self.nodes[id2]["strength"]
                    ) / 20.0

                    if weight >= 0.1:
                        self.edges[id1].append((id2, "related", weight))
                        self.edges[id2].append((id1, "related", weight))

        # 添加显式关联
        for memory in memories:
            mem_id = memory["id"]
            relations = memory.get("associations", {}).get("related_memories", [])
            for rel in relations:
                target_id = rel.get("memory_id")
                rel_type = rel.get("relation_type", "related")
                strength = rel.get("strength", 0.5)
                if target_id in self.nodes:
                    self.edges[mem_id].append((target_id, rel_type, strength))

    def get_related(self, memory_id: str, depth: int = 2) -> List[Tuple[str, float, str]]:
        """
        获取相关记忆

        返回:
            [(memory_id, weight, relation_type)]
        """
        if memory_id not in self.nodes:
            return []

        visited = {memory_id}
        results = []

        # BFS搜索
        current_level = [(memory_id, 1.0, "start")]

        for _ in range(depth):
            next_level = []
            for node_id, accumulated_weight, _ in current_level:
                for neighbor, rel_type, weight in self.edges.get(node_id, []):
                    if neighbor not in visited:
                        visited.add(neighbor)
                        new_weight = accumulated_weight * weight
                        results.append((neighbor, new_weight, rel_type))
                        next_level.append((neighbor, new_weight, rel_type))
            current_level = next_level

        # 按权重排序
        results.sort(key=lambda x: x[1], reverse=True)
        return results

    def save(self, path: Path) -> None:
        """保存图"""
        # 转换set为list以便序列化
        nodes_serializable = {}
        for mem_id, data in self.nodes.items():
            nodes_serializable[mem_id] = {
                "type": data["type"],
                "keywords": list(data["keywords"]),
                "tags": list(data["tags"]),
                "strength": data["strength"]
            }

        edges_serializable = {}
        for mem_id, edges in self.edges.items():
            edges_serializable[mem_id] = [(t, r, w) for t, r, w in edges]

        data = {
            "nodes": nodes_serializable,
            "edges": edges_serializable
        }
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load(self, path: Path) -> None:
        """加载图"""
        if not path.exists():
            return
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        for mem_id, node_data in data.get("nodes", {}).items():
            self.nodes[mem_id] = {
                "type": node_data["type"],
                "keywords": set(node_data["keywords"]),
                "tags": set(node_data["tags"]),
                "strength": node_data["strength"]
            }

        for mem_id, edges in data.get("edges", {}).items():
            self.edges[mem_id] = [(t, r, w) for t, r, w in edges]


# ============================================
# 记忆检索器
# ============================================
class MemoryRetriever:
    """记忆检索器主类"""

    def __init__(self, memory_path: str):
        self.memory_path = Path(memory_path)
        # 新结构: system/indexes
        self.index_path = self.memory_path / "system" / "indexes"
        # 兼容旧结构
        if not self.index_path.exists():
            self.index_path = self.memory_path / "indexes"
        self.index_path.mkdir(parents=True, exist_ok=True)

        # 索引
        self.keyword_index = KeywordIndex()
        self.timeline_index = TimelineIndex()
        self.category_index = CategoryIndex()
        self.association_graph = AssociationGraph()

        # 记忆缓存
        self._memory_cache: Dict[str, Dict] = {}
        self._initialized = False

    def initialize(self) -> None:
        """初始化"""
        if self._initialized:
            return

        # 加载记忆
        memories = self._load_all_memories()

        # 构建索引
        self.keyword_index.build(memories)
        self.timeline_index.build(memories)
        self.category_index.build(memories)
        self.association_graph.build(memories)

        self._initialized = True
        logger.info(f"检索系统初始化完成，共 {len(memories)} 条记忆")

    def _load_all_memories(self) -> List[Dict]:
        """加载所有记忆"""
        if self._memory_cache:
            return list(self._memory_cache.values())

        memories = []
        # 新结构: system/json_memories
        json_dir = self.memory_path / "system" / "json_memories"
        # 兼容旧结构
        old_json_dir = self.memory_path / "json_memories"

        # 优先使用新结构
        if json_dir.exists():
            for file_path in json_dir.glob("*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        memory = json.load(f)
                        memories.append(memory)
                        self._memory_cache[memory["id"]] = memory
                except Exception as e:
                    logger.warning(f"加载记忆失败 {file_path}: {e}")

        # 兼容旧结构
        if old_json_dir.exists() and not memories:
            for file_path in old_json_dir.glob("*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        memory = json.load(f)
                        memories.append(memory)
                        self._memory_cache[memory["id"]] = memory
                except Exception as e:
                    logger.warning(f"加载记忆失败 {file_path}: {e}")

        return memories

    def search(
        self,
        query: str,
        method: SearchMethod = SearchMethod.KEYWORD,
        options: Optional[Dict] = None
    ) -> List[SearchResult]:
        """
        检索记忆

        参数:
            query: 查询内容
            method: 检索方法
            options: 额外选项

        返回:
            检索结果列表
        """
        if not self._initialized:
            self.initialize()

        options = options or {}
        limit = options.get("limit", 10)

        if method == SearchMethod.KEYWORD:
            return self._search_keyword(query, limit)
        elif method == SearchMethod.TIMELINE:
            return self._search_timeline(query, options)
        elif method == SearchMethod.CATEGORY:
            return self._search_category(query, limit)
        elif method == SearchMethod.ASSOCIATION:
            return self._search_association(query, limit)
        elif method == SearchMethod.FUZZY:
            return self._search_fuzzy(query, limit)

        return []

    def _search_keyword(self, query: str, limit: int) -> List[SearchResult]:
        """关键词检索"""
        results = self.keyword_index.search(query, limit)

        search_results = []
        for mem_id, score, reason in results:
            if mem_id in self._memory_cache:
                memory = self._memory_cache[mem_id]
                search_results.append(SearchResult(
                    memory_id=mem_id,
                    memory_type=memory.get("type", "knowledge"),
                    content=memory.get("content", {}),
                    score=score,
                    match_reason=reason,
                    highlights=self._extract_highlights(memory, query),
                    metadata=memory.get("metadata", {})
                ))

        return search_results

    def _search_timeline(self, query: str, options: Dict) -> List[SearchResult]:
        """时间线检索"""
        # 解析查询
        if "start" in options and "end" in options:
            mem_ids = self.timeline_index.search_by_range(options["start"], options["end"])
        elif re.match(r'^\d{4}-\d{2}-\d{2}$', query):
            mem_ids = self.timeline_index.search_by_date(query)
        elif re.match(r'^\d{4}-\d{2}$', query):
            mem_ids = self.timeline_index.month_index.get(query, [])
        elif re.match(r'^\d{4}$', query):
            mem_ids = self.timeline_index.year_index.get(query, [])
        elif query in ["今天", "昨天", "本周", "本月", "上周", "上月",
                       "today", "yesterday", "week", "month"]:
            mem_ids = self.timeline_index.search_by_relative(query)
        else:
            mem_ids = []

        limit = options.get("limit", 10)
        search_results = []
        for mem_id in mem_ids[:limit]:
            if mem_id in self._memory_cache:
                memory = self._memory_cache[mem_id]
                search_results.append(SearchResult(
                    memory_id=mem_id,
                    memory_type=memory.get("type", "knowledge"),
                    content=memory.get("content", {}),
                    score=1.0,
                    match_reason=f"时间匹配: {query}",
                    highlights=[],
                    metadata=memory.get("metadata", {})
                ))

        return search_results

    def _search_category(self, query: str, limit: int) -> List[SearchResult]:
        """分类检索"""
        mem_ids = self.category_index.search_by_category(query)

        search_results = []
        for mem_id in mem_ids[:limit]:
            if mem_id in self._memory_cache:
                memory = self._memory_cache[mem_id]
                search_results.append(SearchResult(
                    memory_id=mem_id,
                    memory_type=memory.get("type", "knowledge"),
                    content=memory.get("content", {}),
                    score=1.0,
                    match_reason=f"分类匹配: {query}",
                    highlights=[],
                    metadata=memory.get("metadata", {})
                ))

        return search_results

    def _search_association(self, query: str, limit: int) -> List[SearchResult]:
        """关联检索"""
        # 先通过关键词找到起始记忆
        initial_results = self.keyword_index.search(query, 3)

        if not initial_results:
            return []

        search_results = []
        seen_ids = set()

        for mem_id, initial_score, _ in initial_results[:2]:
            if mem_id in seen_ids:
                continue
            seen_ids.add(mem_id)

            # 添加起始记忆
            if mem_id in self._memory_cache:
                memory = self._memory_cache[mem_id]
                search_results.append(SearchResult(
                    memory_id=mem_id,
                    memory_type=memory.get("type", "knowledge"),
                    content=memory.get("content", {}),
                    score=initial_score,
                    match_reason=f"直接匹配: {query}",
                    highlights=[],
                    metadata=memory.get("metadata", {})
                ))

            # 获取关联记忆
            related = self.association_graph.get_related(mem_id, depth=2)
            for related_id, weight, rel_type in related:
                if related_id not in seen_ids and related_id in self._memory_cache:
                    seen_ids.add(related_id)
                    memory = self._memory_cache[related_id]
                    search_results.append(SearchResult(
                        memory_id=related_id,
                        memory_type=memory.get("type", "knowledge"),
                        content=memory.get("content", {}),
                        score=weight,
                        match_reason=f"关联记忆 ({rel_type})",
                        highlights=[],
                        metadata=memory.get("metadata", {})
                    ))

        # 按分数排序
        search_results.sort(key=lambda x: x.score, reverse=True)
        return search_results[:limit]

    def _search_fuzzy(self, query: str, limit: int) -> List[SearchResult]:
        """模糊检索（综合多种方法）"""
        all_results: Dict[str, SearchResult] = {}

        # 关键词检索
        keyword_results = self._search_keyword(query, limit)
        for result in keyword_results:
            if result.memory_id not in all_results:
                all_results[result.memory_id] = result
            else:
                all_results[result.memory_id].score += result.score

        # 分类检索
        category_results = self._search_category(query, limit)
        for result in category_results:
            if result.memory_id not in all_results:
                all_results[result.memory_id] = result
            else:
                all_results[result.memory_id].score += result.score * 0.5

        # 排序
        sorted_results = sorted(
            all_results.values(),
            key=lambda x: x.score,
            reverse=True
        )

        return sorted_results[:limit]

    def _extract_highlights(self, memory: Dict, query: str) -> List[str]:
        """提取高亮片段"""
        highlights = []
        content = memory.get("content", {})

        for field in ["concept", "definition", "description", "event",
                     "decision", "preference", "pattern"]:
            if field in content and isinstance(content[field], str):
                text = content[field]
                if query.lower() in text.lower():
                    idx = text.lower().find(query.lower())
                    start = max(0, idx - 20)
                    end = min(len(text), idx + len(query) + 20)
                    highlight = text[start:end]
                    if start > 0:
                        highlight = "..." + highlight
                    if end < len(text):
                        highlight = highlight + "..."
                    highlights.append(highlight)

        return highlights

    def save_indexes(self) -> None:
        """保存所有索引"""
        self.keyword_index.save(self.index_path / "keyword_index.json")
        self.timeline_index.save(self.index_path / "timeline_index.json")
        self.category_index.save(self.index_path / "category_index.json")
        self.association_graph.save(self.index_path / "association_graph.json")

    def load_indexes(self) -> None:
        """加载所有索引"""
        self.keyword_index.load(self.index_path / "keyword_index.json")
        self.timeline_index.load(self.index_path / "timeline_index.json")
        self.category_index.load(self.index_path / "category_index.json")
        self.association_graph.load(self.index_path / "association_graph.json")


# ============================================
# 格式化输出
# ============================================
def format_results(results: List[SearchResult], verbose: bool = False) -> str:
    """格式化检索结果"""
    if not results:
        return "未找到相关记忆"

    lines = [f"📝 找到 {len(results)} 条相关记忆:\n"]
    lines.append("=" * 60)

    for i, result in enumerate(results, 1):
        lines.append(f"\n[{i}] {result.memory_id} ({result.memory_type})")
        lines.append(f"    匹配原因: {result.match_reason}")
        lines.append(f"    相关度: {result.score:.2f}")

        if verbose:
            # 内容摘要
            content = result.content
            summary = ""
            for field in ["concept", "event", "decision", "preference", "skill"]:
                if field in content:
                    summary = str(content[field])[:80]
                    break
            if summary:
                lines.append(f"    摘要: {summary}...")

            # 高亮
            if result.highlights:
                lines.append("    匹配片段:")
                for hl in result.highlights[:2]:
                    lines.append(f"      - {hl}")

    return "\n".join(lines)


# ============================================
# 命令行入口
# ============================================
def main():
    """命令行入口"""
    import argparse

    parser = argparse.ArgumentParser(description="记忆检索工具 v3.0")
    parser.add_argument("--memory-path", "-m", default=".memory",
                       help="记忆存储路径")
    parser.add_argument("--query", "-q", required=True, help="查询内容")
    parser.add_argument("--method", "-M", default="keyword",
                       choices=["keyword", "timeline", "category", "association", "fuzzy"],
                       help="检索方法")
    parser.add_argument("--limit", "-l", type=int, default=10, help="结果数量")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出")

    args = parser.parse_args()

    retriever = MemoryRetriever(args.memory_path)
    retriever.initialize()

    method = SearchMethod(args.method)
    results = retriever.search(args.query, method, {"limit": args.limit})

    print(format_results(results, args.verbose))


if __name__ == "__main__":
    main()
