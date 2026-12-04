import sys
sys.path.insert(0, 'backend')
from app.routers.coach import _db_get_recent_unresolved_injury, _get_db_conn
print("recent_unresolved for 29977661:", _db_get_recent_unresolved_injury(cedula='29977661'))

conn = _get_db_conn()
with conn.cursor() as cur:
    cur.execute("SELECT content FROM coach_mensajes WHERE cedula = '29977661' AND created_at >= NOW() - INTERVAL '48 hours' AND role = 'user';")
    for r in cur.fetchall():
        print("USER MSG:", r[0])
conn.close()
