#!/usr/bin/env python3
"""Utility追踪器 — Skill执行统计 + 有效分计算 + 保护期管理

记录每个skill的执行成功/失败次数、计算有效分、管理进化后保护期。
"""
import json, os, time
from datetime import datetime, timedelta

USAGE_PATH = os.path.expanduser("~/.hermes/skills/.usage.json")
GRACE_DAYS = 30  # 进化后保护期30天

def _load_usage():
    if os.path.isfile(USAGE_PATH):
        with open(USAGE_PATH) as f:
            return json.load(f)
    return {}

def _save_usage(data):
    os.makedirs(os.path.dirname(USAGE_PATH), exist_ok=True)
    with open(USAGE_PATH, "w") as f:
        json.dump(data, f, indent=2)

def record_execution(skill_name, success):
    """记录一次skill执行结果"""
    data = _load_usage()
    s = data.setdefault(skill_name, {
        "use_count": 0, "success_count": 0, "fail_count": 0,
        "evolution_grace_until": None, "effective_score": 1.0,
        "last_use": None
    })
    s["use_count"] += 1
    if success:
        s["success_count"] += 1
    else:
        s["fail_count"] += 1
    s["last_use"] = datetime.now().isoformat()
    s["effective_score"] = calc_effective_score(s)
    _save_usage(data)
    return s["effective_score"]

def calc_effective_score(stat):
    """计算有效分 = 成功率 × 衰减系数 × 保护期加成"""
    total = stat["success_count"] + stat["fail_count"]
    if total == 0:
        return 1.0
    success_rate = stat["success_count"] / total
    
    # 衰减系数（基于last_use）
    if stat.get("last_use"):
        last = datetime.fromisoformat(stat["last_use"])
        days = (datetime.now() - last).days
        decay = 0.97 ** max(days, 0)
    else:
        decay = 1.0
    
    # 保护期加成
    grace_bonus = 1.0
    if stat.get("evolution_grace_until"):
        grace_end = datetime.fromisoformat(stat["evolution_grace_until"])
        if datetime.now() < grace_end:
            grace_bonus = 1.3  # 保护期内加分
    
    score = success_rate * decay * grace_bonus
    return round(min(score, 1.0), 3)

def set_grace_period(skill_name):
    """设置进化后保护期（30天）"""
    data = _load_usage()
    s = data.setdefault(skill_name, {
        "use_count": 0, "success_count": 0, "fail_count": 0,
        "evolution_grace_until": None, "effective_score": 1.0, "last_use": None
    })
    grace_end = datetime.now() + timedelta(days=GRACE_DAYS)
    data[skill_name]["evolution_grace_until"] = grace_end.isoformat()
    data[skill_name]["effective_score"] = calc_effective_score(data[skill_name])
    _save_usage(data)
    return grace_end.isoformat()

def get_skill_stats(skill_name):
    """查询skill的完整统计"""
    data = _load_usage()
    return data.get(skill_name)

def list_all_stats():
    """列出所有skill的统计"""
    data = _load_usage()
    print(f"\n{'='*60}")
    print(f"Skill Utility 统计")
    print(f"{'='*60}")
    print(f"{'Skill名':35s} {'使用':>4s} {'成功':>4s} {'失败':>4s} {'有效分':>7s} {'保护期'}")
    print("-"*60)
    for name, s in sorted(data.items()):
        grace = "⏳" if (s.get("evolution_grace_until") and 
                datetime.now() < datetime.fromisoformat(s["evolution_grace_until"])) else ""
        print(f"{name:35s} {s['use_count']:4d} {s['success_count']:4d} {s['fail_count']:4d} {s['effective_score']:7.3f} {grace}")
    print("-"*60)

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "list":
        list_all_stats()
    elif len(sys.argv) > 2 and sys.argv[1] == "record":
        score = record_execution(sys.argv[2], sys.argv[3] == "1")
        print(f"记录完成，有效分: {score}")
    elif len(sys.argv) > 2 and sys.argv[1] == "grace":
        end = set_grace_period(sys.argv[2])
        print(f"保护期设置到: {end}")
    else:
        list_all_stats()
