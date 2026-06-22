---
name: extract-learnings
description: "经验提取——从近期对话和任务执行中提炼可复用的知识，写入知识库。双agent并行：一个审查已有知识是否过时，一个发现新知识。"
version: 1.0.0
author: 辉辉
metadata:
  hermes:
    tags: [evolution, learning, knowledge-base, meta-cognition]
---

# 经验提取协议 — Extract Learnings

## 核心理念

> 每完成一件有复杂度的事，至少提炼一条可复用的知识。不是"记录发生了什么"，是"下次做什么能更好"。

## 触发时机

- 辉辉说「记住这个」「这条记下来」「提取经验」
- 复杂任务完成后（Check环节发现新标准）
- Cron周度扫描自动触发（与evolution-coordinator联动）
- skill归因后确认为有效模式

## 知识层级

| 层级 | 位置 | 加载方式 | 适合放什么 |
|------|------|---------|-----------|
| L0（人格） | SOUL.md | 每次加载 | 铁柱的行为偏好 |
| L1（项目） | AGENTS.md / .hermes.md | 项目内加载 | 项目级约定/陷阱 |
| L2（动态） | memory tool | 每次加载 | 辉辉的当前偏好、动态事实 |
| L3（稳定）| knowledge.db constraint | 按需查询（type=calibrate） | 可复用的标准/规范/陷阱 |
| Meta（技能） | hermes skills | 按需加载 | 可重复的工作流 |

**提取的重点是L3和Meta**——能在未来任务中直接用来校准agent决策的知识。

## 工作流

### Phase 1：上下文快照

1. 查最近5条知识库条目（了解已有知识，避免重复）
2. 查最近3次session摘要（了解近期工作内容）
3. 查当前加载的skill列表（了解已有能力）

### Phase 2：双agent并行（delegate_task）

派两个子agent并行工作：

**子agent A — 知识审计（Knowledge Auditor）**
- 读取知识库中source_type为rule/standard/checklist/trap的条目
- 审查：哪些条目已过时？哪些功能重叠？哪些从未被使用？
- 标记：STALE（过时）/ REDUNDANT（冗余）/ LOW-VALUE（低价值）/ MERGE（可合并）
- 按优先级排序，输出建议列表

**子agent B — 信号发现（Signal Discoverer）**
- 分析近期任务执行记录
- 寻找可复用的模式：debug技巧、配置陷阱、架构决策、工作流优化
- 每个候选必须满足：agent将来会受益 + 可写为可执行的约束/标准
- 排除：代码里能读到的信息、一次性事件、无规律的偶然错误
- 输出候选列表，每个候选带建议的source_type和置信度

**子agent派发优化（辉辉的耐心约束）：**
- 直接在context参数中给足全部数据，不让子agent自己搜索/查询
- 子agent的goal写清楚输出格式（每行一个、带标记），避免自由文本
- timeout设180s（简单任务60s，复杂任务300s）
- 如果子agent超过60秒没返回，用户会产生等待焦虑

### Phase 3：综合与建议

合并两个子agent的结果：

1. 去重（信号发现的结果不与已有知识重复）
2. 排序：高影响/高频场景的候选优先
3. 限制：每次至少处理2条（删+加），最多5条
4. 生成建议，通过clarify让辉辉批量确认

优先级规则：
- 先处理审计发现（退休/合并）→ 再添加新知识
- 避免知识库无序膨胀

### Phase 4：执行

辉辉确认后：
1. REMOVE → knowledge.py delete（或标记stale）
2. MERGE → 合并内容，删除旧条目
3. ADD → knowledge.py add 写入新条目，设置source_type/confidence=0.7
4. UPDATE confidence → 根据使用反馈调整

## 内容质量标准

每条候选必须通过以下检查：
- [ ] agent将来会受益于知道这个吗？
- [ ] 已压缩到最简形式了吗？
- [ ] 是可复用的原则，不是一次性事件？
- [ ] 不是代码里能读到的信息？
- [ ] 不是已有知识库条目的重复？
