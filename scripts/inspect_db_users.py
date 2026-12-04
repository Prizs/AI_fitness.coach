import sys
sys.path.insert(0, r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\backend")
from app.routers.coach import _get_db_conn
import psycopg2.extras

conn = _get_db_conn()
if conn:
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SELECT id, cedula, nombre, apellido, alergias_alimentarias, patologia_o_alergias, lesiones_actuales, zonas_a_evitar FROM public.usuarios ORDER BY id DESC LIMIT 5;")
        rows = cur.fetchall()
        for r in rows:
            print(dict(r))
    conn.close()
else:
    print("No DB connection")
