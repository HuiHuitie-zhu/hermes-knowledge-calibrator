#!/usr/bin/env python3
"""MCP 服务器 — 让 Hermes 直接搜索 knowledge.db

v2.1 — 增加 type 过滤层，分离约束库（calibrate）与检索库（retrieve）

依赖：Python 3.7+, SQLite (stdlib)
可选：fastembed (BAAI/bge-small-zh-v1.5) 用于语义搜索
"""
import json, sys, sqlite3, os, re

DB = os.path.expanduser("~/.hermes/knowledge.db")

# ── 类型过滤映射 ──────────────────────────────
TYPE_FILTERS = {
    "calibrate": ("calibrate", ('rule', 'checklist', 'trap', 'standard', 'case')),
    "retrieve":  ("retrieve",  ('reference', 'doc', 'note')),
}

def apply_type_filter(sql_where, params, search_type):
    if search_type and search_type in TYPE_FILTERS:
        label, types = TYPE_FILTERS[search_type]
        placeholders = ",".join("?" for _ in types)
        if sql_where:
            sql_where += f" AND n.source_type IN ({placeholders})"
        else:
            sql_where = f"n.source_type IN ({placeholders})"
        params = list(params) + list(types)
    return sql_where, tuple(params)

def respond(data):
    msg = json.dumps(data)
    sys.stdout.write(f"Content-Length: {len(msg)}\r\n\r\n{msg}")
    sys.stdout.flush()

def read_request():
    raw = sys.stdin.buffer.read()
    if not raw:
        return None
    text = raw.decode("utf-8")
    parts = text.split("\r\n\r\n", 1)
    if len(parts) < 2:
        return None
    return json.loads(parts[1])

BASE_COLS = ("n.id, n.title, substr(n.content_raw,1,300) as content, "
             "n.created_at, n.tags_text, n.confidence, n.last_verified, "
             "n.source_type, n.usage_count, n.success_count, n.fail_count")

