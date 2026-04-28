---
name: agent-memory
version: 3.2.0
description: >-
  智能体记忆管理系统 v3.2，模拟人脑记忆模型。
  支持双层记忆架构（总体记忆+项目记忆）、双重存储(MD+JSON)、自动编码检测、
  遗忘曲线+SM-2间隔重复、多维检索(关键词/时间线/分类/关联)、人类可读目录结构。
  8种记忆类型：preference/pattern/knowledge/procedural/decision/episodic/config/milestone。
  总体记忆路径可配置，支持跨项目知识共享和自动同步。
metadata:
  emoji: "🧠"
  features:
    - "双层记忆架构"
    - "双重存储(MD+JSON)"
    - "自动编码检测"
    - "遗忘曲线+SM-2"
    - "多维检索"
    - "人类可读目录结构"
author: Memory System Team
---

# ============================================
# 双层记忆架构
# ============================================
memory_architecture:
  # 总体记忆 - 跨项目的通用知识和偏好
  global:
    description: "总体记忆，存储跨项目的通用知识、偏好和技能"
    path: "~/.agent_memory"  # 可配置，默认在用户目录
    scope: "global"
    use_cases:
      - "通用编程知识"
      - "用户偏好和习惯"
      - "跨项目的工作流程"
      - "常用工具配置"
    auto_sync: true          # 自动同步到项目记忆

  # 项目记忆 - 项目特定的上下文
  project:
    description: "项目记忆，存储项目特定的上下文和决策"
    path: ".memory"          # 项目目录下
    scope: "project"
    use_cases:
      - "项目架构决策"
      - "项目特定配置"
      - "Bug修复记录"
      - "项目进度和里程碑"
    inherit_from_global: true  # 继承总体记忆

  # 记忆层级关系
  hierarchy:
    - level: 0
      name: "总体记忆"
      path: "global_path"
      description: "最顶层，所有项目共享"
    - level: 1
      name: "项目记忆"
      path: "project_path"
      description: "项目级别，继承总体记忆"

# ============================================
# 触发配置
# ============================================
triggers:
  commands:
    - /memory          # 主命令
    - /记忆            # 中文别名
  keywords:
    save:
      - "记住"
      - "记下来"
      - "保存这个"
      - "重要"
    recall:
      - "回忆"
      - "记得吗"
      - "之前说过"
      - "查一下记忆"
    forget:
      - "忘记"
      - "删除记忆"
      - "清理记忆"

