"""Local scan metadata only; no HTML, URL path, query, or credentials stored."""
import sqlite3
from contextlib import closing
from pathlib import Path
from datetime import datetime,timezone,timedelta
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[2]
DB=ROOT/'data/app/history.sqlite3'
TZ=timezone(timedelta(hours=7))
def connect():
    DB.parent.mkdir(parents=True,exist_ok=True)
    conn=sqlite3.connect(DB,timeout=5)
    conn.execute('CREATE TABLE IF NOT EXISTS scans (id INTEGER PRIMARY KEY, created_at TEXT NOT NULL, host TEXT NOT NULL, source TEXT NOT NULL, a_score REAL, a_label INTEGER, b_score REAL, b_label INTEGER, html_status TEXT NOT NULL)')
    return conn
def record(result):
    if result.get('status')!='ok' or not result.get('A'):return
    try:host=urlsplit(result['url']).hostname or 'Không rõ miền'
    except ValueError:host='Không rõ miền'
    a=result['A'];b=result.get('B');status=result.get('html_status',{}).get('status','unknown')
    with closing(connect()) as conn:
        with conn:
            conn.execute('INSERT INTO scans(created_at,host,source,a_score,a_label,b_score,b_label,html_status) VALUES(?,?,?,?,?,?,?,?)',(datetime.now(TZ).isoformat(timespec='seconds'),host[:253],result.get('source','url'),a['score'],a['prediction'],b['score'] if b else None,b['prediction'] if b else None,status))
            conn.execute('DELETE FROM scans WHERE id NOT IN (SELECT id FROM scans ORDER BY id DESC LIMIT 1000)')
def snapshot():
    with closing(connect()) as conn:
        conn.row_factory=sqlite3.Row
        total,b_ready,a_flags,b_flags=conn.execute('SELECT COUNT(*),COUNT(b_score),COALESCE(SUM(a_label),0),COALESCE(SUM(b_label),0) FROM scans').fetchone()
        rows=[dict(r) for r in conn.execute('SELECT * FROM scans ORDER BY id DESC LIMIT 50')]
        trend=[dict(day=r[0],count=r[1]) for r in conn.execute('SELECT SUBSTR(created_at,1,10),COUNT(*) FROM scans GROUP BY SUBSTR(created_at,1,10) ORDER BY 1 DESC LIMIT 14')]
    return {'total':total,'b_ready':b_ready,'a_flags':a_flags,'b_flags':b_flags,'recent':rows,'trend':list(reversed(trend))}
def clear():
    with closing(connect()) as conn:
        with conn:conn.execute('DELETE FROM scans')
