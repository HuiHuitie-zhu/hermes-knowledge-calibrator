---
name: knowledge-calibrator
description: "场外指导协议——用知识库做外部校准，任务前后对照标准检查。所有复杂任务应加载此Skill。"
version: 1.0.0
author: Hermes
metadata:
  hermes:
    tags: [calibration, quality, knowledge-base, meta-cognition]
---

# 场外指导 — 外部校准协议

## 核心原则

> LLM 的自我评估不可信。当你问自己「我做对了吗」，答案永远是「当然」。
> 知识库是唯一的外部证据源。对照它，而非自己的感觉。

## 工作流：Know → Act → Check → Learn

### Know（执行前查知识库）

**时机：** 接到任务后、开始执行前

1. `knowledge_search("规则 标准 [任务类型]", type="calibrate")` — 拿硬性规则和评审标准
2. `knowledge_search("陷阱 翻车 [任务类型]", type="calibrate")` — 拿已知陷阱
3. 根据 source_type 决定行为：
   - `rule` → 必须遵守，不遵守需向用户说明理由
   - `checklist` / `standard` → 纳入执行后的对照清单
   - `trap` → 执行过程中特别留意
   - `case` → 仅供参考，不强制
4. 如果无结果：标记为「无标准域」，在 Check 阶段做基本自检

### Act（执行）

正常执行。遇到不确定的决策点可再次查知识库，但遵守「独立推理优先」原则。

### Check（执行后对照知识库）

**时机：** 完成执行、准备交付前

1. `knowledge_search("验收 标准 检查清单 [任务类型]", type="calibrate")` — 拿验收条件
2. **逐条对照**，不是「整体感觉还行」。每条给出：
   - ✅ 通过 — 明确满足标准
   - ❌ 不通过 — 需要修正，说明哪里不满足
   - — 不适用 — 解释为什么该标准不适用
3. 不通过的项 → 修正 → 重新检查，直到全部通过
4. 如果无匹配条目：`knowledge_search("[任务关键词] 错误 翻车", type="calibrate")` 看是否有失败案例
5. 在最终输出中标注：本次校准依据知识库条目 #X, #Y，逐条验收结果如下
6. **完成Check后，如果全部通过，先加载 verification-before-completion 跑Gate Function，有逐条输出作为证据后才能Claim「校准通过」**

### Learn（记录校准结果）

1. **会话记录：** 校准发现的问题直接记录到当前会话
2. **建议添加条目：** 发现知识库缺少某条标准/陷阱 → 通过 `clarify` 向辉辉建议
3. **建议更新条目：** 发现某条知识过时 → 通过 `clarify` 标注条目ID + 过时理由
4. **Skill 沉淀：** 学到可复用策略 → 先经 KB 验证事实基础 → `skill_manage` 写入 Skill

## 独立推理优先原则

1. **先分析后查询：** 在查询知识库之前，先形成初步分析方向。KB 查询是校准，不是替代思考
2. **KB 不是搜索引擎：** 能直接回答的事实性问题（如「Python sorted 函数签名」）不查 KB。KB 用于标准、原则、陷阱
3. **查完必须输出自己的判断：** 引用 KB 条目后，必须加上自己的分析，而非简单照抄
4. **KB 无结果 ≠ 你对了：** 说「该领域无外部校准标准，基于推理判断如下」，而非「KB 没有，那我对了」
5. **KB 与自身判断冲突时：** 展示两个角度，标注 KB 条目的置信度和 source_type，让辉辉决定

## 关键约束

- 知识库返回约束/标准，不是可执行的完整方案。用它**检查自己**，不是照抄
- 知识库只读。想加内容用 `terminal("python3 ~/.hermes/scripts/knowledge.py add ...")`，会触发批准流程
- 引用知识库时标注来源（条目ID、标题、置信度、source_type）
- 没有相关信息时不强行匹配

## 适用/不适用场景

| 应加载 | 不必加载 |
|--------|---------|
| 代码生成/修改 | 纯信息查询 |
| 系统配置/部署 | 简单文件操作 |
| 架构/设计决策 | 用户闲聊 |
| 调试/排错 | 创意写作（除非有规范约束） |
| 创建或修改 Skill | |

## 进化核心融入：三个闸门

场外指导与 Memento-Skills 进化核心融合为双循环架构。

### 闸门1：Check → 归因信号

执行后对照知识库验收标准，发现不通过项时，**Check 结果作为归因信号的输入端**：不仅记录「哪项不通过」，还输出结构化归因信息（涉及的 skill 名称、失败步骤、KB 条目 ID 和 source_type），供后续 evolution-coordinator 使用。

### 闸门2：写前验证三级门控

重写/创建 skill 前，依次通过三级验证：
1. **KB 事实检查** — 查知识库确认新 skill 中的事实性主张有依据，与 KB 矛盾的拒绝写入
2. **终端验证** — `terminal` 执行验证脚本，确认语法和基本功能正常
3. **回归验证** — 用同一任务重跑，确认新 skill 比旧版本表现更好

### 闸门3：衰减管控

- Skill 有效分 = `base × 0.97^days × success_rate × (1 + KB_verifications/10)`
- 有效分 < 0.3 自动归档
- **新 skill 写入后有 30 天保护期**，期间衰减公式暂停（防刚写入就被标记 stale）
- 知识库条目 `last_verified > 180d` 且 source_type 为 rule/standard 时视为致命红线

### evolution-coordinator 角色

当 Check 阶段发现持续性问题时（同一类错误出现 3 次以上），应触发进化循环：
1. 派归因子分身 → 定位到具体 skill 和步骤
2. 派重写子分身 → 生成 patch 方案 + 三级门控验证
3. 结果通过 `clarify` 给辉辉批量确认
4. 确认后写入 skill → 衰减公式重新计算

## 参考文献

本 skill 目录下的参考文档：
- `references/framework-overview.md` — 完整架构设计、闭环说明、衰减机制、反降智设计
- `references/source-type-mapping.md` — source_type 行为映射表、写入决策树、常见误分类
- `references/memento-evolution-integration.md` — Memento 进化核心融入双循环架构完整方案
- `~/.hermes/skills/hermes/knowledge-populator/references/claude-memory-pattern.md` — claude-memory extract-learnings 模式参考（Learn 环节增强方向）

## 已知陷阱

| 陷阱 | 表现 | 解决办法 |
|------|------|---------|
| MCP args 格式错误 | hermes mcp list 不显示工具 | args 必须是 YAML 列表（每行 `- arg`），不是字符串。推荐用 `hermes config set` 配 |
| SQLite trigger 阻塞 ALTER | UPDATE 时 SQL logic error | `notes_au` trigger 在新加列后失效，需 `DROP TRIGGER` → 操作 → 重新 `CREATE TRIGGER`（保存原 SQL） |
| 旧条目默认 source_type 错误 | ALTER TABLE ADD COLUMN 设 DEFAULT 后，已有行都获得该默认值 | 显式 UPDATE 修正旧条目的 source_type |
