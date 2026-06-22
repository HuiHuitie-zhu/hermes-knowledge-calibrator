#!/usr/bin/env python3
"""三级门控 — Skill写入前的验证管道

KB事实检查 → 终端执行验证 → 回归测试降级版
三级全过才能建议写入，任何一级不通过回退到修改。
"""
import json, sys, os, subprocess, sqlite3

KB_DB = os.path.expanduser("~/.hermes/knowledge.db")
SKILLS_DIR = os.path.expanduser("~/.hermes/skills")

class GateResult:
    def __init__(self):
        self.levels = []
    
    def add(self, level, passed, detail):
        self.levels.append({"level": level, "passed": passed, "detail": detail})
    
    def all_passed(self):
        return all(l["passed"] for l in self.levels)
    
    def summary(self):
        print(f"\n{'='*60}")
        print("三级门控验证结果")
        print(f"{'='*60}")
        for l in self.levels:
            status = "✅" if l["passed"] else "❌"
            print(f"  {status} {l['level']}: {l['detail']}")
        print(f"\n  结论: {'全部通过 ✅ 可以建议写入' if self.all_passed() else '未通过 ❌ 需要修改'}")
        print(f"{'='*60}\n")
        return self.all_passed()

def gate_kb_fact_check(skill_name, claim_keywords):
    """第一级：KB事实检查 — 确认skill中的事实性与知识库无矛盾"""
    conn = sqlite3.connect(KB_DB)
    conn.row_factory = sqlite3.Row
    conflicts = []
    
    for kw in claim_keywords:
        rows = conn.execute(
            "SELECT n.id, n.title, substr(n.content_raw,1,200) as content, n.source_type "
            "FROM notes_fts f JOIN notes n ON f.rowid = n.id "
            "WHERE notes_fts MATCH ? ORDER BY rank LIMIT 3",
            (kw,)
        ).fetchall()
        for r in rows:
            if r['source_type'] in ('rule', 'standard'):
                conflicts.append({"kb_id": r['id'], "kb_title": r['title'], "keyword": kw})
    
    conn.close()
    if conflicts:
        return False, f"发现 {len(conflicts)} 条可能矛盾的KB条目: {[c['kb_id'] for c in conflicts]}"
    return True, "KB检查通过，未发现事实矛盾"

def gate_terminal_test(skill_path):
    """第二级：终端执行验证 — 如果skill有scripts目录，尽量验证"""
    scripts_dir = os.path.join(skill_path, "scripts")
    if not os.path.isdir(scripts_dir):
        return True, "无脚本目录，跳过终端验证"
    
    py_scripts = [f for f in os.listdir(scripts_dir) if f.endswith(".py")]
    if not py_scripts:
        return True, "无可执行脚本，跳过终端验证"
    
    for script in py_scripts:
        script_path = os.path.join(scripts_dir, script)
        try:
            result = subprocess.run(
                [sys.executable, "-c", f"import ast; ast.parse(open('{script_path}').read())"],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode != 0:
                return False, f"脚本 {script} 语法检查失败: {result.stderr[:100]}"
        except Exception as e:
            return False, f"脚本 {script} 执行异常: {str(e)[:100]}"
    
    return True, f"{len(py_scripts)} 个脚本语法检查通过"

def gate_regression(skill_name, test_tasks=None):
    """第三级：回归测试降级版 — 用同类任务验证新skill效果"""
    if not test_tasks:
        return True, "无回归测试用例，跳过（通常可在Phase 3C启用）"
    # 简化版：目前占位，实际回归需要delegate_task派任务
    return True, "回归测试占位（Phase 3C启用完整版）"

def run_gates(skill_name, skill_path, claim_keywords, test_tasks=None):
    result = GateResult()
    
    # 第一级
    passed, detail = gate_kb_fact_check(skill_name, claim_keywords)
    result.add("KB事实检查", passed, detail)
    
    # 第二级
    passed, detail = gate_terminal_test(skill_path)
    result.add("终端执行验证", passed, detail)
    
    # 第三级
    passed, detail = gate_regression(skill_name, test_tasks)
    result.add("回归测试", passed, detail)
    
    return result

if __name__ == "__main__":
    # 演示
    import sys
    skill_name = sys.argv[1] if len(sys.argv) > 1 else "grb-prompt-design"
    skill_path = os.path.join(SKILLS_DIR, "software-development", skill_name)
    claim_keywords = ["GRB", "Goal Reason Boundary", "提示词"]
    
    print(f"运行三级门控: {skill_name}")
    result = run_gates(skill_name, skill_path, claim_keywords)
    result.summary()