# ============================================
# 命令定义
# ============================================
commands:
  # 初始化
  init:
    description: "初始化记忆系统"
    usage: "/memory init [--global|--project]"
    script: "python scripts/init_memory.py"
    examples:
      - "/memory init"                    # 同时初始化总体和项目记忆
      - "/memory init --global"           # 仅初始化总体记忆
      - "/memory init --project"          # 仅初始化项目记忆

  # 配置总体记忆路径
  config:
    description: "配置总体记忆路径"
    usage: "/memory config --global-path <路径>"
    script: "python scripts/memory_manager.py --config-global <路径>"
    examples:
      - "/memory config --global-path ~/.agent_memory"
      - "/memory config --global-path D:/memory_store"

  # 保存记忆
  save:
    description: "保存记忆（自动检测类型和层级）"
    usage: "/memory save <内容> [--scope global|project]"
    script: "python scripts/memory_manager.py --save <内容> [--scope global|project]"
    examples:
      - "/memory save API地址是 https://api.example.com"        # 自动判断层级
      - "/memory save 我喜欢用4空格缩进 --scope global"          # 保存到总体记忆
      - "/memory save 今天修复了登录Bug --scope project"        # 保存到项目记忆

  # 添加偏好（自动保存到总体记忆）
  add-preference:
    description: "添加用户偏好（保存到总体记忆）"
    usage: "/memory add-preference <偏好内容>"
    script: "python scripts/memory_manager.py --add-preference <内容>"
    examples:
      - "/memory add-preference 代码风格使用4空格缩进"
      - "/memory add-preference 优先使用TypeScript"

  # 添加决策（自动保存到项目记忆）
  add-decision:
    description: "添加决策记录（保存到项目记忆）"
    usage: "/memory add-decision <决策> --rationale <原因>"
    script: "python scripts/memory_manager.py --add-decision <决策> <原因>"
    examples:
      - "/memory add-decision 使用PostgreSQL --rationale 需要JSON支持"

  # 添加模式（自动保存到总体记忆）
  add-pattern:
    description: "添加成功模式（保存到总体记忆）"
    usage: "/memory add-pattern <模式描述>"
    script: "python scripts/memory_manager.py --add-pattern <内容>"
    examples:
      - "/memory add-pattern 先写测试再写代码，效率更高"

  # 检索记忆
  recall:
    description: "检索记忆（默认搜索所有层级）"
    usage: "/memory recall <查询> [--scope global|project|all]"
    script: "python scripts/memory_retrieval.py -q <查询> [--scope global|project]"
    examples:
      - "/memory recall 认证"                    # 搜索所有层级
      - "/memory recall 编码风格 --scope global"  # 仅搜索总体记忆
      - "/memory recall Bug修复 --scope project"  # 仅搜索项目记忆

  # 同步记忆
  sync:
    description: "同步总体记忆到当前项目"
    usage: "/memory sync"
    script: "python scripts/memory_manager.py --sync"
    examples:
      - "/memory sync"

  # 巩固记忆
  consolidate:
    description: "巩固记忆"
    usage: "/memory consolidate [--scope global|project|all]"
    script: "python scripts/memory_manager.py --consolidate [--scope global|project]"
    examples:
      - "/memory consolidate"
      - "/memory consolidate --scope global"

  # 遗忘管理
  forget:
    description: "执行遗忘机制"
    usage: "/memory forget [--scope global|project] [--dry-run]"
    script: "python scripts/memory_manager.py --forget [--dry-run]"
    examples:
      - "/memory forget --dry-run"
      - "/memory forget --scope project"

  # 查看状态
  status:
    description: "查看记忆系统状态"
    usage: "/memory status [--scope global|project|all]"
    script: "python scripts/memory_manager.py --status"
    examples:
      - "/memory status"
      - "/memory status --scope global"

  # 导出导入
  export:
    description: "导出记忆"
    usage: "/memory export [文件名] [--scope global|project|all]"
    script: "python scripts/memory_manager.py --export <文件名>"
    examples:
      - "/memory export backup.json"
      - "/memory export global_backup.json --scope global"

  import:
    description: "导入记忆"
    usage: "/memory import <文件> [--scope global|project]"
    script: "python scripts/memory_manager.py --import <文件>"
    examples:
      - "/memory import backup.json"

  # 复习提醒
  review:
    description: "获取需要复习的记忆"
    usage: "/memory review [--scope global|project|all]"
    script: "python scripts/memory_manager.py --review"
    examples:
      - "/memory review"

# ============================================
# 记忆类型定义
# ============================================
memory_types:
  # 总体记忆类型（跨项目）
  global_types:
    preference:
      description: "用户偏好和习惯"
      scope: "global"
      examples:
        - "用户喜欢使用4空格缩进"
        - "优先使用函数式编程风格"
      auto_save_to: "global"

    pattern:
      description: "成功的模式和最佳实践"
      scope: "global"
      examples:
        - "先写测试再写代码效率更高"
        - "小步提交更容易回滚"
      auto_save_to: "global"

    knowledge:
      description: "通用知识"
      scope: "global"
      examples:
        - "JWT是一种认证机制"
        - "React是前端框架"
      auto_save_to: "global"

    procedural:
      description: "通用流程和技能"
      scope: "global"
      examples:
        - "Git工作流：main→feature→PR"
        - "代码审查流程"
      auto_save_to: "global"

  # 项目记忆类型（项目特定）
  project_types:
    decision:
      description: "项目决策及其原因"
      scope: "project"
      examples:
        - "选择PostgreSQL因为需要JSON支持"
        - "使用React因为团队熟悉"
      auto_save_to: "project"

    episodic:
      description: "项目事件和经历"
      scope: "project"
      examples:
        - "今天修复了登录Bug"
        - "上周完成了用户模块重构"
      auto_save_to: "project"

    config:
      description: "项目配置"
      scope: "project"
      examples:
        - "API基础URL是 https://api.example.com"
        - "数据库连接字符串"
      auto_save_to: "project"

    milestone:
      description: "项目里程碑"
      scope: "project"
      examples:
        - "v1.0发布日期"
        - "用户模块完成"
      auto_save_to: "project"

# ============================================
# 自动层级判断规则
# ============================================
scope_detection:
  enabled: true
  rules:
    # 总体记忆关键词
    global_markers:
      - "我喜欢"
      - "我偏好"
      - "一般用"
      - "通常"
      - "习惯"
      - "总是"
      - "标准流程"
      - "最佳实践"

    # 项目记忆关键词
    project_markers:
      - "今天"
      - "这个项目"
      - "本项目"
      - "当前项目"
      - "修复了"
      - "完成了"
      - "决定使用"
      - "选择了"

  # 类型默认层级
  type_default_scope:
    preference: "global"
    pattern: "global"
    knowledge: "global"      # 可根据内容判断
    procedural: "global"     # 可根据内容判断
    decision: "project"
    episodic: "project"
    config: "project"

