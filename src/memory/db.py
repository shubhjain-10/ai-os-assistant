# src/memory/db.py
import sqlite3
from datetime import datetime
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "memory.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS facts (
            key TEXT PRIMARY KEY,
            value TEXT,
            updated_at TEXT
        )
    """)
    conn.commit()
    conn.close()

def remember_fact(key: str, value: str):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO facts (key, value, updated_at) 
        VALUES (?, ?, ?)
        ON CONFLICT(key) DO UPDATE SET 
            value=excluded.value,
            updated_at=excluded.updated_at
    """, (key, value, datetime.now().isoformat()))
    conn.commit()
    conn.close()
    return f"✅ Remembered {key}."

def recall_fact(key: str):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT value, updated_at FROM facts WHERE key=?", (key,))
    row = cur.fetchone()
    conn.close()
    if row:
        return f"📌 {key}: {row[0]} (updated {row[1]})"
    return f"⚠️ No fact found for '{key}'."

def recall_all():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT key, value, updated_at FROM facts ORDER BY updated_at DESC")
    rows = cur.fetchall()
    conn.close()
    if not rows:
        return "⚠️ Memory is empty."
    return "\n".join([f"📌 {k}: {v} (updated {t})" for k,v,t in rows])

def delete_fact(key: str):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("DELETE FROM facts WHERE key=?", (key,))
    conn.commit()
    conn.close()
    return f"🗑️ Deleted '{key}'."