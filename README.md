# 智能体记忆管理系统 v3.2
# Agent Memory Manager

模拟人脑记忆模型的智能体记忆管理系统，融合了双重存储、自动编码、遗忘曲线、多维检索和人类可读目录结构等核心特性。

## 特性

- **双层记忆架构** - 总体记忆（跨项目）+ 项目记忆（项目特定）
- **双重存储** - Markdown（人类可读）+ JSON（程序可读）
- **人类可读结构** - 记忆文件和系统文件分离，方便查看
- **自动编码** - 自动检测记忆类型和重要性
- **遗忘曲线** - 基于艾宾浩斯曲线 + SM-2间隔重复算法
- **多维检索** - 关键词、时间线、分类、关联检索
- **项目独立** - 每个项目独立记忆，可汇总导出

## 目录结构（v3.2 新设计）

```
.memory/
├── 📂 memories/              # 人类可读的记忆内容
│   ├── decisions/            # 决策记录 (*.md)
│   ├── knowledge/            # 知识记忆 (*.md)
│   ├── preferences/          # 偏好设置 (*.md)
│   ├── patterns/             # 成功模式 (*.md)
│   ├── procedural/           # 流程技能 (*.md)
│   ├── episodic/             # 情景事件 (*.md)
│   └── milestones/           # 里程碑 (*.md)
│
├── 📂 system/                # 系统文件（智能体使用）
│   ├── config.yaml           # 配置文件
│   ├── index.json            # 主索引
│   ├── associations.json     # 关联索引
│   ├── forgetting.json       # 遗忘追踪
│   ├── json_memories/        # JSON存储（机器可读）
│   ├── indexes/              # 索引文件
│   │   ├── keyword_index.json
│   │   ├── timeline_index.json
│   │   ├── category_index.json
│   │   └── association_graph.json
│   └── short_term/           # 短期记忆
│
├── archive/                  # 归档
└── backups/                  # 备份
```

**设计理念**：
- `memories/` 目录存放人类可读的 Markdown 文件，方便直接查看和编辑
- `system/` 目录存放系统使用的 JSON 文件和索引，智能体操作时使用
- 双重存储确保既方便人类阅读，又支持高效的机器检索

## 快速开始

### 1. 初始化

```bash
# 在项目根目录执行
python scripts/init_memory.py

# 或指定项目名称
python scripts/init_memory.py -n "我的项目"

# 强制重新初始化
python scripts/init_memory.py --force
```

### 2. 保存记忆

```bash
# 自动检测类型
python scripts/memory_manager.py --save "API地址是 https://api.example.com"

# 添加偏好（保存到总体记忆）
python scripts/memory_manager.py --add-preference "代码风格使用4空格缩进"

# 添加决策（保存到项目记忆）
python scripts/memory_manager.py --add-decision "使用PostgreSQL" "需要JSON支持"

# 添加模式（保存到总体记忆）
python scripts/memory_manager.py --add-pattern "先写测试再写代码效率更高"
```

### 3. 检索记忆

```bash
# 关键词检索
python scripts/memory_retrieval.py -q "认证"

# 时间线检索
python scripts/memory_retrieval.py -q "2024-01" -M timeline

# 分类检索
python scripts/memory_retrieval.py -q "技术" -M category

# 模糊检索
python scripts/memory_retrieval.py -q "数据" -M fuzzy
```

### 4. 管理记忆

```bash
# 查看状态
python scripts/memory_manager.py --status

# 巩固记忆
python scripts/memory_manager.py --consolidate

# 遗忘预览
python scripts/memory_manager.py --forget --dry-run

# 执行遗忘
python scripts/memory_manager.py --forget

# 导出记忆
python scripts/memory_manager.py --export backup.json
```

## 命令参考

| 命令 | 说明 |
|------|------|
| `/memory init` | 初始化记忆系统 |
| `/memory save <内容>` | 保存记忆（自动检测类型） |
| `/memory add-preference <内容>` | 添加偏好（总体记忆） |
| `/memory add-decision <决策> <原因>` | 添加决策（项目记忆） |
| `/memory add-pattern <内容>` | 添加模式（总体记忆） |
| `/memory recall <查询>` | 检索记忆 |
| `/memory consolidate` | 巩固记忆 |
| `/memory forget` | 执行遗忘机制 |
| `/memory status` | 查看状态 |
| `/memory export <文件>` | 导出记忆 |

## 记忆类型

### 总体记忆（跨项目共享）

| 类型 | 说明 | 示例 |
|------|------|------|
| **preference** | 用户偏好 | "代码风格使用4空格缩进" |
| **pattern** | 成功模式 | "先写测试再写代码效率更高" |
| **knowledge** | 通用知识 | "JWT是一种认证机制" |
| **procedural** | 流程技能 | "Git工作流：main→feature→PR" |

### 项目记忆（项目特定）

| 类型 | 说明 | 示例 |
|------|------|------|
| **decision** | 决策记录 | "选择PostgreSQL因为需要JSON支持" |
| **episodic** | 事件经历 | "今天修复了登录Bug" |
| **config** | 项目配置 | "API基础URL是 https://api.example.com" |
| **milestone** | 里程碑 | "v1.0发布日期" |

## 双层记忆架构

```
总体记忆 (~/agent_memory)          项目记忆 (./.memory)
┌─────────────────────┐           ┌─────────────────────┐
│  跨项目通用知识       │ ──────→  │  项目特定上下文       │
│  用户偏好和习惯       │   同步    │  架构决策           │
│  常用工作流程         │           │  Bug修复记录        │
│  工具配置            │           │  项目进度           │
└─────────────────────┘           └─────────────────────┘
```

- **总体记忆**：存储跨项目的通用知识、偏好和技能，自动同步到各项目
- **项目记忆**：存储项目特定的上下文、决策和事件，继承总体记忆

## 遗忘曲线

使用幂函数衰减模型：

```
R(t) = S × (1 + c×t)^(-a) × modifiers

R(t) = 时间t后的保留率
S = 记忆强度 (0-10)
c = 衰减系数 (默认0.5)
t = 时间（天）
```

结合SM-2间隔重复算法计算最佳复习时间。

## 配置

编辑 `.memory/system/config.yaml` 自定义：

```yaml
memory_system:
  forgetting:
    base_half_life: 7      # 基础半衰期（天）
    min_retention: 0.1     # 最小保留率

  consolidation:
    strength_boost: 1.2    # 巩固强度加成
    half_life_multiplier: 1.5

  auto_encoding:
    enabled: true          # 自动编码开关
```

## 与Claude Code集成

在 `.claude/settings.json` 中添加Hook：

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": { "toolName": "ExitPlanMode" },
        "hooks": [
          {
            "type": "command",
            "command": "python .memory/scripts/memory_manager.py --consolidate"
          }
        ]
      }
    ]
  }
}
```

## 依赖

- Python >= 3.8
- 可选: pyyaml, jsonschema

## 更新日志

### v3.2.0
- 新增人类可读目录结构设计
- `memories/` 目录存放 Markdown 文件
- `system/` 目录存放系统文件
- 改进 Windows 编码兼容性
- 优化目录结构文档

### v3.1.0
- 新增双层记忆架构
- 支持总体记忆和项目记忆
- 自动层级检测
- 跨项目知识同步

### v3.0.0
- 初始版本
- 双重存储
- 自动编码
- 遗忘曲线
- 多维检索

## License

MIT License
