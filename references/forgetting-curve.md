# 遗忘曲线参考文档
# Forgetting Curve Reference

本文档详细说明遗忘曲线的实现原理和参数配置。

## 理论基础

### 艾宾浩斯遗忘曲线

艾宾浩斯通过实验发现，记忆保留率随时间呈指数衰减：

```
R = e^(-t/S)

R = 保留率
t = 时间
S = 记忆强度因子
```

标准遗忘数据点：
- 立即：100%
- 20分钟：58%
- 1小时：44%
- 1天：36%
- 2天：28%
- 6天：25%
- 31天：21%

### 改进的幂函数模型

本系统采用幂函数衰减模型，更适合长期记忆：

```
R(t) = S × (1 + c×t)^(-a) × modifiers

参数：
- S: 记忆强度 (0-10)
- c: 衰减系数 (默认0.5)
- a: 衰减指数 (默认1.0)
- t: 时间（天）
```

### SM-2间隔重复算法

SuperMemo的SM-2算法用于计算最佳复习间隔：

```
间隔计算：
- 第一次复习：1天
- 第二次复习：6天
- 后续复习：previous_interval × easiness_factor

易度因子更新：
EF' = EF + (0.1 - (5-q)×(0.08+(5-q)×0.02))

q = 回忆质量 (1-5)
```

## 记忆强度计算

### 初始强度

初始强度由重要性决定：

| 重要性 | 初始强度 |
|--------|----------|
| 1 | 2.0 |
| 5 | 5.0 |
| 10 | 10.0 |

公式：`strength = 2 + (importance - 1) × 0.888`

### 强度影响因素

#### 访问加成

每次访问增加强度：

```
access_bonus = 1 + min(0.02 × access_count, 0.5)

最大加成：50%
```

#### 巩固加成

每次巩固增加强度和半衰期：

```
strength = strength × 1.2
half_life = half_life × 1.5
consolidation_bonus = 1 + min(0.1 × consolidation_count, 1.0)

最大加成：100%
```

#### 重要性加成

```
importance_bonus = 0.8 + importance/50

范围：0.82 - 1.0
```

## 保留率阈值

| 保留率 | 状态 | 操作 |
|--------|------|------|
| > 80% | 清晰 | 无需复习 |
| 60-80% | 良好 | 可复习 |
| 40-60% | 模糊 | 建议复习 |
| 20-40% | 需复习 | 尽快复习 |
| < 20% | 即将遗忘 | 紧急复习 |
| < 10% | 遗忘阈值 | 归档/删除 |

## 复习调度

### 基于保留率的调度

```python
if retention > 0.8:
    next_review = half_life × easiness × 2
elif retention > 0.5:
    next_review = half_life × easiness
else:
    next_review = max(1, half_life × 0.5)
```

### 基于SM-2的调度

| 回忆质量 | 操作 |
|----------|------|
| 5 (完美) | 间隔 × EF |
| 4 (犹豫) | 间隔 × EF |
| 3 (困难) | 间隔 × EF |
| 2 (错误) | 重置为1天 |
| 1 (忘记) | 重置为1天 |

## 最佳巩固时间

基于睡眠科学的研究：

| 时间 | 收益系数 | 说明 |
|------|----------|------|
| 22:00 | 1.3 | 睡前巩固效果最佳 |
| 23:00 | 1.25 | 深度睡眠前 |
| 06:00 | 1.15 | 早晨大脑清醒 |
| 07:00 | 1.1 | 起床后 |
| 14:00 | 1.0 | 午休后 |

### 记忆类型最佳时间

| 记忆类型 | 最佳时间 | 原因 |
|----------|----------|------|
| episodic | 22:00-23:00 | 睡眠对情景记忆巩固效果好 |
| procedural | 22:00-23:00 | 睡眠对程序记忆巩固效果显著 |
| knowledge | 06:00-07:00 | 早晨大脑清醒 |
| decision | 14:00-15:00 | 下午精力充沛 |

## 配置参数

```yaml
forgetting:
  enabled: true
  base_half_life: 7        # 基础半衰期（天）
  min_retention: 0.1       # 最小保留率阈值

  strength_factors:
    access_bonus_rate: 0.02
    consolidation_bonus_rate: 0.1

  sm2:
    min_easiness: 1.3
    default_easiness: 2.5
```

## 示例计算

### 示例1：新记忆

```
参数：
- importance: 6
- strength: 5.56 (初始)
- half_life: 7天

第1天保留率：
R(1) = 5.56 × (1 + 0.5×1)^(-1) × 1 × 1 × 0.92
     = 5.56 × 0.67 × 0.92
     = 3.42 / 10 = 34.2%
```

### 示例2：巩固后的记忆

```
参数：
- importance: 8
- strength: 8.0 (巩固后)
- half_life: 10.5天 (7×1.5)
- consolidation_count: 1
- access_count: 3

第7天保留率：
R(7) = 8 × (1 + 0.5×7)^(-1) × 1.06 × 1.1 × 0.96
     = 8 × 0.22 × 1.12
     = 1.96 / 10 = 19.6%

建议复习时间：第5天
```

## 参考文献

1. Ebbinghaus, H. (1885). Memory: A Contribution to Experimental Psychology
2. Wozniak, P. A. (1990). Optimization of learning using Spaced Repetition
3. Diekelmann, S. & Born, J. (2010). The memory function of sleep