def search_notes(query, limit=5, search_type=None):
    where, params = apply_type_filter("notes_fts MATCH ?", [query], search_type)
    sql = f"SELECT {BASE_COLS} FROM notes_fts f JOIN notes n ON f.rowid = n.id"
    if where:
        sql += f" WHERE {where}"
    sql += " ORDER BY rank LIMIT ?"
    
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(sql, params + (limit,)).fetchall()
    except Exception:
        rows = []
    conn.close()
    
    if rows:
        return [dict(r) for r in rows]
    
    cols = BASE_COLS.replace("n.", "")
    where2, params2 = apply_type_filter(
        "(content_raw LIKE ? OR title LIKE ?)", [f"%{query}%", f"%{query}%"], search_type
    )
    sql2 = f"SELECT {cols} FROM notes"
    if where2:
        sql2 += f" WHERE {where2}"
    sql2 += " LIMIT ?"
    
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(sql2, params2 + (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def semantic_search(query, limit=5, search_type=None):
    """语义向量搜索（可选，需要 fastembed）"""
    try:
        sys.path.insert(0, os.path.expanduser("~/.hermes/scripts"))
        from knowledge import semantic_search as kb_semantic
        results = kb_semantic(query, limit)
        if results:
            conn = sqlite3.connect(DB)
            conn.row_factory = sqlite3.Row
            enriched = []
            for r in results:
                note_id = r.get("id") or r.get("note_id")
                stmt = f"SELECT {BASE_COLS.replace('n.', '')} FROM notes WHERE id=?"
                where, p = apply_type_filter("", [], search_type)
                if where:
                    stmt += f" AND {where}"
                row = conn.execute(stmt, [note_id] + list(p)).fetchone()
                if row:
                    enriched.append(dict(row))
            conn.close()
            return enriched if enriched else results
        return []
    except ImportError:
        return {"error": "semantic_search requires fastembed (pip install fastembed)"}
    except Exception as e:
        return {"error": f"semantic_search unavailable: {str(e)}"}

def list_notes(limit=20, tag=None, search_type=None):
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cols = BASE_COLS.replace("n.", "")
    
    if tag and search_type and search_type in TYPE_FILTERS:
        label, types = TYPE_FILTERS[search_type]
        placeholders = ",".join("?" for _ in types)
        rows = conn.execute(
            f"SELECT {cols} FROM notes n "
            "JOIN note_tags nt ON n.id=nt.note_id JOIN tags t ON nt.tag_id=t.id "
            "WHERE t.name=? AND n.source_type IN ({placeholders}) "
            "ORDER BY n.updated_at DESC LIMIT ?",
            (tag,) + types + (limit,)
        ).fetchall()
    elif tag:
        rows = conn.execute(
            f"SELECT {cols} FROM notes n "
            "JOIN note_tags nt ON n.id=nt.note_id JOIN tags t ON nt.tag_id=t.id "
            "WHERE t.name=? ORDER BY n.updated_at DESC LIMIT ?",
            (tag, limit)
        ).fetchall()
    elif search_type and search_type in TYPE_FILTERS:
        label, types = TYPE_FILTERS[search_type]
        placeholders = ",".join("?" for _ in types)
        rows = conn.execute(
            f"SELECT {cols} FROM notes WHERE source_type IN ({placeholders}) "
            "ORDER BY updated_at DESC LIMIT ?",
            types + (limit,)
        ).fetchall()
    else:
        rows = conn.execute(
            f"SELECT {cols} FROM notes ORDER BY updated_at DESC LIMIT ?",
            (limit,)
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_note(note_id):
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    r = conn.execute("SELECT * FROM notes WHERE id=?", (note_id,)).fetchone()
    conn.close()
    return dict(r) if r else None

TOOLS = {
    "knowledge_search": {
        "description": "搜索知识库（FTS5关键词搜索）。type=calibrate只搜约束类，type=retrieve只搜文档类，不传type搜全部",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索关键词"},
                "limit": {"type": "integer", "default": 5},
                "type": {"type": "string", "enum": ["calibrate", "retrieve", "all"]}
            },
            "required": ["query"]
        },
        "handler": lambda args: search_notes(args["query"], args.get("limit", 5), args.get("type"))
    },
    "knowledge_semantic_search": {
        "description": "语义向量搜索知识库（需安装fastembed）",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索关键词"},
                "limit": {"type": "integer", "default": 5},
                "type": {"type": "string", "enum": ["calibrate", "retrieve", "all"]}
            },
            "required": ["query"]
        },
        "handler": lambda args: semantic_search(args["query"], args.get("limit", 5), args.get("type"))
    },
    "knowledge_list": {
        "description": "列出知识库笔记，可按type过滤（calibrate/retrieve）",
        "parameters": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "default": 20},
                "tag": {"type": "string", "description": "按标签筛选"},
                "type": {"type": "string", "enum": ["calibrate", "retrieve", "all"]}
            }
        },
        "handler": lambda args: list_notes(args.get("limit", 20), args.get("tag"), args.get("type"))
    },
    "knowledge_get": {
        "description": "获取单条笔记的完整内容",
        "parameters": {
            "type": "object",
            "properties": {
                "note_id": {"type": "integer", "description": "笔记 ID"}
            },
            "required": ["note_id"]
        },
        "handler": lambda args: get_note(args["note_id"])
    }
}

def main():
    respond({"jsonrpc": "2.0", "result": {
        "protocolVersion": "0.1.0",
        "serverInfo": {"name": "knowledge-mcp", "version": "2.1.0"},
        "capabilities": {"tools": {}},
        "tools": [{
            "name": name,
            "description": t["description"],
            "inputSchema": t["parameters"]
        } for name, t in TOOLS.items()]
    }})
    while True:
        req = read_request()
        if req is None:
            break
        method = req.get("method")
        _id = req.get("id")
        if method == "tools/call":
            tool_name = req["params"]["name"]
            args = req["params"].get("arguments", {})
            tool = TOOLS.get(tool_name)
            if tool:
                try:
                    result = tool["handler"](args)
                    respond({"jsonrpc": "2.0", "id": _id, "result": result})
                except Exception as e:
                    respond({"jsonrpc": "2.0", "id": _id, "error": {"code": -1, "message": str(e)}})
            else:
                respond({"jsonrpc": "2.0", "id": _id, "error": {"code": -32601, "message": f"Unknown tool: {tool_name}"}})
        elif method == "notifications/initialized":
            continue
        else:
            respond({"jsonrpc": "2.0", "id": _id, "error": {"code": -32601, "message": f"Unknown method: {method}"}})

if __name__ == "__main__":
    main()
