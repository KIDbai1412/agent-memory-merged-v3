# 快速开始指南
# Quick Start Guide

本指南帮助你在5分钟内开始使用记忆管理系统。

## 第一步：初始化

在你的项目根目录运行：

```bash
python scripts/init_memory.py -n "你的项目名"
```

这会创建 `.memory/` 目录和所有必要的文件。

## 第二步：保存记忆

### 自动保存（推荐）

系统会自动检测记忆类型：

```bash
# 知识记忆 - 包含"是"、"定义"等词
python scripts/memory_manager.py --save "API基础URL是 https://api.example.com"

# 情景记忆 - 包含"修复"、"完成"等词
python scripts/memory_manager.py --save "今天修复了登录页面的Safari兼容性问题"

# 程序记忆 - 包含"步骤"、"流程"等词
python scripts/memory_manager.py --save "部署流程：先测试再构建最后部署"
```

### 显式保存

```bash
# 添加偏好
python scripts/memory_manager.py --add-preference "代码风格使用4空格缩进"

# 添加决策（含原因）
python scripts/memory_manager.py --add-decision "使用PostgreSQL" "需要JSON支持和更好的性能"

# 添加模式
python scripts/memory_manager.py --add-pattern "先写测试再写代码，效率更高"
```

## 第三步：检索记忆

```bash
# 关键词检索
python scripts/memory_retrieval.py -q "API"

# 时间线检索
python scripts/memory_retrieval.py -q "今天" -M timeline

# 分类检索
python scripts/memory_retrieval.py -q "decision" -M category

# 详细输出
python scripts/memory_retrieval.py -q "登录" -v
```

## 第四步：管理记忆

```bash
# 查看状态
python scripts/memory_manager.py --status

# 巩固短期记忆
python scripts/memory_manager.py --consolidate

# 预览将被遗忘的记忆
python scripts/memory_manager.py --forget --dry-run

# 导出备份
python scripts/memory_manager.py --export backup.json
```

## 常用命令速查

| 操作 | 命令 |
|------|------|
| 初始化 | `python scripts/init_memory.py` |
| 保存 | `python scripts/memory_manager.py --save "内容"` |
| 检索 | `python scripts/memory_retrieval.py -q "关键词"` |
| 状态 | `python scripts/memory_manager.py --status` |
| 巩固 | `python scripts/memory_manager.py --consolidate` |
| 导出 | `python scripts/memory_manager.py --export backup.json` |

## 记忆类型对照

| 你想保存的内容 | 自动检测类型 | 示例 |
|---------------|-------------|------|
| 配置、知识点 | knowledge | "API地址是..." |
| Bug修复、事件 | episodic | "今天修复了..." |
| 操作流程 | procedural | "部署步骤：..." |
| 个人偏好 | preference | "我喜欢用..." |
| 技术决策 | decision | "选择X因为..." |
| 成功经验 | pattern | "发现...效果更好" |

## 下一步

1. 阅读 [README.md](../README.md) 了解完整功能
2. 查看 [memory_config.yaml](../memory_config.yaml) 自定义配置
3. 参考 [forgetting-curve.md](forgetting-curve.md) 了解遗忘机制

## 常见问题

**Q: 记忆保存在哪里？**

A: 双重存储：
- Markdown: `.memory/long_term/`, `.memory/episodic/`
- JSON: `.memory/json_memories/`

**Q: 如何修改记忆？**

A: 直接编辑Markdown文件，或删除JSON后重新保存。

**Q: 记忆会自动删除吗？**

A: 保留率低于10%的记忆会被归档到 `.memory/archive/`

**Q: 如何备份？**

A: 复制整个 `.memory/` 目录，或使用导出命令。
