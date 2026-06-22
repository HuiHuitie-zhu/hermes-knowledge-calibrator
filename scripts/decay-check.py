#!/usr/bin/env python3
"""衰减查询工具 — 评估 Skill 和知识库条目的当前有效分

v2.0 — 增强版：集成utility_tracker的进化后保护期逻辑
"""
import os, json, time, sqlite3, sys
from datetime import datetime, date

HOME = os.path.expanduser("~")
SKILLS_DIR = os.path.join(HOME, ".hermes", "skills")
KB_DB = os.path.join(HOME, ".hermes", "knowledge.db")
NOW = datetime.now()

def skill_decay_score(skill_path, days_since_last_use, success_rate=1.0, kb_verifications=0):
    """计算 Skill 的衰减有效分"""
    base = 1.0
    days = days_since_last_use
    decayed = base * (0.97 ** days)
    adjusted = decayed * success_rate * (1 + kb_verifications / 10)
    return round(adjusted, 3)

def kb_decay_score(confidence, days_since_verified):
    """计算知识库条目的衰减权重"""
    decayed = confidence * (0.98 ** days_since_verified)
    return round(decayed, 3)

def scan_skills():
    """扫描 skills 目录，估算每条的有效分"""
    print(f"\n{'='*60}")
    print("Skill 衰减评估")
    print(f"{'='*60}")
    print(f"{'Skill名':30s} {'天数':>5s} {'有效分':>7s} {'状态'}")
    print("-"*60)
    
    if not os.path.isdir(SKILLS_DIR):
        print("(skills 目录不存在)")
        return
    
    for cat in os.listdir(SKILLS_DIR):
        cat_path = os.path.join(SKILLS_DIR, cat)
        if not os.path.isdir(cat_path):
            continue
        for skill_name in os.listdir(cat_path):
            skill_path = os.path.join(cat_path, skill_name)
            sk_path = os.path.join(skill_path, "SKILL.md")
            if not os.path.isfile(sk_path):
                continue
            mtime = os.path.getmtime(sk_path)
            days = (NOW.timestamp() - mtime) / 86400
            score = skill_decay_score(skill_path, days)
            # 检查utility_tracker的保护期
            try:
                sys.path.insert(0, os.path.join(HOME, ".hermes", "scripts"))
                from utility_tracker import get_skill_stats
                stats = get_skill_stats(skill_name)
                if stats and stats.get("evolution_grace_until"):
                    grace_end = datetime.fromisoformat(stats["evolution_grace_until"])
                    if datetime.now() < grace_end:
                        score = max(score, 0.6)  # 保护期内最低0.6
            except Exception:
                pass
            status = "✅ active" if score >= 0.5 else "⚠️  stale" if score >= 0.3 else "🗄️  archive"
            display_name = f"{cat}/{skill_name}"[:30]
            print(f"{display_name:30s} {int(days):5d} {score:7.3f} {status}")

def scan_kb():
    """扫描知识库，评估每条的有效分"""
    print(f"\n{'='*60}")
    print("知识库条目衰减评估")
    print(f"{'='*60}")
    print(f"{'ID':>3s} {'类型':12s} {'置信度':>7s} {'衰减分':>7s} {'天数':>5s} {'标题'}")
    print("-"*60)
    
    if not os.path.isfile(KB_DB):
        print("(知识库不存在)")
        return
    
    conn = sqlite3.connect(KB_DB)
    conn.row_factory = sqlite3.Row
    today = date.today()
    
    rows = conn.execute("""
        SELECT id, title, source_type, confidence, last_verified, 
               usage_count, success_count, fail_count
        FROM notes ORDER BY id
    """).fetchall()
    
    stale_count = 0
    for r in rows:
        if r['last_verified']:
            lv = datetime.strptime(r['last_verified'], "%Y-%m-%d").date()
            days = (today - lv).days
        else:
            days = 999  # 从未验证
        
        decay = kb_decay_score(r['confidence'], days)
        
        # 引用反馈腐败警告：fail占比过高
        corruption_warn = ""
        if r['usage_count'] and r['usage_count'] > 0:
            fail_ratio = r['fail_count'] / r['usage_count']
            if fail_ratio > 0.3:
                corruption_warn = " 💀 高失败率（建议审查）"
                stale_count += 1
        
        status = ""
        if days > 180 and r['source_type'] in ('rule', 'standard'):
            status = " ⛔ 致命红线（需忽略）"
            stale_count += 1
        elif days > 90:
            status = " ⚠️  stale"
            stale_count += 1
        
        print(f"{r['id']:3d} {r['source_type']:12s} {r['confidence']:7.2f} {decay:7.3f} {days:5d} {r['title'][:40]}{status}")
    
    conn.close()
    
    print(f"\n过期条目: {stale_count} 条")
    if stale_count > 0:
        print("建议: 对超过 90 天未验证的条目安排审查")

if __name__ == "__main__":
    scan_skills()
    scan_kb()