# ============================================
# 存储配置
# ============================================
storage:
  # 总体记忆路径（可配置）
  global_path:
    default: "~/.agent_memory"
    configurable: true
    env_var: "AGENT_MEMORY_GLOBAL_PATH"
    description: "总体记忆存储路径，可通过环境变量或配置文件修改"

  # 项目记忆路径
  project_path:
    default: ".memory"
    configurable: false
    description: "项目记忆存储路径，固定在项目目录下"

  # 双重存储
  dual_storage: true
  markdown:
    enabled: true
    human_readable: true
    description: "人类可读的记忆文件，存储在 memories/ 目录"
  json:
    enabled: true
    machine_readable: true
    validate_schema: true
    description: "机器可读的记忆文件，存储在 system/json_memories/ 目录"

  # 目录结构（v3.2 新设计）
  # 人类可读和系统文件分离
  structure:
    # 项目记忆结构
    project:
      base: ".memory"
      human_readable:
        base: "memories"
        description: "人类可读的记忆内容"
        directories:
          decisions: "decisions"       # 决策记录
          knowledge: "knowledge"       # 知识记忆
          preferences: "preferences"   # 偏好设置
          patterns: "patterns"         # 成功模式
          procedural: "procedural"     # 流程技能
          episodic: "episodic"         # 情景事件
          milestones: "milestones"     # 里程碑
      system:
        base: "system"
        description: "系统文件（智能体使用）"
        directories:
          json_memories: "json_memories"  # JSON存储
          indexes: "indexes"              # 索引文件
          short_term: "short_term"        # 短期记忆
          config: "config.yaml"           # 配置文件
          index: "index.json"             # 主索引
      other:
        archive: "archive"           # 归档
        backups: "backups"           # 备份

    # 总体记忆结构（类似）
    global:
      base: "{global_path}"
      human_readable:
        base: "memories"
        directories:
          preferences: "preferences"
          patterns: "patterns"
          knowledge: "knowledge"
          procedural: "procedural"
      system:
        base: "system"
        directories:
          json_memories: "json_memories"
          indexes: "indexes"
          short_term: "short_term"

# ============================================
# 检索配置
# ============================================
recall:
  # 默认搜索范围
  default_scope: "all"      # global / project / all

  # 搜索优先级
  priority:
    - "project"              # 项目记忆优先
    - "global"               # 总体记忆次之

  methods:
    keyword:
      description: "关键词检索"
      algorithm: "TF-IDF + 强度加权"
    timeline:
      description: "时间线检索"
    category:
      description: "分类检索"
    association:
      description: "关联检索"

# ============================================
# 同步配置
# ============================================
sync:
  enabled: true
  # 同步方向
  direction: "global_to_project"  # 总体记忆同步到项目

  # 同步内容
  sync_types:
    - "preference"
    - "pattern"
    - "procedural"

  # 同步时机
  triggers:
    - "project_init"         # 项目初始化时
    - "session_start"        # 会话开始时
    - "explicit_request"     # 显式请求时

# ============================================
# 遗忘曲线配置
# ============================================
forgetting:
  enabled: true
  formula: "R(t) = S × (1 + c×t)^(-a) × modifiers"
  params:
    base_half_life: 7
    min_retention: 0.1

  # 不同层级的不同参数
  scope_params:
    global:
      half_life_multiplier: 1.5   # 总体记忆半衰期更长
      importance_threshold: 6     # 总体记忆重要性阈值更高
    project:
      half_life_multiplier: 1.0   # 项目记忆正常衰减
      importance_threshold: 4

# ============================================
# 巩固配置
# ============================================
consolidation:
  triggers:
    session_end: true
    threshold_reached: true
    explicit_request: true

  effects:
    strength_boost: 1.2
    half_life_multiplier: 1.5

  # 不同层级的巩固策略
  scope_strategy:
    global:
      auto_consolidate: false     # 总体记忆需要显式巩固
      optimal_time: "22:00"
    project:
      auto_consolidate: true      # 项目记忆自动巩固
      optimal_time: "session_end"

