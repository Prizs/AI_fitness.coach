import sys
sys.path.insert(0, r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\backend")
from app.routers.coach import _get_db_conn

conn = _get_db_conn()
if conn:
    with conn:
        with conn.cursor() as cur:
            # Clear test injuries and separate food allergies from pathologies for Freddy Rincon (29977661)
            cur.execute("""
                UPDATE public.usuarios
                SET alergias_alimentarias = 'Camarones y Mariscos',
                    patologia_o_alergias = '',
                    lesiones_actuales = '',
                    zonas_a_evitar = ''
                WHERE cedula = '29977661' OR cedula = 'V-29977661';
            """)
            print("Updated rows:", cur.rowcount)
    conn.close()
    print("Database updated successfully.")
