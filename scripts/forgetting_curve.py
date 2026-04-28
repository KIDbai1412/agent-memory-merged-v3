#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
遗忘曲线模块 v3.0
Forgetting Curve Module

实现：
- 艾宾浩斯遗忘曲线（幂函数衰减）
- SM-2间隔重复算法
- 记忆衰减追踪
- 巩固时间优化

作者：Memory System Team
版本：3.0.0
"""

import sys

# 修复 Windows 控制台编码问题
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

import math
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum


# ============================================
# 枚举定义
# ============================================
class RecallQuality(Enum):
    """回忆质量等级（SM-2算法）"""
    PERFECT = 5       # 完美回忆，不犹豫
    HESITANT = 4      # 犹豫后正确回忆
    DIFFICULT = 3     # 困难但正确回忆
    INCORRECT = 2     # 错误但有些印象
    BLANK = 1         # 完全忘记
    UNRECOGNIZED = 0  # 不认识


class DecayType(Enum):
    """衰减类型"""
    POWER = "power"           # 幂函数衰减
    EXPONENTIAL = "exponential"  # 指数衰减


# ============================================
# 数据类
# ============================================
@dataclass
class ForgettingParams:
    """遗忘曲线参数"""
    strength: float = 5.0          # 记忆强度 (0-10)
    importance: int = 5            # 重要性 (1-10)
    half_life: float = 7.0         # 半衰期（天）
    access_count: int = 0          # 访问次数
    consolidation_count: int = 0   # 巩固次数
    easiness_factor: float = 2.5   # SM-2易度因子
    created_at: Optional[datetime] = None
    last_accessed: Optional[datetime] = None


@dataclass
class ReviewSchedule:
    """复习计划"""
    next_review_days: int
    next_review_date: str
    easiness_factor: float
    interval: int
    retention: float


# ============================================
# 幂函数衰减曲线
# ============================================
class PowerDecayCurve:
    """
    幂函数衰减曲线

    公式: R(t) = S × (1 + c×t)^(-a) × modifiers

    其中:
    - R(t) = 时间t后的保留率
    - S = 记忆强度
    - c = 衰减系数
    - a = 衰减指数
    - t = 时间（天）
    """

    # 标准衰减参数
    DEFAULT_COEFFICIENT = 0.5
    DEFAULT_EXPONENT = 1.0

    @staticmethod
    def calculate(
        days: float,
        strength: float,
        importance: int,
        access_count: int = 0,
        consolidation_count: int = 0,
        coefficient: float = 0.5,
        exponent: float = 1.0
    ) -> float:
        """
        计算记忆保留率

        参数:
            days: 距上次访问天数
            strength: 记忆强度 (0-10)
            importance: 重要性 (1-10)
            access_count: 访问次数
            consolidation_count: 巩固次数
            coefficient: 衰减系数
            exponent: 衰减指数

        返回:
            保留率 (0-1)
        """
        # 基础衰减
        base = strength * math.pow(1 + coefficient * max(0, days), -exponent)

        # 归一化到0-1
        retention = base / 10.0

        # 访问加成（最多+50%）
        access_bonus = 1.0 + min(0.02 * access_count, 0.5)

        # 巩固加成（最多+100%）
        consolidation_bonus = 1.0 + min(0.1 * consolidation_count, 1.0)

        # 重要性加成
        importance_bonus = 0.8 + (importance / 50.0)

        # 综合保留率
        result = retention * access_bonus * consolidation_bonus * importance_bonus

        return max(0.0, min(1.0, result))

    @staticmethod
    def get_decay_timeline(
        strength: float,
        importance: int,
        days: int = 30,
        access_count: int = 0,
        consolidation_count: int = 0
    ) -> List[Dict]:
        """
        获取衰减时间线

        返回未来N天的保留率变化
        """
        timeline = []

        for day in range(days + 1):
            retention = PowerDecayCurve.calculate(
                day, strength, importance,
                access_count, consolidation_count
            )

            status = PowerDecayCurve._get_status(retention)

            timeline.append({
                "day": day,
                "date": (datetime.now() + timedelta(days=day)).strftime("%Y-%m-%d"),
                "retention": round(retention, 4),
                "retention_percent": round(retention * 100, 1),
                "status": status
            })

        return timeline

    @staticmethod
    def _get_status(retention: float) -> str:
        """获取记忆状态"""
        if retention >= 0.8:
            return "清晰"
        elif retention >= 0.6:
            return "良好"
        elif retention >= 0.4:
            return "模糊"
        elif retention >= 0.2:
            return "需复习"
        else:
            return "即将遗忘"


# ============================================
# SM-2间隔重复算法
# ============================================
class SM2Algorithm:
    """
    SM-2间隔重复算法

    经典的Anki/SuperMemo算法，用于计算最佳复习时间
    """

    # 参数常量
    MIN_EASINESS = 1.3
    DEFAULT_EASINESS = 2.5

    @staticmethod
    def calculate_next_interval(
        previous_interval: int,
        easiness_factor: float,
        quality: RecallQuality
    ) -> Tuple[int, float]:
        """
        计算下次复习间隔

        参数:
            previous_interval: 上次间隔（天）
            easiness_factor: 当前易度因子
            quality: 回忆质量

        返回:
            (下次间隔天数, 新易度因子)
        """
        # 计算新的易度因子
        # EF' = EF + (0.1 - (5-q)×(0.08+(5-q)×0.02))
        q = quality.value
        new_ef = easiness_factor + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
        new_ef = max(SM2Algorithm.MIN_EASINESS, new_ef)

        # 计算下次间隔
        if quality.value < 3:
            # 回忆失败，重置间隔
            next_interval = 1
        elif previous_interval == 0:
            next_interval = 1
        elif previous_interval == 1:
            next_interval = 6
        else:
            next_interval = int(previous_interval * new_ef)

        return next_interval, new_ef

    @staticmethod
    def calculate_review_schedule(
        strength: float,
        importance: int,
        quality: RecallQuality,
        days_since_last: int = 0
    ) -> ReviewSchedule:
        """
        计算完整复习计划

        参数:
            strength: 当前记忆强度
            importance: 重要性
            quality: 这次回忆的质量
            days_since_last: 距上次复习天数

        返回:
            ReviewSchedule对象
        """
        # 根据强度和重要性确定基础参数
        if strength >= 8:
            base_interval = 21
            ef = 2.5
        elif strength >= 6:
            base_interval = 14
            ef = 2.3
        elif strength >= 4:
            base_interval = 7
            ef = 2.0
        else:
            base_interval = 3
            ef = 1.8

        # 重要性调整
        ef += (importance - 5) * 0.05
        ef = max(SM2Algorithm.MIN_EASINESS, ef)

        # 计算下次间隔
        effective_interval = max(1, base_interval - days_since_last)
        next_interval, new_ef = SM2Algorithm.calculate_next_interval(
            effective_interval, ef, quality
        )

        # 计算当前保留率
        retention = PowerDecayCurve.calculate(
            days_since_last, strength, importance
        )

        return ReviewSchedule(
            next_review_days=next_interval,
            next_review_date=(datetime.now() + timedelta(days=next_interval)).strftime("%Y-%m-%d"),
            easiness_factor=round(new_ef, 2),
            interval=next_interval,
            retention=round(retention, 4)
        )

    @staticmethod
    def get_review_sequence(
        quality_sequence: List[RecallQuality],
        initial_ef: float = 2.5
    ) -> List[Dict]:
        """
        获取复习序列

        模拟多次复习后的间隔变化
        """
        sequence = []
        interval = 0
        ef = initial_ef

        for i, quality in enumerate(quality_sequence):
            interval, ef = SM2Algorithm.calculate_next_interval(interval, ef, quality)

            sequence.append({
                "review_number": i + 1,
                "quality": quality.name,
                "interval_days": interval,
                "easiness_factor": round(ef, 2),
                "cumulative_days": sum(s["interval_days"] for s in sequence) + interval
            })

        return sequence


# ============================================
# 记忆衰减追踪器
# ============================================
class MemoryDecayTracker:
    """记忆衰减追踪器"""

    def __init__(self, retention_threshold: float = 0.3):
        """
        参数:
            retention_threshold: 需要复习的阈值
        """
        self.threshold = retention_threshold

    def find_optimal_review_time(
        self,
        params: ForgettingParams,
        target_retention: float = 0.5
    ) -> Dict:
        """
        找到最佳复习时间

        参数:
            params: 遗忘参数
            target_retention: 目标保留率

        返回:
            最佳复习时间信息
        """
        # 反向计算：找到保留率降到目标值的时间
        # R = S × (1 + 0.5×t)^(-1) × modifiers
        # 求解 t

        # 计算加成因子
        access_bonus = 1.0 + min(0.02 * params.access_count, 0.5)
        consolidation_bonus = 1.0 + min(0.1 * params.consolidation_count, 0.5)
        importance_bonus = 0.8 + (params.importance / 50.0)

        total_bonus = access_bonus * consolidation_bonus * importance_bonus

        # 反向求解
        # target = (S/10) × (1 + 0.5t)^(-1) × bonus
        # (1 + 0.5t) = (S/10) × bonus / target
        # t = 2 × ((S/10) × bonus / target - 1)

        base = (params.strength / 10.0) * total_bonus / target_retention
        optimal_days = max(0, 2 * (base - 1))

        # 考虑半衰期
        optimal_days = optimal_days * (params.half_life / 7.0)

        current_retention = PowerDecayCurve.calculate(
            0, params.strength, params.importance,
            params.access_count, params.consolidation_count
        )

        return {
            "optimal_days": round(optimal_days, 1),
            "optimal_date": (datetime.now() + timedelta(days=optimal_days)).strftime("%Y-%m-%d"),
            "target_retention": target_retention,
            "current_retention": round(current_retention, 4),
            "urgency": self._calculate_urgency(current_retention)
        }

    def _calculate_urgency(self, retention: float) -> str:
        """计算紧急程度"""
        if retention < 0.2:
            return "紧急"
        elif retention < 0.4:
            return "高"
        elif retention < 0.6:
            return "中"
        else:
            return "低"

    def get_memories_needing_review(
        self,
        memories: List[Dict],
        threshold: Optional[float] = None
    ) -> List[Dict]:
        """
        筛选需要复习的记忆

        参数:
            memories: 记忆列表
            threshold: 自定义阈值

        返回:
            需要复习的记忆列表（按紧急程度排序）
        """
        if threshold is None:
            threshold = self.threshold

        need_review = []

        for memory in memories:
            metrics = memory.get("memory_metrics", {})

            # 计算距上次访问天数
            last_accessed = metrics.get("last_accessed", "")
            if last_accessed:
                try:
                    last_time = datetime.fromisoformat(last_accessed.replace('Z', '+00:00'))
                    days = (datetime.now() - last_time.replace(tzinfo=None)).days
                except:
                    days = 0
            else:
                days = 0

            retention = PowerDecayCurve.calculate(
                days,
                metrics.get("strength", 5.0),
                metrics.get("importance", 5),
                metrics.get("access_count", 0),
                metrics.get("consolidation_count", 0)
            )

            if retention < threshold:
                memory_copy = memory.copy()
                memory_copy["_retention"] = retention
                memory_copy["_urgency_score"] = (threshold - retention) / threshold
                memory_copy["_days_since_access"] = days
                need_review.append(memory_copy)

        # 按紧急程度排序
        need_review.sort(key=lambda m: m["_urgency_score"], reverse=True)

        return need_review


# ============================================
# 巩固时间优化器
# ============================================
class ConsolidationOptimizer:
    """
    巩固时间优化器

    基于睡眠科学优化记忆巩固时间
    """

    # 最佳巩固时间（基于昼夜节律和睡眠科学）
    OPTIMAL_TIMES = [
        {"time": "22:00", "hour": 22, "benefit": 1.3, "description": "睡前巩固效果最佳"},
        {"time": "23:00", "hour": 23, "benefit": 1.25, "description": "深度睡眠前"},
        {"time": "06:00", "hour": 6, "benefit": 1.15, "description": "早晨大脑清醒"},
        {"time": "07:00", "hour": 7, "benefit": 1.1, "description": "起床后"},
        {"time": "14:00", "hour": 14, "benefit": 1.0, "description": "午休后"},
    ]

    # 记忆类型的最佳巩固时间
    TYPE_OPTIMAL_TIMES = {
        "episodic": [22, 23],      # 情景记忆：睡前
        "procedural": [22, 23],    # 程序记忆：睡前（睡眠对程序记忆巩固效果显著）
        "knowledge": [6, 7],       # 知识记忆：早晨
        "decision": [14, 15],      # 决策记忆：下午
        "preference": [6, 7],      # 偏好记忆：早晨
    }

    @staticmethod
    def get_optimal_time(memory_type: str = "all") -> Dict:
        """
        获取最佳巩固时间

        参数:
            memory_type: 记忆类型

        返回:
            最佳时间信息
        """
        current_hour = datetime.now().hour

        # 获取该类型的最佳时间
        optimal_hours = ConsolidationOptimizer.TYPE_OPTIMAL_TIMES.get(
            memory_type, [22, 23]
        )

        # 找到最近的最佳时间
        best_time = None
        min_diff = 24

        for time_info in ConsolidationOptimizer.OPTIMAL_TIMES:
            if time_info["hour"] in optimal_hours or memory_type == "all":
                diff = abs(time_info["hour"] - current_hour)
                if diff < min_diff:
                    min_diff = diff
                    best_time = time_info

        if best_time is None:
            best_time = ConsolidationOptimizer.OPTIMAL_TIMES[0]

        return {
            "current_hour": current_hour,
            "optimal_time": best_time["time"],
            "optimal_hour": best_time["hour"],
            "benefit": best_time["benefit"],
            "description": best_time["description"],
            "hours_until": (best_time["hour"] - current_hour) % 24
        }

    @staticmethod
    def calculate_consolidation_benefit(
        memory_type: str,
        hour: Optional[int] = None
    ) -> float:
        """
        计算巩固收益

        参数:
            memory_type: 记忆类型
            hour: 当前小时

        返回:
            巩固收益系数
        """
        if hour is None:
            hour = datetime.now().hour

        # 基础收益
        base_benefit = 0.5

        # 时间因素
        for time_info in ConsolidationOptimizer.OPTIMAL_TIMES:
            if time_info["hour"] == hour:
                base_benefit = time_info["benefit"]
                break

        # 类型因素
        type_factors = {
            "episodic": 1.2,      # 情景记忆在睡眠时巩固效果好
            "procedural": 1.3,    # 程序记忆在睡眠时巩固效果显著
            "knowledge": 1.0,
            "decision": 0.9,
            "preference": 1.0
        }
        type_factor = type_factors.get(memory_type, 1.0)

        return base_benefit * type_factor

    @staticmethod
    def suggest_consolidation_schedule(
        memories: List[Dict]
    ) -> Dict:
        """
        建议巩固计划

        参数:
            memories: 待巩固记忆列表

        返回:
            巩固建议
        """
        # 按类型分组
        type_counts = {}
        for memory in memories:
            mem_type = memory.get("type", "knowledge")
            type_counts[mem_type] = type_counts.get(mem_type, 0) + 1

        # 生成建议
        suggestions = []

        # 程序记忆和情景记忆：睡前巩固
        if type_counts.get("procedural", 0) > 0 or type_counts.get("episodic", 0) > 0:
            suggestions.append({
                "time": "22:00",
                "memory_types": ["procedural", "episodic"],
                "count": type_counts.get("procedural", 0) + type_counts.get("episodic", 0),
                "reason": "睡眠前巩固程序和情景记忆效果最佳",
                "expected_benefit": 1.3
            })

        # 知识记忆和偏好记忆：早晨巩固
        if type_counts.get("knowledge", 0) > 0 or type_counts.get("preference", 0) > 0:
            suggestions.append({
                "time": "06:00",
                "memory_types": ["knowledge", "preference"],
                "count": type_counts.get("knowledge", 0) + type_counts.get("preference", 0),
                "reason": "早晨大脑清醒，适合巩固知识",
                "expected_benefit": 1.15
            })

        # 决策记忆：下午巩固
        if type_counts.get("decision", 0) > 0:
            suggestions.append({
                "time": "14:00",
                "memory_types": ["decision"],
                "count": type_counts.get("decision", 0),
                "reason": "下午精力充沛，适合回顾决策",
                "expected_benefit": 1.0
            })

        return {
            "current_time": datetime.now().strftime("%H:%M"),
            "total_memories": len(memories),
            "type_distribution": type_counts,
            "suggestions": suggestions
        }


# ============================================
# 便捷函数
# ============================================
def calculate_retention(
    days: float,
    strength: float,
    importance: int = 5,
    access_count: int = 0,
    consolidation_count: int = 0
) -> float:
    """
    计算记忆保留率的便捷函数

    参数:
        days: 距上次访问天数
        strength: 记忆强度 (0-10)
        importance: 重要性 (1-10)
        access_count: 访问次数
        consolidation_count: 巩固次数

    返回:
        保留率 (0-1)
    """
    return PowerDecayCurve.calculate(
        days, strength, importance,
        access_count, consolidation_count
    )


def get_next_review(
    strength: float,
    importance: int,
    quality: int
) -> ReviewSchedule:
    """
    获取下次复习计划的便捷函数

    参数:
        strength: 记忆强度
        importance: 重要性
        quality: 回忆质量 (1-5)

    返回:
        ReviewSchedule对象
    """
    quality_enum = RecallQuality(quality)
    return SM2Algorithm.calculate_review_schedule(
        strength, importance, quality_enum
    )


# ============================================
# 演示代码
# ============================================
if __name__ == "__main__":
    print("=" * 60)
    print("遗忘曲线演示 v3.0")
    print("=" * 60)

    # 示例：计算保留率
    print("\n📊 记忆保留率计算:")
    for days in [0, 1, 3, 7, 14, 30]:
        retention = calculate_retention(days, strength=7.0, importance=6)
        print(f"  {days:2d}天后: {retention:.1%}")

    # 示例：衰减时间线
    print("\n📈 衰减时间线:")
    timeline = PowerDecayCurve.get_decay_timeline(
        strength=7.0, importance=6, days=14
    )
    for entry in timeline[::2]:
        print(f"  Day {entry['day']:2d}: {entry['retention_percent']:5.1f}% - {entry['status']}")

    # 示例：SM-2复习计划
    print("\n📅 SM-2复习计划:")
    schedule = get_next_review(strength=7.0, importance=6, quality=4)
    print(f"  下次复习: {schedule.next_review_days}天后 ({schedule.next_review_date})")
    print(f"  易度因子: {schedule.easiness_factor}")

    # 示例：最佳巩固时间
    print("\n⏰ 最佳巩固时间:")
    optimal = ConsolidationOptimizer.get_optimal_time("episodic")
    print(f"  当前时间: {datetime.now().strftime('%H:%M')}")
    print(f"  最佳时间: {optimal['optimal_time']}")
    print(f"  收益系数: {optimal['benefit']}")
    print(f"  说明: {optimal['description']}")
