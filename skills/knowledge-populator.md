---
name: knowledge-populator
description: "知识库填充协议——帮辉辉把经验/知识写入 knowledge.db，确保符合场外指导的条目规范"
version: 1.0.0
author: Hermes
metadata:
  hermes:
    tags: [knowledge-base, writing, quality]
---

# Knowledge Populator — 知识库填充协议

## 写入前检查：每一条都问自己

- [ ] 这是稳定知识（非临时性）吗？→ 临时信息不写
- [ ] 时效性长吗（非 API 版本号等快速变化的信息）？→ 版本号不写
- [ ] 有明确的适用边界吗？→ 在 content 中写明适用场景
- [ ] 这是约束/标准/陷阱，还是完整操作步骤？
      → 如果是完整步骤：改写为「应该满足的条件」，而非「应该执行的命令」
- [ ] 与现有条目语义重复吗？→ 用 `knowledge_semantic_search` 检查相似度 > 0.85 则拒绝

## source_type 选择指南

| source_type | 何时用 | agent 会怎么对待它 |
|-------------|--------|-------------------|
| rule | 硬性规则，必须遵守 | 必须遵守，违反需说明理由 |
| checklist | 可逐条执行的检查清单 | 执行后逐条对照 |
| trap | 已知的失败模式/坑 | 执行中特别留意 |
| standard | 评审/验收标准 | 用于判断输出质量 |
| case | 案例参考（成功/失败） | 仅供参考，不强制 |
| **reference** | **检索知识（文档/教程/参考资料）** | **按需查询，不走校准流程** |

## calibrate 域 vs retrieve 域

知识库分两套隔离的域名，通过 `type` 参数过滤：

| 域 | 类型 | 用途 | 查询方式 |
|----|------|------|---------|
| **calibrate** | rule/checklist/trap/standard/case | agent执行校准用（约束/标准/陷阱） | `knowledge_search(..., type="calibrate")` |
| **retrieve** | reference/doc/note | 辉辉查信息用（小说设定/项目文档/技术参考） | `knowledge_search(..., type="retrieve")` |

**写入原则：** 判断条目会不会被 agent 的校准闭环用到。会 → 选 calibrate 域。不会（纯粹信息查询用）→ 选 retrieve 域。

## 写入前检查：每一条都问自己

- 每次最多建议写入 **2 条**（防止批量批准的知识污染）
- 新条目默认 `confidence=0.7`（保守初始值，经 3 次以上成功引用后可建议提升）
- 每个条目至少打两个标签：领域标签 + source_type 标签
- `source` + `source_ref` 字段必填

## 更新规范

- **提升 confidence：** 经 3 次以上成功引用后可建议提升（例如从 0.7 → 0.85）
- **降低 confidence：** 发现条目有误时立即建议降低
- **更新 last_verified：** 定期审查时刷新

## 参考文献

本 skill 依赖的外部参考：
- `references/schema-fields-setup.md` — `knowledge.py add` 后的 schema 字段设置（confidence/source_type/last_verified）
- `references/claude-memory-pattern.md` — claude-memory extract-learnings 模式（Learn 环节增强方向）
- `~/.hermes/skills/hermes/knowledge-calibrator/references/source-type-mapping.md` — source_type 完整选择指南和常见误分类
- `~/.hermes/skills/hermes/knowledge-calibrator/references/framework-overview.md` — 场外指导框架总览（含衰减机制和反降智设计）
- `~/.hermes/skills/hermes/knowledge-calibrator/references/memento-evolution-integration.md` — Memento 进化核心融入双循环架构

## 已知陷阱

- **ALTER TABLE 后 trigger 失效**：`notes_au` trigger 在增删列后需要重建。批量 UPDATE 前先 `DROP TRIGGER`，操作完成后重新 `CREATE TRIGGER`（保存原始 SQL 定义）
- **默认值陷阱**：`ALTER TABLE ADD COLUMN ... DEFAULT x` 会让所有已有行获得该默认值。新增字段后必须显式 UPDATE 旧条目的正确值
- **内存-知识库边界**：辉辉的个性化偏好、会话事实、动态信息放 memory（快速访问）；稳定事实、配置、规则放 knowledge.db（持久参考）
- **辉辉模式特有风险**：批量批准模式（默认全部批准）下，建议写入时控制每次最多 2 条，新条目设保守 confidence=0.7
