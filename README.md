# Hermes Knowledge Calibrator

**让 Agent 从「自己判断好不好」变成「对照外部证据判断」。**

> Hermes Agent skills + 知识库MCP + 衰减机制 + 进化核心
> 一套完整的 Agent 外部校准体系

---

## 设计理念

### 问题

LLM Agent 最大的幻觉不是编造事实，是**对自己判断的过度自信**。

当你问 Agent「你做对了吗」，它的答案永远是「当然」。MIRROR 基准测试证实：LLM 的自信错误率高达 **0.600**，而单纯给它看自己的校准分数**没有任何改善效果**——必须靠外部架构约束。

### 解法

我们不给 Agent 装上更好的眼睛，而是给它一面镜子——**知识库作为独立的外部真值源，Agent 能查不能改**。

```
Know（执行前查约束）
  → Act（执行）
    → Check（对照知识库逐条验收）
      → Learn（记录/沉淀）
```

关键设计：**知识库存「约束」不存「答案」**。不是告诉 Agent「怎么做」，而是告诉它「什么条件必须满足」。Agent 必须自己想办法达到标准。

### 反降智

为了防止 Agent 退化成知识库转发器，我们设计了 6 道防线：
- 约束不答案（核心原则）
- 查询结果带置信度指示器
- 独立推理优先条款
- 查询频次自限（只在关键节点查）
- 上下文配额保护（limit=5）
- 条目质量门控（写入前检查）

---

## 架构

```
Hermes Agent（调度层）
  │
  ├── Skills 层（执行策略）
  │   ├── knowledge-calibrator → 校准协议
  │   ├── knowledge-populator → 知识库填充
  │   ├── evolution-attribution → 归因引擎
  │   ├── evolution-discover → 发现引擎
  │   └── extract-learnings → 经验提取
  │
  ├── MCP 工具层（只读）
  │   └── knowledge_mcp.py → 4个只读工具
  │       ├── knowledge_search（FTS5 + type过滤）
  │       ├── knowledge_semantic_search（可选，需fastembed）
  │       ├── knowledge_list
  │       └── knowledge_get
  │
  ├── 衰减机制（scripts/）
  │   ├── decay-check.py → 有效分评估
  │   ├── evolution_gate.py → 三级门控
  │   └── utility_tracker.py → 执行统计 + 保护期
  │
  └── 知识库（SQLite FTS5）
      └── source_type 分类：rule/checklist/trap/standard/case/reference
```

---

## 快速开始

### 1. 创建知识库

```sql
sqlite3 ~/.hermes/knowledge.db < schema.sql
```

### 2. 注册 MCP 服务器

```bash
hermes mcp add knowledge --command python3 \\
  --args ~/.hermes/scripts/knowledge_mcp.py
```

### 3. 安装 Skills

```bash
hermes skills install knowledge-calibrator
hermes skills install knowledge-populator
```

### 4. 启动会话

```bash
hermes -s knowledge-calibrator
```

Agnet 会自动在任务执行前查知识库拿标准，执行后对照标准逐条验收。

---

## 进化核心（可选）

当校准体系稳定后，可以启用进化核心，让 Skill 库自进化：

```
cron: 每周一9:00自动扫描
  ├── 衰减检查 → 低分Skill自动归档
  ├── 发现扫描 → 寻找合并/新建机会
  ├── 归因分析 → 定位失败根因
  └── 经验提取 → 从对话中提炼可复用知识
```

安装进化 skills：

```bash
hermes skills install evolution-attribution
hermes skills install evolution-coordinator
hermes skills install extract-learnings
```

---

## 条目规范

| source_type | 行为 |
|-------------|------|
| `rule` | 硬性规则，必须遵守，违反需说明理由 |
| `checklist` | 检查清单，执行后逐条对照 |
| `trap` | 已知陷阱，执行中特别留意 |
| `standard` | 评审标准，用于判断输出质量 |
| `case` | 案例参考，仅供参考不强制 |

每条知识库条目带 `confidence`、`last_verified`、`usage_count` 等元数据，配合衰减机制自动标记过期条目。

---

## 设计参考

- **Memento-Skills**（arXiv 2603.18743）— 外部技能库驱动自进化
- **MIRROR Benchmark**（arXiv 2604.19809）— 外部校准降错76%
- **Superpowers**（Codex plugin）— Skill 调度策略启发
- **claude-memory**（Claudest）— 经验提取的双agent模式

---

## License

MIT