# ============================================
# 自动编码配置
# ============================================
auto_encoding:
  enabled: true
  # 自动检测层级
  auto_scope_detection: true

  type_markers:
    episodic: ["修复", "解决", "完成", "实现", "今天", "昨天"]
    procedural: ["步骤", "流程", "方法", "先", "然后", "最后"]
    preference: ["喜欢", "偏好", "习惯", "倾向", "更喜欢"]
    decision: ["决定", "选择", "采用", "因为", "原因是"]

  importance_markers:
    high: ["重要", "关键", "必须", "记住", "切记"]
    medium: ["注意", "需要", "建议", "推荐"]
    low: ["顺便", "可能", "也许"]

# ============================================
# 行为钩子
# ============================================
hooks:
  on_session_start:
    - action: load_global_memory
      description: "加载总体记忆"
    - action: load_project_memory
      description: "加载项目记忆"
    - action: sync_global_to_project
      description: "同步总体记忆到项目"

  on_session_end:
    - action: save_session
      description: "保存会话记忆"
    - action: auto_consolidate_project
      description: "自动巩固项目记忆"

  on_project_init:
    - action: create_project_memory
      description: "创建项目记忆目录"
    - action: sync_from_global
      description: "从总体记忆同步"

# ============================================
# 输出模板
# ============================================
templates:
  save_success: |
    ✅ 记忆已保存
    📁 层级: {scope}
    📝 类型: {memory_type}
    🆔 ID: {memory_id}
    💪 强度: {strength:.1f}

  recall_result: |
    📝 找到 {count} 条相关记忆:

    【项目记忆】({project_count}条)
    {project_memories}

    【总体记忆】({global_count}条)
    {global_memories}

  status_report: |
    📊 记忆系统状态

    🌐 总体记忆 ({global_path})
    ├── 偏好: {preference_count} 条
    ├── 模式: {pattern_count} 条
    ├── 知识: {knowledge_count} 条
    └── 程序: {procedural_count} 条
    └── 总计: {global_total} 条

    📁 项目记忆 ({project_path})
    ├── 决策: {decision_count} 条
    ├── 事件: {episodic_count} 条
    ├── 配置: {config_count} 条
    └── 总计: {project_total} 条

    💪 平均强度: {avg_strength:.2f}

# ============================================
# 依赖
# ============================================
dependencies:
  python: ">=3.8"
  packages:
    required: []
    optional:
      - pyyaml
      - jsonschema

# ============================================
# 脚本使用说明
# ============================================

## 目录结构（v3.2）

记忆系统采用人类可读和系统文件分离的设计：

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

## 脚本文件

| 脚本 | 功能 | 主要命令 |
|------|------|---------|
| `scripts/memory_manager.py` | 核心管理脚本 | init, save, recall, consolidate, forget, status |
| `scripts/memory_retrieval.py` | 检索工具 | search, timeline, category, fuzzy |
| `scripts/forgetting_curve.py` | 遗忘曲线计算 | simulate, calculate |
| `scripts/init_memory.py` | 初始化脚本 | init |

## 执行方式

智能体在处理 `/memory` 命令时，会根据上述 `script` 字段调用对应的Python脚本：

```bash
# 示例：用户输入 /memory save "API地址是..."
# 智能体执行：
python scripts/memory_manager.py --save "API地址是..."

# 示例：用户输入 /memory recall "认证"
# 智能体执行：
python scripts/memory_retrieval.py -q "认证"
```

## 脚本参数说明

### memory_manager.py

```bash
python scripts/memory_manager.py [选项]

选项:
  --init                  初始化记忆系统
  --config-global PATH    配置总体记忆路径
  --save CONTENT          保存记忆
  --scope global|project  指定层级
  --add-preference TEXT   添加偏好
  --add-decision DEC RAT  添加决策
  --add-pattern TEXT      添加模式
  --recall QUERY          检索记忆
  --sync                  同步总体记忆到项目
  --consolidate           巩固记忆
  --forget                执行遗忘
  --dry-run               仅预览不执行
  --status                查看状态
  --export FILE           导出记忆
```

### memory_retrieval.py

```bash
python scripts/memory_retrieval.py [选项]

选项:
  -q, --query QUERY       查询内容
  -M, --method METHOD     检索方法: keyword/timeline/category/association/fuzzy
  -l, --limit N           结果数量限制
  -v, --verbose           详细输出
```

## 工作目录

脚本默认在项目根目录执行，会自动查找 `.memory/` 目录。
总体记忆路径通过环境变量 `AGENT_MEMORY_GLOBAL_PATH` 或配置文件指定。