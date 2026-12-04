import sys
sys.path.insert(0, 'backend')
from app.routers.coach import _get_db_conn
conn = _get_db_conn()
with conn.cursor() as cur:
    cur.execute("SELECT role, content, created_at FROM coach_mensajes WHERE cedula = '29977661' ORDER BY created_at DESC LIMIT 5;")
    for r in cur.fetchall():
        print(f"{r[0]} ({r[2]}): {r[1][:120]}")
conn.close()
