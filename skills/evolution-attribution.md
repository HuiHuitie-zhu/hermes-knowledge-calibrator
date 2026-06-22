---
name: evolution-attribution
description: "进化归因引擎——执行失败后，结合KB校准结果定位到具体skill和步骤，输出结构化归因报告"
version: 1.0.0
author: Hermes
metadata:
  hermes:
    tags: [evolution, attribution, meta-cognition]
scripts:
  attribution_runner: scripts/attribution_runner.py
---

# 进化归因引擎协议

## 触发条件

以下情况应触发归因分析：
1. Check环节显示：执行结果不符合KB标准，差距≥2项
2. 用户明确说「这个做错了」或「这个不对」
3. 同一类任务连续2次失败（需查阅当前会话历史）
4. utility_tracker显示某skill近期success_rate < 0.5

## 归因流程

### 输入
- 执行轨迹（任务描述 + 工具调用序列 + 输出）— 工具调用序列必须有，不能只有任务描述
- KB校准结果（对照条目的逐项通过/不通过）
- 当前加载的skill列表 — **优先从当前加载的skill中筛选**，再扩展至未加载的
- （可选）历史归因记录 — 避免对同一skill重复归因

### 流程

1. **筛选候选skill**：从当前加载的skill中选出与任务类型相关的。如果无加载skill命中，再扩至全部skill
2. **逐skill排查**：对每个候选skill，判断其SKILL.md中的指导是否被正确执行。引用KB校准结果做交叉验证
3. **定位根因**：
   - 是skill的内容本身有问题？ → root_type: skill_defect
   - 是agent执行时没按skill做？ → root_type: execution_deviation
   - 是skill遗漏了关键步骤？ → root_type: skill_gap
   - 是KB标准冲突导致矛盾？ → root_type: kb_conflict
4. **输出归因报告**（见产出物格式）。**报告必须标注每条结论是否引用了KB条目**（未引用KB的置信度上限0.7）

## 归因优先级规则

参考KB条目「归因优先级规则」：
1. 先查执行偏差（最常见）
2. 再查skill缺陷（次常见）
3. 再查skill遗漏（较少见）
4. 最后查KB冲突（极少见，但最严重）

### 置信度门槛
- 执行偏差：confidence > 0.7 即可认定
- skill缺陷：confidence > 0.85 才建议操作
- KB冲突：confidence > 0.9 才上报（最严重，需用户决定）

## 产出物格式

```json
{
  "task_id": "会话摘要或任务描述",
  "root_skill": "skill名称",
  "root_type": "execution_deviation | skill_defect | skill_gap | kb_conflict",
  "root_step": "SKILL.md中第几步",
  "kb_refs": ["引用的KB条目ID"],
  "evidence": "为什么定位到这里",
  "confidence": 0.0-1.0,
  "suggested_action": "patch | rewrite | discover | none"
}
```
