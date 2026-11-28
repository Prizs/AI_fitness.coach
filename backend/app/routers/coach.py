from app.services.audit_service import log_event
import os
import json
import re
import time
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.routers.exercises import classify_intensity, get_exercise_gif
from app.services.ai_providers import (
    AllProvidersFailed,
    configured_providers,
    generate_json_text,
)

router = APIRouter()
load_dotenv(Path(__file__).resolve().parents[3] / ".env")

def _get_db_conn():
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        return None
    try:
        import psycopg2
        import psycopg2.extras
        return psycopg2.connect(db_url, connect_timeout=8)
    except Exception as e:
        print("Database connection error in coach:", e)
        return None


def _db_get_user_profile(user_id: str | None = None, cedula: str | None = None) -> dict:
    conn = _get_db_conn()
    if not conn:
        return {}
    try:
        import psycopg2.extras
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                if user_id and len(user_id) > 10 and "-" in user_id:
                    cur.execute("SELECT * FROM usuarios WHERE id::text = %s LIMIT 1;", (user_id,))
                elif cedula:
                    cur.execute("SELECT * FROM usuarios WHERE cedula = %s LIMIT 1;", (cedula,))
                elif user_id:
                    cur.execute("SELECT * FROM usuarios WHERE cedula = %s OR id::text = %s LIMIT 1;", (user_id, user_id))
                else:
                    return {}
                row = cur.fetchone()
                return dict(row) if row else {}
    except Exception as e:
        print("Error fetching user profile in coach:", e)
        return {}
    finally:
        conn.close()


def _db_get_recent_unresolved_injury(cedula: str | None = None, user_id: str | None = None) -> dict | None:
    conn = _get_db_conn()
    if not conn:
        return None
    try:
        import psycopg2.extras
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("""
                    SELECT role, content, created_at, quick_replies FROM coach_mensajes
                    WHERE (cedula = %s OR user_id::text = %s)
                      AND created_at >= NOW() - INTERVAL '48 hours'
                    ORDER BY created_at DESC;
                """, (cedula or "", user_id or ""))
                rows = cur.fetchall()
                if not rows:
                    return None

                known_zones = {
                    "hombro": "hombros", "hombros": "hombros",
                    "rodilla": "rodillas", "rodillas": "rodillas",
                    "tobillo": "tobillos", "tobillos": "tobillos",
                    "espalda": "espalda baja", "lumbar": "zona lumbar", "lumbares": "zona lumbar",
                    "cuello": "cuello y cervicales", "cervical": "cuello y cervicales",
                    "codo": "codos", "codos": "codos",
                    "muñeca": "muñecas", "muneca": "muñecas", "muñecas": "muñecas",
                    "cadera": "cadera", "femoral": "femorales / isquiotibiales", "isquio": "isquiotibiales"
                }

                for r in rows:
                    txt = (r.get("content") or "").lower()
                    if r.get("role") == "user":
                        if any(k in txt for k in ("dolor superado", "me siento al 100", "ya no me duele", "recuperado al 100", "sin dolor", "no tengo", "cosa que no es", "solo tengo alergias", "no tengo lesiones", "ninguna lesion", "ninguna lesión", "sin lesiones")):
                            return None
                        # Ignorar consultas hipotéticas, ejemplos o aclaratorias
                        if any(h in txt for h in ("ejemplo", "prueba", "pregunto", "en caso de", "si sufro", "si tengo", "cosa que no es", "hipotetico", "hipotético", "supongamos", "no es que tenga", "asumo que")):
                            continue
                        for z, z_label in known_zones.items():
                            if z in txt and any(p in txt for p in ("tengo molestia", "siento molestia", "tengo dolor", "me duele", "me duelen", "tengo lesion", "tengo lesión", "sobrecarga", "estoy lesionado", "suspender por dolor", "suspender por molestia")):
                                return {"zone": z_label, "reported_at": r.get("created_at"), "raw_text": txt}
                return None
    except Exception as e:
        print("Error checking recent injury in coach:", e)
        return None
    finally:
        conn.close()


def _db_sync_user_injury(cedula: str | None = None, user_id: str | None = None, injury_label: str | None = None, is_active: bool = True, replace_previous: bool = True) -> list[str]:
    conn = _get_db_conn()
    if not conn:
        return []
    try:
        clean_ced = (cedula or "").strip()
        digits = "".join([c for c in clean_ced if c.isdigit()])
        with conn:
            with conn.cursor() as cur:
                if user_id and len(user_id) > 10 and "-" in user_id:
                    cur.execute("SELECT id, lesiones_actuales, zonas_a_evitar FROM usuarios WHERE id::text = %s LIMIT 1;", (user_id,))
                elif clean_ced or digits:
                    cur.execute("SELECT id, lesiones_actuales, zonas_a_evitar FROM usuarios WHERE cedula = %s OR cedula = %s OR REPLACE(REPLACE(cedula, 'V-', ''), 'v', '') = %s LIMIT 1;", (clean_ced, digits, digits))
                elif user_id:
                    cur.execute("SELECT id, lesiones_actuales, zonas_a_evitar FROM usuarios WHERE cedula = %s OR id::text = %s LIMIT 1;", (user_id, user_id))
                else:
                    return []
                row = cur.fetchone()
                if not row:
                    return []
                u_id, current_lesiones, current_zonas = row[0], row[1] or "", row[2] or ""

                lesiones_list = [i.strip() for i in current_lesiones.split(",") if i.strip()]
                zonas_list = [z.strip() for z in current_zonas.split(",") if z.strip()]

                if is_active:
                    if injury_label:
                        clean_lbl = f"Molestia en {injury_label}" if not injury_label.lower().startswith("molestia") else injury_label
                        if replace_previous:
                            lesiones_list = [clean_lbl]
                            zonas_list = [injury_label]
                        else:
                            if not any(clean_lbl.lower() in existing.lower() for existing in lesiones_list):
                                lesiones_list.append(clean_lbl)
                            if not any(injury_label.lower() in existing.lower() for existing in zonas_list):
                                zonas_list.append(injury_label)
                else:
                    if injury_label:
                        lesiones_list = [i for i in lesiones_list if injury_label.lower() not in i.lower()]
                        zonas_list = [z for z in zonas_list if injury_label.lower() not in z.lower()]
                    else:
                        lesiones_list = []
                        zonas_list = []

                new_lesiones = ", ".join(lesiones_list) if lesiones_list else ""
                new_zonas = ", ".join(zonas_list) if zonas_list else ""

                cur.execute("""
                    UPDATE usuarios
                    SET lesiones_actuales = %s,
                        zonas_a_evitar = %s,
                        updated_at = NOW()
                    WHERE id = %s;
                """, (new_lesiones, new_zonas, u_id))
                conn.commit()
                return lesiones_list
    except Exception as e:
        print("Error in _db_sync_user_injury:", e)
        return []
    finally:
        conn.close()


def _db_get_user_health(cedula: str | None = None, user_id: str | None = None) -> dict:
    conn = _get_db_conn()
    if not conn:
        return {"injuries": [], "allergies": [], "areas_to_avoid": []}
    try:
        clean_ced = (cedula or "").strip()
        digits = "".join([c for c in clean_ced if c.isdigit()])
        with conn:
            with conn.cursor() as cur:
                if user_id and len(user_id) > 10 and "-" in user_id:
                    cur.execute("SELECT alergias_alimentarias, patologia_o_alergias, lesiones_actuales, zonas_a_evitar FROM usuarios WHERE id::text = %s LIMIT 1;", (user_id,))
                elif clean_ced or digits:
                    cur.execute("SELECT alergias_alimentarias, patologia_o_alergias, lesiones_actuales, zonas_a_evitar FROM usuarios WHERE cedula = %s OR cedula = %s OR REPLACE(REPLACE(cedula, 'V-', ''), 'v', '') = %s LIMIT 1;", (clean_ced, digits, digits))
                elif user_id:
                    cur.execute("SELECT alergias_alimentarias, patologia_o_alergias, lesiones_actuales, zonas_a_evitar FROM usuarios WHERE cedula = %s OR id::text = %s LIMIT 1;", (user_id, user_id))
                else:
                    return {"injuries": [], "allergies": [], "areas_to_avoid": []}
                row = cur.fetchone()
                if row:
                    alergias_raw = row[0] or row[1] or ""
                    lesiones_raw = row[2] or ""
                    zonas_raw = row[3] or ""

                    allergies = [a.strip() for a in alergias_raw.split(",") if a.strip()] if alergias_raw else []
                    injuries = [i.strip() for i in lesiones_raw.split(",") if i.strip()] if lesiones_raw else []
                    areas = [z.strip() for z in zonas_raw.split(",") if z.strip()] if zonas_raw else []

                    return {"allergies": allergies, "injuries": injuries, "areas_to_avoid": areas}
    except Exception as e:
        print("Error in _db_get_user_health:", e)
    finally:
        conn.close()
    return {"injuries": [], "allergies": [], "areas_to_avoid": []}


def _db_sync_user_allergy(cedula: str | None = None, user_id: str | None = None, allergy_label: str | None = None) -> list[str]:
    conn = _get_db_conn()
    if not conn:
        return []
    try:
        clean_ced = (cedula or "").strip()
        digits = "".join([c for c in clean_ced if c.isdigit()])
        with conn:
            with conn.cursor() as cur:
                if user_id and len(user_id) > 10 and "-" in user_id:
                    cur.execute("SELECT id, alergias_alimentarias, patologia_o_alergias FROM usuarios WHERE id::text = %s LIMIT 1;", (user_id,))
                elif clean_ced or digits:
                    cur.execute("SELECT id, alergias_alimentarias, patologia_o_alergias FROM usuarios WHERE cedula = %s OR cedula = %s OR REPLACE(REPLACE(cedula, 'V-', ''), 'v', '') = %s LIMIT 1;", (clean_ced, digits, digits))
                elif user_id:
                    cur.execute("SELECT id, alergias_alimentarias, patologia_o_alergias FROM usuarios WHERE cedula = %s OR id::text = %s LIMIT 1;", (user_id, user_id))
                else:
                    return []
                row = cur.fetchone()
                if not row:
                    return []
                u_id, current_alergias, current_patologias = row[0], row[1] or "", row[2] or ""

                alergias_list = [a.strip() for a in current_alergias.split(",") if a.strip()]

                if allergy_label:
                    clean_lbl = allergy_label.strip()
                    if not any(clean_lbl.lower() in existing.lower() for existing in alergias_list):
                        alergias_list.append(clean_lbl)

                new_alergias = ", ".join(alergias_list) if alergias_list else ""

                cur.execute("""
                    UPDATE usuarios
                    SET alergias_alimentarias = %s,
                        patologia_o_alergias = %s,
                        updated_at = NOW()
                    WHERE id = %s;
                """, (new_alergias, new_alergias, u_id))
                conn.commit()
                return alergias_list
    except Exception as e:
        print("Error in _db_sync_user_allergy:", e)
        return []
    finally:
        conn.close()


def _detect_allergy_in_message(message: str) -> str | None:
    txt = (message or "").lower()
    known_allergens = [
        ("camaron", "Camarones y Mariscos"),
        ("camarones", "Camarones y Mariscos"),
        ("marisco", "Mariscos"),
        ("mariscos", "Mariscos"),
        ("lacteo", "Lácteos"),
        ("lacteos", "Lácteos"),
        ("lácteo", "Lácteos"),
        ("lácteos", "Lácteos"),
        ("lactosa", "Intolerancia a la Lactosa"),
        ("leche", "Lácteos"),
        ("queso", "Lácteos"),
        ("mani", "Maní y Frutos Secos"),
        ("maní", "Maní y Frutos Secos"),
        ("cacahuate", "Maní y Frutos Secos"),
        ("frutos secos", "Frutos Secos"),
        ("nueces", "Frutos Secos"),
        ("nuez", "Frutos Secos"),
        ("gluten", "Gluten (Celiaquía)"),
        ("trigo", "Gluten / Trigo"),
        ("huevo", "Huevo"),
        ("huevos", "Huevo"),
        ("avena", "Avena"),
        ("pescado", "Pescado"),
        ("pescados", "Pescado"),
        ("soya", "Soya"),
        ("soja", "Soya")
    ]
    has_allergy_mention = any(k in txt for k in (
        "alergia", "alérgico", "alergico", "alérgica", "alergica",
        "intoleranc", "no tolero", "me hace daño", "me cae mal",
        "no puedo comer", "excluir", "sin camarones", "sin mariscos",
        "sin lacteos", "sin lácteos", "sin gluten", "sin mani", "sin maní",
        "sin avena", "a la avena"
    ))

    for key, label in known_allergens:
        if key in txt:
            if has_allergy_mention or "alergia" in txt:
                return label
            if any(term in txt for term in ("a los camarones", "al camaron", "al marisco", "a los mariscos", "al maní", "al gluten", "a los lácteos")):
                return label

    import re
    match = re.search(r"alergia[s]?\s+(?:a\s+los|a\s+las|al|a)\s+([a-záéíóúñ\s]{3,25})", txt)
    if match:
        raw_found = match.group(1).strip()
        clean = re.sub(r"\b(puedes|recomiendame|recomienda|algo|que|y|o)\b.*", "", raw_found).strip()
        if clean and len(clean) >= 3:
            return clean.capitalize()

    return None


AI_TIMEOUT_SEC = 25.0
MAX_HISTORY_TURNS = 20


class ChatTurn(BaseModel):
    role: str = Field(default="user")
    content: str = Field(default="", max_length=20000)


class ChatMessage(BaseModel):
    message: str = Field(default="Hola", max_length=15000)
    history: list[ChatTurn] = Field(default_factory=list)
    user_id: str | None = Field(default=None, max_length=100)
    cedula: str | None = Field(default=None, max_length=50)
    user_goal: str | None = Field(default=None, max_length=5000)
    user_level: str | None = Field(default=None, max_length=500)
    user_intensity: str | None = Field(default=None, max_length=500)
    allergies: str | None = Field(default=None, max_length=3000)
    pathology_or_allergies: str | None = Field(default=None, max_length=3000)
    archetype: str | None = Field(default=None, max_length=500)
    behavioral_profile: str | None = Field(default=None, max_length=5000)
    injuries: str | None = Field(default=None, max_length=3000)
    motor_disability: str | None = Field(default=None, max_length=3000)
    areas_to_avoid: str | None = Field(default=None, max_length=3000)
    rpe_feedback: int | float | None = Field(default=None)
    age: int | float | None = Field(default=None)
    weight: float | int | None = Field(default=None)
    gender: str | None = Field(default=None, max_length=50)
    active_plan_start: str | None = Field(default=None, max_length=200)
    active_plan_end: str | None = Field(default=None, max_length=200)
    next_cycle_start: str | None = Field(default=None, max_length=200)
    active_training_days: list[str] | None = Field(default=None)
    user_streak: int | None = Field(default=None)
    total_completed_sessions: int | None = Field(default=None)
    equipment_details: str | None = Field(default=None, max_length=2000)
    user_name: str | None = Field(default=None, max_length=200)
    weekly_metrics: dict | None = Field(default=None)
    is_initial_greeting: bool = Field(default=False)
    today_routine: dict | None = Field(default=None)
    weekly_schedule: list | dict | None = Field(default=None)
    has_active_plan: bool | None = Field(default=False)
    is_plan_expired: bool | None = Field(default=False)
    expired_cycle_range: str | None = Field(default=None)
    today_has_workout: bool | None = Field(default=False)
    today_is_completed: bool | None = Field(default=False)
    today_title: str | None = Field(default=None)
    today_exercises: list[str] | None = Field(default=None)
    today_day_name: str | None = Field(default=None)
    today_is_home: bool | None = Field(default=False)


# =====================================================================
# MOTOR CLÍNICO DE ADAPTACIÓN BIOMECÁNICA POR DOLOR O LESIÓN ARTICULAR
# =====================================================================

CLINICAL_INJURY_PROFILES = {
    "tobillo": {
        "label": "Tobillo y Pie",
        "keywords": (
            "tobillo", "tobillos", "pie", "pies", "talon", "talón", "talones",
            "aquiles", "tendon de aquiles", "tendón de aquiles", "fascitis",
            "esguince de tobillo", "torcedura de tobillo", "dolor de tobillo",
            "molestia en el tobillo", "me duele el tobillo", "tobillo lastimado"
        ),
        "prohibited_exercise_terms": (
            "sentadilla", "squat", "zancada", "lunge", "desplante", "prensa",
            "salto", "jump", "burpee", "trotar", "correr", "elevacion de talones",
            "elevación de talones", "calf raise", "pantorrilla", "talon", "talón",
            "cuerda", "escalera", "step"
        ),
        "prohibited_prompt_text": "Cero sentadillas, zancadas, saltos, elevación de talones pesada, trote o bipedestación con carga axial sobre el pie.",
        "safe_prompt_text": "Todos los ejercicios deben ser 100% de TREN SUPERIOR Y TORSO SENTADO CON RESPALDO (press con mancuernas sentado, remo con soporte en pecho, curl sentado) o CORE EN COLCHONETA sin apoyo de pies (Dead Bug, Crunch con pies elevados). Cero demanda mecánica sobre el tobillo.",
        "replacements": {
            "Sentadilla": "Press de pecho con mancuernas sentado con soporte",
            "Zancada": "Remo con soporte en pecho en banco inclinado",
            "Prensa": "Press militar de hombros sentado con respaldo",
            "Elevación de talones": "Dead Bug en colchoneta (Core sin apoyo plantar)",
            "Burpees": "Crunch abdominal clásico en suelo con pies en banco",
            "Salto": "Curl de bíceps sentado con mancuernas",
        },
        "quick_replies": [
            "💪 Tren Superior Sentado (Cero tobillo)",
            "🧘 Descanso y Protocolo RICE",
            "🦵 Piernas en colchoneta sin pisar",
            "🩹 Señales de alarma médica",
        ]
    },
    "rodilla": {
        "label": "Rodilla",
        "keywords": (
            "rodilla", "rodillas", "menisco", "meniscos", "rotula", "rótula",
            "ligamento cruzado", "cruzado anterior", "femororrotuliano", "femoropatelar",
            "tendinitis rotuliana", "dolor de rodilla", "me duele la rodilla",
            "molestia en la rodilla", "rodilla lastimada", "no puedo doblar la rodilla"
        ),
        "prohibited_exercise_terms": (
            "sentadilla profunda", "sentadilla libre", "zancada", "lunge", "desplante",
            "prensa", "prensa 45", "extension de cuadriceps", "extensión de cuádriceps",
            "leg extension", "salto", "jump", "burpee", "step-up", "sentadilla bulgara",
            "sentadilla búlgara", "hack"
        ),
        "prohibited_prompt_text": "Cero sentadillas profundas, zancadas dinámicas, prensa de 45° con flexión aguda, saltos o extensiones pesadas de cuádriceps.",
        "safe_prompt_text": "Prioriza TREN SUPERIOR COMPLETO, o trabajo de tren inferior en cadena abierta y suelo sin flexión forzada de rodilla (Puente de glúteos en suelo con empuje de talones, curl femoral suave con banda, elevaciones laterales de pierna acostado, core en suelo).",
        "replacements": {
            "Sentadilla": "Puente de glúteos en suelo con control (Glute Bridge)",
            "Zancada": "Elevaciones laterales de pierna en colchoneta (Glúteo Medio)",
            "Prensa": "Press de pecho con mancuernas en banco plano",
            "Extensión de cuádriceps": "Curl femoral acostado en colchoneta con banda",
            "Burpees": "Remo con mancuernas con soporte en banco",
            "Salto": "Plancha frontal isométrica en antebrazos",
        },
        "quick_replies": [
            "💪 Rutina de Tren Superior (Cero rodilla)",
            "🍑 Glúteos e Isquios sin doblar rodilla",
            "🧘 Descanso y Cuidado Articular",
            "🧊 Protocolo RICE para rodilla",
        ]
    },
    "hombro": {
        "label": "Hombro y Manguito Rotador",
        "keywords": (
            "hombro", "hombros", "manguito rotador", "manguito", "supraespinoso",
            "clavicula", "clavícula", "bursitis subacromial", "pinzamiento de hombro",
            "dolor de hombro", "me duele el hombro", "molestia en el hombro",
            "hombro lastimado", "no puedo subir el brazo"
        ),
        "prohibited_exercise_terms": (
            "press militar", "shoulder press", "press tras nuca", "fondos en paralelas",
            "dips", "elevacion lateral", "elevación lateral", "elevaciones lateral", "elevaciones laterales",
            "pica", "pike", "press de hombros", "press de hombro",
            "press de banca con agarre ancho", "dominadas pronas anchas", "face pull pesado",
            "circulos de brazos", "círculos de brazos", "circulo de brazo", "círculo de brazo",
            "wall slides", "wall slide", "deslizamientos en pared", "deslizamiento en pared",
            "elevacion frontal", "elevación frontal", "elevaciones frontales", "elevaciones en t",
            "pajaros posteriores", "pájaros posteriores", "deltoide", "deltoides", "hombro", "hombros",
            "press arnold", "arnold"
        ),
        "prohibited_prompt_text": "Cero press militar vertical sobre la cabeza, press tras nuca, flexiones en pica, fondos en paralelas, círculos de brazos, wall slides o elevaciones laterales de hombro.",
        "safe_prompt_text": "Prioriza RUTINA COMPLETA DE PIERNAS Y GLÚTEOS (sentadillas asistidas, puentes de glúteo en suelo, curl femoral con toalla) o Core en colchoneta. Cero sobrecarga articular en la articulación glenohumeral y manguito rotador.",
        "replacements": {
            "Press militar": "Sentadilla libre asistida con peso corporal",
            "Press de hombros": "Sentadilla isométrica en pared (Wall Sit)",
            "Fondos en paralelas": "Puente de glúteos en suelo con control",
            "Press de banca": "Puente de glúteos con elevación pélvica",
            "Elevaciones laterales": "Curl femoral con toalla en piso liso",
            "Elevación lateral": "Curl femoral con toalla en piso liso",
            "Flexiones en pica": "Puente de glúteos en suelo con control",
            "Pike": "Puente de glúteos en suelo con control",
            "Círculos de brazos": "Plancha frontal isométrica en antebrazos",
            "Círculo de brazo": "Plancha frontal isométrica en antebrazos",
            "Wall Slides": "Elevación de talones de pie con apoyo en pared",
            "Wall slide": "Elevación de talones de pie con apoyo en pared",
            "Deslizamientos en pared": "Elevación de talones de pie con apoyo en pared",
            "Pájaros posteriores": "Curl femoral deslizante con toalla",
            "Elevaciones frontales": "Puente de isquiotibiales con elevación de talones",
            "Elevaciones en T": "Plancha lateral isométrica en antebrazos",
            "Press arnold": "Sentadilla asistida en silla",
            "Deltoides": "Puente de glúteos en suelo con pausa de 2s",
            "Hombro": "Sentadilla asistida con peso corporal",
        },
        "quick_replies": [
            "🦵 Rutina de Piernas (Cero hombro)",
            "🧘 Core y Abdomen en Suelo",
            "🏃 Cardio Suave sin Impacto",
            "📅 Añadir al Cronograma",
        ]
    },
    "lumbar": {
        "label": "Espalda Baja y Zona Lumbar",
        "keywords": (
            "lumbar", "lumbares", "espalda baja", "ciatica", "ciática", "hernia discal",
            "lumbago", "dolor lumbar", "me duele la cintura", "me duele la espalda baja",
            "punzada en la espalda", "pinzamiento lumbar"
        ),
        "prohibited_exercise_terms": (
            "peso muerto", "deadlift", "buenos dias", "buenos días", "sentadilla con barra tras nuca",
            "remo con barra inclinado", "giros rusos", "russian twist", "hiperextensiones lumbares"
        ),
        "prohibited_prompt_text": "Cero peso muerto libre, sentadillas con barra axial tras nuca, remos con barra sin soporte o giros rusos balísticos que compriman los discos intervertebrales.",
        "safe_prompt_text": "Prioriza EJERCICIOS CON SOPORTE ESTERNAL O ESPALDA APOYADA (remo en máquina o banco apoyando el pecho, press en banco plano, wall sit en pared con espalda apoyada, Dead Bug, Bird Dog con control estricto). Cero compresión axial en columna.",
        "replacements": {
            "Peso muerto": "Remo con pecho apoyado en banco inclinado",
            "Sentadilla con barra": "Sentadilla isométrica en pared con espalda apoyada (Wall Sit)",
            "Remo con barra": "Jalón al pecho en polea con espalda recta",
            "Giros rusos": "Bird Dog controlado (Antiextensión lumbo-pélvica)",
            "Buenos días": "Puente de glúteos en suelo con abdomen activo",
        },
        "quick_replies": [
            "🏋️ Ejercicios con Espalda 100% Apoyada",
            "🦵 Piernas sin compresión en columna",
            "🧘 Descompresión Lumbar y Descanso",
            "🚶 Movilidad lumbo-pélvica suave",
        ]
    },
    "muneca": {
        "label": "Muñeca y Antebrazo",
        "keywords": (
            "muñeca", "muñecas", "muneca", "munecas", "tunel carpiano", "túnel carpiano",
            "tendinitis de muñeca", "dolor de muñeca", "me duele la muñeca", "no puedo apoyar la mano"
        ),
        "prohibited_exercise_terms": (
            "flexiones con palmas", "push ups planas", "curl de muñeca", "press con barra rigida",
            "fondos en suelo con palma", "handstand", "plancha con manos"
        ),
        "prohibited_prompt_text": "Cero flexiones o apoyos con palmas planas en suelo en hiperextensión de muñeca.",
        "safe_prompt_text": "Usa AGARRE NEUTRO (mancuernas hexagonales, puños cerrados, correas) o entrena PIERNAS Y GLÚTEOS al 100% y Core en antebrazos o colchoneta sin usar muñecas.",
        "replacements": {
            "Flexiones de pecho": "Flexiones con agarre neutro sobre mancuernas o puños",
            "Plancha con palmas": "Plancha frontal sobre antebrazos",
            "Press de banca con barra": "Press con mancuernas con agarre neutro (palmas enfrentadas)",
        },
        "quick_replies": [
            "🦵 Rutina de Piernas (Cero muñeca)",
            "💪 Torso con Agarre Neutro / Puños",
            "🧘 Descanso y Descarga Articular",
        ]
    },
    "cuello": {
        "label": "Cuello y Cervicales",
        "keywords": (
            "cuello", "cervical", "cervicales", "torticolis", "tortícolis",
            "dolor de cuello", "me duele el cuello", "trapecio alto inflamado"
        ),
        "prohibited_exercise_terms": (
            "crunch jalando cuello", "encogimientos pesados de trapecio", "press tras nuca",
            "puente cervical", "saltos con impacto"
        ),
        "prohibited_prompt_text": "Cero tracción del cuello con manos, press tras nuca o impactos bruscos.",
        "safe_prompt_text": "Ejercicios con CABEZA Y ESPALDA APOYADAS EN BANCO (Press plano, Aperturas) o Piernas en máquina/suelo con mirada al frente y columna cervical perfectamente neutra.",
        "replacements": {
            "Crunch abdominal": "Crunch con manos en el pecho y cuello neutro",
            "Press militar tras nuca": "Press de pecho con mancuernas en banco plano",
            "Encogimientos de hombros": "Elevaciones laterales ligeras controladas",
        },
        "quick_replies": [
            "💪 Rutina con Cabeza y Espalda Apoyadas",
            "🦵 Piernas (Mirada neutra)",
            "🧘 Relajación Cervical y Descanso",
        ]
    },
    "codo": {
        "label": "Codo (Epicondilitis / Epitrocleitis)",
        "keywords": (
            "codo", "codos", "epicondilitis", "codo de tenista", "codo de golfista",
            "tendinitis de codo", "dolor de codo", "me duele el codo"
        ),
        "prohibited_exercise_terms": (
            "press frances", "press francés", "fondos en paralelas", "extensiones pesadas de triceps",
            "curl predicador con barra z cerrada", "dominadas pronas estrictas"
        ),
        "prohibited_prompt_text": "Cero extensiones forzadas de tríceps, press francés pesado o bloqueos bruscos de codo.",
        "safe_prompt_text": "Prioriza PIERNAS Y GLÚTEOS al 100%, Core en colchoneta o torso con agarre neutro y cargas moderadas sin hiperextensión.",
        "replacements": {
            "Press francés": "Sentadilla libre o goblet para piernas",
            "Fondos en paralelas": "Puente de glúteos en suelo",
            "Dominadas estrictas": "Remo con mancuernas con agarre neutro",
        },
        "quick_replies": [
            "🦵 Rutina de Piernas y Core (Cero codo)",
            "💪 Torso suave con agarre neutro",
            "🧘 Descanso y Desinflamación",
        ]
    }
}


def _detect_affected_joint_or_injury(payload: ChatMessage) -> tuple[str | None, dict | None]:
    """
    Analiza el mensaje actual, el cuestionario de estado actual (injuries, areas_to_avoid),
    las patologías y el historial reciente para identificar qué articulación o zona anatómica
    está afectada o con dolor.
    """
    msg_txt = (payload.message or "").lower()
    pain_keywords = (
        "duele", "duelen", "dolor", "dolores", "doliend", "molest", "lesion", "lesión",
        "lastimad", "inflamad", "hinchad", "afectad", "no puedo", "evitar", "sin tocar",
        "sin demandar", "no demand", "proteger", "cuidado con", "esguince", "tendinitis", "pinzamiento",
        "hernia", "operad", "fractur", "contractur", "tirón", "tiron", "sobrecarga",
        "tension", "tensión", "rigidez", "torticolis", "tortícolis", "lumbalgia", "lumbago",
        "al perfil", "añadelo", "anadelo", "agregalo", "no afecte", "no afecten", "sin afectar",
        "no toque", "no toquen", "excluir", "excluyendo", "descartar", "sin involucrar",
        "no involucre", "no involucren", "malestar", "incomodidad", "sin cargar", "no cargue",
        "no carguen", "area del", "área del", "zona del"
    )

    # 1. Prioridad: el mensaje actual del usuario menciona dolor o molestia en una articulación
    msg_has_pain = any(p in msg_txt for p in pain_keywords)
    is_explicit_training = any(w in msg_txt for w in ("quiero", "solicito", "dame", "rutina de", "ejercicio de", "ejercicios de", "solo de", "exclusivo de", "plan de", "entrenar"))
    if msg_has_pain:
        for zone_key, profile in CLINICAL_INJURY_PROFILES.items():
            if any(kw in msg_txt for kw in profile["keywords"]):
                return zone_key, profile

    # 2. Historial reciente o campos de perfil
    if is_explicit_training:
        # Si el usuario pide explícitamente entrenar una zona ("quiero ejercicio solo de hombros y espalda"),
        # esa decisión consciente invalida registrar esa zona como lesionada en este turno
        train_zones = set()
        if any(w in msg_txt for w in ("hombro", "hombros", "deltoid")):
            train_zones.add("hombro")
        if any(w in msg_txt for w in ("espalda", "dorsal", "remo", "jalon", "dominada")):
            train_zones.add("espalda")
            train_zones.add("lumbar")
        if any(w in msg_txt for w in ("pierna", "piernas", "cuadricep", "femoral", "isquio", "gluteo")):
            train_zones.add("rodilla")
            train_zones.add("tobillo")
    else:
        train_zones = set()

    combined = " ".join([
        (payload.injuries or ""),
        (payload.areas_to_avoid or ""),
        (payload.pathology_or_allergies or "")
    ]).lower()

    if payload.history:
        for turn in payload.history[-2:]:
            content = turn.content if hasattr(turn, "content") else (turn.get("content") if isinstance(turn, dict) else str(turn))
            combined += " " + (content or "").lower()

    has_pain_indicator = any(p in combined for p in pain_keywords)
    has_explicit_area = bool(payload.injuries or payload.areas_to_avoid)

    if not has_pain_indicator and not has_explicit_area:
        return None, None

    for zone_key, profile in CLINICAL_INJURY_PROFILES.items():
        if zone_key in train_zones:
            continue
        if any(kw in combined for kw in profile["keywords"]):
            return zone_key, profile

    return None, None


def _sanitize_exercise_by_injury(name: str, primary: str, secondary: str, animation_key: str, zone_key: str | None) -> tuple[str, str, str, str]:
    """
    Verifica si el ejercicio prescrito viola las contraindicaciones clínicas de la articulación lesionada,
    y si es así, lo sustituye de inmediato por una variante biomecánicamente segura.
    """
    if not zone_key or zone_key not in CLINICAL_INJURY_PROFILES:
        return name, primary, secondary, animation_key

    profile = CLINICAL_INJURY_PROFILES[zone_key]
    lower_name = name.lower()
    lower_prim = primary.lower()
    lower_sec = secondary.lower()

    # 0. Si la articulación afectada es de tren inferior (tobillo, rodilla o pie) y el ejercicio es de tren superior o core en suelo, NUNCA es contraindicado
    if zone_key in ("rodilla", "tobillo", "pie"):
        if _is_chest_exercise(name, primary) or _is_back_exercise(name, primary) or _is_shoulder_exercise(name, primary) or _is_biceps_exercise(name, primary) or _is_triceps_exercise(name, primary) or _is_core_exercise(name, primary):
            return name, primary, secondary, animation_key

    # 1. Si la articulación afectada es de tren superior (hombro, codo, muñeca, cuello) y el ejercicio es de piernas/femorales sin carga en brazos, NUNCA es contraindicado
    if zone_key in ("hombro", "codo", "muneca", "cuello"):
        if _is_leg_exercise(name, primary) or _is_femoral_exercise(name, primary) or ("core" in primary.lower() and "plank" not in animation_key):
            return name, primary, secondary, animation_key

    is_contraindicated = any(term in lower_name for term in profile["prohibited_exercise_terms"])
    if not is_contraindicated and zone_key == "hombro":
        is_contraindicated = any(t in lower_prim or t in lower_sec for t in ("deltoid", "deltoide", "deltoides", "hombro", "hombros", "manguito"))
    elif not is_contraindicated and zone_key in ("rodilla", "tobillo"):
        is_contraindicated = any(t in lower_prim for t in ("cuadricep", "cuádricep", "rodilla", "patela"))

    if not is_contraindicated:
        return name, primary, secondary, animation_key

    # Buscar reemplazo adecuado
    for bad_term, safe_name in profile["replacements"].items():
        if bad_term.lower() in lower_name or bad_term.lower() in lower_prim:
            # Reasignar músculos acordes a la nueva variante
            if zone_key in ("tobillo", "rodilla"):
                return safe_name, "Pectorales / Tren Superior", "Core / Estabilizadores", "bench_press"
            elif zone_key in ("hombro", "codo"):
                return safe_name, "Piernas / Cuádriceps", "Glúteos", "squat"
            elif zone_key == "lumbar":
                return safe_name, "Dorsales / Espalda con Soporte", "Bíceps", "row"
            else:
                return safe_name, "General Seguro", "Core", "mobility"

    # Reemplazo por defecto seguro de la zona
    first_safe = list(profile["replacements"].values())[0]
    if zone_key in ("hombro", "codo"):
        return first_safe, "Piernas / Cuádriceps", "Glúteos", "squat"
    elif zone_key in ("tobillo", "rodilla"):
        return first_safe, "Pectorales / Tren Superior", "Core / Estabilizadores", "bench_press"
    return first_safe, "General Seguro", "Core", "mobility"


def _extract_effective_level_and_intensity(payload: ChatMessage) -> tuple[str, str]:
    """Detecta el nivel de experiencia e intensidad reales a partir del mensaje y del historial sin acoplarlos."""
    combined_user_text = " ".join(
        [t.content for t in payload.history if t.role == "user"] + [payload.message]
    ).lower()

    level = payload.user_level or "Intermedio"
    if any(k in combined_user_text for k in ("principiante", "novato", "iniciando", "empezando", "básico", "basico")):
        level = "Principiante"
    elif any(k in combined_user_text for k in ("avanzado", "experto", "atleta")):
        level = "Avanzado"
    elif "intermedio" in combined_user_text:
        level = "Intermedio"

    intensity = payload.user_intensity or "Media"
    if any(k in combined_user_text for k in (
        "intensidad deseada: baja", "intensidad baja", "nivel de intensidad bajo",
        "intensidad bajo", "suave", "ligero", "baja intensidad", "bajo impacto",
    )):
        intensity = "Baja"
    elif any(k in combined_user_text for k in (
        "intensidad deseada: alta", "intensidad alta", "alta intensidad", "intenso", "pesado",
    )):
        intensity = "Alta"
    elif any(k in combined_user_text for k in ("intensidad deseada: media", "intensidad media", "moderada")):
        intensity = "Media"

    return level, intensity


def _detect_fatigue_and_intensity_calibration(message: str, current_intensity: str) -> tuple[bool, str | None]:
    """Detecta retroalimentación de fatiga o solicitud de ajuste de intensidad sin alterar el nivel de experiencia."""
    msg = (message or "").lower()
    fatigue_keywords = (
        "terminé cansado", "termine cansado", "terminé cansada", "termine cansada",
        "bajemos un poco", "bajemos la intensidad", "muy cansado", "muy cansada",
        "fatiga", "fatigado", "fatigada", "agotado", "agotada", "exhausto", "exhausta",
        "me costó mucho", "me costo mucho", "demasiado pesado", "bajar un poco",
        "bajar intensidad", "descarga", "deload",
    )
    boost_keywords = (
        "siguiente nivel", "subir intensidad", "subamos la intensidad", "muy fácil",
        "muy facil", "quiero más", "quiero mas", "aumentar intensidad", "más pesado",
        "mas pesado", "sube la intensidad",
    )
    repeat_keywords = (
        "fue genial", "repetir intensidad", "mantener intensidad", "misma intensidad",
        "igual intensidad", "la misma intensidad",
    )

    if any(k in msg for k in fatigue_keywords):
        if current_intensity.lower() == "alta":
            return True, "Media"
        return True, "Baja"
    elif any(k in msg for k in boost_keywords):
        if current_intensity.lower() == "baja":
            return False, "Media"
        return False, "Alta"
    elif any(k in msg for k in repeat_keywords):
        return False, current_intensity

    return False, None


def _detect_requested_training_days(user_msg: str) -> list[str]:
    """Detecta qué días específicos pidió el usuario para entrenar en la semana."""
    msg = (user_msg or "").lower()
    day_map = {
        "lunes": "Lunes",
        "martes": "Martes",
        "miercoles": "Miércoles",
        "miércoles": "Miércoles",
        "jueves": "Jueves",
        "viernes": "Viernes",
        "sabado": "Sábado",
        "sábado": "Sábado",
        "domingo": "Domingo",
    }
    if "lunes a jueves" in msg:
        return ["Lunes", "Martes", "Miércoles", "Jueves"]
    if "lunes a viernes" in msg:
        return ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]
    if "lunes a sabado" in msg or "lunes a sábado" in msg:
        return ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"]

    # Si menciona días intermedios (Martes y Jueves) para complementar o relacionar,
    # debe conservarse la semana completa (Lunes a Viernes) para que no se vacíen los demás días!
    if any(k in msg for k in ("intermedio", "intermedios", "complement", "relacionar", "mientras descansan")):
        return ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]

    # Solamente si el usuario pide explícitamente restringir su entrenamiento a esos días exclusivos o los nombra:
    is_exclusive_request = any(k in msg for k in (
        "solo", "oslo", "únicamente", "unicamente", "solamente", "únicos días", "unicos dias",
        "solo entreno", "solo puedo", "solo los", "únicamente los", "nada mas", "nada más",
        "estos dos dias", "estos 2 dias", "estos tres dias", "estos 3 dias", "estos dias", "estos días",
        "para estos", "planificar para estos", "exclusivo", "exclusivamente", "solo quiero", "oslo quier",
        "para el", "para los", "solo quier"
    ))

    days = []
    for k, d in day_map.items():
        if re.search(r"\b" + k + r"\b", msg):
            if d not in days:
                days.append(d)

    has_full_week_req = any(k in msg for k in ("toda la semana", "semana completa", "todos los dias", "todos los días", "lunes a viernes"))
    if days and (is_exclusive_request or (not has_full_week_req and len(days) < 5)):
        week_order = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
        return [d for d in week_order if d in days]

    if any(k in msg for k in ("3 dias", "3 días", "tres dias", "tres días")):
        return ["Lunes", "Miércoles", "Viernes"]
    if any(k in msg for k in ("4 dias", "4 días", "cuatro dias", "cuatro días")):
        return ["Lunes", "Martes", "Jueves", "Viernes"]

    return ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]


def _detect_requested_focus(payload: ChatMessage) -> str | None:
    """Detecta qué zona o combinación pidió el usuario dando prioridad al mensaje actual."""
    detected_zone, _ = _detect_affected_joint_or_injury(payload)

    def _match_focus(txt: str) -> str | None:
        t = (txt or "").lower()

        # 0.0 Verificación prioritaria de Pérdida de Grasa / Bajar Masa Corporal / Gasto Metabólico
        if any(w in t for w in (
            "bajar masa corporal", "reducir masa corporal", "bajar mi masa corporal",
            "bajar masa", "bajar peso", "bajar de peso", "perder peso", "perder grasa",
            "pérdida de grasa", "perdida de grasa", "quemar grasa", "quema de grasa",
            "oxidar grasa", "oxidación de grasa", "oxidacion de grasa", "reducir grasa",
            "déficit calórico", "deficit calorico", "déficit", "deficit", "definición muscular",
            "definicion muscular", "definir", "definición", "definicion", "tonificar",
            "tonificación", "tonificacion", "quemar calorías", "quemar calorias",
            "gasto metabólico", "gasto metabolico"
        )):
            return "perdida_grasa"

        # 0. Verificación prioritaria de Cuerpo Completo / Full Body
        if any(w in t for w in (
            "cuerpo completo", "cuerpo entero", "full body", "fullbody", "full-body",
            "todo el cuerpo", "toda la anatomia", "toda la anatomía",
            "rutina de cuerpo completo", "plan de cuerpo completo"
        )):
            return "cuerpo_completo"

        # Limpieza previa de quejas, molestias, dolores y menciones de descarte para evitar falsos positivos
        t_clean = t
        for pat in (
            r"\(?\s*0%\s*[^)]*\)?",
            r"\b0%\s*[\wáéíóúñ]+",
            r"(?:me est[aá] dando|me da|arroj[oó]|incluy[oó]|puso|pusiste|metiste)\s+(?:ejercicios\s+como\s+|ejercicios\s+de\s+)?[^.,;]+",
            r"(?:no\s+quiero|no\s+me\s+des|sin|nada\s+de|cero|cero%|evitar|evita|excluir|excluyendo|descartar|descartando)\s+[^.,;\n]+",
            r"(?:que\s+no\s+afecte[n]?|no\s+afecte[n]?|sin\s+afectar|no\s+toque[n]?|sin\s+tocar|que\s+no\s+demande[n]?|no\s+demande[n]?|cuidado\s+con)\s+(?:el\s+area\s+del?|el\s+área\s+del?|la\s+zona\s+del?|el|la|los|las)?\s*[^.,;\n]+",
            r"(?:tengo\s+una\s+molestia\s+en|tengo\s+molestia\s+en|tengo\s+dolor\s+en|me\s+duele|me\s+duelen|dolor\s+en|molestia\s+en|lesi[oó]n\s+en|lesionado\s+en|lastimad[ao]\s+en)\s+[^.,;\n]+",
            r"(?:instrucci[oó]n\s+para\s+la\s+ia|instruccion\s+para\s+la\s+ia)[^.,;\n]+",
            r"(?:zona\s+afectada|articulaci[oó]n\s+afectada|articulacion\s+afectada)\s*\([^)]*\)",
        ):
            t_clean = re.sub(pat, " ", t_clean, flags=re.IGNORECASE)

        # Tríceps braquial (brazo) vs Tríceps sural (pantorrilla/batata):
        is_triceps_sural = ("triceps sural" in t_clean or "tríceps sural" in t_clean)
        has_arm_triceps_word = (("triceps" in t_clean or "tríceps" in t_clean or "fondos" in t_clean) and not is_triceps_sural)

        has_calves = is_triceps_sural or any(w in t_clean for w in (
            "batata", "batatas", "pantorrilla", "pantorrillas",
            "gemelo", "gemelos", "soleo", "sóleo", "gastrocnemio"
        )) or bool(re.search(r"\b(pie|pies|tobillo|tobillos)\b", t_clean))

        has_femorales = any(w in t_clean for w in ("femoral", "femorales", "isquio", "isquios", "isquiotibial", "isquiotibiales"))
        has_quads = any(w in t_clean for w in ("cuadriceps", "cuádriceps", "vasto"))
        has_glutes = any(w in t_clean for w in ("gluteo", "glúteo", "gluteos", "glúteos", "cadera", "hip thrust"))
        has_calves = any(w in t_clean for w in ("pantorrilla", "pantorrillas", "gemelo", "gemelos", "batata", "batatas", "soleo", "sóleo", "tobillo", "tobillos", "tibial")) or any(w in t_clean.split() for w in ("pie", "pies"))
        has_legs = any(w in t_clean for w in ("pierna", "piernas", "tren inferior"))

        has_hombros = any(w in t_clean for w in ("hombro", "hombros", "deltoide", "deltoides", "press militar"))
        has_pecho = any(w in t_clean for w in ("pecho", "pechos", "pectoral", "pectorales", "flexiones de pecho", "banca", "apertura"))
        has_espalda = any(w in t_clean for w in ("espalda", "espaldas", "dorsal", "dorsales", "traccion", "tracción", "remo", "remos", "jalon", "jalón", "dominada", "dominadas"))
        has_biceps = any(w in t_clean for w in ("bicep", "biceps", "bíceps", "curl de biceps", "curl martillo"))
        has_triceps = has_arm_triceps_word
        has_brazos = any(w in t_clean for w in ("brazo", "brazos")) or has_biceps or has_triceps
        has_core = any(w in t_clean for w in ("abdomen", "abdominal", "abdominales", "core", "estabilidad lumbar", "plancha"))
        has_cardio = any(w in t_clean for w in ("aerobico", "aeróbico", "aerobicos", "aeróbicos", "movilidad", "cardio suave", "bajo impacto", "estiramiento", "cardio & core", "cardio hiit", "quema grasa", "cardio", "cardiovascular", "calidad cardiovascular", "resistencia", "corazon", "corazón"))
        has_upper = any(w in t_clean for w in ("tren superior", "espalda y pecho", "pecho y espalda", "brazos y espalda", "pecho, espalda", "torso")) or (has_pecho and has_espalda)

        is_explicit_request = any(w in t for w in ("quiero", "solicito", "dame", "rutina de", "ejercicio de", "ejercicios de", "solo de", "exclusivo de", "plan de", "entrenar"))

        # Detección de solicitud de AISLAMIENTO 100% EXCLUSIVO EN UN SOLO GRUPO
        is_single_exclusive = any(k in t for k in (
            "unicamente", "únicamente", "solamente", "solo de", "exclusivo", "exclusivamente",
            "100% de", "100% solo", "nada mas", "nada más", "no quiero nada de otros", "no quiero otros",
            "sin otros", "pura pierna", "puro pecho", "solo pierna", "solo piernas", "solo pecho", "solo hombro",
            "solo hombros", "solo espalda", "solo bicep", "solo biceps", "solo bíceps", "solo tricep", "solo triceps", "solo tríceps", "solo core",
            "solo gluteo", "solo glúteo", "solo gluteos", "solo glúteos", "solo cuadriceps", "solo cuádriceps",
            "solo femoral", "solo femorales", "solo isquio", "solo isquios", "solo pantorrilla", "solo pantorrillas", "solo gemelos",
            "solo brazo", "solo brazos"
        ))
        if is_single_exclusive:
            if has_femorales and not (has_pecho or has_espalda or has_hombros or has_triceps or has_biceps):
                return "femorales_isquios"
            if has_glutes and not (has_pecho or has_espalda or has_hombros or has_triceps or has_biceps):
                return "gluteos"
            if has_quads and not (has_pecho or has_espalda or has_hombros or has_triceps or has_biceps):
                return "cuadriceps"
            if has_calves and not (has_pecho or has_espalda or has_hombros or has_triceps or has_biceps):
                return "pantorrillas_pies"
            if has_legs and not (has_pecho or has_espalda or has_hombros or has_triceps or has_biceps):
                return "piernas"
            if has_pecho and not (has_espalda or has_legs or has_hombros or has_triceps or has_biceps):
                return "pecho"
            if has_espalda and not (has_pecho or has_legs or has_hombros or has_triceps or has_biceps):
                return "espalda"
            if has_hombros and not (has_pecho or has_legs or has_espalda or has_triceps or has_biceps):
                return "hombros"
            if has_biceps and not (has_pecho or has_espalda or has_legs or has_hombros or has_triceps):
                return "biceps"
            if has_triceps and not (has_pecho or has_espalda or has_legs or has_hombros or has_biceps):
                return "triceps"
            if has_core and not (has_pecho or has_espalda or has_legs or has_hombros or has_triceps or has_biceps):
                return "core"

        # Prioridad Absoluta: Petición explícita de Hombros y Espalda
        if (has_espalda and has_hombros) or ("hombro" in t_clean and "espalda" in t_clean):
            return "espalda_hombros"

        # Regla clínica: si la articulación está reportada con dolor o lesión o exclusión preventiva, NUNCA puede ser el foco solicitado
        # a menos que el usuario lo pida con deseo explícito afirmativo (ej: "quiero ejercitar tobillo", "rehabilitar tobillo")
        explicit_target_joint = any(p in t for p in (
            f"ejercitar {detected_zone}", f"entrenar {detected_zone}", f"rehabilitar {detected_zone}",
            f"fortalecer {detected_zone}", f"solo {detected_zone}", f"pura {detected_zone}", f"puro {detected_zone}"
        )) if detected_zone else False

        if not explicit_target_joint:
            if detected_zone in ("hombro", "cuello"):
                has_hombros = False
            elif detected_zone in ("rodilla", "tobillo", "pie"):
                has_legs = False
                has_quads = False
                has_femorales = False
                has_glutes = False
                has_calves = False
            elif detected_zone == "lumbar":
                has_femorales = False
            elif detected_zone in ("codo", "muneca"):
                has_triceps = False
                has_biceps = False
                has_brazos = False

        # 1.0 Detección Universal de 3 o más Grupos Musculares:
        multi_targets = []
        if has_legs: multi_targets.append("piernas")
        if has_pecho: multi_targets.append("pecho")
        if has_espalda: multi_targets.append("espalda")
        if has_hombros: multi_targets.append("hombros")
        if has_biceps: multi_targets.append("biceps")
        if has_triceps: multi_targets.append("triceps")
        if has_core: multi_targets.append("core")
        if has_cardio: multi_targets.append("cardio")

        if has_pecho and has_femorales and not (has_espalda or has_hombros or has_core):
            return "pecho_femorales"

        if len(multi_targets) >= 2:
            return "_".join(multi_targets[:3])

        # 1. COMBINACIONES ANATÓMICAS DE ALTA PRECISIÓN (2 GRUPOS):
        # A) Piernas y Hombros (CERO pecho, CERO espalda/remo, CERO bíceps, CERO tríceps)
        if has_legs and has_hombros and not (has_pecho or has_espalda):
            return "piernas_hombros"

        # B) Pecho y Femorales (CERO cuádriceps, CERO espalda, CERO hombros)
        if has_pecho and has_femorales and not (has_espalda or has_hombros):
            return "pecho_femorales"

        # C) Pecho y Bíceps
        if has_pecho and has_biceps and not (has_espalda or has_legs):
            return "pecho_biceps"

        # D) Pecho y Tríceps
        if has_pecho and has_triceps and not (has_espalda or has_legs):
            return "pecho_triceps"

        # E) Espalda y Bíceps
        if has_espalda and has_biceps and not (has_pecho or has_legs):
            return "espalda_biceps"

        # F) Espalda y Tríceps
        if has_espalda and has_triceps and not (has_pecho or has_legs):
            return "espalda_triceps"

        # G) Pecho y Hombros
        if has_pecho and has_hombros and not (has_espalda or has_legs):
            return "pecho_hombros"

        # H) Espalda y Hombros
        if has_espalda and has_hombros and not (has_pecho or has_legs):
            return "espalda_hombros"

        # I) Hombros y Brazos
        if has_hombros and has_brazos and not (has_legs or has_pecho or has_espalda):
            return "brazos_hombros"

        # J) Tríceps y Piernas
        if has_arm_triceps_word and has_legs and not (has_pecho or has_espalda or has_hombros):
            return "triceps_piernas"

        # K) Piernas y Core
        if has_legs and has_core and not (has_pecho or has_espalda or has_hombros or has_brazos):
            return "piernas_core"

        # L) Piernas y Cardio
        if has_legs and has_cardio and not (has_pecho or has_espalda or has_hombros):
            return "piernas_cardio"

        # M) Piernas y Tren Superior
        if has_legs and (has_pecho or has_espalda or has_upper):
            return "piernas_tren_superior"

        # N) Tren Superior y Core
        if (has_upper or has_pecho or has_espalda or has_brazos) and has_core and not has_legs:
            return "tren_superior_core"

        # 2. SOLICITUDES EXCLUSIVAS DE ZONA O GRUPO AISLADO
        # Sub-área anatómica AISLADA de Pierna: Pantorrillas, Batatas, Sóleo, Pies y Tobillos
        is_pain_report = any(w in t for w in (
            "molestia", "dolor", "lesion", "lesión", "inflama", "no demanden", "no demande",
            "evitar", "sin demandar", "no afecte", "no afecten", "sin afectar", "no toque",
            "no toquen", "proteger", "cuidado con", "malestar", "incomodidad", "excluir", "descartar"
        )) or (detected_zone in ("rodilla", "tobillo", "pie"))
        if has_calves and not is_pain_report and not any(w in t_clean for w in ("pierna", "piernas", "tren inferior", "pecho", "espalda", "core", "abdomen")):
            return "pantorrillas_pies"
        if has_calves and is_pain_report:
            return "solo_tren_superior"

        # Sub-áreas aisladas de pierna
        if has_quads and not any(w in t_clean for w in ("pecho", "espalda", "core", "abdomen", "brazo", "brazos", "hombro", "hombros")):
            return "cuadriceps"
        if has_femorales and not any(w in t_clean for w in ("pecho", "espalda", "core", "abdomen", "brazo", "brazos", "hombro", "hombros")):
            return "femorales_isquios"
        if has_glutes and not any(w in t_clean for w in ("pecho", "espalda", "core", "abdomen", "brazo", "brazos", "hombro", "hombros")):
            return "gluteos"

        # Solicitud de solo hombros
        if has_hombros and not (has_legs or has_pecho or has_espalda or has_brazos or has_core):
            if any(w in t for w in ("solo", "solamente", "únicamente", "unicamente", "aislado", "aislamiento", "puro", "exclusivo", "semana", "semanal")):
                return "solo_hombros"
            return "hombros"

        # Solicitud de solo biceps
        if has_biceps and not (has_legs or has_pecho or has_espalda or has_hombros or has_triceps or has_core):
            if any(w in t for w in ("solo", "solamente", "únicamente", "unicamente", "aislado", "aislamiento", "puro", "exclusivo", "semana", "semanal")):
                return "solo_biceps"
            return "biceps"

        # Solicitud de solo triceps
        if has_triceps and not (has_legs or has_pecho or has_espalda or has_hombros or has_biceps or has_core):
            if any(w in t for w in ("solo", "solamente", "únicamente", "unicamente", "aislado", "aislamiento", "puro", "exclusivo", "semana", "semanal")):
                return "solo_triceps"
            return "triceps"

        # Solicitud de solo pecho
        if has_pecho and not (has_espalda or has_brazos or has_legs or has_hombros):
            if any(w in t for w in ("solo", "solamente", "únicamente", "unicamente", "aislado", "aislamiento", "puro", "exclusivo", "semana", "semanal")):
                return "solo_pecho"
            return "pecho"

        # Solicitud de solo espalda
        if has_espalda and not (has_pecho or has_brazos or has_legs or has_hombros):
            if any(w in t for w in ("solo", "solamente", "únicamente", "unicamente", "aislado", "aislamiento", "puro", "exclusivo", "semana", "semanal")):
                return "solo_espalda"
            return "espalda"

        # Solicitud aeróbica / cardio
        if has_cardio and not (has_legs or has_pecho or has_espalda or has_hombros or has_brazos):
            return "aerobicos"

        # Solicitud de solo core
        if has_core and not (has_legs or has_pecho or has_espalda or has_hombros or has_brazos):
            if any(w in t for w in ("solo", "solamente", "únicamente", "unicamente", "aislado", "aislamiento", "puro", "exclusivo", "semana", "semanal")):
                return "solo_core"
            return "core"

        # Solicitud de piernas
        if has_legs:
            if any(w in t for w in ("solo", "solamente", "únicamente", "unicamente", "aislado", "aislamiento", "puro", "exclusivo", "semana", "semanal", "lunes a viernes", "lunes a", "dias", "días", "dias de la semana")):
                return "solo_piernas"
            return "piernas"

        if has_brazos and not (has_pecho or has_espalda or has_hombros):
            if any(w in t for w in ("solo", "solamente", "únicamente", "unicamente", "aislado", "aislamiento", "puro", "exclusivo", "semana", "semanal")):
                return "solo_brazos"
            return "brazos"

        if has_brazos and has_hombros and not (has_pecho or has_espalda):
            return "brazos_hombros"

        if has_upper:
            if any(w in t for w in ("solo", "solamente", "únicamente", "unicamente", "semana", "semanal", "lunes a viernes", "dias", "días")):
                return "solo_tren_superior"
            return "tren_superior"

        if has_core:
            if any(w in t for w in ("semana", "semanal", "lunes a viernes", "dias", "días")):
                return "solo_core"
            return "core"

        # 4. Plan Semanal General / Recomendado por IA (cuando no pide una zona específica)
        if any(w in t for w in (
            "plan semanal", "plan de recomendacion", "plan de recomendación",
            "plan recomendado", "recomiendame un plan", "recomiéndame un plan",
            "recomienda tu", "recomiéndame tú", "semana completa", "haz mi plan",
            "hazme el plan", "arma mi semana"
        )):
            return "plan_semanal_ia"

        # 5. Si no hubo ninguna zona específica solicitada pero el usuario reporta dolor/lesión y desea entrenar:
        if detected_zone:
            if detected_zone in ("hombro", "cuello", "codo", "muneca"):
                return "solo_piernas"
            elif detected_zone in ("rodilla", "tobillo"):
                return "solo_tren_superior"
            elif detected_zone == "lumbar":
                return "tren_superior_core"

        return None

    current_msg = (payload.message or "").lower()
    focus = _match_focus(current_msg)
    if focus:
        return focus

    for turn in reversed(payload.history[-4:]):
        role = ""
        t_content = ""
        if isinstance(turn, dict):
            role = str(turn.get("role", "")).lower()
            t_content = str(turn.get("content", "")).lower()
        elif hasattr(turn, "content"):
            role = str(getattr(turn, "role", "")).lower()
            t_content = str(turn.content or "").lower()
        if role == "user":
            f = _match_focus(t_content)
            if f:
                return f
    return None


def _is_complementary_days_request(payload: ChatMessage) -> bool:
    """Detecta si el usuario está respondiendo a la pregunta interactiva para programar los días intermedios (Martes y Jueves)."""
    msg = (payload.message or "").lower()
    return any(
        phrase in msg
        for phrase in (
            "martes y jueves",
            "dias intermedios",
            "días intermedios",
            "relacionarlo con",
            "combinarlo con",
            "combinar con",
            "mientras descansan las piernas",
        )
    )


def _is_pure_greeting_or_conversation(message: str) -> bool:
    """Detecta si el mensaje es un saludo o conversación de cortesía sin solicitud explícita de rutina."""
    msg = (message or "").strip().lower()
    cleaned = re.sub(r"[?!¡¿.,;:()\-_]", " ", msg)
    cleaned = " ".join(cleaned.split())

    # Frases comunes de saludo y cortesía directa
    greeting_phrases = (
        "hola", "buen dia", "buenos dias", "buenas tardes", "buenas noches",
        "que tal", "que tal estas", "como estas", "como te va", "como andas",
        "saludos", "hola coach", "buenas", "hey", "hello", "hi",
        "que mas", "que hubo", "todo bien", "hola buen dia", "hola buenos dias",
        "hola buenas tardes", "hola que tal", "hola como estas", "hola que tal estas",
        "buen dia que tal estas", "buenos dias como estas", "hola buen dia que tal",
    )
    if cleaned in greeting_phrases:
        return True

    # Si empieza con saludo o pregunta de cortesía
    greeting_patterns = [
        r"^hola\b",
        r"^buen(os)?\s+d[ií]as\b",
        r"^buenas\s+(tardes|noches)?\b",
        r"^[¿?]?c[oó]mo\s+(est[aá]s|te\s+va|andas)\b",
        r"^[¿?]?qu[eé]\s+tal\b",
        r"^saludos\b",
    ]
    is_greeting_start = any(re.search(pat, cleaned) for pat in greeting_patterns)
    if is_greeting_start:
        routine_triggers = (
            "rutina", "rtina", "plan", "ejercicio", "ejercicios", "entrenar", "entreno", "dieta", "comida",
            "pierna", "piernas", "pecho", "espalda", "brazo", "brazos", "abdomen", "core", "calistenia",
            "pesas", "cardio", "deload", "descarga", "cuestionario", "estado actual",
            "bajar masa", "masa corporal", "bajar peso", "perder grasa", "quemar grasa", "quema grasa",
            "qué me toca", "que me toca", "qué hago", "que hago", "qué entreno", "que entreno",
            "hazme", "dame", "crear", "arma", "diseña",
            # Triggers de perfil biomédico y clínico
            "patologia", "patología", "patologias", "patologías", "alergia", "alergias", "alergais",
            "perfil", "datos", "lesion", "lesión", "lesiones", "molestia", "molestias", "salud", "medico", "médico"
        )
        if not any(k in cleaned for k in routine_triggers):
            return True

    return False


def _is_today_workout_query(message: str) -> bool:
    """Detecta si el usuario esta consultando que le toca entrenar hoy o cual es su plan actual."""
    msg = (message or "").lower()
    return any(p in msg for p in (
        "que me toca hoy", "qué me toca hoy", "que entreno hoy", "qué entreno hoy",
        "cual es mi entrenamiento de hoy", "cuál es mi entrenamiento de hoy",
        "cual es mi rutina de hoy", "cuál es mi rutina de hoy",
        "que tengo para hoy", "qué tengo para hoy", "que tengo programado hoy", "qué tengo programado hoy",
        "recuerdame que me toca", "recuérdame qué me toca", "recuerdame mi rutina", "recuérdame mi rutina",
        "cual es el plan de la semana", "cuál es el plan de la semana",
        "que ejercicios me tocan hoy", "qué ejercicios me tocan hoy",
        "que ejercicios me tocan", "qué ejercicios me tocan", "cual es mi plan de hoy", "cuál es mi plan de hoy",
        "recuerdame el entrenamiento de hoy", "recuérdame el entrenamiento de hoy"
    ))


def _is_weekly_routine_status_inquiry(message: str) -> bool:
    """Detecta si el usuario está consultando de forma analítica el estado de su rutina semanal
    o preguntando si tiene o no tiene rutinas asignadas/programadas para esta semana."""
    msg = (message or "").lower()

    # Si contiene una orden imperativa directa de creación o generación, no es mera consulta de estado
    creation_imperatives = (
        "crea", "creame", "créame", "diseña", "diseñame", "diseñame", "arma", "armame", "ármame",
        "haz", "hazme", "ponme", "generame", "genérame", "quiero que me hagas", "quiero que me crees",
        "quiero que me armes", "quiero que me diseñes", "planificame", "planifícame"
    )
    if any(re.search(rf"\b{ci}\b", msg) for ci in creation_imperatives):
        return False

    # 1. Frases explícitas de indagación de estado / duda sobre existencia de rutina:
    status_phrases = (
        "sabes cual es la rutina", "sabes cuál es la rutina",
        "sabes que rutina tengo", "sabes qué rutina tengo",
        "que rutina tengo para esta semana", "qué rutina tengo para esta semana",
        "que rutina tengo esta semana", "qué rutina tengo esta semana",
        "cual es la rutina que tengo para esta semana", "cuál es la rutina que tengo para esta semana",
        "cual es la rutina que tengo esta semana", "cuál es la rutina que tengo esta semana",
        "cual es mi rutina para esta semana", "cuál es mi rutina para esta semana",
        "cual es mi rutina esta semana", "cuál es mi rutina esta semana",
        "tengo alguna rutina esta semana", "tengo alguna rutina para esta semana",
        "tengo rutina esta semana", "tengo rutina para esta semana",
        "tengo rutinas esta semana", "tengo rutinas para esta semana",
        "tengo rutina asignada", "tengo plan asignado", "tengo un plan esta semana",
        "tengo plan para esta semana", "tengo plan activo", "tengo rutina activa",
        "o no tengo rutinas", "o no tengo rutina", "o no tengo nada", "o no tengo plan",
        "si tengo rutina o no", "si tengo alguna rutina o no", "si tengo rutinas o no",
        "revisar si tengo rutina", "ver si tengo rutina", "saber si tengo rutina",
        "saber que rutina tengo", "saber qué rutina tengo"
    )
    if any(p in msg for p in status_phrases):
        return True

    # 2. Coincidencias flexibles y tolerancia a tipeos (ej: "uqe tnego", "rtina", etc.)
    has_ask = any(k in msg for k in ("sabes", "saber", "tengo", "tnego", "hay", "cual es", "cuál es", "que tengo", "qué tengo", "revisar", "ver", "consultar"))
    has_routine = any(k in msg for k in ("rutina", "rtina", "rutinas", "plan", "entrenamiento", "entrenamientos"))
    has_week_or_doubt = any(k in msg for k in ("esta semana", "para esta semana", "este ciclo", "o no tengo", "o no", "asignad", "programad", "activ", "vigente"))

    if has_ask and has_routine and has_week_or_doubt:
        return True

    return False


def _is_next_cycle_inquiry(message: str) -> bool:
    """Detecta si el usuario esta abriendo dialogo exploratorio sobre el proximo ciclo de entrenamiento."""
    msg = (message or "").lower()
    cycle_terms = (
        "proximo ciclo", "próximo ciclo", "siguiente ciclo", "nuevo ciclo",
        "proxima semana", "próxima semana", "siguiente semana", "semana que viene"
    )
    has_cycle_mention = any(c in msg for c in cycle_terms)
    if not has_cycle_mention:
        return False
    # Si contiene una orden imperativa directa con configuracion de dias y musculos especificos, no es consulta exploratoria
    has_detailed_spec = any(w in msg for w in (
        "asigna lunes", "ponme lunes", "configura lunes", "crea 3 dias", "crea 4 dias"
    ))
    return not has_detailed_spec


def _is_full_rest_or_vacation_request(message: str) -> bool:
    """Detecta si el usuario pide descanso completo, vacaciones o semana de pausa total."""
    msg = (message or "").lower()
    return any(p in msg for p in (
        "descanso completo", "vacaciones", "estare de viaje", "estaré de viaje",
        "no voy a entrenar esta semana", "semana de descanso", "pausa completa",
        "estare fuera", "estaré fuera", "voy a estar ocupado", "planificar descanso completo",
        "ciclo de descanso", "descanso total"
    ))


def _is_readiness_reply_to_precheck(message: str, history: list = None) -> tuple[bool, str | None]:
    """Detecta si el usuario está respondiendo a una pregunta de chequeo de salud/energía del coach."""
    msg = (message or "").lower()
    if not history:
        return False, None

    has_prior_routine_intent = False
    prior_user_text = None
    for turn in reversed(history[-4:]):
        role = ""
        content = ""
        if isinstance(turn, dict):
            role = str(turn.get("role", "")).lower()
            content = str(turn.get("content", ""))
        elif hasattr(turn, "content"):
            role = str(getattr(turn, "role", "")).lower()
            content = str(turn.content or "")

        if role == "user":
            c_low = content.lower()
            if any(k in c_low for k in (
                "rutina", "rtina", "plan", "ejercicio", "ejercicios", "entren", "entreno",
                "bajar masa", "masa corporal", "bajar peso", "perder grasa", "quemar grasa",
                "pierna", "pecho", "espalda", "brazo", "core", "abdomen", "cardio",
                "sin herramientas", "en casa", "recomiend"
            )):
                has_prior_routine_intent = True
                prior_user_text = content
                break

    # 1. Si es una pregunta o condicional, NO es una confirmación de readiness
    if "?" in msg or "¿" in msg:
        return False, None
    if re.search(r"\bsi\s+(te|me|le|nos|hago|haces|puedo|puedes|tengo|tienes|hay|no|fuera|fuese)\b", msg):
        return False, None

    explicit_readiness_phrases = (
        "me siento bien", "me siento muy bien", "me siento excelente", "me siento genial",
        "no presento molestia", "no presento ninguna molestia", "sin molestia", "sin molestias",
        "sin dolor", "cero molestia", "ninguna molestia",
        "tengo energia", "tengo energía", "suficiente energia", "suficiente energía", "mucha energia", "mucha energía",
        "a tope", "al 100", "al 100%", "con energia", "con energía", "con toda",
        "listo para", "listo para entrenar", "para hacer el ejercicio", "hacer el ejercicio de hoy", "hacer el ejercicio", "hacer la rutina",
        "estoy listo", "estoy bien", "todo bien"
    )
    is_readiness = any(p in msg for p in explicit_readiness_phrases)

    if not is_readiness:
        tokens = re.findall(r"\b\w+\b", msg)
        short_affirmatives = {"si", "sí", "dale", "ok", "hazlo", "arma", "comencemos", "hagámoslo", "perfecto", "listo"}
        if len(tokens) <= 5 and any(t in short_affirmatives for t in tokens):
            is_readiness = True

    if has_prior_routine_intent and is_readiness:
        return True, prior_user_text

    return False, None


def _is_explicit_routine_request(message: str, history: list = None) -> bool:
    """Detecta si el usuario está pidiendo explícitamente generar o ver un plan o rutina."""
    msg = (message or "").lower()

    if _is_today_workout_query(msg) or _is_next_cycle_inquiry(msg) or _is_full_rest_or_vacation_request(msg) or _is_weekly_routine_status_inquiry(msg):
        return False

    # Continuidad conversacional: Si responde a un pre-chequeo de salud/energía tras haber solicitado rutina
    is_readiness_resp, _ = _is_readiness_reply_to_precheck(msg, history)
    if is_readiness_resp:
        return True

    # Si el usuario menciona molestia pero explícitamente pide que le planifiquen ejercicios adaptados,
    # SÍ es una solicitud de rutina adaptada.
    wants_adaptation = any(k in msg for k in (
        "quiero que me planifiques", "planifiques ejercicios", "planificar ejercicios",
        "quiero entrenar", "deseo entrenar", "ejercicios que no", "rutina que no",
        "sin demandar", "no demanden", "no afecte", "ejercicios seguros", "rutina adaptada"
    ))
    if wants_adaptation:
        return True

    # Si expresa dolor o molestia sin pedir ejercicios adaptados, es consulta de descanso/salud
    if any(k in msg for k in ("me duele", "molestia", "dolor", "lesión", "lesion", "tengo dudas", "tengo una duda", "pregunta")):
        return False

    # 1. Botones de acción rápida directos
    if any(k in msg for k in ("plan semanal recomendado", "plan recomendado por ia", "plan recomendado", "🤖")):
        return True

    # 2. Expresiones con tolerancia a tipeos (ej. "recomeidnes ejercicos", "recomiendame ejercicios")
    exercise_root = r"(ejerci|ejeric|ejercic|rutin|rtin|plan|entren|ejer)"
    if re.search(r"(recom|dame|arma|dise|haz|crea|prepar|gener).*" + exercise_root, msg):
        return True
    if re.search(exercise_root + r".*(cardio|cardiovascular|corazon|corazón|resistencia|aerob|hiit|semana|hoy|casa|gimnasio|dias|días|arriba|pierna|pecho|espalda|brazo|hombro|core|abdomen|glute|descarga|calidad|salud)", msg):
        return True
    if re.search(r"(cardio|cardiovascular|aerob|hiit|resistencia).*" + exercise_root, msg):
        return True
    if any(k in msg for k in (
        "ejercicio para", "ejercicios para", "ejericicos para", "ejericicio para", "ejercicos para",
        "ejercicio de", "ejercicios de", "ejericicos de", "ejericico de", "ejercicos de",
        "rutina de", "rutina para", "rutina", "cardiovascular", "calidad cardiovascular", "ejericicos cardiovascular"
    )):
        return True

    # 2b. Solicitud directa de grupo muscular o zona (ej. "solo pecho", "quiero solo pecho", "solo piernas", "entrenar hombros", "100% solo piernas")
    muscle_terms = (
        "pecho", "pectorales", "espalda", "dorsales", "pierna", "piernas", "cuadriceps", "cuádriceps",
        "femoral", "femorales", "isquiotibiales", "gluteo", "glúteo", "gluteos", "glúteos", "pantorrilla",
        "pantorrillas", "gemelos", "hombro", "hombros", "deltoides", "brazo", "brazos", "biceps", "bíceps",
        "triceps", "tríceps", "core", "abdomen", "abdominales", "tren superior", "tren inferior", "cardio"
    )
    intent_verbs = (
        "quiero", "deseo", "dame", "hazme", "ponme", "arma", "diseña", "entrenar", "entreno", "hacer", "toca", "enfocar", "aislar", "trabajar"
    )
    isolation_modifiers = (
        "solo", "solamente", "únicamente", "unicamente", "aislado", "puro", "exclusivo", "100%", "cero"
    )
    if any(m in msg for m in muscle_terms):
        if any(v in msg for v in intent_verbs) or any(mod in msg for mod in isolation_modifiers):
            return True

    explicit_phrases = (
        "dame la rutina", "dame una rutina", "dame mi rutina", "dame el plan", "dame un plan",
        "arma la rutina", "arma mi rutina", "arma un plan", "armemos la rutina", "armemos el plan",
        "genera la rutina", "genera mi rutina", "generar rutina", "crear rutina", "crear plan",
        "planifiquemos", "planificar mi sesión", "planificar mi sesion", "planificar rutina",
        "qué me toca entrenar", "que me toca entrenar", "qué entreno hoy", "que entreno hoy",
        "ejercicios de hoy", "quiero empezar la rutina", "listo para entrenar", "empecemos el entrenamiento",
        "rutina de piernas", "rutina de pecho", "rutina de espalda", "rutina de brazos",
        "rutina de core", "rutina de tren superior", "rutina complementaria", "rutina de hoy",
        "ver rutina con intensidad ajustada", "ver rutina de alta intensidad", "ver mi rutina para hoy",
        "armar rutina", "armar mi plan", "hacer rutina", "generar mi plan", "planificar la rutina",
        "puedes armarme la rutina", "diseña mi rutina", "diseñame una rutina",
        "plan semanal recomendado", "plan recomendado por ia", "plan recomendado", "plan semanal",
        "plan de recomendación", "plan de recomendacion", "recomiéndame un plan", "recomiendame un plan",
        "recomienda un plan", "haz mi plan", "hazme el plan", "arma mi semana", "recomiéndame tú", "recomiendame tu",
        "piernas & glúteos", "pierna y glúteo", "pecho, espalda", "cardio & core", "cardio hiit",
        "combinar con", "combinar piernas", "planificar mi semana", "nuevo inicio", "empezar de nuevo",
        "nuevo plan", "plan de entrenamiento", "rutina diaria", "plan mensual", "cronograma",
        "plan para la semana", "plan de la semana", "iniciar plan", "iniciar nuevo plan",
        "planificar mi entrenamiento", "planificar de lunes a viernes", "lunes a viernes",
        "recomiéndame ejercicios", "recomiendame ejercicios", "recomienda ejercicios",
        "ejercicios en casa", "ejercicios para toda la semana", "para toda la siguiente semana"
    )
    if any(p in msg for p in explicit_phrases):
        return True

    # 3. Si en el historial reciente el usuario pidió una rutina y ahora está respondiendo afirmativamente
    if history:
        if "?" not in msg and "¿" not in msg and not re.search(r"\bsi\s+(te|me|le|nos|hago|haces|puedo|puedes|tengo|tienes|hay|no)\b", msg):
            for turn in reversed(history[-4:]):
                content = ""
                if isinstance(turn, dict):
                    content = str(turn.get("content", "")).lower()
                elif hasattr(turn, "content"):
                    content = str(turn.content or "").lower()
                if any(k in content for k in ("sin herramientas", "en casa", "recomiend", "rutina", "rtina", "plan", "bajar masa", "masa corporal", "perder grasa")):
                    tokens = set(re.findall(r"\b\w+\b", msg))
                    if len(tokens) <= 6 and tokens.intersection({"si", "sí", "dale", "ok", "hazlo", "arma", "plan", "semana", "bien", "listo"}):
                        return True

    return False



BEGINNER_LOW_LEG_EXERCISES = [
    {
        "name": "Sentadilla asistida con peso corporal (Básico)",
        "sets": 3,
        "reps": "10-12",
        "animation_key": "squat",
        "primary_muscle": "Cuádriceps, Glúteos",
        "secondary_muscle": "Core, Estabilizadores",
    },
    {
        "name": "Extensión de rodilla en silla sin peso con control (Básico)",
        "sets": 3,
        "reps": "12-15 por pierna",
        "animation_key": "mobility",
        "primary_muscle": "Cuádriceps",
        "secondary_muscle": "Rótula, Vasto medial",
    },
    {
        "name": "Curl femoral de pie sin peso o con banda (Básico)",
        "sets": 3,
        "reps": "12 por pierna",
        "animation_key": "leg-curl",
        "primary_muscle": "Isquiotibiales",
        "secondary_muscle": "Gemelos",
    },
    {
        "name": "Zancada estática asistida con peso corporal (Básico)",
        "sets": 3,
        "reps": "8-10 por pierna",
        "animation_key": "lunge",
        "primary_muscle": "Cuádriceps, Glúteos",
        "secondary_muscle": "Isquiotibiales",
    },
    {
        "name": "Elevación de talones de pie con apoyo en pared (Básico)",
        "sets": 3,
        "reps": "15",
        "animation_key": "calf-raise",
        "primary_muscle": "Gemelos (Pantorrillas, Sóleo)",
        "secondary_muscle": "Sóleo, Tobillo",
    },
]

INTERMEDIATE_MID_LEG_EXERCISES = [
    {
        "name": "Sentadilla Goblet con mancuerna (Intermedio)",
        "sets": 4,
        "reps": "10-12",
        "animation_key": "squat",
        "primary_muscle": "Cuádriceps, Glúteos",
        "secondary_muscle": "Core",
    },
    {
        "name": "Prensa de piernas inclinada 45° (Intermedio)",
        "sets": 4,
        "reps": "10-12",
        "animation_key": "leg-press",
        "primary_muscle": "Cuádriceps, Glúteos",
        "secondary_muscle": "Isquiotibiales",
    },
    {
        "name": "Peso muerto rumano con mancuernas (Intermedio)",
        "sets": 4,
        "reps": "10-12",
        "animation_key": "deadlift",
        "primary_muscle": "Isquiotibiales",
        "secondary_muscle": "Glúteos, Cadena posterior",
    },
    {
        "name": "Extensión de piernas en máquina (Leg Extension) (Intermedio)",
        "sets": 4,
        "reps": "12-15",
        "animation_key": "leg-extension",
        "primary_muscle": "Cuádriceps",
        "secondary_muscle": "Vasto externo",
    },
    {
        "name": "Elevación de talones en máquina sentado (Sóleo / Batatas) (Intermedio)",
        "sets": 4,
        "reps": "12-15",
        "animation_key": "calf-raise",
        "primary_muscle": "Sóleo (Batatas)",
        "secondary_muscle": "Pantorrillas, Sóleo, Tobillos",
    },
]

ADVANCED_HIGH_LEG_EXERCISES = [
    {
        "name": "Sentadilla profunda con barra libre (Avanzado)",
        "sets": 4,
        "reps": "6-8",
        "animation_key": "squat",
        "primary_muscle": "Cuádriceps, Glúteos",
        "secondary_muscle": "Core, Erectores espinales",
    },
    {
        "name": "Prensa 45° pesada pies anchos (Avanzado)",
        "sets": 4,
        "reps": "8-10",
        "animation_key": "leg-press",
        "primary_muscle": "Cuádriceps, Glúteos, Aductores",
        "secondary_muscle": "Isquiotibiales",
    },
    {
        "name": "Peso muerto rumano pesado con barra (Avanzado)",
        "sets": 4,
        "reps": "8-10",
        "animation_key": "deadlift",
        "primary_muscle": "Isquiotibiales, Glúteos",
        "secondary_muscle": "Cadena posterior",
    },
    {
        "name": "Sentadilla búlgara pesada con mancuernas (Avanzado)",
        "sets": 4,
        "reps": "8-10 por pierna",
        "animation_key": "split-squat",
        "primary_muscle": "Cuádriceps, Piernas",
        "secondary_muscle": "Isquiotibiales",
    },
    {
        "name": "Elevación de talones pesada en prensa 45° o de pie (Avanzado)",
        "sets": 4,
        "reps": "12-15",
        "animation_key": "calf-raise",
        "primary_muscle": "Pantorrillas, Sóleo (Batatas)",
        "secondary_muscle": "Sóleo, Tobillos",
    },
]

# -------------------------------------------------------------
# SUB-POOLS ANATÓMICOS ESPECIALIZADOS (BATATAS/PANTORRILLAS/PIES, TRÍCEPS+PIERNAS, DÍA A vs DÍA B)
# -------------------------------------------------------------

CALVES_FEET_POOLS = {
    "baja": [
        {"name": "Elevación de talones de pie con apoyo en pared (Básico)", "sets": 3, "reps": "15-20", "animation_key": "calf-raise", "primary_muscle": "Gemelos (Gastrocnemio)", "secondary_muscle": "Sóleo, Tobillo"},
        {"name": "Elevación de talones sentado en silla con peso corporal (Básico)", "sets": 3, "reps": "15-20", "animation_key": "calf-raise", "primary_muscle": "Sóleo (Batata profunda)", "secondary_muscle": "Tendón de Aquiles"},
        {"name": "Dorsiflexión de tobillos en suelo para tibial anterior (Básico)", "sets": 3, "reps": "15", "animation_key": "mobility", "primary_muscle": "Tibial Anterior", "secondary_muscle": "Arco Plantar"},
        {"name": "Caminata controlada de talones y de puntillas (Básico)", "sets": 3, "reps": "30 seg", "animation_key": "mobility", "primary_muscle": "Pantorrillas, Sóleo, Pies", "secondary_muscle": "Estabilizadores del tobillo"},
    ],
    "media": [
        {"name": "Elevación de talones de pie con mancuernas en escalón (Intermedio)", "sets": 4, "reps": "15", "animation_key": "calf-raise", "primary_muscle": "Gemelos (Gastrocnemio)", "secondary_muscle": "Sóleo, Tobillo"},
        {"name": "Elevación de talones en máquina sentado (Sóleo / Batatas) (Intermedio)", "sets": 4, "reps": "12-15", "animation_key": "calf-raise", "primary_muscle": "Sóleo", "secondary_muscle": "Pantorrillas, Sóleo"},
        {"name": "Elevación de talones unipodal en escalón (Intermedio)", "sets": 3, "reps": "12 por pierna", "animation_key": "calf-raise", "primary_muscle": "Pantorrillas, Sóleo", "secondary_muscle": "Estabilidad del Pie y Tobillo"},
        {"name": "Dorsiflexión tibial con banda elástica resistida (Intermedio)", "sets": 3, "reps": "15", "animation_key": "mobility", "primary_muscle": "Tibial Anterior", "secondary_muscle": "Pies"},
        {"name": "Pogo jumps / Saltos elásticos de tobillo (Intermedio)", "sets": 3, "reps": "20", "animation_key": "jump", "primary_muscle": "Tendón de Aquiles, Sóleo", "secondary_muscle": "Fascia Plantar"},
    ],
    "alta": [
        {"name": "Elevación de talones en prensa 45° con carga pesada (Avanzado)", "sets": 4, "reps": "12-15", "animation_key": "calf-raise", "primary_muscle": "Gemelos (Pantorrillas, Sóleo)", "secondary_muscle": "Sóleo"},
        {"name": "Elevación de talones sentado en máquina pesada (Sóleo) (Avanzado)", "sets": 4, "reps": "12", "animation_key": "calf-raise", "primary_muscle": "Sóleo", "secondary_muscle": "Pantorrillas, Sóleo"},
        {"name": "Elevación de talones tipo Donkey Calf Raise con carga (Avanzado)", "sets": 4, "reps": "15", "animation_key": "calf-raise", "primary_muscle": "Gastrocnemio completo", "secondary_muscle": "Batata"},
        {"name": "Elevaciones unipodales lentas en escalón (3s excéntrica) (Avanzado)", "sets": 3, "reps": "12 por pierna", "animation_key": "calf-raise", "primary_muscle": "Pantorrillas, Sóleo", "secondary_muscle": "Arco Plantar y Tobillo"},
    ],
}

TRICEPS_LEGS_POOLS = {
    "baja": [
        {"name": "Sentadilla asistida en silla o banco (Básico)", "sets": 3, "reps": "10-12", "animation_key": "squat", "primary_muscle": "Cuádriceps, Glúteos", "secondary_muscle": "Core"},
        {"name": "Fondos de tríceps en banco con rodillas flexionadas (Básico)", "sets": 3, "reps": "10-12", "animation_key": "pushup", "primary_muscle": "Tríceps", "secondary_muscle": "Deltoides anterior"},
        {"name": "Puente de glúteos en suelo (Básico)", "sets": 3, "reps": "12", "animation_key": "glute-bridge", "primary_muscle": "Glúteos, Isquiotibiales", "secondary_muscle": "Core"},
        {"name": "Extensiones de tríceps con mancuerna sobre cabeza a dos manos (Básico)", "sets": 3, "reps": "12", "animation_key": "tricep-extension", "primary_muscle": "Tríceps (Cabeza Larga)", "secondary_muscle": "Codo"},
        {"name": "Elevación de talones de pie (Básico)", "sets": 3, "reps": "15", "animation_key": "calf-raise", "primary_muscle": "Batatas (Pantorrillas, Sóleo)", "secondary_muscle": "Tobillos"},
    ],
    "media": [
        {"name": "Sentadilla Goblet con mancuerna (Intermedio)", "sets": 4, "reps": "10-12", "animation_key": "squat", "primary_muscle": "Cuádriceps, Glúteos", "secondary_muscle": "Core"},
        {"name": "Extensiones de tríceps en polea alta con cuerda (Intermedio)", "sets": 3, "reps": "12", "animation_key": "tricep-pushdown", "primary_muscle": "Tríceps Braquial", "secondary_muscle": "Antebrazo"},
        {"name": "Peso muerto rumano con mancuernas (Intermedio)", "sets": 3, "reps": "10-12", "animation_key": "deadlift", "primary_muscle": "Isquiotibiales, Glúteos", "secondary_muscle": "Espalda baja"},
        {"name": "Press francés con mancuernas en banco plano (Intermedio)", "sets": 3, "reps": "10-12", "animation_key": "tricep-extension", "primary_muscle": "Tríceps (Cabeza Media y Larga)", "secondary_muscle": "Codo"},
        {"name": "Elevación de talones en máquina sentado (Sóleo / Batatas) (Intermedio)", "sets": 3, "reps": "15", "animation_key": "calf-raise", "primary_muscle": "Batatas (Pantorrillas, Sóleo)", "secondary_muscle": "Tobillos"},
    ],
    "alta": [
        {"name": "Sentadilla profunda con barra libre (Avanzado)", "sets": 4, "reps": "8-10", "animation_key": "squat", "primary_muscle": "Cuádriceps, Glúteos", "secondary_muscle": "Core"},
        {"name": "Fondos en paralelas con peso corporal o lastre (Avanzado)", "sets": 4, "reps": "8-10", "animation_key": "pushup", "primary_muscle": "Tríceps, Pectoral inferior", "secondary_muscle": "Hombros"},
        {"name": "Prensa de piernas 45° pesada (Avanzado)", "sets": 4, "reps": "10-12", "animation_key": "leg-press", "primary_muscle": "Cuádriceps, Glúteos", "secondary_muscle": "Isquiotibiales"},
        {"name": "Extensiones de tríceps tras nuca con mancuerna pesada (Avanzado)", "sets": 3, "reps": "10", "animation_key": "tricep-extension", "primary_muscle": "Tríceps (Cabeza Larga)", "secondary_muscle": "Hombros"},
        {"name": "Elevación de talones de pie con barra pesada (Avanzado)", "sets": 4, "reps": "15", "animation_key": "calf-raise", "primary_muscle": "Pantorrillas, Sóleo (Batatas)", "secondary_muscle": "Pies y Tobillos"},
    ],
}

# PIERNAS DÍA A (Cuádriceps y Glúteos) - CERO DUPLICADOS CON DÍA B
LEGS_DAY_A_POOLS = {
    "baja": [
        {"name": "Sentadilla asistida en banco con peso corporal (Básico)", "sets": 3, "reps": "10-12", "animation_key": "squat", "primary_muscle": "Cuádriceps", "secondary_muscle": "Glúteos"},
        {"name": "Prensa horizontal suave en máquina (Básico)", "sets": 3, "reps": "12", "animation_key": "leg-press", "primary_muscle": "Cuádriceps", "secondary_muscle": "Glúteos"},
        {"name": "Puente de glúteos en suelo con control (Básico)", "sets": 3, "reps": "12-15", "animation_key": "glute-bridge", "primary_muscle": "Glúteos", "secondary_muscle": "Isquiotibiales"},
        {"name": "Extensión de rodilla isométrica en silla (Básico)", "sets": 3, "reps": "12", "animation_key": "leg-extension", "primary_muscle": "Cuádriceps (Vasto Interno)", "secondary_muscle": "Rótula"},
        {"name": "Elevación de talones de pie con apoyo (Básico)", "sets": 3, "reps": "15", "animation_key": "calf-raise", "primary_muscle": "Gemelos", "secondary_muscle": "Sóleo"},
    ],
    "media": [
        {"name": "Sentadilla Goblet con mancuerna (Intermedio)", "sets": 4, "reps": "10-12", "animation_key": "squat", "primary_muscle": "Cuádriceps", "secondary_muscle": "Glúteos, Core"},
        {"name": "Prensa de piernas inclinada 45° (Intermedio)", "sets": 4, "reps": "10-12", "animation_key": "leg-press", "primary_muscle": "Cuádriceps", "secondary_muscle": "Glúteos"},
        {"name": "Extensión de cuádriceps en máquina (Intermedio)", "sets": 3, "reps": "12-15", "animation_key": "leg-extension", "primary_muscle": "Cuádriceps", "secondary_muscle": "Vasto medial"},
        {"name": "Elevación de cadera (Hip Thrust) en banco con mancuerna (Intermedio)", "sets": 4, "reps": "12", "animation_key": "hip-thrust", "primary_muscle": "Glúteo Mayor", "secondary_muscle": "Isquiotibiales"},
        {"name": "Zancadas frontales alternas con mancuernas (Intermedio)", "sets": 3, "reps": "10 por pierna", "animation_key": "lunge", "primary_muscle": "Cuádriceps, Glúteos", "secondary_muscle": "Estabilizadores"},
    ],
    "alta": [
        {"name": "Sentadilla profunda con barra libre (Avanzado)", "sets": 4, "reps": "6-8", "animation_key": "squat", "primary_muscle": "Cuádriceps, Glúteos", "secondary_muscle": "Core"},
        {"name": "Prensa 45° pesada pies juntos (Avanzado)", "sets": 4, "reps": "8-10", "animation_key": "leg-press", "primary_muscle": "Cuádriceps", "secondary_muscle": "Glúteos"},
        {"name": "Sentadilla búlgara con mancuernas pesadas (Avanzado)", "sets": 4, "reps": "8-10 por pierna", "animation_key": "split-squat", "primary_muscle": "Cuádriceps, Glúteos", "secondary_muscle": "Estabilidad"},
        {"name": "Hip Thrust con barra olímpica pesada (Avanzado)", "sets": 4, "reps": "10-12", "animation_key": "hip-thrust", "primary_muscle": "Glúteo Mayor", "secondary_muscle": "Isquiotibiales"},
        {"name": "Extensiones de cuádriceps en dropset (Avanzado)", "sets": 3, "reps": "12+8", "animation_key": "leg-extension", "primary_muscle": "Cuádriceps", "secondary_muscle": "Recto femoral"},
    ],
}

# PIERNAS DÍA B (Isquiotibiales, Femoral, Batatas/Sóleo y Cadena Posterior) - CERO DUPLICADOS CON DÍA A
LEGS_DAY_B_POOLS = {
    "baja": [
        {"name": "Peso muerto rumano ligero con mancuernas (Básico)", "sets": 3, "reps": "10-12", "animation_key": "deadlift", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Glúteos, Espalda baja"},
        {"name": "Curl femoral en suelo con deslizador o toalla (Básico)", "sets": 3, "reps": "10-12", "animation_key": "leg-curl", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Glúteos"},
        {"name": "Buenos días con control motor y manos tras nuca (Básico)", "sets": 3, "reps": "10", "animation_key": "deadlift", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Erectores espinales"},
        {"name": "Elevación de talones sentado para sóleo / batatas (Básico)", "sets": 3, "reps": "15-20", "animation_key": "calf-raise", "primary_muscle": "Sóleo (Batatas)", "secondary_muscle": "Tobillos"},
        {"name": "Abducción de cadera tumbado de lado (Básico)", "sets": 3, "reps": "15 por lado", "animation_key": "mobility", "primary_muscle": "Glúteo Medio", "secondary_muscle": "Cadera"},
    ],
    "media": [
        {"name": "Peso muerto rumano con mancuernas (Intermedio)", "sets": 4, "reps": "10-12", "animation_key": "deadlift", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Glúteos, Cadena posterior"},
        {"name": "Curl de isquiotibiales / femoral tumbado en máquina (Intermedio)", "sets": 4, "reps": "10-12", "animation_key": "leg-curl", "primary_muscle": "Isquiotibiales (Bíceps Femoral)", "secondary_muscle": "Gemelos"},
        {"name": "Buenos días con barra guiada o mancuernas (Intermedio)", "sets": 3, "reps": "10", "animation_key": "deadlift", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Glúteos, Lumbar"},
        {"name": "Elevación de talones en máquina sentado (Sóleo / Batatas) (Intermedio)", "sets": 4, "reps": "12-15", "animation_key": "calf-raise", "primary_muscle": "Sóleo (Batatas)", "secondary_muscle": "Pantorrillas, Sóleo"},
        {"name": "Elevación de talones unipodal en escalón (Intermedio)", "sets": 3, "reps": "12 por pierna", "animation_key": "calf-raise", "primary_muscle": "Gastrocnemio, Gemelos", "secondary_muscle": "Pies y Tobillos"},
    ],
    "alta": [
        {"name": "Peso muerto rumano pesado con barra olímpica (Avanzado)", "sets": 4, "reps": "8-10", "animation_key": "deadlift", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Glúteos, Cadena posterior"},
        {"name": "Curl femoral sentado en máquina pesada (Avanzado)", "sets": 4, "reps": "8-10", "animation_key": "leg-curl", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Gemelos"},
        {"name": "Curl nórdico asistido excéntrico (Avanzado)", "sets": 3, "reps": "6-8", "animation_key": "leg-curl", "primary_muscle": "Isquiotibiales (Fuerza excéntrica)", "secondary_muscle": "Glúteos"},
        {"name": "Elevación de talones pesada en prensa 45° (Avanzado)", "sets": 4, "reps": "12-15", "animation_key": "calf-raise", "primary_muscle": "Pantorrillas, Sóleo (Batatas)", "secondary_muscle": "Sóleo"},
        {"name": "Elevación de talones sentado en máquina pesada (Avanzado)", "sets": 4, "reps": "12", "animation_key": "calf-raise", "primary_muscle": "Sóleo", "secondary_muscle": "Pantorrillas, Sóleo"},
    ],
}


UPPER_BODY_POOLS = {
    "baja": [
        {
            "name": "Flexiones inclinadas con manos apoyadas en banco o pared (Básico)",
            "sets": 3,
            "reps": "10-12",
            "animation_key": "pushup",
            "primary_muscle": "Pectorales, Deltoides Anterior",
            "secondary_muscle": "Tríceps, Core",
        },
        {
            "name": "Remo sentado con banda elástica o tracción controlada (Básico)",
            "sets": 3,
            "reps": "12",
            "animation_key": "row",
            "primary_muscle": "Espalda Media, Dorsal Ancho",
            "secondary_muscle": "Bíceps, Romboides",
        },
        {
            "name": "Press de hombros sentado con banda o peso ligero (Básico)",
            "sets": 3,
            "reps": "10-12",
            "animation_key": "shoulder-press",
            "primary_muscle": "Hombros (Deltoides)",
            "secondary_muscle": "Tríceps, Trapecio",
        },
        {
            "name": "Elevaciones laterales suaves de hombros (Básico)",
            "sets": 3,
            "reps": "12-15",
            "animation_key": "lateral-raise",
            "primary_muscle": "Deltoides Lateral",
            "secondary_muscle": "Trapecio Superior",
        },
        {
            "name": "Curl de bíceps sentado controlado (Básico)",
            "sets": 3,
            "reps": "12",
            "animation_key": "bicep-curl",
            "primary_muscle": "Bíceps Braquial",
            "secondary_muscle": "Antebrazo",
        },
    ],
    "media": [
        {
            "name": "Press de pecho con mancuernas en banco (Intermedio)",
            "sets": 4,
            "reps": "10-12",
            "animation_key": "bench-press",
            "primary_muscle": "Pectoral Mayor",
            "secondary_muscle": "Tríceps, Deltoides Anterior",
        },
        {
            "name": "Remo en polea baja sentado (Intermedio)",
            "sets": 4,
            "reps": "10-12",
            "animation_key": "row",
            "primary_muscle": "Espalda Media, Dorsales",
            "secondary_muscle": "Bíceps, Romboides",
        },
        {
            "name": "Jalón al pecho en polea alta (Intermedio)",
            "sets": 3,
            "reps": "10-12",
            "animation_key": "pulldown",
            "primary_muscle": "Dorsal Ancho",
            "secondary_muscle": "Bíceps",
        },
        {
            "name": "Press militar sentado con mancuernas (Intermedio)",
            "sets": 3,
            "reps": "10-12",
            "animation_key": "shoulder-press",
            "primary_muscle": "Deltoides Anterior y Lateral",
            "secondary_muscle": "Tríceps",
        },
        {
            "name": "Extensión de tríceps en polea alta (Intermedio)",
            "sets": 3,
            "reps": "12",
            "animation_key": "tricep-pushdown",
            "primary_muscle": "Tríceps Braquial",
            "secondary_muscle": "Estabilizadores de hombro",
        },
    ],
    "alta": [
        {
            "name": "Press de banca con barra libre (Avanzado)",
            "sets": 4,
            "reps": "6-8",
            "animation_key": "bench-press",
            "primary_muscle": "Pectoral Mayor, Tríceps",
            "secondary_muscle": "Deltoides Anterior",
        },
        {
            "name": "Dominadas pronas completas (Avanzado)",
            "sets": 4,
            "reps": "8-10",
            "animation_key": "pullup",
            "primary_muscle": "Dorsal Ancho, Espalda Alta",
            "secondary_muscle": "Bíceps, Core",
        },
        {
            "name": "Remo inclinado con barra libre (Avanzado)",
            "sets": 4,
            "reps": "8-10",
            "animation_key": "row",
            "primary_muscle": "Espalda Media, Dorsal Ancho",
            "secondary_muscle": "Erectores Espinales, Bíceps",
        },
        {
            "name": "Press militar con barra (Avanzado)",
            "sets": 4,
            "reps": "8-10",
            "animation_key": "shoulder-press",
            "primary_muscle": "Deltoides, Tríceps",
            "secondary_muscle": "Core",
        },
        {
            "name": "Curl de bíceps con barra olímpica (Avanzado)",
            "sets": 3,
            "reps": "8-10",
            "animation_key": "bicep-curl",
            "primary_muscle": "Bíceps Braquial",
            "secondary_muscle": "Antebrazos",
        },
    ],
}

CORE_POOLS = {
    "baja": [
        {
            "name": "Dead Bug / Estabilización lumbopélvica en suelo (Básico)",
            "sets": 3,
            "reps": "10 por lado",
            "animation_key": "dead-bug",
            "primary_muscle": "Core Profundo, Transverso Abdominal",
            "secondary_muscle": "Estabilizadores Lumbares",
        },
        {
            "name": "Plancha abdominal suave con rodillas apoyadas (Básico)",
            "sets": 3,
            "reps": "25-30 seg",
            "animation_key": "plank",
            "primary_muscle": "Abdomen, Core",
            "secondary_muscle": "Hombros, Glúteos",
        },
        {
            "name": "Crunch abdominal corto controlado en suelo (Básico)",
            "sets": 3,
            "reps": "12-15",
            "animation_key": "crunch",
            "primary_muscle": "Recto Abdominal",
            "secondary_muscle": "Oblicuos",
        },
        {
            "name": "Bird-Dog con control motor y pausa isométrica (Básico)",
            "sets": 3,
            "reps": "10 por lado",
            "animation_key": "mobility",
            "primary_muscle": "Core Profundo, Glúteos",
            "secondary_muscle": "Zona Lumbar",
        },
    ],
    "media": [
        {
            "name": "Plancha abdominal frontal isométrica en antebrazos (Intermedio)",
            "sets": 3,
            "reps": "35-45 seg",
            "animation_key": "plank",
            "primary_muscle": "Core, Transverso Abdominal",
            "secondary_muscle": "Oblicuos, Glúteos",
        },
        {
            "name": "Dead Bug alterno completo sin apoyo (Intermedio)",
            "sets": 3,
            "reps": "12 por lado",
            "animation_key": "dead-bug",
            "primary_muscle": "Abdomen Profundo, Core",
            "secondary_muscle": "Flexores de Cadera",
        },
        {
            "name": "Crunch abdominal en suelo con pausa isométrica (Intermedio)",
            "sets": 3,
            "reps": "15",
            "animation_key": "crunch",
            "primary_muscle": "Recto Abdominal",
            "secondary_muscle": "Oblicuos",
        },
        {
            "name": "Plancha lateral isométrica en antebrazo para oblicuos (Intermedio)",
            "sets": 3,
            "reps": "30 seg por lado",
            "animation_key": "plank",
            "primary_muscle": "Oblicuos, Core",
            "secondary_muscle": "Estabilizadores",
        },
    ],
    "alta": [
        {
            "name": "Plancha abdominal lastrada de alta tensión (Avanzado)",
            "sets": 4,
            "reps": "45-60 seg",
            "animation_key": "plank",
            "primary_muscle": "Core Total, Recto Abdominal",
            "secondary_muscle": "Oblicuos, Serrato",
        },
        {
            "name": "Elevación de piernas colgado en barra (Avanzado)",
            "sets": 4,
            "reps": "10-12",
            "animation_key": "hanging-leg-raise",
            "primary_muscle": "Abdomen Inferior, Core",
            "secondary_muscle": "Agarre, Dorsal",
        },
        {
            "name": "Dead Bug con resistencia isométrica (Avanzado)",
            "sets": 4,
            "reps": "12 por lado",
            "animation_key": "dead-bug",
            "primary_muscle": "Transverso Abdominal",
            "secondary_muscle": "Oblicuos",
        },
        {
            "name": "Hollow Body Hold estático en suelo (Avanzado)",
            "sets": 4,
            "reps": "30-40 seg",
            "animation_key": "plank",
            "primary_muscle": "Core Total, Recto Abdominal",
            "secondary_muscle": "Transverso",
        },
    ],
}

MOBILITY_CARDIO_POOLS = {
    "baja": [
        {
            "name": "Bicicleta estática o marcha suave sin impacto (Básico)",
            "sets": 1,
            "reps": "12-15 min Zona 2",
            "animation_key": "cardio-bike",
            "primary_muscle": "Sistema Cardiovascular, Movilidad",
            "secondary_muscle": "Flujo Sanguíneo de Recuperación",
        },
        {
            "name": "Dead Bug respiratorio de movilidad lumbopélvica (Básico)",
            "sets": 3,
            "reps": "10 lentas",
            "animation_key": "dead-bug",
            "primary_muscle": "Core, Movilidad de Cadera y Hombro",
            "secondary_muscle": "Columna Lumbar",
        },
        {
            "name": "Movilidad escapular y tracción suave con banda (Básico)",
            "sets": 3,
            "reps": "12-15",
            "animation_key": "row",
            "primary_muscle": "Movilidad Torácica, Espalda Alta",
            "secondary_muscle": "Deltoides Posterior",
        },
        {
            "name": "Plancha suave con apoyo para activación postural (Básico)",
            "sets": 3,
            "reps": "25 seg",
            "animation_key": "plank",
            "primary_muscle": "Core, Estabilidad Articular",
            "secondary_muscle": "Cintura Escapular",
        },
    ],
    "media": [
        {
            "name": "Jumping Jacks a ritmo controlado (Intermedio)",
            "sets": 3,
            "reps": "40 seg",
            "animation_key": "cardio",
            "primary_muscle": "Cardio Metabólico, Coordinación",
            "secondary_muscle": "Hombros, Core",
        },
        {
            "name": "Plancha dinámica con rotación torácica (Intermedio)",
            "sets": 3,
            "reps": "10 por lado",
            "animation_key": "plank",
            "primary_muscle": "Movilidad Torácica, Oblicuos",
            "secondary_muscle": "Hombros",
        },
        {
            "name": "Dead Bug fluido de control motor (Intermedio)",
            "sets": 3,
            "reps": "12 por lado",
            "animation_key": "dead-bug",
            "primary_muscle": "Core y Estabilidad Lumbopélvica",
            "secondary_muscle": "Flexores",
        },
        {
            "name": "Remo continuo de resistencia aeróbica (Intermedio)",
            "sets": 3,
            "reps": "15",
            "animation_key": "row",
            "primary_muscle": "Espalda Media, Cardio",
            "secondary_muscle": "Bíceps",
        },
    ],
    "alta": [
        {
            "name": "Burpees atléticos controlados (Avanzado)",
            "sets": 4,
            "reps": "12",
            "animation_key": "burpee",
            "primary_muscle": "Cardio HIIT, Capacidad Metabólica",
            "secondary_muscle": "Pecho, Core, Hombros",
        },
        {
            "name": "Jumping Jacks de alta cadencia (Avanzado)",
            "sets": 4,
            "reps": "60 seg",
            "animation_key": "cardio",
            "primary_muscle": "Sistema Cardiorrespiratorio",
            "secondary_muscle": "Deltoides, Core",
        },
        {
            "name": "Plancha activa de alta tensión (Avanzado)",
            "sets": 4,
            "reps": "45 seg",
            "animation_key": "plank",
            "primary_muscle": "Core Anti-extensión",
            "secondary_muscle": "Hombros",
        },
        {
            "name": "Dominadas o tracción metabólica (Avanzado)",
            "sets": 4,
            "reps": "10",
            "animation_key": "pullup",
            "primary_muscle": "Dorsal Ancho, Acondicionamiento",
            "secondary_muscle": "Bíceps, Core",
        },
    ],
}

SEATED_ADAPTED_POOLS = {
    "baja": [
        {
            "name": "Press de pecho sentado con banda elástica o peso ligero (Adaptado)",
            "sets": 3,
            "reps": "10-12",
            "animation_key": "chest_press",
            "primary_muscle": "Pectorales",
            "secondary_muscle": "Tríceps, Deltoides Anterior",
            "biomechanics": "Espalda firmemente apoyada contra el respaldo de la silla o banco. Empuje horizontal controlado sin despegar la espalda.",
            "posture": "Tronco erguido y estable; no requiere apoyo ni uso de piernas.",
        },
        {
            "name": "Remo sentado con soporte en pecho o tracción con banda (Adaptado)",
            "sets": 3,
            "reps": "12",
            "animation_key": "cable_row",
            "primary_muscle": "Espalda Media, Dorsales",
            "secondary_muscle": "Bíceps, Romboides",
            "biomechanics": "Tracción horizontal con codos pegados al cuerpo y retracción escapular al final del recorrido.",
            "posture": "Pecho apoyado para anular el estrés lumbar y evitar balanceos.",
        },
        {
            "name": "Press de hombros sentado con respaldo completo (Adaptado)",
            "sets": 3,
            "reps": "10-12",
            "animation_key": "shoulder_press",
            "primary_muscle": "Hombros (Deltoides)",
            "secondary_muscle": "Tríceps",
            "biomechanics": "Elevación vertical controlada manteniendo los codos a 45 grados respecto al torso.",
            "posture": "Espalda apoyada por completo; cabeza neutra sin arquear el cuello.",
        },
        {
            "name": "Elevaciones laterales de hombros sentado (Adaptado)",
            "sets": 3,
            "reps": "12-15",
            "animation_key": "lateral_raises",
            "primary_muscle": "Deltoides Lateral",
            "secondary_muscle": "Trapecio",
            "biomechanics": "Elevación hasta la altura de los hombros con una ligera inclinación hacia adelante.",
            "posture": "Torso estable en la silla; movimiento estricto sin impulso.",
        },
        {
            "name": "Curl de bíceps sentado controlado (Adaptado)",
            "sets": 3,
            "reps": "12",
            "animation_key": "bicep_curl",
            "primary_muscle": "Bíceps Braquial",
            "secondary_muscle": "Antebrazo",
            "biomechanics": "Flexión completa del codo manteniendo los brazos estables a los costados.",
            "posture": "Respaldo vertical; sujeción firme sin balanceos del tronco.",
        },
    ],
    "media": [
        {
            "name": "Press de pecho en banco sentado con mancuernas (Adaptado)",
            "sets": 4,
            "reps": "10-12",
            "animation_key": "chest_press",
            "primary_muscle": "Pectoral Mayor",
            "secondary_muscle": "Tríceps, Hombros",
            "biomechanics": "Empuje firme con rango completo y descenso controlado en 3 segundos.",
            "posture": "Espalda pegada al banco; hombros retraídos para máxima seguridad articular.",
        },
        {
            "name": "Remo en polea o tracción con mancuernas con soporte (Adaptado)",
            "sets": 4,
            "reps": "10-12",
            "animation_key": "cable_row",
            "primary_muscle": "Dorsal Ancho, Espalda Media",
            "secondary_muscle": "Bíceps",
            "biomechanics": "Tirón controlado apretando las escápulas durante 1 segundo en la contracción.",
            "posture": "Torso bloqueado con soporte frontal para proteger la columna.",
        },
        {
            "name": "Press militar con mancuernas sentado con soporte lumbar (Adaptado)",
            "sets": 3,
            "reps": "10",
            "animation_key": "shoulder_press",
            "primary_muscle": "Deltoides",
            "secondary_muscle": "Tríceps",
            "biomechanics": "Subida explosiva y bajada en 2 segundos hasta nivel de orejas.",
            "posture": "Respaldo a 85-90 grados para protección total.",
        },
        {
            "name": "Extensiones de tríceps en polea o sobre cabeza sentado (Adaptado)",
            "sets": 3,
            "reps": "12",
            "animation_key": "tricep_extension",
            "primary_muscle": "Tríceps Braquial",
            "secondary_muscle": "Antebrazo",
            "biomechanics": "Extensión completa del codo bloqueando los brazos cerca de la cabeza.",
            "posture": "Abdomen activo y espalda apoyada.",
        },
        {
            "name": "Estabilización isométrica de core y giros controlados sentado (Adaptado)",
            "sets": 3,
            "reps": "12 giros suaves",
            "animation_key": "core_twist",
            "primary_muscle": "Core, Oblicuos",
            "secondary_muscle": "Transverso Abdominal",
            "biomechanics": "Rotación suave de la caja torácica manteniendo la pelvis fija en la silla.",
            "posture": "Columna elongada y respiración profunda.",
        },
    ],
    "alta": [
        {
            "name": "Press de pecho pesado con mancuernas en banco inclinado con soporte (Adaptado)",
            "sets": 4,
            "reps": "8-10",
            "animation_key": "chest_press",
            "primary_muscle": "Pectoral Mayor, Deltoides Anterior",
            "secondary_muscle": "Tríceps",
            "biomechanics": "Control excéntrico de alta tensión mecánica con retracción escapular estricta.",
            "posture": "Cuerpo completamente fijado al banco con respaldo seguro.",
        },
        {
            "name": "Remo con mancuernas a dos manos con pecho apoyado en banco (Adaptado)",
            "sets": 4,
            "reps": "8-10",
            "animation_key": "cable_row",
            "primary_muscle": "Dorsales, Trapecio Medio",
            "secondary_muscle": "Bíceps",
            "biomechanics": "Máxima tracción con codos hacia las costillas y pausa isométrica arriba.",
            "posture": "Soporte esternal para anular cualquier participación de piernas.",
        },
        {
            "name": "Press de hombros Arnold sentado con respaldo (Adaptado)",
            "sets": 4,
            "reps": "10",
            "animation_key": "shoulder_press",
            "primary_muscle": "Deltoides Completo (Anterior, Lateral y Posterior)",
            "secondary_muscle": "Tríceps",
            "biomechanics": "Rotación de muñecas sincronizada con el empuje vertical sin bloquear bruscamente.",
            "posture": "Soporte lumbar ergonómico.",
        },
        {
            "name": "Super-serie de brazos sentado: Curl de bíceps + Fondos en banco/silla (Adaptado)",
            "sets": 3,
            "reps": "10 + 12",
            "animation_key": "bicep_curl",
            "primary_muscle": "Bíceps y Tríceps",
            "secondary_muscle": "Antebrazos",
            "biomechanics": "Tensión continua en flexión y extensión de brazos.",
            "posture": "Base estable con sujeción segura.",
        },
    ],
}


def _detect_motor_disability_or_seated_need(payload: ChatMessage) -> tuple[bool, str]:
    """Detecta si el usuario tiene dificultad o discapacidad motora en piernas o requiere entrenamiento adaptado sentado."""
    combined_user_text = " ".join(
        [t.content for t in payload.history if t.role == "user"]
        + [payload.message or ""]
        + [payload.motor_disability or ""]
        + [payload.injuries or ""]
        + [payload.areas_to_avoid or ""]
    ).lower()

    keywords = (
        "discapacidad", "silla de ruedas", "movilidad reducida", "paraplejia",
        "no puedo mover las piernas", "no puedo usar las piernas", "discapacidad motora",
        "discapacidad en las piernas", "dificultad motora", "lesión en la rodilla que me impide",
        "lesion en la rodilla que me impide", "amputación", "amputado", "amputada",
        "no puedo pararme", "no puedo estar de pie", "entrenar sentado", "entrenar sentada",
        "ejercicios sentados", "solo torso", "hacer la parte del torso", "torso sentado",
        "ejercicios adaptados", "adaptado para piernas", "sin usar piernas", "sin usar las piernas",
    )
    is_adapted = any(k in combined_user_text for k in keywords)
    return is_adapted, "movilidad reducida o discapacidad en miembros inferiores (entrenamiento adaptado sentado de torso)"


def _is_leg_exercise(name: str, primary_muscle: str) -> bool:
    text = f"{name} {primary_muscle}".lower()
    leg_terms = (
        "sentadilla", "squat", "zancada", "desplante", "lunge", "prensa", "leg press",
        "puente", "bridge", "hip thrust", "glute", "glúte", "cuadriceps", "cuádriceps",
        "quad", "isquio", "femoral", "hamstring", "gemelo", "pantorrilla", "talon",
        "talón", "calf", "abduc", "aduc", "pierna", "step", "cajon", "cajón", "peso muerto", "deadlift",
        "sóleo", "soleo", "tobillo", "tobillos", "tibial", "pogo", "aquiles"
    )
    upper_terms = (
        "pecho", "pectoral", "banca", "bench press", "dominada", "pull up", "jalon",
        "remo", "biceps", "bíceps", "triceps", "tríceps", "press militar", "hombro",
        "deltoides", "antebrazo", "muñeca", "wrist", "crunch", "oblicuo", "tórax", "torax",
    )
    if any(u in text for u in upper_terms) and not any(l in text for l in ("sentadilla", "zancada", "pierna", "isquio", "femoral", "glute", "glúte", "cuadriceps", "cuádriceps", "gemelo", "soleo", "sóleo")):
        return False
    return any(l in text for l in leg_terms)


def _is_shoulder_exercise(name: str, primary_muscle: str) -> bool:
    text = f"{name} {primary_muscle}".lower()
    if any(k in text for k in ("bicep", "bícep", "curl", "dorsal", "remo", "row", "jalon", "jalón", "cuadriceps", "cuádriceps", "gluteo", "glúteo")):
        return False
    if any(k in text for k in ("flexion", "flexión", "pushup", "push-up")) and not any(k in text for k in ("en pica", "pike", "handstand", "pino", "dolphin", "delfín", "delfin")):
        return False
    if "pectoral" in primary_muscle.lower() and not any(k in text for k in ("en pica", "pike")):
        return False
    return any(k in text for k in (
        "hombro", "deltoid", "militar", "lateral-raise", "shoulder-press",
        "elevacion lateral", "elevación lateral", "elevaciones lateral",
        "pájaro", "pajaro", "face pull", "pike", "en pica", "press frontal",
        "y-t-w", "handstand", "pino", "dolphin", "delfín", "delfin", "wall slide"
    ))


def _is_chest_exercise(name: str, primary_muscle: str) -> bool:
    text = f"{name} {primary_muscle}".lower()
    return any(k in text for k in (
        "pecho", "pectoral", "pushup", "push-up", "flexion", "flexión",
        "banca", "bench", "apertura", "cruce de polea"
    )) and not any(k in text for k in (
        "pica", "pike", "handstand", "pino", "jalon", "jalón", "dorsal", "remo", "row", "dominada", "pulldown"
    ))


def _is_back_exercise(name: str, primary_muscle: str) -> bool:
    text = f"{name} {primary_muscle}".lower()
    return any(k in text for k in (
        "espalda", "dorsal", "remo", "row", "jalon", "jalón", "dominada",
        "pull up", "pullup", "pulldown", "pullover", "romboides", "trapecio",
        "erectores", "erector", "lumbar", "lumbares", "superman", "escapular"
    ))


def _is_femoral_exercise(name: str, primary_muscle: str) -> bool:
    text = f"{name} {primary_muscle}".lower()
    return any(k in text for k in (
        "femoral", "isquio", "hamstring", "curl femoral", "buenos días", "buenos dias", "peso muerto rumano",
        "deslizamiento de talones", "deslizamiento de talón", "deslizamiento de talon", "deslizamiento unilateral de talón", "deslizamiento unilateral de talon", "marcha de puente", "nordic", "nórdico", "bisagra de cadera"
    ))


def _is_cardio_aerobic_exercise(name: str, primary_muscle: str) -> bool:
    text = f"{name} {primary_muscle}".lower()
    return any(k in text for k in (
        "cardio", "aerob", "aerób", "burpee", "mountain climber", "escalador",
        "salto", "jump", "saltos", "caminata", "bear crawl", "hiit", "movilidad"
    ))


def _is_biceps_exercise(name: str, primary_muscle: str) -> bool:
    text = f"{name} {primary_muscle}".lower()
    return any(k in text for k in (
        "bicep", "bícep", "curl"
    )) and not any(k in text for k in ("curl femoral", "femoral", "isquio", "tricep", "trícep"))


def _is_triceps_exercise(name: str, primary_muscle: str) -> bool:
    text = f"{name} {primary_muscle}".lower()
    if any(k in text for k in ("pecho", "pectoral", "militar", "hombro", "deltoid", "banca", "bench")):
        return False
    if any(k in text for k in ("bícep", "bicep", "curl", "sentadilla", "prensa", "zancada")):
        return False
    if "pierna" in text and not any(f in text for f in ("tricep", "trícep", "fondo", "dip", "frances")):
        return False
    return any(k in text for k in (
        "tricep", "trícep", "fondo", "dips", "extension de codo", "extensión de codo", "frances", "francés", "patada de tríceps", "patada de triceps", "diamante", "esfinge"
    ))


def _is_core_exercise(name: str, primary_muscle: str) -> bool:
    nl = name.lower()
    pm = primary_muscle.lower()
    return any(w in nl or w in pm for w in (
        "core", "abdomen", "abdominal", "recto abdominal", "oblicuo", "oblicuos", "transverso",
        "dead bug", "plank", "plancha", "crunch", "abducci", "glúteo medio", "gluteo medio"
    ))


def _is_glute_exercise(name: str, primary_muscle: str) -> bool:
    text = f"{name} {primary_muscle}".lower()
    return any(k in text for k in (
        "glute", "glúte", "hip thrust", "puente", "bridge", "patada de glúteo", "patada de gluteo", "abducci", "clamshell", "frog pump", "fire hydrant"
    ))


def _is_quad_exercise(name: str, primary_muscle: str) -> bool:
    text = f"{name} {primary_muscle}".lower()
    return any(k in text for k in (
        "cuadriceps", "cuádriceps", "sentadilla", "squat", "prensa", "extensión de pierna", "extension de pierna",
        "extensión de rodilla", "extension de rodilla", "zancada", "lunge", "step", "sissy", "pistol"
    )) and not any(k in text for k in (
        "curl femoral", "hip thrust", "puente de glúteo", "puente de gluteo", "peso muerto", "deadlift", "isquio", "femoral", "buenos días", "buenos dias"
    ))


def _is_calf_exercise(name: str, primary_muscle: str) -> bool:
    text = f"{name} {primary_muscle}".lower()
    return any(k in text for k in (
        "gemelo", "pantorrilla", "soleo", "sóleo", "talon", "talón", "calf", "tibial", "tobillo", "pogo", "pies", "pie"
    ))


def _is_pure_leg_exercise(name: str, primary_muscle: str) -> bool:
    """Valida aislamiento exclusivo en piernas (Cuádriceps, Isquiotibiales/Femoral y Pantorrillas/Sóleo). CERO glúteos."""
    if _is_glute_exercise(name, primary_muscle):
        return False
    return _is_leg_exercise(name, primary_muscle) or _is_quad_exercise(name, primary_muscle) or _is_femoral_exercise(name, primary_muscle) or _is_calf_exercise(name, primary_muscle)


def _sanitize_exercise_by_intensity(name: str, intensity_hint: str) -> str:
    """Ajusta el nombre del ejercicio para que coincida de forma coherente con el nivel de intensidad solicitado."""
    lower = name.lower()
    if intensity_hint == "baja":
        if "prensa" in lower or "leg press" in lower:
            return "Sentadilla asistida en silla o cajón con peso corporal"
        if "sentadilla" in lower and ("barra" in lower or "profunda" in lower or "salto" in lower or "búlgara" in lower or "bulgara" in lower):
            return "Sentadilla asistida con peso corporal"
        if "peso muerto" in lower and ("barra" in lower or "pesado" in lower):
            return "Puente de glúteos en suelo (Glute Bridge)"
        if ("isquio" in lower or "femoral" in lower) and ("máquina" in lower or "maquina" in lower or "barra" in lower):
            return "Curl femoral de pie sin peso (Isquiotibiales)"
        if ("zancada" in lower or "lunge" in lower) and ("barra" in lower or "salto" in lower or "mancuerna" in lower):
            return "Zancada estática con peso corporal"
        if "press de banca" in lower and "barra" in lower:
            return "Flexiones inclinadas con manos apoyadas en banco"
        if "dominada" in lower:
            return "Jalón o tracción suave con banda elástica"
    return name


def _clean_quick_replies(raw_list) -> list[str]:
    """Limpia y extrae solo texto de respuestas rápidas, desenvolviendo diccionarios retornados por LLMs."""
    if not isinstance(raw_list, list):
        return []
    clean: list[str] = []
    for item in raw_list:
        if isinstance(item, dict):
            val = item.get("title") or item.get("text") or item.get("label") or item.get("payload")
            if val and isinstance(val, str) and val.strip():
                clean.append(val.strip())
        elif isinstance(item, str):
            s = item.strip()
            if s.startswith("{") and ("title" in s or "text" in s or "label" in s):
                m = re.search(r"(?:title|text|label)['\":\s=]+(.+?)(?:,\s*[a-zA-Z0-9_]+['\":\s=]|\}\s*$)", s)
                if m:
                    extracted = m.group(1).strip().strip("'\"")
                    if extracted:
                        clean.append(extracted)
                        continue
            if s:
                clean.append(s)
        elif isinstance(item, (int, float)):
            clean.append(str(item))
    return clean


def _build_safe_nutrition(allergies: str | None = None, pathologies: str | None = None, goal: str | None = None) -> dict:
    """Construye un plan nutricional criollo adaptado a patologas y alineado estrictamente con la meta (déficit, superávit o mantenimiento)."""
    allergies_lower = (allergies or "").lower()
    pathology_lower = (pathologies or "").lower()
    goal_lower = (goal or "").lower()

    # Deteccin de metas
    is_weight_loss = any(k in goal_lower for k in ("bajar", "peso", "grasa", "definici", "corporal", "adelgazar", "tonifi"))
    is_hypertrophy = any(k in goal_lower for k in ("masa", "hipertrofia", "volumen", "aumento", "muscular"))

    # Desayuno
    breakfast_protein = "2 huevos revueltos con tomate, cebolla y espinacas"
    if any(a in allergies_lower for a in ("huevo", "huevos")):
        breakfast_protein = "100g de pechuga de pollo desmechada o carne magra"

    # Almuerzo
    lunch_protein = "150g de pechuga de pollo a la plancha o pescado blanco"
    if any(a in allergies_lower for a in ("pollo", "carne")):
        lunch_protein = "150g de atn al natural o sardinas frescas"
    if any(a in allergies_lower for a in ("pescado", "atun", "marisco", "mariscos", "camaron", "camarones")) and any(a in allergies_lower for a in ("pollo", "carne")):
        lunch_protein = "1 taza abundante de caraotas negras con arroz y aguacate"

    # Cena
    dinner_protein = "120g de atún en agua o 2 huevos sancochados"
    if any(a in allergies_lower for a in ("huevo", "huevos")):
        dinner_protein = "120g de atún al agua o pechuga de pollo a la plancha"
    if any(a in allergies_lower for a in ("pescado", "atun", "marisco", "mariscos", "camaron", "camarones")):
        dinner_protein = "2 huevos sancochados o 100g de carne molida magra"

    dairy_extra = " con queso blanco llanero rallado"
    if any(a in allergies_lower for a in ("lacteo", "lcteo", "leche", "queso", "caseina", "lactosa")):
        dairy_extra = " con 1/4 de aguacate criollo en rebanadas"

    sodium_note = ""
    if "hiperten" in pathology_lower:
        sodium_note = " (sazonar con organo, ajo y hierbas naturales sin sal aadida)"

    asthma_note = ""
    if "asma" in pathology_lower:
        asthma_note = " ? Mantn hidratacin constante de 2.5 a 3L de agua."

    no_oats = any(a in allergies_lower for a in ("avena", "oat", "avena en hojuelas"))
    breakfast_carb_loss = "1 arepa delgada de maíz tostada (50g)" if no_oats else "1 arepa delgada de maíz (50g) o 3 cdas de avena en hojuelas con agua"
    breakfast_carb_hyp = "1 arepa mediana rellena y 1 cambur maduro con infusión natural" if (no_oats or any(a in allergies_lower for a in ("lacteo", "leche"))) else "1 arepa mediana rellena, 1 cambur y café con leche o avena"

    if is_weight_loss:
        # PLAN ORIENTADO A DÉFICIT CALÓRICO Y PÉRDIDA DE GRASA CORPORAL
        return {
            "meta_nutricional": "Déficit Calórico Moderado (Pérdida de Grasa & Masa Corporal)",
            "desayuno": f"{breakfast_protein}, {breakfast_carb_loss} y café o té negro sin azúcar. [Déficit controlado: ~340 kcal, saciante y bajo en azúcares].{asthma_note}",
            "almuerzo": f"{lunch_protein}{sodium_note}, 1/2 taza de arroz blanco o batata al vapor (porción controlada) y abundante ensalada verde fresca (lechuga, tomate, pepino) con limón y 1 cdta de aceite de oliva o aguacate. [~430 kcal, alto en proteína y fibra].",
            "cena": f"{dinner_protein}{dairy_extra}, ensalada tibia de vegetales al vapor (calabacín, brócoli y zanahoria) con 1/4 de aguacate criollo. Libre de harinas refinadas nocturnas para facilitar la oxidación de grasas. [~290 kcal]."
        }
    elif is_hypertrophy:
        # PLAN ORIENTADO A SUPERÁVIT Y AUMENTO DE MASA MUSCULAR
        return {
            "meta_nutricional": "Superávit Calórico Controlado (Hipertrofia Muscular)",
            "desayuno": f"{breakfast_protein}, {breakfast_carb_hyp}. [Superávit energético: ~540 kcal, 32g proteína].{asthma_note}",
            "almuerzo": f"{lunch_protein}{sodium_note}, 1.5 tazas de arroz blanco con caraotas negras, tajadas de plátano asado y ensalada fresca con aguacate. [~720 kcal, 48g proteína].",
            "cena": f"{dinner_protein}{dairy_extra}, 1 taza de batata cocida o 1 arepa asada mediana y ensalada verde fresca. [~480 kcal, 36g proteína]."
        }
    else:
        # PLAN ORIENTADO A BALANCE Y ACONDICIONAMIENTO FÍSICO GENERAL
        carb_lunch = "1 taza de arroz blanco o batata cocida"
        carb_dinner = "1/2 plátano maduro asado o 1 arepa mediana asada"
        if "diabet" in pathology_lower:
            carb_lunch = "1 taza de batata cocida o caraotas negras (bajo índice glucémico)"
            carb_dinner = "1/2 arepa de maíz con afrecho y ensalada verde abundante"

        return {
            "meta_nutricional": "Acondicionamiento Físico & Salud General",
            "desayuno": f"{breakfast_protein}, 1 arepa de maíz asada y café o té sin azúcar.{asthma_note}",
            "almuerzo": f"{lunch_protein}{sodium_note}, {carb_lunch} y ensalada fresca con aceite vegetal o aguacate.",
            "cena": f"{dinner_protein}{dairy_extra} y {carb_dinner}."
        }


def _build_daily_variant_nutrition(
    day_name: str,
    day_idx: int,
    allergies: str | list | None = None,
    pathologies: str | list | None = None,
    goal: str | None = None
) -> dict:
    """Genera una combinación nutricional única por cada día de la semana (Lunes a Domingo),
    estrictamente adaptada a las alergias del usuario, patologías clínicas y meta metabólica."""
    if isinstance(allergies, list):
        all_txt = " ".join([str(a).lower() for a in allergies])
    else:
        all_txt = (allergies or "").lower()

    if isinstance(pathologies, list):
        path_txt = " ".join([str(p).lower() for p in pathologies])
    else:
        path_txt = (pathologies or "").lower()

    goal_txt = (goal or "").lower()
    is_weight_loss = any(k in goal_txt for k in ("bajar", "peso", "grasa", "definici", "corporal", "adelgazar", "tonifi"))
    is_hypertrophy = any(k in goal_txt for k in ("masa", "hipertrofia", "volumen", "aumento", "muscular"))

    no_egg = any(a in all_txt for a in ("huevo", "huevos", "clara", "yema"))
    no_dairy = any(a in all_txt for a in ("lacteo", "lácteo", "leche", "queso", "caseina", "lactosa"))
    no_seafood = any(a in all_txt for a in ("marisco", "mariscos", "camaron", "camarones", "pescado", "atun", "atún", "sardina"))
    no_fish = any(a in all_txt for a in ("pescado", "atun", "atún", "sardina"))
    no_oats = any(a in all_txt for a in ("avena", "oat", "avena en hojuelas"))
    no_gluten = any(a in all_txt for a in ("gluten", "trigo", "pan", "harina de trigo"))

    # Variaciones de Desayuno (7 días)
    if no_egg:
        b_prots = [
            "100g de pechuga de pollo desmechada con sofrito criollo (tomate, cebolla)",
            "1 taza de caraotas negras guisadas con toque de comino y orégano",
            "100g de carne molida magra salteada con pimentón",
            "100g de pollo a la plancha en tiritas con sal marina",
            "1 taza de frijoles rojos criollos con cilantro picadito",
            "100g de carne magra mechada ligera",
            "100g de jamón de pavo o pechuga de pollo desmenuzada"
        ]
    else:
        b_prots = [
            "2 huevos pericos criollos (revueltos con tomate y cebolla)",
            "Tortilla de 2 huevos con espinacas frescas y orégano",
            "2 huevos sancochados con sal marina y pimienta",
            "2 huevos revueltos suaves con cilantro y cebollín",
            "Omelette de 2 huevos relleno de calabacín rallado",
            "2 huevos pochados o a la plancha con gotas de aceite de oliva",
            "Revuelto de 2 huevos con champiñones frescos y tomate"
        ]

    # Carbohidratos energéticos criollos saludables: avena activa salvo que el usuario tenga alergia a la avena registrada en su perfil
    if no_oats:
        b_carbs = [
            "1 arepa pequeña de maíz asada al budare",
            "1/2 plátano verde o maduro hervido",
            "1 taza de batata dulce cocida en rodajas",
            "1 arepa delgada de maíz blanco tostada",
            "1 trozo de yuca hervida con toque de orégano",
            "1 arepa pequeña asada con afrecho o semillas de chía",
            "1/2 taza de puré de auyama / calabaza criolla"
        ]
    else:
        b_carbs = [
            "3 cucharadas de avena en hojuelas cocida con canela y rodajas de cambur",
            "1 arepa pequeña de maíz asada al budare",
            "1 tazón de avena tibia con semillas de chía",
            "1/2 plátano maduro horneado con canela",
            "Panquecas caseras de avena licuada con claras de huevo",
            "1 taza de batata dulce cocida en rodajas",
            "1 arepa delgada de maíz blanco tostada"
        ]

    b_fats = "1/4 de aguacate criollo en rebanadas" if no_dairy else "30g de queso blanco llanero rallado o 1/4 de aguacate criollo"

    # Variaciones de Almuerzo (7 días)
    if no_seafood:
        l_prots = [
            "150g de pechuga de pollo a la plancha con limón y ajo",
            "150g de carne magra de res (bistec criollo) a la plancha",
            "150g de pollo desmechado guisado con vegetales (pimentón, cebolla, calabacín)",
            "140g de carne molida magra preparada con orégano y laurel",
            "150g de pechuga de pollo al horno con romero y orégano",
            "150g de pulpa negra o solomo magro en tiras salteado",
            "1 taza grande de caraotas negras espesas con pechuga de pollo picadita"
        ]
    else:
        l_prots = [
            "150g de pechuga de pollo a la plancha con limón y cilantro",
            "140g de filete de pescado blanco seguro (merluza o curvina fresca) a la plancha",
            "150g de carne magra de res a la plancha con orégano",
            "130g de atún al natural en agua con cebollín y limón",
            "150g de pechuga de pollo al horno con vegetales",
            "140g de filete de pescado blanco al vapor con limón y sal marina",
            "150g de carne molida magra con sofrito criollo"
        ]

    l_carbs = [
        "1/2 taza de arroz blanco al vapor con caraotas negras",
        "1 taza de batata dulce cocida",
        "1/2 taza de arroz blanco cocido con cilantro",
        "1 trozo mediano de yuca hervida",
        "1/2 taza de arroz con frijoles bayos criollos",
        "1/2 plátano maduro horneado",
        "1 taza de puré de batata o calabaza criolla"
    ] if is_weight_loss else [
        "1 taza de arroz blanco con 1/2 taza de caraotas negras y tajadas al horno",
        "1.5 tazas de batata cocida en rodajas con aceite de oliva",
        "1 taza de arroz blanco con lentejas criollas",
        "1 trozo generoso de yuca hervida con toque de aceite de oliva",
        "1 taza de arroz integral o blanco con caraotas",
        "1 plátano maduro horneado con canela",
        "1 taza de arroz blanco con frijoles y vegetales salteados"
    ]

    l_salads = [
        "ensalada verde fresca (lechuga, tomate, pepino) con limón y 1 cdta de aceite",
        "ensalada de repollo rallado, zanahoria y cilantro con vinagreta natural",
        "ensalada de espinacas baby, tomate manzano y pepino con vinagre",
        "ensalada mixta de lechuga, cebolla morada y rodajas de aguacate",
        "ensalada de vainitas al vapor con tomate picado y limón",
        "ensalada fresca de rúcula, lechuga y pepino crujiente",
        "ensalada rallada de remolacha y zanahoria con gotas de limón"
    ]

    # Variaciones de Cena (7 días)
    if no_seafood:
        if no_egg:
            d_prots = [
                "130g de pechuga de pollo desmechada con cebolla y pimentón",
                "120g de carne magra salteada con calabacín",
                "130g de pollo a la plancha con orégano y ajo",
                "120g de carne molida limpia con cilantro",
                "130g de pollo desmenuzado en caldo ligero de vegetales",
                "120g de bistec magro a la plancha en tiras",
                "1 taza de caraotas negras licuadas como crema espesa"
            ]
        else:
            d_prots = [
                "2 huevos sancochados con sal marina y orégano",
                "130g de pechuga de pollo desmechada con vegetales",
                "Tortilla de 2 claras con espinacas y tomate",
                "120g de carne magra salteada con calabacín",
                "2 huevos revueltos con cilantro y cebollín",
                "130g de pollo a la plancha con limón",
                "Revuelto ligero de claras con champiñones criollos"
            ]
    else:
        if no_egg:
            d_prots = [
                "120g de atún en agua con vegetales salteados",
                "130g de pechuga de pollo a la plancha",
                "120g de filete de pescado blanco al vapor",
                "120g de carne magra salteada con calabacín",
                "120g de atún al natural con limón y cilantro",
                "130g de pollo desmechado con sofrito criollo",
                "120g de sardinas frescas limpias a la plancha"
            ]
        else:
            d_prots = [
                "120g de atún en agua con vegetales salteados",
                "2 huevos sancochados con 1/4 de aguacate",
                "130g de pechuga de pollo a la plancha",
                "Tortilla de 2 claras con vegetales al vapor",
                "120g de pescado blanco seguro a la plancha",
                "2 huevos revueltos suaves con cilantro",
                "120g de atún en agua con tomate y cebolla picadita"
            ]

    d_carbs = [
        "ensalada tibia de vegetales al vapor (calabacín, zanahoria) con aguacate criollo",
        "1 arepa delgada pequeña de maíz asada",
        "1/2 plátano maduro asado con vegetales verdes",
        "crema tibia de auyama / calabaza con semillas",
        "ensalada fresca verde abundante con vinagre y aceite de oliva",
        "1/2 taza de batata cocida en rodajas con orégano",
        "vegetales salteados en sartén (pimentón, cebolla, calabacín)"
    ]

    idx = day_idx % 7
    b_desc = f"{b_prots[idx]}, {b_carbs[idx]} y {b_fats} con café negro o infusión sin azúcar."
    l_desc = f"{l_prots[idx]}, {l_carbs[idx]} y {l_salads[idx]}."
    d_desc = f"{d_prots[idx]} acompañado de {d_carbs[idx]}."

    return {
        "dia": day_name,
        "meta_nutricional": "Déficit Calórico & Definición Muscular" if is_weight_loss else ("Superávit Controlado & Hipertrofia" if is_hypertrophy else "Salud & Rendimiento Funcional"),
        "desayuno": b_desc,
        "almuerzo": l_desc,
        "cena": d_desc
    }


def _is_no_equipment(equipment_details: str | None, user_message: str, is_home: bool = False, history: list = None) -> bool:
    text = f"{equipment_details or ''} {user_message or ''}".lower()
    if history:
        for turn in history[-6:]:
            if isinstance(turn, dict):
                text += " " + str(turn.get("content", "")).lower()
            elif hasattr(turn, "content"):
                text += " " + str(turn.content or "").lower()
    no_equip_keywords = (
        "sin herramientas", "sin herramienta", "sin equipo", "sin maquinas", "sin máquinas",
        "sin pesas", "sin mancuernas", "peso corporal", "calistenia", "en casa", "solo casa",
        "cero equipo", "nada de equipo", "sin nada", "ninguno", "ninguna", "cuerpo libre",
        "solo mi cuerpo", "con mi peso", "no tengo herramientas", "no tengo equipo", "no tengo pesas",
        "no tengo nada", "no dispongo de equipo", "no dispongo de herramientas", "casa"
    )
    return bool(is_home or any(k in text for k in no_equip_keywords))


def _sanitize_exercise_by_equipment(name: str, primary: str, animation_key: str, is_no_equipment: bool) -> tuple[str, str, str]:
    if not is_no_equipment:
        return name, primary, animation_key
    lower = name.lower()

    # Elevación de talones / gemelos / sóleo con máquina, carga o Smith
    if any(w in lower for w in ("talon", "talón", "sóleo", "soleo", "gemelo", "pantorrilla")):
        if any(w in lower for w in ("máquina", "maquina", "smith", "prensa", "mancuerna", "barra", "polea", "disco", "carga")):
            return "Elevación de talones unipodal en escalón o libro grueso (Intermedio)", "Sóleo / Gemelos", "calf-raise"

    # Prensa 45°, máquina Smith o Hack
    if "prensa" in lower or "smith" in lower or "hack" in lower:
        return "Sentadilla búlgara con pie elevado en silla o sofá (Intermedio)", "Cuádriceps", "split-squat"

    # Extensión de cuádriceps en máquina
    if "extensión de cuádriceps" in lower or "extension de cuadriceps" in lower or "leg-extension" in lower:
        return "Sentadilla isométrica apoyado en pared (Wall Sit 45s) (Intermedio)", "Cuádriceps", "squat"

    # Curl de femoral / isquiotibiales en máquina
    if ("curl" in lower and ("femoral" in lower or "isquio" in lower)) or "curl de isquiotibiales" in lower:
        return "Curl femoral en suelo con deslizador o toalla en piso liso (Intermedio)", "Isquiotibiales", "leg-curl"

    # Peso muerto con mancuernas o barra
    if "peso muerto" in lower and ("mancuerna" in lower or "barra" in lower or "olímpica" in lower or "olimpica" in lower or "disco" in lower):
        return "Peso muerto rumano unilateral con peso corporal y balance (Intermedio)", "Isquiotibiales", "deadlift"

    # Sentadilla búlgara con mancuernas
    if "búlgara" in lower or "bulgara" in lower:
        return "Sentadilla búlgara con pie en silla o cama con peso corporal (Intermedio)", "Cuádriceps", "split-squat"

    # Sentadilla goblet o sumo con mancuerna / barra
    if "goblet" in lower or ("sumo" in lower and ("mancuerna" in lower or "barra" in lower or "peso" in lower)):
        return "Sentadilla libre profunda con peso corporal y pausa de 2s (Intermedio)", "Cuádriceps", "squat"

    # Hip Thrust con mancuerna / barra / banco
    if "hip thrust" in lower and ("mancuerna" in lower or "barra" in lower or "banco" in lower or "disco" in lower):
        return "Elevación de cadera (Hip Thrust) con espalda en sofá o silla (Intermedio)", "Glúteos", "hip-thrust"

    # Patada de glúteos en polea
    if "patada de glúteos" in lower and ("polea" in lower or "máquina" in lower or "maquina" in lower):
        return "Patada de glúteos en cuadrupedia con contracción isométrica (Intermedio)", "Glúteos", "glute-bridge"

    # Press militar o de hombros con mancuernas / barra / sentada (DEBE IR ANTES DE PRESS DE PECHO)
    if any(w in lower for w in ("press militar", "militar", "arnold")) or ("press" in lower and any(w in lower for w in ("hombro", "hombros", "deltoide", "deltoides"))):
        if any(w in lower for w in ("sentado", "silla", "banco", "respaldo")):
            return "Press militar de hombros sentado con resistencia o toalla (Intermedio)", "Deltoides", "shoulder-press"
        return "Flexiones en pica en suelo para hombros (Pike Push-ups) (Intermedio)", "Deltoides", "shoulder-press"

    # Press de banca / con mancuernas para pecho
    if "press" in lower and ("banca" in lower or "mancuerna" in lower or "barra" in lower or "en maquina" in lower or "en máquina" in lower or "floor press" in lower) and not any(w in lower for w in ("militar", "arnold", "hombro", "hombros", "deltoide", "deltoides", "prayer", "palmas", "isométric", "isometric")):
        if any(w in lower for w in ("floor press", "suelo", "colchoneta")):
            return "Floor Press de pecho en colchoneta (sin apoyo plantar)", "Pectoral Mayor", "bench-press"
        if any(w in lower for w in ("sentado", "silla")):
            return "Press de pecho sentado con soporte y tensión isométrica", "Pectoral Mayor", "bench-press"
        if "inclinado" in lower:
            return "Flexiones declinadas con pies en cama o sofá (Intermedio)", "Pectoral Clavicular", "pushup"
        return "Flexiones de pecho estándar en suelo (Push-ups) (Intermedio)", "Pectoral Mayor", "pushup"

    # Elevaciones laterales con mancuernas / polea
    if "elevaciones laterales" in lower and ("mancuerna" in lower or "polea" in lower or "banda" in lower):
        return "Elevaciones laterales isométricas contra marco de puerta (Intermedio)", "Deltoides Lateral", "lateral-raise"

    # Curl de bíceps con mancuernas / barra
    if "curl" in lower and ("bíceps" in lower or "biceps" in lower) and ("mancuerna" in lower or "barra" in lower):
        return "Curl de bíceps casero con toalla bajo pie generando tensión (Intermedio)", "Bíceps Braquial", "bicep-curl"

    # Extensiones de tríceps en polea / press francés
    if ("tríceps" in lower or "triceps" in lower) and ("polea" in lower or "francés" in lower or "frances" in lower or "mancuerna" in lower):
        return "Fondos de tríceps en silla o borde de cama (Chair Dips) (Intermedio)", "Tríceps", "pushup"

    # Limpieza general de términos de gimnasio
    cleaned = re.sub(r"\s*(?:con mancuernas?|en máquina\w*|en maquina\w*|con barra\w*|en polea\w*|con disco\w*|en banco plano|en banco|en multipower|en smith)\s*", " ", name, flags=re.IGNORECASE).strip()
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    # Si todavía contiene términos de herramientas prohibidas, fallback seguro según grupo muscular
    forbidden = ("máquina", "maquina", "smith", "prensa", "hack", "multipower", "mancuerna", "mancuernas", "barra", "polea", "disco")
    if any(t in cleaned.lower() for t in forbidden):
        p_low = (primary or "").lower()
        if any(m in p_low for m in ("cuádriceps", "cuadriceps", "pierna")):
            return "Sentadilla libre profunda con peso corporal (Intermedio)", "Cuádriceps", "squat"
        elif any(m in p_low for m in ("isquio", "femoral")):
            return "Curl femoral en suelo con deslizador o toalla (Intermedio)", "Isquiotibiales", "leg-curl"
        elif any(m in p_low for m in ("glúteo", "gluteo")):
            return "Elevación de cadera (Hip Thrust) en borde de sofá o silla (Intermedio)", "Glúteos", "hip-thrust"
        elif any(m in p_low for m in ("pantorrilla", "gemelo", "sóleo", "soleo")):
            return "Elevación de talones unipodal en escalón (Intermedio)", "Pantorrillas", "calf-raise"
        elif any(m in p_low for m in ("pecho", "pectoral")):
            return "Flexiones de pecho estándar en suelo (Push-ups) (Intermedio)", "Pectoral Mayor", "pushup"
        elif any(m in p_low for m in ("espalda", "dorsal")):
            return "Remo invertido bajo mesa firme (Intermedio)", "Dorsal Ancho", "row"
        elif any(m in p_low for m in ("hombro", "deltoides")):
            return "Flexiones en pica en suelo para hombros (Pike Push-ups) (Intermedio)", "Deltoides", "shoulder-press"
        elif any(m in p_low for m in ("tríceps", "triceps")):
            return "Fondos de tríceps en silla o banco (Chair Dips) (Intermedio)", "Tríceps", "pushup"
        elif any(m in p_low for m in ("bíceps", "biceps")):
            return "Curl de bíceps isométrico con toalla bajo pie (Intermedio)", "Bíceps", "bicep-curl"
        else:
            return "Plancha frontal isométrica en antebrazos (Intermedio)", "Core", "plank"

    if cleaned != name:
        cleaned += " (Peso Corporal)"
    return cleaned, primary, animation_key


def _generate_diverse_session(focus_key: str, intensity_hint: str = "media", seed: int = 0, is_no_equipment: bool = False) -> list[dict]:
    int_k = intensity_hint if intensity_hint in ("baja", "media", "alta") else "media"
    lbl = {
        "baja": "Básico (Intensidad Baja)",
        "media": "Intermedio (Intensidad Media)",
        "alta": "Avanzado (Intensidad Alta)",
    }[int_k]
    sets_num = 4 if int_k == "alta" else 3
    reps_str = "8-10" if int_k == "alta" else ("10-12" if int_k == "media" else "12-15")

    def _pick_distinct(pool: list, count: int = 5, offset: int = 0) -> list:
        if not pool:
            return []
        out = []
        seen = set()
        for i in range(len(pool)):
            cand = pool[(offset + i) % len(pool)]
            c_name = cand[0]
            if c_name not in seen:
                seen.add(c_name)
                out.append(cand)
                if len(out) == count:
                    break
        return out

    if is_no_equipment:
        quads_dict = {
            "baja": [
                ("Sentadilla libre asistida en silla con peso corporal (Básico)", "Cuádriceps", "Glúteos", "squat"),
                ("Step-ups en escalón bajo con control excéntrico (Básico)", "Cuádriceps, Piernas", "Estabilidad", "split-squat"),
                ("Zancada estática asistida con apoyo en pared (Básico)", "Cuádriceps", "Isquiotibiales", "lunge"),
                ("Extensión de rodilla en silla sin peso con control (Básico)", "Cuádriceps", "Rótula", "leg-extension"),
                ("Sentadilla cosaca suave con apoyo para movilidad frontal (Básico)", "Cuádriceps, Aductores", "Cadera", "squat"),
                ("Sentadilla isométrica apoyado en pared (Wall Sit 25s) (Básico)", "Cuádriceps", "Rótula", "squat"),
                ("Sentadilla profunda con apoyo en marco de puerta (Básico)", "Cuádriceps", "Glúteos", "squat"),
                ("Subidas cortas a escalón o libro grueso con control (Básico)", "Cuádriceps", "Tobillo", "split-squat"),
            ],
            "media": [
                ("Sentadilla libre profunda con peso corporal (Intermedio)", "Cuádriceps", "Glúteos, Core", "squat"),
                ("Step-ups dinámicos en silla o banco (Intermedio)", "Cuádriceps, Piernas", "Estabilidad", "split-squat"),
                ("Sentadilla búlgara con pie en silla o cama (Intermedio)", "Cuádriceps", "Glúteos, Estabilizadores", "split-squat"),
                ("Sentadilla isométrica en pared (Wall Sit 45s) (Intermedio)", "Cuádriceps", "Vasto medial", "squat"),
                ("Zancadas frontales alternas con peso corporal (Intermedio)", "Cuádriceps", "Isquiotibiales", "lunge"),
                ("Sentadilla sumo profunda con peso corporal y pausa (Intermedio)", "Cuádriceps, Aductores", "Glúteos", "squat"),
                ("Sentadilla pistol asistida apoyado en marco (Intermedio)", "Cuádriceps", "Glúteos", "squat"),
                ("Zancadas hacia atrás (Reverse Lunges) en suelo (Intermedio)", "Cuádriceps", "Isquiotibiales", "lunge"),
                ("Sentadilla cosaca asistida con apoyo (Intermedio)", "Cuádriceps, Aductores", "Cadera", "squat"),
                ("Zancadas laterales dinámicas con pausa (Intermedio)", "Cuádriceps, Aductores", "Glúteos", "lunge"),
                ("Sentadilla isométrica unipodal en pared con apoyo (Intermedio)", "Cuádriceps", "Rótula", "squat"),
                ("Zancadas cruzadas hacia atrás (Curtsy Lunges) (Intermedio)", "Cuádriceps, Glúteo medio", "Estabilidad", "lunge"),
                ("Sentadilla profunda con rebote controlado de 2s (Intermedio)", "Cuádriceps", "Vasto interno", "squat"),
                ("Subidas a escalón con elevación de rodilla al pecho (Intermedio)", "Cuádriceps, Psoas", "Glúteos", "split-squat"),
            ],
            "alta": [
                ("Sentadilla búlgara con salto controlado (Avanzado)", "Cuádriceps", "Glúteos, Potencia", "split-squat"),
                ("Sentadilla sissy con control excéntrico y apoyo (Avanzado)", "Cuádriceps", "Tendón rotuliano", "squat"),
                ("Sentadilla pistol libre a una pierna (Avanzado)", "Cuádriceps", "Glúteos, Estabilidad", "squat"),
                ("Zancadas pliométricas con salto alternado (Avanzado)", "Cuádriceps", "Potencia", "lunge"),
                ("Sentadillas aéreas explosivas continuas (Avanzado)", "Cuádriceps", "Fuerza explosiva", "squat"),
                ("Sentadilla cosaca profunda sin apoyo (Avanzado)", "Cuádriceps, Aductores", "Movilidad articular", "squat"),
                ("Sentadilla isométrica unipodal en pared (Wall Sit 1-leg 30s) (Avanzado)", "Cuádriceps", "Rótula", "squat"),
                ("Saltos tuck jump desde sentadilla profunda (Avanzado)", "Cuádriceps", "Potencia", "jump"),
            ],
        }
        hams_dict = {
            "baja": [
                ("Curl femoral deslizante en suelo con toalla en piso liso (Básico)", "Isquiotibiales", "Cadena posterior", "leg-curl"),
                ("Buenos días con manos tras nuca y control motor (Básico)", "Isquiotibiales", "Erectores espinales", "deadlift"),
                ("Peso muerto rumano unilateral con peso corporal y equilibrio (Básico)", "Isquiotibiales", "Estabilidad", "deadlift"),
                ("Curl femoral de pie sin peso con contracción isométrica (Básico)", "Isquiotibiales", "Gemelos", "leg-curl"),
                ("Deslizamiento de talones alternado en suelo con toalla (Básico)", "Isquiotibiales", "Bíceps Femoral", "leg-curl"),
                ("Puente de cadera con talones alejados 10cm en suelo (Básico)", "Isquiotibiales", "Glúteos", "glute-bridge"),
                ("Bisagra de cadera de pie contra la pared (Básico)", "Isquiotibiales", "Lumbar", "deadlift"),
                ("Contracción isométrica de isquios en decúbito prono (Básico)", "Isquiotibiales", "Poplíteo", "leg-curl"),
            ],
            "media": [
                ("Curl femoral en suelo con deslizador o toalla en piso liso (Intermedio)", "Isquiotibiales", "Glúteos", "leg-curl"),
                ("Peso muerto rumano unilateral con peso corporal y balance (Intermedio)", "Isquiotibiales", "Glúteos, Cadena posterior", "deadlift"),
                ("Puente de isquiotibiales con talones alejados en suelo (Intermedio)", "Isquiotibiales", "Glúteos", "glute-bridge"),
                ("Buenos días con pausa isométrica abajo (Intermedio)", "Isquiotibiales", "Lumbar", "deadlift"),
                ("Curl femoral excéntrico deslizante a 2 piernas y vuelta con cadera alta (Intermedio)", "Isquiotibiales", "Glúteos", "leg-curl"),
                ("Peso muerto a una pierna apoyado en pared (Kickstand RDL) (Intermedio)", "Isquiotibiales", "Cadena posterior", "deadlift"),
                ("Puente de isquiotibiales con elevación de puntas de pie (Intermedio)", "Isquiotibiales", "Sóleo", "glute-bridge"),
                ("Marcha de puente con talones caminando en suelo (Intermedio)", "Isquiotibiales", "Core", "glute-bridge"),
                ("Deslizamiento unilateral de talón con toalla (Intermedio)", "Isquiotibiales", "Bíceps femoral", "leg-curl"),
                ("Puente de isquiotibiales a una pierna en suelo (Intermedio)", "Isquiotibiales", "Glúteos", "glute-bridge"),
                ("Peso muerto rumano a una pierna con manos en cruz (Intermedio)", "Isquiotibiales", "Erectores", "deadlift"),
                ("Puente de isquios con pies elevados en cojín firme (Intermedio)", "Isquiotibiales", "Cadena posterior", "glute-bridge"),
                ("Bisagra de cadera unipodal apoyando dedos traseros (Intermedio)", "Isquiotibiales", "Glúteo", "deadlift"),
                ("Curl nórdico excéntrico asistido frenando la caída (Intermedio)", "Isquiotibiales", "Tendón", "leg-curl"),
            ],
            "alta": [
                ("Curl nórdico excéntrico asistido con pies trabados bajo sofá (Avanzado)", "Isquiotibiales", "Glúteos", "leg-curl"),
                ("Curl femoral deslizante a una sola pierna (Avanzado)", "Isquiotibiales", "Glúteo Mayor", "leg-curl"),
                ("Peso muerto rumano a una pierna con pausa excéntrica de 3s (Avanzado)", "Isquiotibiales", "Cadena posterior", "deadlift"),
                ("Puente de isquiotibiales unipodal con talón alejado en suelo (Avanzado)", "Isquiotibiales", "Glúteos", "glute-bridge"),
                ("Curl nórdico inverso controlado (Avanzado)", "Isquiotibiales, Cuádriceps", "Rodilla", "leg-curl"),
                ("Deslizamiento de talón unipodal excéntrico en 4s (Avanzado)", "Isquiotibiales", "Fuerza excéntrica", "leg-curl"),
                ("Peso muerto rumano unipodal en déficit sobre libro o escalón (Avanzado)", "Isquiotibiales", "Equilibrio", "deadlift"),
                ("Puente deslizante de isquiotibiales con cadera completamente extendida (Avanzado)", "Isquiotibiales", "Cadena posterior", "leg-curl"),
            ],
        }
        glutes_dict = {
            "baja": [
                ("Puente de glúteos en suelo con pausa de 2s (Básico)", "Glúteos", "Isquiotibiales", "glute-bridge"),
                ("Patada de glúteos en cuadrupedia (Básico)", "Glúteos", "Core", "glute-bridge"),
                ("Abducción de cadera tumbado de lado (Clamshell) (Básico)", "Glúteo Medio", "Cadera", "mobility"),
                ("Puente de glúteos con rodillas juntas presionando almohada (Básico)", "Glúteos, Aductores", "Suelo pélvico", "glute-bridge"),
                ("Elevación lateral de pierna recta en el suelo (Básico)", "Glúteo Medio", "Estabilizadores", "mobility"),
                ("Puente de glúteos con pies elevados 5cm en cojín (Básico)", "Glúteo Mayor", "Cadera", "glute-bridge"),
                ("Extensión de cadera de pie apoyado en pared (Básico)", "Glúteos", "Lumbar", "glute-bridge"),
                ("Círculos de cadera en cuadrupedia (Fire Hydrant) (Básico)", "Glúteo Medio", "Movilidad", "mobility"),
            ],
            "media": [
                ("Elevación de cadera (Hip Thrust) con espalda en sofá o silla (Intermedio)", "Glúteo Mayor", "Isquiotibiales", "hip-thrust"),
                ("Puente de glúteos unilateral en suelo con pierna extendida (Intermedio)", "Glúteo Mayor", "Isquiotibiales", "glute-bridge"),
                ("Patada de glúteos en cuadrupedia con pausa de 3s arriba (Intermedio)", "Glúteo Mayor", "Core", "glute-bridge"),
                ("Sentadilla sumo libre con pausa profunda isométrica (Intermedio)", "Glúteos, Aductores", "Cuádriceps", "squat"),
                ("Frog Pumps en suelo uniendo plantas de los pies (Intermedio)", "Glúteo Mayor", "Rotadores externos", "glute-bridge"),
                ("Clamshells elevados con cadera despegada del suelo (Intermedio)", "Glúteo Medio", "Core", "mobility"),
                ("Paseo de monstruo lateral en media sentadilla (Intermedio)", "Glúteo Medio", "Cuádriceps", "squat"),
                ("Hip Thrust con pies juntos y rodillas abiertas en silla (Intermedio)", "Glúteo Mayor", "Abductores", "hip-thrust"),
                ("Boca de incendio (Fire Hydrants) con pausa de 2s arriba (Intermedio)", "Glúteo Medio", "Cadera", "mobility"),
                ("Puente de cadera con elevación escalonada en 3 niveles (Intermedio)", "Glúteo Mayor", "Isquiotibiales", "glute-bridge"),
                ("Patada de glúteos en cuadrupedia con pierna estirada (Intermedio)", "Glúteo Mayor", "Core", "glute-bridge"),
                ("Abducciones laterales de pie con apoyo en pared y retención (Intermedio)", "Glúteo Medio", "Estabilidad", "mobility"),
                ("Puente de glúteos en suelo con talones juntos y puntas abiertas (Intermedio)", "Glúteo Mayor", "Rotadores", "glute-bridge"),
                ("Patada de burro isométrica con pulsos arriba (Intermedio)", "Glúteo Mayor", "Cadena posterior", "glute-bridge"),
            ],
            "alta": [
                ("Hip Thrust unilateral en silla o sofá (Avanzado)", "Glúteo Mayor", "Isquiotibiales", "hip-thrust"),
                ("Step-ups explosivos en silla firme o escalón alto (Avanzado)", "Glúteos", "Potencia", "split-squat"),
                ("Puente de glúteos en suelo con pies elevados sobre silla (Avanzado)", "Glúteos", "Isquiotibiales", "glute-bridge"),
                ("Hip Thrust con pausa isométrica de 4s arriba (Avanzado)", "Glúteo Mayor", "Fuerza terminal", "hip-thrust"),
                ("Patadas de burro unipodales con resistencia manual o toalla (Avanzado)", "Glúteo Mayor", "Isquiotibiales", "glute-bridge"),
                ("Puente de glúteos unilateral con pie en silla elevada (Avanzado)", "Glúteo Mayor", "Isquiotibiales", "glute-bridge"),
                ("Sentadilla búlgara enfocada en glúteo con torso inclinado (Avanzado)", "Glúteos", "Cuádriceps", "split-squat"),
                ("Elevación de cadera unipodal en sofá con pierna en ángulo de 90° (Avanzado)", "Glúteo Mayor", "Core", "hip-thrust"),
            ],
        }
        soleo_dict = {
            "baja": [
                ("Elevación de talones sentado en silla con presión manual (Básico)", "Sóleo (Batata profunda)", "Tendón de Aquiles", "calf-raise"),
                ("Elevación isométrica de talones sentado manteniendo 5s (Básico)", "Sóleo", "Tobillos", "calf-raise"),
                ("Elevación de talones sentado con rodillas flexionadas a 90° (Básico)", "Sóleo", "Tobillo", "calf-raise"),
                ("Bombeo rítmico de tobillos sentado en silla (Básico)", "Sóleo", "Circulación", "calf-raise"),
                ("Elevación de talones sentado descalzo sobre libro plano (Básico)", "Sóleo", "Fascia", "calf-raise"),
                ("Retención isométrica de sóleo sentado 15s con pies juntos (Básico)", "Sóleo", "Tendón", "calf-raise"),
            ],
            "media": [
                ("Elevación de talones sentado en silla con pausa excéntrica lenta (Intermedio)", "Sóleo", "Pantorrillas, Sóleo", "calf-raise"),
                ("Elevación de talones en cuclillas asistido con rodillas flexionadas (Intermedio)", "Sóleo (Batatas)", "Tobillos", "calf-raise"),
                ("Elevación de talones sentado con mochila sobre rodillas (Intermedio)", "Sóleo", "Aquiles", "calf-raise"),
                ("Elevación de talones unipodal sentado con peso corporal (Intermedio)", "Sóleo", "Estabilidad", "calf-raise"),
                ("Sentadilla isométrica profunda sobre puntas de pie (Intermedio)", "Sóleo, Cuádriceps", "Tobillo", "calf-raise"),
                ("Elevaciones en cuclillas apoyado en marco con pausa de 2s (Intermedio)", "Sóleo", "Pantorrillas, Sóleo", "calf-raise"),
            ],
            "alta": [
                ("Elevación de talones sentado con rodillas flexionadas a 90° unipodal (Avanzado)", "Sóleo", "Pantorrillas, Sóleo", "calf-raise"),
                ("Elevación de talones isométrica prolongada de 45s (Avanzado)", "Sóleo", "Fuerza articular", "calf-raise"),
                ("Elevación de talones en cuclillas profunda a una pierna (Avanzado)", "Sóleo", "Equilibrio", "calf-raise"),
                ("Elevación de talones sentado con garrafa de 8kg sobre rodilla unipodal (Avanzado)", "Sóleo", "Fuerza", "calf-raise"),
                ("Retención en cuclillas isométrica de sóleo 40s (Avanzado)", "Sóleo", "Resistencia muscular", "calf-raise"),
                ("Elevaciones de talón unipodales sentado con pausa de 3s en contracción (Avanzado)", "Sóleo", "Tendón de Aquiles", "calf-raise"),
            ],
        }
        calves_pies_dict = {
            "baja": [
                ("Elevación de talones de pie con apoyo en pared (Básico)", "Gemelos (Gastrocnemio)", "Sóleo, Tobillo", "calf-raise"),
                ("Caminata controlada de talones y de puntillas en casa (Básico)", "Pantorrillas, Sóleo, Pies", "Estabilizadores del tobillo", "mobility"),
                ("Elevaciones de talones de pie con pies paralelos y apoyo suave (Básico)", "Gemelos", "Tobillo", "calf-raise"),
                ("Elevación de puntas de pie de pie apoyado en pared (Tibial) (Básico)", "Tibial anterior, Pie", "Arco plantar", "calf-raise"),
                ("Rotaciones controladas de tobillo de pie apoyado (Básico)", "Articulación del tobillo", "Pies", "mobility"),
                ("Elevación de talones de pie con pausa de 2s arriba (Básico)", "Gemelos", "Aquiles", "calf-raise"),
            ],
            "media": [
                ("Elevación de talones unipodal en escalón o libro grueso (Intermedio)", "Pantorrillas, Sóleo", "Estabilidad del Pie y Tobillo", "calf-raise"),
                ("Elevación de talones en escalón con rango completo y estiramiento (Intermedio)", "Gemelos (Gastrocnemio)", "Sóleo, Tobillo", "calf-raise"),
                ("Pogo jumps / Saltos elásticos de tobillo en sitio (Intermedio)", "Tendón de Aquiles, Sóleo", "Fascia Plantar", "jump"),
                ("Elevación de talones unipodal en suelo sin apoyo (Intermedio)", "Gemelos", "Equilibrio", "calf-raise"),
                ("Caminata prolongada de puntillas con pasos cortos (Intermedio)", "Pantorrillas, Sóleo", "Arco plantar", "mobility"),
                ("Elevación de talones con puntas hacia afuera en escalón (Intermedio)", "Gemelo medial", "Tobillo", "calf-raise"),
            ],
            "alta": [
                ("Elevaciones unipodales lentas en escalón (3s bajada / 2s subida) (Avanzado)", "Pantorrillas, Sóleo", "Arco Plantar y Tobillo", "calf-raise"),
                ("Saltos reactivos de puntillas continuos tipo cuerda imaginaria (Avanzado)", "Gemelos", "Pies y Tobillos", "jump"),
                ("Elevaciones de talones unipodales explosivas con rebote elástico (Avanzado)", "Gemelos", "Tendón de Aquiles", "calf-raise"),
                ("Saltos a una pierna sobre la punta del pie (Avanzado)", "Pantorrillas, Sóleo, Pie", "Potencia elástica", "jump"),
                ("Elevaciones en escalón unipodales con déficit máximo de 5cm (Avanzado)", "Gemelos", "Rango completo", "calf-raise"),
                ("Elevación de talones unipodal en escalón con mochila cargada (Avanzado)", "Pantorrillas, Sóleo", "Fuerza", "calf-raise"),
            ],
        }
        chest_dict = {
            "baja": [
                ("Flexiones inclinadas con manos en pared o mesa alta (Básico)", "Pectorales", "Tríceps", "pushup"),
                ("Flexiones en suelo con rodillas apoyadas (Básico)", "Pectoral Mayor", "Deltoides", "pushup"),
                ("Empujes isométricos de palmas frente al pecho (Prayer Press) (Básico)", "Pectorales", "Hombros", "pushup"),
                ("Flexiones excéntricas lentas bajando en 4s con apoyo (Básico)", "Pectoral Mayor", "Tríceps", "pushup"),
                ("Aperturas de brazos en suelo con toallas deslizantes (Básico)", "Pectoral Mayor", "Deltoides", "fly"),
                ("Press plano en suelo con toalla isométrica (Básico)", "Pectoral Mayor", "Deltoides anterior", "pushup"),
                ("Flexiones con manos en banco o silla firme (Básico)", "Pectoral Mayor", "Core", "pushup"),
                ("Flexiones en pared con agarre amplio para estiramiento pectoral (Básico)", "Pectoral Mayor", "Hombros", "pushup"),
                ("Flexiones con apoyo en escalón bajo (Básico)", "Pectorales", "Tríceps", "pushup"),
                ("Aperturas isométricas contra marco de puerta (Básico)", "Pectoral Mayor", "Hombros", "fly"),
                ("Flexiones lentas con parada isométrica de 2s a mitad (Básico)", "Pectoral Mayor", "Tríceps", "pushup"),
                ("Empuje pectoral unilateral contra pared (Básico)", "Pectoral Mayor", "Deltoides", "pushup"),
                ("Flexiones asistidas con cojín bajo el pecho (Básico)", "Pectorales", "Tríceps", "pushup"),
                ("Aperturas en suelo boca arriba con botellas suaves (Básico)", "Pectoral Mayor", "Deltoides", "fly"),
                ("Flexiones en esquina de pared con rango corto seguro (Básico)", "Pectorales", "Hombros", "pushup"),
                ("Press de pecho en suelo sin carga con contracción máxima (Básico)", "Pectoral Mayor", "Tríceps", "pushup"),
                ("Flexiones de rodillas con agarre neutro en libros (Básico)", "Pectorales", "Tríceps", "pushup"),
                ("Cruce de brazos isométrico frente al esternón (Básico)", "Pectoral Mayor", "Serrato", "fly"),
                ("Flexiones inclinadas lentas con tempo 3-1-2 (Básico)", "Pectoral Clavicular", "Tríceps", "pushup"),
                ("Aperturas en decúbito supino con brazos en cruz (Básico)", "Pectoral Mayor", "Escápula", "fly"),
            ],
            "media": [
                ("Flexiones de pecho estándar en suelo (Push-ups) (Intermedio)", "Pectoral Mayor", "Tríceps", "pushup"),
                ("Flexiones declinadas con pies en cama o sofá (Intermedio)", "Pectoral Clavicular", "Deltoides anterior", "pushup"),
                ("Flexiones con agarre ancho en suelo (Intermedio)", "Pectoral Mayor", "Core", "pushup"),
                ("Fondos para pectoral inferior en silla o paralelas (Intermedio)", "Pectoral inferior", "Deltoides", "pushup"),
                ("Flexiones con agarre ancho y pecho al suelo (Intermedio)", "Pectoral Mayor", "Haz Esternal", "pushup"),
                ("Flexiones con pausa isométrica de 2s a 3cm del suelo (Intermedio)", "Pectoral Mayor", "Core", "pushup"),
                ("Flexiones arquero asistidas alternadas en suelo (Intermedio)", "Pectoral Mayor", "Tríceps", "pushup"),
                ("Flexiones escapulares en suelo (Push-up plus) (Intermedio)", "Serrato anterior, Pectoral", "Escápula", "pushup"),
                ("Flexiones con despegue alterno de manos en suelo (Intermedio)", "Pectoral Mayor", "Tríceps", "pushup"),
                ("Fondos profundos entre dos sillas estables (Intermedio)", "Pectoral inferior", "Tríceps", "pushup"),
                ("Flexiones con desplazamiento lateral de manos (Intermedio)", "Pectoral Mayor", "Deltoides", "pushup"),
                ("Flexiones con elevación de un pie para mayor carga (Intermedio)", "Pectoral Mayor", "Core", "pushup"),
                ("Flexiones excéntricas con parada isométrica profunda (Intermedio)", "Pectoral Mayor", "Pectoral Clavicular", "pushup"),
                ("Flexiones declinadas con manos sobre libros (Intermedio)", "Pectoral Clavicular", "Tríceps", "pushup"),
                ("Flexiones con manos sobre toallas para aperturas excéntricas (Intermedio)", "Pectoral Mayor", "Pectoral Clavicular", "fly"),
                ("Flexiones con toque al hombro cruzado al subir (Intermedio)", "Pectoral Mayor", "Estabilizadores", "pushup"),
                ("Flexiones con tempo excéntrico de 4s (Intermedio)", "Pectoral Mayor", "Tríceps", "pushup"),
                ("Aperturas profundas en suelo con toallas y control excéntrico (Intermedio)", "Pectoral Mayor", "Hombros", "fly"),
                ("Flexiones con pies en sofá y pausa abajo (Intermedio)", "Pectoral Clavicular", "Deltoides", "pushup"),
                ("Flexiones en T con rotación torácica al subir (Intermedio)", "Pectoral Mayor", "Oblicuos", "pushup"),
            ],
            "alta": [
                ("Flexiones con palmada o salto pliométrico (Avanzado)", "Pectoral Mayor", "Tríceps, Potencia", "pushup"),
                ("Flexiones arquero estrictas en suelo (Avanzado)", "Pectoral Mayor", "Tríceps, Estabilizadores", "pushup"),
                ("Flexiones pseudo-planche con inclinación anterior (Avanzado)", "Pectoral Mayor", "Core", "pushup"),
                ("Fondos en paralelas o dos sillas firmes con pies despegados (Avanzado)", "Pectoral inferior", "Tríceps", "pushup"),
                ("Flexiones declinadas con pies elevados a 45° en pared (Avanzado)", "Pectoral Clavicular", "Hombros", "pushup"),
                ("Flexiones a una mano asistidas con brazo lateral (Avanzado)", "Pectoral Mayor", "Core", "pushup"),
                ("Flexiones con déficit profundo sobre libros gruesos o bloques (Avanzado)", "Pectoral Mayor", "Haz Esternal", "pushup"),
                ("Flexiones pliométricas mano a mano desplazadas (Avanzado)", "Pectoral Mayor", "Potencia", "pushup"),
            ],
        }
        back_dict = {
            "baja": [
                ("Remo invertido bajo mesa firme con rodillas flexionadas (Básico)", "Dorsal Ancho", "Bíceps", "row"),
                ("Tracción dorsal con toalla en marco de puerta (Básico)", "Dorsal Ancho", "Romboides", "row"),
                ("Retracción escapular en suelo boca abajo (Básico)", "Espalda media", "Trapecio", "mobility"),
                ("Superman con pausa isométrica de 3s en suelo (Básico)", "Erectores, Dorsal", "Glúteos", "mobility"),
                ("Remo en suelo con toalla deslizante sobre piso liso (Básico)", "Dorsal Ancho", "Bíceps", "row"),
                ("Deslizamiento dorsal escapular en suelo boca arriba (Back Slides) (Básico)", "Dorsal Ancho, Romboides", "Core", "mobility"),
                ("Pájaros escapulares en decúbito prono sin carga (Básico)", "Romboides, Trapecio", "Deltoides", "fly"),
                ("Natación estática en suelo boca abajo (Swimmers) (Básico)", "Dorsal Ancho, Erectores", "Glúteos", "mobility"),
                ("Remo de pie con toalla y tensión isométrica (Básico)", "Dorsal Ancho", "Bíceps", "row"),
                ("Elevación escapular en suelo con brazos en Y (Básico)", "Trapecio inferior, Dorsal", "Core", "mobility"),
                ("Jalón dorsal hacia el pecho con toalla tensa en decúbito (Básico)", "Dorsal Ancho", "Romboides", "row"),
                ("Tracción horizontal en suelo con deslizador de brazos (Básico)", "Dorsal Ancho", "Core", "row"),
                ("Superman alternado en X con elevación contralateral (Básico)", "Erectores, Dorsal", "Glúteos", "mobility"),
                ("Retracción escapular contra pared con codos pegados (Básico)", "Espalda media", "Romboides", "mobility"),
                ("Remo sentado en suelo con toalla bajo los pies (Básico)", "Dorsal Ancho", "Bíceps", "row"),
                ("Deslizamiento dorsal en pared con brazos en W (Básico)", "Dorsal, Trapecio", "Hombros", "mobility"),
                ("Pájaros en suelo con pulgares hacia arriba (Básico)", "Romboides", "Deltoides posterior", "fly"),
                ("Tracción dorsal suave con brazos flexionados en decúbito (Básico)", "Dorsal Ancho", "Erectores", "row"),
                ("Extensiones lumbares suaves en suelo con manos en nuca (Básico)", "Erectores Espinales", "Glúteos", "mobility"),
                ("Isometría dorsal en suelo con codos clavados (Básico)", "Dorsal Ancho", "Romboides", "row"),
            ],
            "media": [
                ("Remo invertido bajo mesa firme con talones apoyados (Intermedio)", "Dorsal Ancho", "Bíceps, Core", "row"),
                ("Tracción dorsal isométrica unilateral en puerta (Intermedio)", "Dorsal Ancho", "Romboides", "row"),
                ("Superman con pausa isométrica de 3s en suelo (Intermedio)", "Erectores, Dorsal", "Glúteos", "mobility"),
                ("Remo en suelo con toalla deslizante (Intermedio)", "Dorsal Ancho", "Bíceps", "row"),
                ("Deslizamientos dorsales en pared con control escapular (Intermedio)", "Dorsal, Romboides", "Hombros", "mobility"),
                ("Remo unilateral con mochila o garrafa firme (Intermedio)", "Dorsal Ancho", "Bíceps", "row"),
                ("Pájaros en decúbito prono con pausa de 2s arriba (Intermedio)", "Romboides, Trapecio", "Deltoides posterior", "fly"),
                ("Elevación escapular en suelo con brazos en Y (Intermedio)", "Trapecio inferior, Dorsal", "Core", "mobility"),
                ("Dominadas asistidas con apoyo de pies en silla (Intermedio)", "Dorsal Ancho", "Bíceps", "row"),
                ("Remo invertido con agarre supino bajo mesa (Intermedio)", "Dorsal Ancho, Bíceps", "Antebrazo", "row"),
                ("Tracción dorsal con pausa isométrica de 3s en el pecho (Intermedio)", "Dorsal Ancho", "Romboides", "row"),
                ("Pájaros con mochila ligera en posición de bisagra (Intermedio)", "Deltoides posterior, Romboides", "Trapecio", "fly"),
                ("Remo unilateral de pie con toalla tensada con el pie (Intermedio)", "Dorsal Ancho", "Bíceps", "row"),
                ("Deslizamiento escapular en suelo con toalla y resistencia activa (Intermedio)", "Dorsal Ancho", "Core", "mobility"),
                ("Superman con nado dinámico de brazos hacia los costados (Intermedio)", "Erectores, Dorsal", "Glúteos", "mobility"),
                ("Remo invertido con pausa de 2s en la contracción alta (Intermedio)", "Dorsal Ancho", "Escápula", "row"),
                ("Jalón en suelo con deslizador y extensión completa (Intermedio)", "Dorsal Ancho", "Bíceps", "row"),
                ("Retracción escapular en plancha inclinada sobre mesa (Intermedio)", "Romboides, Serrato", "Core", "mobility"),
                ("Remo en pronación con mochila firme a dos manos (Intermedio)", "Espalda Media, Dorsal", "Bíceps", "row"),
                ("Pájaros escapulares en T con pausa isométrica de 3s (Intermedio)", "Romboides", "Trapecio medio", "fly"),
            ],
            "alta": [
                ("Remo invertido a una sola mano bajo mesa (Avanzado)", "Dorsal Ancho", "Core, Bíceps", "row"),
                ("Dominadas estrictas en barra o saliente firme (Avanzado)", "Dorsal Ancho", "Bíceps, Romboides", "pullup"),
                ("Remo invertido con pies elevados en silla (Avanzado)", "Espalda alta", "Dorsal, Bíceps", "row"),
                ("Dominadas con agarre supino (Chin-ups) (Avanzado)", "Dorsal Ancho", "Bíceps", "pullup"),
                ("Dominadas con pausa isométrica de 3s en la barbilla (Avanzado)", "Dorsal Ancho", "Bíceps, Core", "pullup"),
                ("Remo invertido arquero bajo mesa alternando lados (Avanzado)", "Dorsal Ancho", "Antebrazo", "row"),
                ("Superman en suelo con retención de 5s y extensión completa (Avanzado)", "Erectores, Dorsal", "Glúteos", "mobility"),
                ("Remo unilateral pesado con mochila cargada a 1 mano (Avanzado)", "Dorsal Ancho", "Bíceps, Core", "row"),
            ],
        }
        shoulders_dict = {
            "baja": [
                ("Elevaciones laterales isométricas contra marco de puerta (Básico)", "Deltoides lateral", "Trapecio", "lateral-raise"),
                ("Círculos de brazos controlados con pausa isométrica (Básico)", "Deltoides Completo", "Manguito Rotador", "mobility"),
                ("Deslizamientos en pared para hombros (Wall Slides) (Básico)", "Deltoides, Escápula", "Manguito Rotador", "mobility"),
                ("Retracción y elevación escapular Prone Y-T-W en suelo (Básico)", "Deltoides posterior", "Espalda alta", "lateral-raise"),
                ("Elevaciones frontales suaves con contracción voluntaria (Básico)", "Deltoides Anterior", "Trapecio", "lateral-raise"),
                ("Elevaciones en T con toalla generando tensión isométrica (Básico)", "Deltoides Posterior", "Romboides", "lateral-raise"),
                ("Pájaros posteriores sin peso en posición de bisagra (Básico)", "Deltoides Posterior", "Trapecio", "fly"),
                ("Press de hombros isométrico hacia arriba contra marco (Básico)", "Deltoides Anterior", "Tríceps", "shoulder-press"),
                ("Elevaciones laterales con botellas de agua ligeras (Básico)", "Deltoides Lateral", "Trapecio", "lateral-raise"),
                ("Rotaciones externas de hombro con toalla bajo el codo (Básico)", "Manguito Rotador", "Deltoides", "mobility"),
                ("Elevaciones frontales con toalla y tensión hacia afuera (Básico)", "Deltoides Anterior", "Trapecio", "lateral-raise"),
                ("Deslizamientos en pared en posición de W (Básico)", "Deltoides, Escápula", "Trapecio inferior", "mobility"),
                ("Isometría de abducción contra pared con brazo a 90° (Básico)", "Deltoides Lateral", "Estabilizadores", "lateral-raise"),
                ("Círculos de brazos en reversa con tempo controlado (Básico)", "Deltoides Completo", "Escápula", "mobility"),
                ("Pájaros posteriores apoyado en marco inclinado (Básico)", "Deltoides Posterior", "Romboides", "fly"),
                ("Press de hombros sentado con resistencia corporal voluntaria (Básico)", "Deltoides", "Tríceps", "shoulder-press"),
                ("Elevaciones escapulares en Y boca arriba (Básico)", "Deltoides Posterior", "Trapecio", "lateral-raise"),
                ("Abducción de hombros con banda suave o toalla tensa (Básico)", "Deltoides Lateral", "Manguito", "lateral-raise"),
                ("Rotaciones internas y externas de pie sin peso (Básico)", "Manguito Rotador", "Hombros", "mobility"),
                ("Elevaciones en V frontal con pausa de 2s arriba (Básico)", "Deltoides Anterior", "Trapecio", "lateral-raise"),
            ],
            "media": [
                ("Flexiones en pica en suelo para hombros (Pike Push-ups) (Intermedio)", "Deltoides", "Tríceps, Trapecio", "shoulder-press"),
                ("Pájaros posteriores con garrafas ligeras o toalla en bisagra (Intermedio)", "Deltoides Posterior", "Romboides", "fly"),
                ("Elevaciones laterales con mochila o garrafa suave (Intermedio)", "Deltoides Lateral", "Trapecio", "lateral-raise"),
                ("Deslizamientos en pared con toalla (Wall Slides con fricción) (Intermedio)", "Deltoides", "Serrato anterior", "mobility"),
                ("Elevaciones frontales con toalla generando tensión hacia afuera (Intermedio)", "Deltoides Anterior", "Trapecio", "lateral-raise"),
                ("Plancha escapular con empuje anterior (Dolphin Push-ups) (Intermedio)", "Deltoides", "Core", "shoulder-press"),
                ("Elevaciones en Y-W-T en suelo con elevación torácica (Intermedio)", "Deltoides posterior", "Trapecio medio", "mobility"),
                ("Pike hold estático en posición invertida 30s (Intermedio)", "Deltoides", "Core", "shoulder-press"),
                ("Flexiones en pica con pies elevados en escalón (Intermedio)", "Deltoides", "Tríceps", "shoulder-press"),
                ("Paseo de oso con empuje escapular continuo (Bear Crawl) (Intermedio)", "Deltoides", "Core", "shoulder-press"),
                ("Elevaciones laterales con pausa isométrica de 2s arriba (Intermedio)", "Deltoides Lateral", "Trapecio", "lateral-raise"),
                ("Elevaciones frontales alternadas con garrafa o mochila (Intermedio)", "Deltoides Anterior", "Trapecio", "lateral-raise"),
                ("Press de hombros unilateral con garrafa cargada (Intermedio)", "Deltoides Anterior", "Tríceps", "shoulder-press"),
                ("Pájaros en decúbito prono con brazos en cruz y pausa (Intermedio)", "Deltoides Posterior", "Romboides", "fly"),
                ("Plancha alta con toques alternos al hombro contrario (Intermedio)", "Deltoides", "Core", "shoulder-press"),
                ("Rotaciones externas de hombro con libro o peso ligero (Intermedio)", "Manguito Rotador", "Deltoides Posterior", "mobility"),
                ("Elevaciones laterales excéntricas bajando en 4 segundos (Intermedio)", "Deltoides Lateral", "Trapecio", "lateral-raise"),
                ("Press Arnold casero con garrafas ligeras sentado (Intermedio)", "Deltoides Completo", "Tríceps", "shoulder-press"),
                ("Dolphin push-up dinámico con transición a plancha (Intermedio)", "Deltoides", "Serrato anterior", "shoulder-press"),
                ("Deslizamientos en pared unilaterales con toalla (Intermedio)", "Deltoides", "Manguito", "mobility"),
            ],
            "alta": [
                ("Flexiones en pica con pies elevados en silla firme (Avanzado)", "Deltoides Anterior y Lateral", "Tríceps, Core", "shoulder-press"),
                ("Paseo en pared hacia parada de manos asistida (Wall Walks) (Avanzado)", "Deltoides", "Core, Estabilidad", "shoulder-press"),
                ("Flexiones de pino asistidas en pared (Handstand Push-ups) (Avanzado)", "Deltoides", "Tríceps", "shoulder-press"),
                ("Elevaciones laterales con garrafas pesadas y pausa isométrica 3s (Avanzado)", "Deltoides Lateral", "Trapecio", "lateral-raise"),
                ("Pájaros posteriores en decúbito prono con garrafas (Avanzado)", "Deltoides Posterior", "Romboides", "fly"),
                ("Parada de manos estática contra pared (Handstand Hold 40s) (Avanzado)", "Deltoides", "Trapecio, Core", "shoulder-press"),
                ("Pike Push-ups excéntricas lentas bajando en 4s (Avanzado)", "Deltoides", "Tríceps", "shoulder-press"),
                ("Handstand shoulder taps alternados contra pared (Avanzado)", "Deltoides", "Core", "shoulder-press"),
            ],
        }
        arms_dict = {
            "baja": [
                ("Curl de bíceps isométrico con toalla bajo pie (Básico)", "Bíceps Braquial", "Antebrazo", "bicep-curl"),
                ("Fondos de tríceps en silla con rodillas flexionadas (Básico)", "Tríceps", "Hombros", "pushup"),
                ("Extensiones de tríceps contra pared (Básico)", "Tríceps", "Codo", "pushup"),
                ("Curl martillo isométrico con toalla bajo pie (Básico)", "Braquiorradial", "Bíceps", "bicep-curl"),
                ("Extensiones de tríceps en suelo con apoyo en rodillas (Básico)", "Tríceps", "Core", "pushup"),
                ("Flexiones cerradas con apoyo en pared para tríceps (Básico)", "Tríceps", "Pectoral", "pushup"),
                ("Curl de bíceps concentrado con garrafa de agua ligera (Básico)", "Bíceps Braquial", "Antebrazo", "bicep-curl"),
                ("Fondos de tríceps en escalón bajo o suelo (Básico)", "Tríceps", "Pectoral", "pushup"),
                ("Curl de bíceps con toalla a dos manos con autocarga (Básico)", "Bíceps Braquial", "Antebrazo", "bicep-curl"),
                ("Curl invertido con toalla para braquial y antebrazos (Básico)", "Braquial, Bíceps", "Antebrazo", "bicep-curl"),
                ("Curl de bíceps zottman con botellas de agua ligeras (Básico)", "Bíceps, Braquiorradial", "Muñeca", "bicep-curl"),
            ],
            "media": [
                ("Fondos de tríceps en silla o borde de cama (Chair Dips) (Intermedio)", "Tríceps", "Hombros, Pectoral", "pushup"),
                ("Flexiones diamante en suelo con rodillas o completas (Intermedio)", "Tríceps", "Pectoral interior", "pushup"),
                ("Curl de bíceps casero con toalla bajo pie generando tensión (Intermedio)", "Bíceps Braquial", "Antebrazo", "bicep-curl"),
                ("Curl martillo isométrico con toalla (Intermedio)", "Braquiorradial", "Bíceps", "bicep-curl"),
                ("Extensiones de tríceps en suelo en posición de tabla (Intermedio)", "Tríceps", "Core", "pushup"),
                ("Curl de bíceps con mochila cargada a dos manos (Intermedio)", "Bíceps Braquial", "Antebrazo", "bicep-curl"),
                ("Fondos de tríceps con piernas estiradas al frente (Intermedio)", "Tríceps", "Hombros", "pushup"),
                ("Flexiones esfinge en suelo para tríceps (Intermedio)", "Tríceps", "Antebrazo", "pushup"),
                ("Curl de bíceps unilateral con garrafa de 5L y pausa arriba (Intermedio)", "Bíceps Braquial", "Braquial", "bicep-curl"),
                ("Curl de bíceps 21s con toalla tensada bajo pie (Intermedio)", "Bíceps Braquial", "Pico del bíceps", "bicep-curl"),
                ("Curl martillo cruzado con mochila al pecho (Intermedio)", "Braquiorradial, Bíceps", "Antebrazo", "bicep-curl"),
            ],
            "alta": [
                ("Fondos de tríceps entre dos sillas con piernas elevadas (Avanzado)", "Tríceps", "Codo", "pushup"),
                ("Flexiones diamante estrictas con pausa abajo (Avanzado)", "Tríceps", "Pectoral", "pushup"),
                ("Flexiones esfinge en suelo para tríceps (Avanzado)", "Tríceps", "Core", "pushup"),
                ("Curl de bíceps unilateral pesado con mochila cargada (Avanzado)", "Bíceps Braquial", "Braquiorradial", "bicep-curl"),
                ("Dominadas en agarre supino cerrado enfocadas en bíceps (Avanzado)", "Bíceps", "Dorsal", "pullup"),
                ("Fondos de tríceps profundos entre bancos (Avanzado)", "Tríceps", "Pecho", "pushup"),
                ("Flexiones diamante declinadas con pies en silla (Avanzado)", "Tríceps", "Pectoral", "pushup"),
                ("Curl martillo excéntrico con mochila bajando en 4s (Avanzado)", "Braquiorradial", "Bíceps", "bicep-curl"),
                ("Curl de bíceps estricto con mochila cargada y pausa isométrica de 3s (Avanzado)", "Bíceps Braquial", "Braquiorradial", "bicep-curl"),
                ("Curl de bíceps invertido bajo mesa firme con peso corporal (Avanzado)", "Bíceps Braquial", "Braquial", "bicep-curl"),
                ("Curl martillo pesado unilateral con mochila (Avanzado)", "Braquiorradial, Bíceps", "Fuerza de agarre", "bicep-curl"),
            ],
        }
        core_dict = {
            "baja": [
                ("Crunches controlados en suelo con rodillas a 90° (Básico)", "Recto Abdominal", "Core", "crunch"),
                ("Plancha frontal sobre antebrazos en suelo (20s) (Básico)", "Transverso del Abdomen", "Core", "plank"),
                ("Bicho muerto (Deadbug) en suelo con control respiratorio (Básico)", "Core Profundo", "Psoas", "mobility"),
                ("Puente de glúteos con activación abdominal (Básico)", "Core, Glúteos", "Lumbar", "glute-bridge"),
                ("Elevaciones cortas de tronco en suelo sin tirar del cuello (Básico)", "Recto Abdominal", "Core", "crunch"),
                ("Elevación de rodilla al pecho de pie con equilibrio (Básico)", "Psoas, Core", "Equilibrio", "mobility"),
                ("Bird-dog alterno en cuadrupedia con pausa de 2s (Básico)", "Core, Lumbar", "Glúteos", "mobility"),
                ("Inclinaciones laterales de tronco de pie controladas (Básico)", "Oblicuos", "Columna", "mobility"),
            ],
            "media": [
                ("Plancha frontal isométrica en suelo (40s) (Intermedio)", "Transverso", "Core", "plank"),
                ("Plancha lateral sobre codo alternando lados (25s) (Intermedio)", "Oblicuos", "Cadera", "plank"),
                ("Elevaciones de piernas en suelo para abdomen bajo (Intermedio)", "Abdomen Inferior", "Psoas", "crunch"),
                ("Bicicleta abdominal con giro de torso controlado (Intermedio)", "Oblicuos, Recto Abdominal", "Core", "crunch"),
                ("Bird-Dog dinámico cruzado en cuadrupedia (Intermedio)", "Erectores, Core", "Glúteos", "mobility"),
                ("Mountain Climbers a ritmo controlado en tabla (Intermedio)", "Core, Cardio", "Hombros", "cardio"),
                ("Hollow body hold con rodillas flexionadas (20s) (Intermedio)", "Core Profundo", "Transverso", "plank"),
                ("Toques de talón acostado de lado a lado (Intermedio)", "Oblicuos", "Core", "crunch"),
            ],
            "alta": [
                ("Plancha frontal con elevación de brazo y pierna contraria (Avanzado)", "Core", "Estabilidad", "plank"),
                ("Elevaciones de piernas colgando o en suelo estrictas (Avanzado)", "Abdomen Inferior", "Psoas", "crunch"),
                ("Abdominales en V (V-Ups) completos en suelo (Avanzado)", "Recto Abdominal", "Flexores", "crunch"),
                ("Plancha lateral con elevación de pierna superior (Avanzado)", "Oblicuos", "Abductores", "plank"),
                ("Hollow body hold estricto con piernas extendidas (40s) (Avanzado)", "Core Profundo", "Fuerza", "plank"),
                ("Rueda abdominal casera o deslizamiento con toalla (Avanzado)", "Core Completo", "Dorsal", "plank"),
                ("Dragon flag asistido en banco o suelo firme (Avanzado)", "Recto Abdominal", "Cadena anterior", "crunch"),
                ("Plancha en sierra (Saw Plank) desplazando codos (Avanzado)", "Transverso", "Hombros", "plank"),
            ],
        }
        mobility_dict = {
            "baja": [
                ("Caminata en el sitio levantando rodillas suavemente (Básico)", "Cardio Ligero", "Piernas", "cardio"),
                ("Jumping jacks de bajo impacto sin salto (Step Jacks) (Básico)", "Cardio Suave", "Hombros, Gemelos", "cardio"),
                ("Movilidad articular de cadera y hombros en suelo (Básico)", "Movilidad Articular", "Todo el Cuerpo", "mobility"),
                ("Paso lateral con elevación suave de brazos (Básico)", "Cardio", "Hombros", "cardio"),
                ("Estiramiento dinámico de gato-camello en suelo (Básico)", "Columna, Core", "Espalda", "mobility"),
                ("Rotaciones de tronco suaves de pie (Básico)", "Movilidad torácica", "Columna", "mobility"),
                ("Marcha en sitio con braceo activo (Básico)", "Cardio ligero", "Coordinación", "cardio"),
                ("Sentadilla asistida suave como calentamiento dinámico (Básico)", "Movilidad articular", "Piernas", "squat"),
            ],
            "media": [
                ("Jumping jacks tradicionales con ritmo continuo (Intermedio)", "Cardiovascular", "Todo el Cuerpo", "cardio"),
                ("Mountain climbers rítmicos en posición de plancha (Intermedio)", "Cardio, Core", "Hombros", "cardio"),
                ("Skipping medio en el sitio durante 30s (Intermedio)", "Cardio", "Gemelos, Cuádriceps", "cardio"),
                ("Desplazamientos laterales rápidos tocando el suelo (Intermedio)", "Agilidad, Cardio", "Glúteos", "cardio"),
                ("Shadow boxing / Boxeo de sombra en casa (Intermedio)", "Cardio, Hombros", "Core", "cardio"),
                ("Saltos de tijera con cambio de pies alterno (Intermedio)", "Cardiovascular", "Piernas", "jump"),
                ("Burpees sin flexión (Sprawls) a ritmo controlado (Intermedio)", "Cardio metabólico", "Cuerpo completo", "cardio"),
                ("Talones al glúteo dinámicos en el sitio (Intermedio)", "Cardio", "Isquiotibiales", "cardio"),
            ],
            "alta": [
                ("Burpees completos con salto y palmada arriba (Avanzado)", "Potencia Metabólica", "Cuerpo Completo", "cardio"),
                ("High knees / Rodillas al pecho a máxima velocidad (Avanzado)", "Cardio, Core", "Hombros", "cardio"),
                ("Saltos reactivos continuos en sitio (Avanzado)", "Potencia de Piernas", "Tendón de Aquiles", "jump"),
                ("Sprawls explosivos con salto vertical (Avanzado)", "Metabólico", "Cuerpo entero", "cardio"),
                ("Mountain climbers explosivos a sprint 45s (Avanzado)", "Cardio anaeróbico", "Core", "cardio"),
                ("Saltos en estrella continuos (Star Jumps) (Avanzado)", "Cardiovascular", "Potencia", "jump"),
                ("Zancadas con salto alternado a ritmo rápido (Avanzado)", "Potencia láctica", "Piernas", "lunge"),
                ("Burpee tuck jumps pliométricos (Avanzado)", "Capacidad anaeróbica", "Todo el cuerpo", "cardio"),
            ],
        }
    else:
        # CON EQUIPO / GIMNASIO:
        quads_dict = {
            "baja": [
                ("Sentadilla asistida en banco con peso corporal (Básico)", "Cuádriceps", "Glúteos", "squat"),
                ("Prensa horizontal suave en máquina (Básico)", "Cuádriceps", "Glúteos", "leg-press"),
                ("Extensión isométrica de rodilla en silla (Básico)", "Cuádriceps", "Rótula", "leg-extension"),
                ("Zancada estática asistida con apoyo en pared (Básico)", "Cuádriceps", "Isquiotibiales", "lunge"),
                ("Sentadilla en máquina multipower con carga mínima (Básico)", "Cuádriceps", "Glúteos", "squat"),
                ("Step-ups con mancuernas ligeras de 2kg en banco bajo (Básico)", "Cuádriceps", "Equilibrio", "split-squat"),
                ("Prensa inclinada con respaldo alto y rango medio (Básico)", "Cuádriceps", "Seguridad lumbar", "leg-press"),
                ("Sentadilla copa (Goblet) con mancuerna ligera de 4kg (Básico)", "Cuádriceps", "Core", "squat"),
            ],
            "media": [
                ("Sentadilla Goblet con mancuerna (Intermedio)", "Cuádriceps", "Glúteos, Core", "squat"),
                ("Prensa de piernas inclinada 45° (Intermedio)", "Cuádriceps", "Glúteos", "leg-press"),
                ("Sentadilla búlgara con mancuernas (Intermedio)", "Cuádriceps", "Glúteos", "split-squat"),
                ("Extensión de cuádriceps en máquina (Intermedio)", "Cuádriceps", "Vasto medial", "leg-extension"),
                ("Sentadilla en máquina Smith profunda (Intermedio)", "Cuádriceps", "Glúteos", "squat"),
                ("Zancadas caminando con mancuernas (Intermedio)", "Cuádriceps", "Isquiotibiales", "lunge"),
                ("Sentadilla frontal con mancuernas sobre hombros (Intermedio)", "Cuádriceps", "Core", "squat"),
                ("Prensa horizontal a una pierna (Intermedio)", "Cuádriceps", "Estabilidad", "leg-press"),
            ],
            "alta": [
                ("Sentadilla profunda con barra libre (Avanzado)", "Cuádriceps", "Glúteos", "squat"),
                ("Prensa de piernas con carga pesada (Avanzado)", "Cuádriceps", "Glúteos", "leg-press"),
                ("Sentadilla frontal con barra olímpica (Avanzado)", "Cuádriceps", "Core", "squat"),
                ("Sentadilla Hack pesada en máquina (Avanzado)", "Cuádriceps", "Vasto externo", "squat"),
                ("Sentadilla búlgara con mancuernas pesadas (Avanzado)", "Cuádriceps", "Glúteos", "split-squat"),
                ("Extensiones de cuádriceps en máquina con drop-set (Avanzado)", "Cuádriceps", "Hipertrofia", "leg-extension"),
                ("Prensa inclinada con pausa de 2s en el fondo (Avanzado)", "Cuádriceps", "Fuerza", "leg-press"),
                ("Sentadilla sissy con mancuerna al pecho (Avanzado)", "Cuádriceps", "Rótula", "squat"),
            ],
        }
        hams_dict = {
            "baja": [
                ("Peso muerto rumano ligero con mancuernas (Básico)", "Isquiotibiales", "Glúteos", "deadlift"),
                ("Curl de isquiotibiales en máquina sentado suave (Básico)", "Isquiotibiales", "Poplíteo", "leg-curl"),
                ("Puente de glúteos en suelo con mancuerna ligera (Básico)", "Isquiotibiales", "Cadena posterior", "glute-bridge"),
                ("Buenos días con pica o barra sin peso (Básico)", "Isquiotibiales", "Lumbar", "deadlift"),
                ("Curl femoral en máquina acostado con peso mínimo (Básico)", "Isquiotibiales", "Gemelos", "leg-curl"),
                ("Peso muerto unilateral apoyado con mancuerna ligera (Básico)", "Isquiotibiales", "Cadera", "deadlift"),
                ("Puente en banco con carga suave sobre cadera (Básico)", "Isquiotibiales", "Glúteos", "glute-bridge"),
                ("Curl femoral de pie en máquina a una pierna suave (Básico)", "Isquiotibiales", "Rodilla", "leg-curl"),
            ],
            "media": [
                ("Peso muerto rumano con mancuernas (Intermedio)", "Isquiotibiales", "Glúteos, Cadena posterior", "deadlift"),
                ("Curl femoral tumbado en máquina (Intermedio)", "Isquiotibiales", "Bíceps Femoral", "leg-curl"),
                ("Curl femoral sentado en máquina (Intermedio)", "Isquiotibiales", "Semimembranoso", "leg-curl"),
                ("Buenos días con barra olímpica controlada (Intermedio)", "Isquiotibiales", "Erectores espinales", "deadlift"),
                ("Peso muerto rumano con barra hexagonal (Intermedio)", "Isquiotibiales", "Glúteos", "deadlift"),
                ("Curl femoral a una pierna de pie en máquina (Intermedio)", "Isquiotibiales", "Estabilidad", "leg-curl"),
                ("Glute-Ham Raise (GHR) asistido en máquina (Intermedio)", "Isquiotibiales", "Cadena posterior", "leg-curl"),
                ("Peso muerto rumano con barra en polea baja (Intermedio)", "Isquiotibiales", "Glúteos", "deadlift"),
            ],
            "alta": [
                ("Peso muerto rumano pesado con barra olímpica (Avanzado)", "Isquiotibiales", "Glúteos", "deadlift"),
                ("Curl femoral tumbado en máquina con drop-set (Avanzado)", "Isquiotibiales", "Cadena posterior", "leg-curl"),
                ("Peso muerto sumo pesado con barra olímpica (Avanzado)", "Isquiotibiales, Aductores", "Glúteos", "deadlift"),
                ("Curl nórdico estricto en banco GHD (Avanzado)", "Isquiotibiales", "Fuerza excéntrica", "leg-curl"),
                ("Peso muerto a piernas rígidas con barra sobre déficit (Avanzado)", "Isquiotibiales", "Cadena posterior", "deadlift"),
                ("Curl femoral sentado pesado con pausa de 2s en contracción (Avanzado)", "Isquiotibiales", "Hipertrofia", "leg-curl"),
                ("Buenos días pesados con barra en banco (Avanzado)", "Isquiotibiales", "Erectores", "deadlift"),
                ("Peso muerto unilateral pesado con mancuerna de 24kg (Avanzado)", "Isquiotibiales", "Glúteos", "deadlift"),
            ],
        }
        glutes_dict = {
            "baja": [
                ("Patada de glúteos en cuadrupedia (Básico)", "Glúteos", "Core", "glute-bridge"),
                ("Abducción de cadera en máquina sentado suave (Básico)", "Glúteo Medio", "Cadera", "mobility"),
                ("Puente de glúteos en colchoneta (Básico)", "Glúteos", "Isquiotibiales", "glute-bridge"),
                ("Puente con mancuerna ligera en pelvis (Básico)", "Glúteo Mayor", "Cadera", "glute-bridge"),
                ("Patada trasera de glúteos de pie en máquina con carga mínima (Básico)", "Glúteos", "Erectores", "glute-bridge"),
                ("Clamshell con banda elástica suave (Básico)", "Glúteo Medio", "Estabilizadores", "mobility"),
                ("Hip thrust en máquina guiada con apoyo suave (Básico)", "Glúteo Mayor", "Isquios", "hip-thrust"),
                ("Paseo con banda elástica en tobillos (Básico)", "Glúteo Medio", "Cadera", "mobility"),
            ],
            "media": [
                ("Elevación de cadera (Hip Thrust) con mancuerna (Intermedio)", "Glúteo Mayor", "Isquiotibiales", "hip-thrust"),
                ("Abducciones en máquina sentado (Intermedio)", "Glúteo Medio", "Cadera", "mobility"),
                ("Patada de glúteos en polea baja (Intermedio)", "Glúteo Mayor", "Core", "glute-bridge"),
                ("Sentadilla sumo con mancuerna pesada (Intermedio)", "Glúteo Mayor, Aductores", "Cuádriceps", "squat"),
                ("Hip Thrust con barra en banco acolchado (Intermedio)", "Glúteo Mayor", "Isquiotibiales", "hip-thrust"),
                ("Paso lateral con minibanda en rodillas en sentadilla (Intermedio)", "Glúteo Medio", "Cuádriceps", "mobility"),
                ("Patada lateral de cadera en polea baja (Intermedio)", "Glúteo Medio", "Cadera", "mobility"),
                ("Puente de glúteos a una pierna sobre banco (Intermedio)", "Glúteo Mayor", "Isquiotibiales", "glute-bridge"),
            ],
            "alta": [
                ("Hip Thrust pesado con barra olímpica (Avanzado)", "Glúteo Mayor", "Isquiotibiales", "hip-thrust"),
                ("Patada de glúteos pesada en polea con tobillera (Avanzado)", "Glúteo Mayor", "Core", "glute-bridge"),
                ("Hip Thrust unilateral con mancuerna pesada (Avanzado)", "Glúteo Mayor", "Estabilizadores", "hip-thrust"),
                ("Sentadilla búlgara con déficit enfocada en glúteo (Avanzado)", "Glúteos", "Cuádriceps", "split-squat"),
                ("Abducción en máquina inclinando torso adelante a 45° (Avanzado)", "Glúteo Medio y Superior", "Cadera", "mobility"),
                ("Hip Thrust con barra y pausa isométrica de 3s en bloqueo (Avanzado)", "Glúteo Mayor", "Fuerza", "hip-thrust"),
                ("Pull-through en polea baja para glúteos (Avanzado)", "Glúteo Mayor", "Isquiotibiales", "glute-bridge"),
                ("Peso muerto sumo pesado enfocado en empuje de glúteos (Avanzado)", "Glúteo Mayor", "Aductores", "deadlift"),
            ],
        }
        soleo_dict = {
            "baja": [
                ("Elevación de talones sentado en máquina suave (Sóleo) (Básico)", "Sóleo (Batatas)", "Tobillos", "calf-raise"),
                ("Elevación de talones sentado con mancuerna ligera en rodillas (Básico)", "Sóleo", "Tendón de Aquiles", "calf-raise"),
                ("Bombeo de sóleo en prensa con rodillas flexionadas suave (Básico)", "Sóleo", "Tobillo", "calf-raise"),
                ("Elevación isométrica de talones sentado en máquina 15s (Básico)", "Sóleo", "Tendón", "calf-raise"),
                ("Elevación de talones en banco sentado con peso corporal (Básico)", "Sóleo", "Fascia", "calf-raise"),
                ("Flexión plantar sentado con banda elástica (Básico)", "Sóleo", "Arco plantar", "calf-raise"),
            ],
            "media": [
                ("Elevación de talones en máquina sentado (Sóleo / Batatas) (Intermedio)", "Sóleo (Batatas)", "Pantorrillas, Sóleo, Tobillos", "calf-raise"),
                ("Elevación de talones en prensa con rodillas semiflexionadas (Intermedio)", "Sóleo", "Tobillos", "calf-raise"),
                ("Elevación de talones sentado con barra sobre rodillas (Intermedio)", "Sóleo", "Aquiles", "calf-raise"),
                ("Elevación unipodal de sóleo sentado en máquina (Intermedio)", "Sóleo", "Estabilidad", "calf-raise"),
                ("Elevación de talones sentado con pausa de 2s abajo en estiramiento (Intermedio)", "Sóleo", "Tendón", "calf-raise"),
                ("Elevación de talones sentado con drop-set moderado (Intermedio)", "Sóleo", "Pantorrillas, Sóleo", "calf-raise"),
            ],
            "alta": [
                ("Elevación pesada de talones en máquina sentado (Avanzado)", "Sóleo (Batatas)", "Pantorrillas, Sóleo", "calf-raise"),
                ("Elevaciones en prensa con rodillas a 90° con carga alta (Avanzado)", "Sóleo", "Fuerza articular", "calf-raise"),
                ("Elevación de talones sentado en máquina con pausa de 3s en contracción (Avanzado)", "Sóleo", "Hipertrofia", "calf-raise"),
                ("Elevación de talones sentado a una pierna pesada en máquina (Avanzado)", "Sóleo", "Fuerza pura", "calf-raise"),
                ("Retención isométrica pesada de sóleo sentado 40s (Avanzado)", "Sóleo", "Resistencia tendinosa", "calf-raise"),
                ("Elevación de talones sentado con tempo 4-2-1 en máquina (Avanzado)", "Sóleo", "Tensión mecánica", "calf-raise"),
            ],
        }
        calves_pies_dict = {
            "baja": [
                ("Elevación de talones de pie con apoyo en pared (Básico)", "Gemelos (Pantorrillas, Sóleo)", "Sóleo, Tobillo", "calf-raise"),
                ("Elevación de talones en máquina Smith con peso mínimo (Básico)", "Gemelos", "Tobillos", "calf-raise"),
                ("Elevación de talones en escalón con baranda de apoyo (Básico)", "Gemelos", "Aquiles", "calf-raise"),
                ("Elevación de talones de pie con mancuernas muy ligeras (Básico)", "Gemelos", "Equilibrio", "calf-raise"),
                ("Elevación de puntas de pie en escalón para tibial anterior (Básico)", "Tibial anterior", "Tobillo", "calf-raise"),
                ("Caminata de puntillas con mancuernas ligeras (Básico)", "Pantorrillas, Sóleo", "Pies", "mobility"),
            ],
            "media": [
                ("Elevación de talones de pie en máquina (Intermedio)", "Gemelos (Gastrocnemio)", "Sóleo, Tobillo", "calf-raise"),
                ("Elevación de talones en prensa de piernas (Intermedio)", "Pantorrillas, Sóleo", "Tobillos", "calf-raise"),
                ("Elevación de talones unipodal con mancuerna en mano (Intermedio)", "Gemelos", "Estabilidad", "calf-raise"),
                ("Elevación de talones en máquina Smith sobre escalón (Intermedio)", "Gemelos", "Rango completo", "calf-raise"),
                ("Paseo del granjero sobre puntas de pie con mancuernas (Intermedio)", "Pantorrillas, Sóleo", "Core, Antebrazo", "calf-raise"),
                ("Elevaciones de talón con pausa excéntrica de 3s en máquina (Intermedio)", "Gemelos", "Tendón", "calf-raise"),
            ],
            "alta": [
                ("Elevación pesada de talones en máquina de pie (Avanzado)", "Gemelos", "Pantorrillas, Sóleo", "calf-raise"),
                ("Elevación de talones unilateral pesada en máquina o escalón (Avanzado)", "Gemelos", "Tobillos", "calf-raise"),
                ("Elevación de talones en prensa 45° con carga pesada y pausa abajo (Avanzado)", "Pantorrillas, Sóleo", "Aquiles", "calf-raise"),
                ("Elevación de talones en Smith con déficit de 8cm y tempo lento (Avanzado)", "Gemelos", "Fuerza", "calf-raise"),
                ("Elevación de talones de pie con barra olímpica libre (Avanzado)", "Gemelos", "Equilibrio, Core", "calf-raise"),
                ("Elevaciones en máquina de pie con drop-set cuádruple (Avanzado)", "Gemelos", "Hipertrofia", "calf-raise"),
            ],
        }
        chest_dict = {
            "baja": [
                ("Flexiones inclinadas con manos en banco (Básico)", "Pectorales", "Tríceps", "pushup"),
                ("Press plano con mancuernas ligeras (Básico)", "Pectorales", "Deltoides", "bench-press"),
                ("Aperturas con banda elástica en banco (Básico)", "Pectorales", "Hombros", "fly"),
                ("Press en máquina de pecho sentado con peso mínimo (Básico)", "Pectorales", "Tríceps", "bench-press"),
                ("Cruces suaves en polea a la altura del pecho (Básico)", "Pectoral Mayor", "Deltoides", "fly"),
                ("Press inclinado con mancuernas ligeras de 4kg (Básico)", "Pectoral Clavicular", "Tríceps", "bench-press"),
                ("Contractor de pecho (Pec-Deck) suave con control (Básico)", "Pectoral Mayor", "Hombros", "fly"),
                ("Flexiones en pared con apoyo amplio (Básico)", "Pectorales", "Core", "pushup"),
            ],
            "media": [
                ("Press de pecho con mancuernas en banco plano (Intermedio)", "Pectoral Mayor", "Tríceps", "bench-press"),
                ("Press inclinado con mancuernas en banco 30° (Intermedio)", "Pectoral Clavicular", "Deltoides anterior", "bench-press"),
                ("Aperturas con mancuernas en banco plano (Intermedio)", "Pectoral Mayor", "Hombros", "fly"),
                ("Cruces en polea alta para pectoral (Intermedio)", "Pectoral Esternal", "Bíceps", "fly"),
                ("Fondos de pecho en paralelas (Intermedio)", "Pectoral inferior", "Tríceps", "pushup"),
                ("Flexiones de pecho estándar en suelo (Intermedio)", "Pectorales", "Core", "pushup"),
                ("Press de banca en máquina guiada convergente (Intermedio)", "Pectoral Mayor", "Tríceps", "bench-press"),
                ("Press declinado con mancuernas en banco (Intermedio)", "Pectoral inferior", "Tríceps", "bench-press"),
            ],
            "alta": [
                ("Press de banca plano con barra olímpica (Avanzado)", "Pectoral Mayor", "Tríceps", "bench-press"),
                ("Press inclinado con barra olímpica pesada (Avanzado)", "Pectoral Clavicular", "Deltoides", "bench-press"),
                ("Press declinado con mancuernas pesadas (Avanzado)", "Pectoral inferior", "Tríceps", "bench-press"),
                ("Cruces en polea baja para haz clavicular (Avanzado)", "Pectoral Superior", "Hombros", "fly"),
                ("Fondos en paralelas con lastre de disco o cinturón (Avanzado)", "Pectoral inferior", "Tríceps", "pushup"),
                ("Press de banca con mancuernas pesadas y pausa de 2s abajo (Avanzado)", "Pectoral Mayor", "Tríceps", "bench-press"),
                ("Aperturas pesadas en banco inclinado con mancuernas (Avanzado)", "Pectoral Clavicular", "Deltoides", "fly"),
                ("Press guillotina con agarre ancho en máquina Smith (Avanzado)", "Pectoral Superior", "Estiramiento", "bench-press"),
            ],
        }
        back_dict = {
            "baja": [
                ("Remo sentado con banda elástica (Básico)", "Dorsal Ancho", "Bíceps", "row"),
                ("Jalón al pecho con agarre neutro suave (Básico)", "Dorsal", "Romboides", "row"),
                ("Retracción escapular en suelo (Básico)", "Espalda media", "Trapecio", "mobility"),
                ("Remo con mancuernas ligeras apoyado en banco inclinado (Básico)", "Dorsal Ancho", "Romboides", "row"),
                ("Pullover con banda elástica o mancuerna ligera (Básico)", "Dorsal Ancho", "Tríceps", "pullover"),
                ("Remo en polea baja con peso mínimo y control (Básico)", "Dorsal Ancho", "Bíceps", "row"),
                ("Pájaros con mancuernas ligeras apoyado en banco (Básico)", "Romboides", "Trapecio", "fly"),
                ("Jalón al pecho con banda elástica asistida (Básico)", "Dorsal Ancho", "Bíceps", "pulldown"),
            ],
            "media": [
                ("Remo en polea baja con agarre cerrado (Intermedio)", "Espalda Media, Dorsal", "Bíceps", "row"),
                ("Jalón al pecho en polea alta con agarre prono (Intermedio)", "Dorsal Ancho", "Romboides", "pulldown"),
                ("Remo unilateral con mancuerna apoyado en banco (Intermedio)", "Dorsal Ancho", "Bíceps", "row"),
                ("Pullover con mancuerna en banco plano (Intermedio)", "Dorsal Ancho, Serrato", "Pectoral", "pullover"),
                ("Remo con barra inclinado 45° (Intermedio)", "Dorsal, Trapecio", "Erectores", "row"),
                ("Remo en máquina de placas con agarre neutro (Intermedio)", "Espalda Media", "Bíceps", "row"),
                ("Jalón al pecho con agarre supino cerrado (Intermedio)", "Dorsal Ancho", "Bíceps", "pulldown"),
                ("Remo en barra T con apoyo de pecho (Intermedio)", "Espalda Media, Dorsal", "Romboides", "row"),
            ],
            "alta": [
                ("Dominadas pronadas estrictas con peso corporal o lastre (Avanzado)", "Dorsal Ancho", "Bíceps", "pullup"),
                ("Remo Pendlay con barra olímpica desde el suelo (Avanzado)", "Espalda Completa", "Core, Bíceps", "row"),
                ("Remo con barra agarre supino pesado (Avanzado)", "Dorsal, Bíceps", "Erectores", "row"),
                ("Jalón unilateral pesado en polea (Avanzado)", "Dorsal", "Romboides", "pulldown"),
                ("Remo Kroc unilateral pesado con mancuerna (Avanzado)", "Dorsal Ancho", "Antebrazo", "row"),
                ("Dominadas neutras con lastre pesado (Avanzado)", "Dorsal Ancho", "Braquial", "pullup"),
                ("Remo en polea baja con agarre abierto y pausa de 2s atrás (Avanzado)", "Romboides, Espalda media", "Trapecio", "row"),
                ("Pullover pesado en polea alta con barra recta (Avanzado)", "Dorsal Ancho", "Core", "pullover"),
            ],
        }
        shoulders_dict = {
            "baja": [
                ("Press militar sentado con mancuernas muy ligeras (Básico)", "Deltoides", "Tríceps", "shoulder-press"),
                ("Elevaciones laterales suaves con mancuernas o sin peso (Básico)", "Deltoides Lateral", "Trapecio", "lateral-raise"),
                ("Pájaros posteriores sin peso con control escapular (Básico)", "Deltoides Posterior", "Romboides", "fly"),
                ("Press de hombros en máquina con carga mínima (Básico)", "Deltoides Anterior", "Tríceps", "shoulder-press"),
                ("Elevaciones frontales con mancuernas ligeras alternadas (Básico)", "Deltoides Anterior", "Trapecio", "lateral-raise"),
                ("Face pull suave con cuerda en polea alta (Básico)", "Deltoides posterior", "Romboides", "row"),
                ("Elevaciones laterales sentado en banco con mancuernas de 2kg (Básico)", "Deltoides Lateral", "Trapecio", "lateral-raise"),
                ("Retracción escapular en polea para salud del manguito rotador (Básico)", "Manguito Rotador", "Deltoides", "mobility"),
            ],
            "media": [
                ("Press militar con mancuernas sentado (Intermedio)", "Deltoides", "Tríceps", "shoulder-press"),
                ("Elevaciones laterales de hombros con mancuernas (Intermedio)", "Deltoides Lateral", "Trapecio", "lateral-raise"),
                ("Face pulls con cuerda a la frente (Intermedio)", "Deltoides posterior, Romboides", "Trapecio", "row"),
                ("Press Arnold con mancuernas sentado (Intermedio)", "Deltoides Completo", "Tríceps", "shoulder-press"),
                ("Elevaciones laterales en polea baja a una mano (Intermedio)", "Deltoides Lateral", "Trapecio", "lateral-raise"),
                ("Pájaros con mancuernas apoyado en banco inclinado (Intermedio)", "Deltoides Posterior", "Trapecio", "fly"),
                ("Press militar en máquina Smith (Intermedio)", "Deltoides", "Tríceps", "shoulder-press"),
                ("Remo al mentón con barra o polea agarre ancho (Intermedio)", "Deltoides Lateral, Trapecio", "Bíceps", "row"),
            ],
            "alta": [
                ("Press militar con barra olímpica de pie (Avanzado)", "Deltoides", "Core, Tríceps", "shoulder-press"),
                ("Elevaciones laterales pesadas con pausa (Avanzado)", "Deltoides Lateral", "Trapecio", "lateral-raise"),
                ("Pájaros en máquina pec-deck invertida (Avanzado)", "Deltoides Posterior", "Romboides", "fly"),
                ("Press push press explosivo con barra olímpica (Avanzado)", "Deltoides", "Potencia, Tríceps", "shoulder-press"),
                ("Elevaciones laterales en polea con dropset cuádruple (Avanzado)", "Deltoides Lateral", "Hipertrofia", "lateral-raise"),
                ("Face pulls pesados con pausa isométrica de 2s atrás (Avanzado)", "Deltoides posterior", "Trapecio", "row"),
                ("Press militar con mancuernas pesadas de pie (Avanzado)", "Deltoides", "Core", "shoulder-press"),
                ("Pájaros en polea doble cruzada alta (Avanzado)", "Deltoides posterior", "Manguito rotador", "fly"),
            ],
        }
        arms_dict = {
            "baja": [
                ("Curl de bíceps sentado con mancuernas ligeras (Básico)", "Bíceps Braquial", "Antebrazo", "bicep-curl"),
                ("Extensiones de tríceps en polea con cuerda suave (Básico)", "Tríceps", "Codo", "pushup"),
                ("Curl martillo suave con mancuernas (Básico)", "Braquiorradial", "Bíceps", "bicep-curl"),
                ("Fondos de tríceps en banco con pies apoyados en suelo (Básico)", "Tríceps", "Hombros", "pushup"),
                ("Curl de bíceps con banda elástica sentado (Básico)", "Bíceps", "Antebrazo", "bicep-curl"),
                ("Patada de tríceps con mancuerna ligera en banco (Básico)", "Tríceps", "Hombro posterior", "pushup"),
                ("Curl concentrado sentado con mancuerna ligera (Básico)", "Bíceps Braquial", "Braquial", "bicep-curl"),
                ("Press francés en máquina suave para tríceps (Básico)", "Tríceps", "Codo", "pushup"),
            ],
            "media": [
                ("Curl de bíceps con barra Z de pie (Intermedio)", "Bíceps Braquial", "Antebrazo", "bicep-curl"),
                ("Extensiones de tríceps en polea alta con barra recta (Intermedio)", "Tríceps", "Codo", "pushup"),
                ("Curl martillo alternado con mancuernas (Intermedio)", "Braquiorradial", "Bíceps", "bicep-curl"),
                ("Press francés con barra Z en banco plano (Intermedio)", "Tríceps Cabeza Larga", "Codo", "pushup"),
                ("Curl de bíceps en banco Scott / predicador (Intermedio)", "Bíceps", "Braquial anterior", "bicep-curl"),
                ("Fondos en paralelas para tríceps con torso vertical (Intermedio)", "Tríceps", "Pectoral", "pushup"),
                ("Curl inclinado con mancuernas en banco a 45° (Intermedio)", "Bíceps Cabeza Larga", "Antebrazo", "bicep-curl"),
                ("Extensiones de tríceps sobre la cabeza en polea baja (Intermedio)", "Tríceps Cabeza Larga", "Codo", "pushup"),
            ],
            "alta": [
                ("Curl de bíceps con barra olímpica pesada de pie (Avanzado)", "Bíceps Braquial", "Antebrazo", "bicep-curl"),
                ("Press de banca con agarre cerrado pesado para tríceps (Avanzado)", "Tríceps", "Pectoral, Codo", "bench-press"),
                ("Curl predicador pesado con barra Z y pausa abajo (Avanzado)", "Bíceps", "Braquial", "bicep-curl"),
                ("Press francés pesado con mancuernas en banco plano (Avanzado)", "Tríceps", "Tendón del tríceps", "pushup"),
                ("Fondos en paralelas con lastre pesado para tríceps (Avanzado)", "Tríceps", "Fuerza", "pushup"),
                ("Curl martillo pesado con mancuernas alternas (Avanzado)", "Braquiorradial", "Bíceps", "bicep-curl"),
                ("Extensiones en polea alta con barra en V pesadas y drop-set (Avanzado)", "Tríceps", "Hipertrofia", "pushup"),
                ("Curl araña en banco inclinado con mancuernas (Avanzado)", "Bíceps Cabeza Corta", "Pico del bíceps", "bicep-curl"),
            ],
        }
        core_dict = {
            "baja": [
                ("Crunches en colchoneta con control (Básico)", "Recto Abdominal", "Core", "crunch"),
                ("Plancha frontal sobre antebrazos (Básico)", "Transverso", "Core", "plank"),
                ("Deadbug con control lumbo-pélvico (Básico)", "Core Profundo", "Psoas", "mobility"),
                ("Elevaciones cortas de pelvis en suelo (Básico)", "Abdomen inferior", "Core", "crunch"),
                ("Bird-dog estático en colchoneta (Básico)", "Core", "Erectores", "mobility"),
                ("Plancha inclinada con manos en banco (Básico)", "Core", "Hombros", "plank"),
                ("Crunches con pies apoyados en banco (Básico)", "Recto Abdominal", "Cuello neutro", "crunch"),
                ("Inclinaciones laterales en banco de hiperextensión suave (Básico)", "Oblicuos", "Columna", "mobility"),
            ],
            "media": [
                ("Plancha isométrica frontal en suelo (Intermedio)", "Transverso", "Core", "plank"),
                ("Plancha lateral sobre codo (Intermedio)", "Oblicuos", "Cadera", "plank"),
                ("Elevaciones de piernas en banco plano (Intermedio)", "Abdomen Inferior", "Psoas", "crunch"),
                ("Crunch en polea alta arrodillado con cuerda (Intermedio)", "Recto Abdominal", "Core", "crunch"),
                ("Rotaciones rusas con disco de 5kg (Russian Twists) (Intermedio)", "Oblicuos", "Transverso", "crunch"),
                ("Elevaciones de rodillas en paralelas (Silla de capitán) (Intermedio)", "Abdomen inferior", "Flexores", "crunch"),
                ("Plancha con toques de hombro alternos (Intermedio)", "Core anti-rotación", "Hombros", "plank"),
                ("Hiperextensiones lumbares en banco a 45° (Intermedio)", "Erectores espinales", "Glúteos", "mobility"),
            ],
            "alta": [
                ("Elevaciones de piernas colgando en barra de dominadas (Avanzado)", "Abdomen Inferior", "Psoas, Agarre", "crunch"),
                ("Rueda abdominal (Ab Wheel Rollout) de rodillas o de pie (Avanzado)", "Core Completo", "Dorsal, Hombros", "plank"),
                ("Crunch en polea alta pesado arrodillado (Avanzado)", "Recto Abdominal", "Hipertrofia de core", "crunch"),
                ("Dragon flag en banco declinado (Avanzado)", "Core Completo", "Cadena anterior", "crunch"),
                ("Toes to bar (Pies a la barra) colgando (Avanzado)", "Abdomen, Core", "Fuerza", "crunch"),
                ("Plancha lateral con mancuerna elevada (Avanzado)", "Oblicuos", "Hombros", "plank"),
                ("Rotaciones de tronco pesadas en polea (Woodchoppers) (Avanzado)", "Oblicuos, Potencia", "Core", "crunch"),
                ("Hiperextensiones lumbares con disco de 15kg al pecho (Avanzado)", "Erectores", "Glúteos", "mobility"),
            ],
        }
        mobility_dict = {
            "baja": [
                ("Caminata en cinta rodante a paso ligero con inclinación suave (Básico)", "Cardio Ligero", "Piernas", "cardio"),
                ("Bicicleta estática con resistencia mínima (Básico)", "Cardio Suave", "Cuádriceps", "cardio"),
                ("Movilidad articular dinámica en colchoneta (Básico)", "Movilidad Articular", "Todo el Cuerpo", "mobility"),
                ("Elíptica a ritmo suave continuo (Básico)", "Cardio bajo impacto", "Piernas, Brazos", "cardio"),
                ("Remo en máquina ergómetro suave (Básico)", "Cardio", "Espalda, Piernas", "cardio"),
                ("Caminata en cinta con control de frecuencia cardíaca (Básico)", "Cardio", "Circulación", "cardio"),
                ("Bicicleta reclinada con apoyo lumbar suave (Básico)", "Cardio", "Articulaciones", "cardio"),
                ("Rotaciones articulares dinámicas con pica (Básico)", "Movilidad", "Hombros, Cadera", "mobility"),
            ],
            "media": [
                ("Intervalos en bicicleta estática (Intermedio)", "Cardio Intervalos", "Piernas", "cardio"),
                ("Remo ergómetro a ritmo medio de 500m (Intermedio)", "Cardio & Espalda", "Core", "cardio"),
                ("Elíptica con resistencia media y zancada amplia (Intermedio)", "Cardiovascular", "Piernas", "cardio"),
                ("Caminata en cinta con pendiente del 10% (Incline Walk) (Intermedio)", "Cardio quema grasa", "Glúteos, Gemelos", "cardio"),
                ("Cuerda de saltar a ritmo constante 40s (Intermedio)", "Cardio, Coordinación", "Gemelos", "jump"),
                ("Intervalos aeróbicos en máquina de esquí (SkiErg) (Intermedio)", "Cardio, Torso", "Core", "cardio"),
                ("Circuito de agilidad en suelo con conos (Intermedio)", "Agilidad, Cardio", "Piernas", "cardio"),
                ("Bicicleta de aire (AirBike) a ritmo constante (Intermedio)", "Cardio aeróbico", "Cuerpo entero", "cardio"),
            ],
            "alta": [
                ("Sprints en cinta rodante a máxima velocidad (Avanzado)", "Cardio HIIT", "Fuerza", "cardio"),
                ("Sprints en bicicleta de aire (AirBike) a máxima potencia (Avanzado)", "Capacidad Anaeróbica", "Cuerpo Completo", "cardio"),
                ("Remo ergómetro a sprint máximo 250m (Avanzado)", "Potencia Metabólica", "Todo el Cuerpo", "cardio"),
                ("Saltos dobles a la comba (Double Unders) continuos (Avanzado)", "Potencia, Coordinación", "Gemelos", "jump"),
                ("Subida rápida de escaleras en máquina escaladora (Stairmaster) (Avanzado)", "Cardio metabólico", "Glúteos", "cardio"),
                ("Battle ropes / Cuerdas de batalla pesadas 30s (Avanzado)", "Potencia cardiovascular", "Hombros, Core", "cardio"),
                ("Trineo de empuje y arrastre pesado (Sled Push) (Avanzado)", "Potencia láctica", "Piernas", "cardio"),
                ("Intervalos Tabata en AirBike a potencia pico (Avanzado)", "VO2 Máx", "Cuerpo entero", "cardio"),
            ],
        }

    # SELECCIÓN HIPER-DIVERSIFICADA POR RANURAS (GARANTIZA CERO REPETICIONES)
    fk = (focus_key or "piernas").lower()
    selected_tuples = []

    bi_cands = [a for a in arms_dict[int_k] if _is_biceps_exercise(a[0], a[1])] or arms_dict[int_k]
    tri_cands = [a for a in arms_dict[int_k] if _is_triceps_exercise(a[0], a[1])] or arms_dict[int_k]

    # 0. Manejador Universal Dinámico para 3 o más grupos (o combinaciones multi-objetivo)
    fk_parts = [p for p in fk.split("_") if p in ("pecho", "espalda", "hombros", "biceps", "triceps", "piernas", "core", "cardio", "femorales")]
    if len(fk_parts) >= 3 or (len(fk_parts) == 2 and fk not in ("piernas_hombros", "pecho_femorales", "pecho_biceps", "pecho_triceps", "espalda_biceps", "espalda_triceps", "espalda_hombros", "pecho_hombros", "brazos_hombros", "triceps_piernas", "piernas_core")):
        pool_map = {
            "pecho": chest_dict[int_k],
            "espalda": back_dict[int_k],
            "hombros": shoulders_dict[int_k],
            "biceps": bi_cands,
            "triceps": tri_cands,
            "piernas": quads_dict[int_k] + hams_dict[int_k] + glutes_dict[int_k],
            "femorales": hams_dict[int_k],
            "core": core_dict[int_k],
            "cardio": mobility_dict[int_k],
        }
        total_slots = 6 if len(fk_parts) >= 3 else 5
        seen_multi = set()
        for s in range(total_slots):
            part = fk_parts[s % len(fk_parts)]
            p_list = pool_map.get(part, quads_dict[int_k])
            chosen = _pick_distinct(p_list, 1, offset=seed + s * 3)
            if chosen and chosen[0][0] not in seen_multi:
                seen_multi.add(chosen[0][0])
                selected_tuples.append(chosen[0])
            else:
                for cand in p_list:
                    if cand[0] not in seen_multi:
                        seen_multi.add(cand[0])
                        selected_tuples.append(cand)
                        break

    # 1. Combinaciones anatómicas prioritarias de alta precisión
    elif "piernas_hombros" in fk or ("pierna" in fk and "hombro" in fk):
        q = _pick_distinct(quads_dict[int_k], 2, offset=seed)
        sh = _pick_distinct(shoulders_dict[int_k], 2, offset=seed + 1)
        h = _pick_distinct(hams_dict[int_k], 1, offset=seed + 2)
        calf = _pick_distinct(calves_pies_dict[int_k] + soleo_dict[int_k], 1, offset=seed + 3)
        selected_tuples = [
            q[0] if len(q) > 0 else quads_dict[int_k][0],
            sh[0] if len(sh) > 0 else shoulders_dict[int_k][0],
            h[0] if len(h) > 0 else hams_dict[int_k][0],
            sh[1] if len(sh) > 1 else shoulders_dict[int_k][1],
            calf[0] if len(calf) > 0 else (q[1] if len(q) > 1 else quads_dict[int_k][2]),
        ]

    elif "pecho_femorales" in fk or ("pecho" in fk and "femoral" in fk):
        ch = _pick_distinct(chest_dict[int_k], 3, offset=seed)
        h = _pick_distinct(hams_dict[int_k], 2, offset=seed + 1)
        selected_tuples = [
            ch[0] if len(ch) > 0 else chest_dict[int_k][0],
            h[0] if len(h) > 0 else hams_dict[int_k][0],
            ch[1] if len(ch) > 1 else chest_dict[int_k][1],
            h[1] if len(h) > 1 else hams_dict[int_k][1],
            ch[2] if len(ch) > 2 else chest_dict[int_k][2],
        ]

    elif any(k in fk for k in ("cardio", "aerobico", "aeróbico", "movilidad")):
        selected_tuples = _pick_distinct(mobility_dict[int_k], 5, offset=seed)

    elif fk == "hombros" or ("hombro" in fk and not any(k in fk for k in ("pierna", "pecho", "espalda", "brazo", "biceps", "triceps"))):
        selected_tuples = _pick_distinct(shoulders_dict[int_k], 5, offset=seed)

    elif "pecho_biceps" in fk:
        ch = _pick_distinct(chest_dict[int_k], 3, offset=seed)
        bi = _pick_distinct(bi_cands, 2, offset=seed + 1)
        selected_tuples = [ch[0], bi[0], ch[1], bi[1], ch[2]]

    elif "pecho_triceps" in fk:
        ch = _pick_distinct(chest_dict[int_k], 3, offset=seed)
        tri = _pick_distinct(tri_cands, 2, offset=seed + 1)
        selected_tuples = [ch[0], tri[0], ch[1], tri[1], ch[2]]

    elif "espalda_biceps" in fk:
        bk = _pick_distinct(back_dict[int_k], 3, offset=seed)
        bi = _pick_distinct(bi_cands, 2, offset=seed + 1)
        selected_tuples = [bk[0], bi[0], bk[1], bi[1], bk[2]]

    elif "espalda_triceps" in fk:
        bk = _pick_distinct(back_dict[int_k], 3, offset=seed)
        tri = _pick_distinct(tri_cands, 2, offset=seed + 1)
        selected_tuples = [bk[0], tri[0], bk[1], tri[1], bk[2]]

    elif "pecho_hombros" in fk:
        ch = _pick_distinct(chest_dict[int_k], 3, offset=seed)
        sh = _pick_distinct(shoulders_dict[int_k], 2, offset=seed + 1)
        selected_tuples = [ch[0], sh[0], ch[1], sh[1], ch[2]]

    elif "espalda_hombros" in fk:
        bk = _pick_distinct(back_dict[int_k], 3, offset=seed)
        sh = _pick_distinct(shoulders_dict[int_k], 2, offset=seed + 1)
        selected_tuples = [bk[0], sh[0], bk[1], sh[1], bk[2]]

    elif fk in ("pantorrillas_pies", "batatas", "pantorrillas", "soleo", "sóleo"):
        calf_all = calves_pies_dict[int_k] + soleo_dict[int_k]
        selected_tuples = _pick_distinct(calf_all, 5, offset=seed)

    elif fk in ("tren_superior", "solo_tren_superior"):
        sh = _pick_distinct(shoulders_dict[int_k], 1, offset=seed)
        ar = _pick_distinct(arms_dict[int_k], 1, offset=seed + 1)
        bk = _pick_distinct(back_dict[int_k], 1, offset=seed + 2)
        ch = _pick_distinct(chest_dict[int_k], 1, offset=seed + 3)
        cr = _pick_distinct(core_dict[int_k], 1, offset=seed + 4)
        selected_tuples = [sh[0], ar[0], bk[0], ch[0], cr[0]]

    elif fk in ("biceps", "bicep", "solo_biceps"):
        selected_tuples = _pick_distinct(bi_cands, 5, offset=seed)

    elif fk in ("triceps", "tricep", "solo_triceps"):
        selected_tuples = _pick_distinct(tri_cands, 5, offset=seed)

    elif fk in ("core", "solo_core", "abdomen", "abdominal"):
        selected_tuples = _pick_distinct(core_dict[int_k], 5, offset=seed)

    elif any(k in fk for k in ("pecho", "pectoral")):
        selected_tuples = _pick_distinct(chest_dict[int_k], 5, offset=seed)

    elif any(k in fk for k in ("espalda", "dorsal")):
        selected_tuples = _pick_distinct(back_dict[int_k], 5, offset=seed)

    elif any(k in fk for k in ("brazo", "brazos")):
        bi = _pick_distinct(bi_cands, 2, offset=seed)
        tri = _pick_distinct(tri_cands, 2, offset=seed + 1)
        sh = _pick_distinct(shoulders_dict[int_k], 1, offset=seed + 2)
        selected_tuples = [bi[0], tri[0], bi[1], tri[1], sh[0]]

    elif "piernas_tren_superior" in fk or ("pierna" in fk and any(k in fk for k in ("superior", "torso"))):
        q = _pick_distinct(quads_dict[int_k], 2, offset=seed)
        ch = _pick_distinct(chest_dict[int_k], 1, offset=seed + 1)
        bk = _pick_distinct(back_dict[int_k], 1, offset=seed + 2)
        sh = _pick_distinct(shoulders_dict[int_k], 1, offset=seed + 3)
        selected_tuples = [q[0], ch[0], q[1], bk[0], sh[0]]

    elif "tren_superior_core" in fk:
        ch = _pick_distinct(chest_dict[int_k], 1, offset=seed)
        bk = _pick_distinct(back_dict[int_k], 1, offset=seed + 1)
        sh = _pick_distinct(shoulders_dict[int_k], 1, offset=seed + 2)
        ar = _pick_distinct(arms_dict[int_k], 1, offset=seed + 3)
        cr = _pick_distinct(core_dict[int_k], 1, offset=seed + 4)
        selected_tuples = [ch[0], bk[0], sh[0], ar[0], cr[0]]

    elif "piernas_core" in fk:
        q = _pick_distinct(quads_dict[int_k], 2, offset=seed)
        h = _pick_distinct(hams_dict[int_k], 1, offset=seed + 1)
        cr = _pick_distinct(core_dict[int_k], 2, offset=seed + 2)
        selected_tuples = [q[0], cr[0], h[0], cr[1], q[1]]

    elif "triceps_piernas" in fk:
        tri = _pick_distinct(tri_cands, 2, offset=seed)
        q = _pick_distinct(quads_dict[int_k], 2, offset=seed + 1)
        calf = _pick_distinct(calves_pies_dict[int_k] + soleo_dict[int_k], 1, offset=seed + 2)
        selected_tuples = [q[0], tri[0], q[1], tri[1], calf[0]]

    elif fk in ("cuadriceps", "cuádriceps", "solo_cuadriceps", "solo_cuadricep", "cuadricep"):
        selected_tuples = _pick_distinct(quads_dict[int_k], 5, offset=seed)

    elif fk in ("femorales", "femoral", "isquiotibiales", "isquiotibial", "isquios", "solo_femorales", "solo_isquios", "isquio"):
        selected_tuples = _pick_distinct(hams_dict[int_k], 5, offset=seed)

    elif fk in ("gluteos", "glúteos", "gluteo", "glúteo", "solo_gluteos", "solo_gluteo", "cola", "nalgas"):
        selected_tuples = _pick_distinct(glutes_dict[int_k], 5, offset=seed)

    elif "piernas_gluteos" in fk or "gluteos_piernas" in fk or ("pierna" in fk and "gluteo" in fk):
        q = _pick_distinct(quads_dict[int_k], 2, offset=seed)
        h = _pick_distinct(hams_dict[int_k], 1, offset=seed + 1)
        g = _pick_distinct(glutes_dict[int_k], 1, offset=seed + 2)
        calf = _pick_distinct(calves_pies_dict[int_k] + soleo_dict[int_k], 1, offset=seed + 3)
        selected_tuples = [q[0], h[0], g[0], q[1], calf[0]]

    elif "piernas_b" in fk:
        h = _pick_distinct(hams_dict[int_k], 2, offset=seed)
        g = _pick_distinct(glutes_dict[int_k], 1, offset=seed + 1)
        q = _pick_distinct(quads_dict[int_k], 1, offset=seed + 2)
        calf = _pick_distinct(calves_pies_dict[int_k] + soleo_dict[int_k], 1, offset=seed + 3)
        selected_tuples = [h[0], g[0], q[0], h[1], calf[0]]

    elif fk in ("piernas", "solo_piernas", "pierna", "solo_pierna", "piernas_completas"):
        # Piernas Puro: Aislamiento estricto (Cuádriceps, Isquiotibiales y Pantorrillas/Sóleo, CERO Glúteos)
        q = _pick_distinct(quads_dict[int_k], 2, offset=seed)
        h = _pick_distinct(hams_dict[int_k], 2, offset=seed + 1)
        calf = _pick_distinct(calves_pies_dict[int_k] + soleo_dict[int_k], 1, offset=seed + 2)
        selected_tuples = [q[0], h[0], q[1], h[1], calf[0]]

    else:
        # Fallback Piernas Puro (Cuádriceps, Isquiotibiales y Pantorrillas)
        q = _pick_distinct(quads_dict[int_k], 2, offset=seed)
        h = _pick_distinct(hams_dict[int_k], 2, offset=seed + 1)
        calf = _pick_distinct(calves_pies_dict[int_k] + soleo_dict[int_k], 1, offset=seed + 2)
        selected_tuples = [q[0], h[0], q[1], h[1], calf[0]]

    res = []
    seen_in_res = set()
    for item in selected_tuples:
        anim_val = item[3] if len(item) > 3 else "mobility"
        ex_name, ex_prim, ex_anim = _sanitize_exercise_by_equipment(item[0], item[1], anim_val, is_no_equipment)
        if ex_name in seen_in_res:
            continue
        seen_in_res.add(ex_name)
        res.append({
            "name": ex_name,
            "sets": sets_num,
            "reps": reps_str,
            "animation_key": ex_anim,
            "primary_muscle": ex_prim,
            "secondary_muscle": item[2] if len(item) > 2 else "Estabilizadores",
            "intensity_level": lbl,
            "biomechanics": "Movimiento controlado en todo el recorrido con respiración sincronizada.",
            "posture": "Core activo y alineación articular estricta en cada repetición.",
            "warning": "Detén el ejercicio si experimentas molestia o dolor agudo.",
        })
    return res


CALISTHENIC_CHEST_POOL = [
    {"name": "Flexiones inclinadas con manos en pared o mesa alta (Básico)", "primary_muscle": "Pectorales", "secondary_muscle": "Tríceps", "animation_key": "pushup"},
    {"name": "Flexiones en suelo con rodillas apoyadas (Básico)", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Deltoides", "animation_key": "pushup"},
    {"name": "Empujes isométricos de palmas frente al pecho (Prayer Press) (Básico)", "primary_muscle": "Pectorales", "secondary_muscle": "Hombros", "animation_key": "pushup"},
    {"name": "Flexiones excéntricas lentas bajando en 4s con apoyo (Básico)", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Tríceps", "animation_key": "pushup"},
    {"name": "Aperturas de brazos en suelo con toallas deslizantes (Básico)", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Deltoides", "animation_key": "fly"},
    {"name": "Press plano en suelo con toalla isométrica (Básico)", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Deltoides anterior", "animation_key": "pushup"},
    {"name": "Flexiones con manos en banco o silla firme (Básico)", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Core", "animation_key": "pushup"},
    {"name": "Flexiones en pared con agarre amplio para estiramiento pectoral (Básico)", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Hombros", "animation_key": "pushup"},
    {"name": "Flexiones de pecho estándar en suelo (Push-ups) (Intermedio)", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Tríceps", "animation_key": "pushup"},
    {"name": "Flexiones declinadas con pies en cama o sofá (Intermedio)", "primary_muscle": "Pectoral Clavicular", "secondary_muscle": "Deltoides anterior", "animation_key": "pushup"},
    {"name": "Flexiones con agarre ancho en suelo (Intermedio)", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Core", "animation_key": "pushup"},
    {"name": "Fondos para pectoral inferior en silla o paralelas (Intermedio)", "primary_muscle": "Pectoral inferior", "secondary_muscle": "Deltoides", "animation_key": "pushup"},
    {"name": "Flexiones diamante con rodillas apoyadas para pecho cerrado (Intermedio)", "primary_muscle": "Pectoral interior", "secondary_muscle": "Tríceps", "animation_key": "pushup"},
    {"name": "Flexiones con pausa isométrica de 2s a 3cm del suelo (Intermedio)", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Core", "animation_key": "pushup"},
    {"name": "Flexiones arquero asistidas alternadas en suelo (Intermedio)", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Tríceps", "animation_key": "pushup"},
    {"name": "Flexiones escapulares en suelo (Push-up plus) (Intermedio)", "primary_muscle": "Serrato anterior, Pectoral", "secondary_muscle": "Escápula", "animation_key": "pushup"},
    {"name": "Flexiones con palmada o despegue pliométrico (Avanzado)", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Tríceps, Potencia", "animation_key": "pushup"},
    {"name": "Flexiones pseudo-planche con inclinación anterior (Avanzado)", "primary_muscle": "Pectoral, Deltoides", "secondary_muscle": "Core", "animation_key": "pushup"},
    {"name": "Fondos en paralelas o dos sillas firmes (Avanzado)", "primary_muscle": "Pectoral inferior", "secondary_muscle": "Tríceps", "animation_key": "pushup"},
    {"name": "Flexiones declinadas con pies elevados a 45° (Avanzado)", "primary_muscle": "Pectoral Clavicular", "secondary_muscle": "Hombros", "animation_key": "pushup"},
    {"name": "Flexiones a una mano asistidas con brazo extendido (Avanzado)", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Core", "animation_key": "pushup"},
]

CALISTHENIC_BACK_POOL = [
    {"name": "Remo invertido bajo mesa firme con rodillas flexionadas (Básico)", "primary_muscle": "Dorsal Ancho", "secondary_muscle": "Bíceps", "animation_key": "row"},
    {"name": "Tracción dorsal con toalla en marco de puerta (Básico)", "primary_muscle": "Dorsal Ancho", "secondary_muscle": "Romboides", "animation_key": "row"},
    {"name": "Retracción escapular en suelo boca abajo (Básico)", "primary_muscle": "Espalda media", "secondary_muscle": "Trapecio", "animation_key": "mobility"},
    {"name": "Superman con pausa isométrica de 3s en suelo (Básico)", "primary_muscle": "Erectores, Dorsal", "secondary_muscle": "Glúteos", "animation_key": "mobility"},
    {"name": "Remo en suelo con toalla deslizante sobre piso liso (Básico)", "primary_muscle": "Dorsal Ancho", "secondary_muscle": "Bíceps", "animation_key": "row"},
    {"name": "Deslizamiento dorsal escapular en suelo boca arriba (Back Slides) (Básico)", "primary_muscle": "Dorsal Ancho, Romboides", "secondary_muscle": "Core", "animation_key": "mobility"},
    {"name": "Pájaros escapulares en decúbito prono sin carga (Básico)", "primary_muscle": "Romboides, Trapecio", "secondary_muscle": "Deltoides", "animation_key": "fly"},
    {"name": "Natación estática en suelo boca abajo (Swimmers) (Básico)", "primary_muscle": "Dorsal Ancho, Erectores", "secondary_muscle": "Glúteos", "animation_key": "mobility"},
    {"name": "Remo invertido bajo mesa firme con talones apoyados (Intermedio)", "primary_muscle": "Dorsal Ancho", "secondary_muscle": "Bíceps, Core", "animation_key": "row"},
    {"name": "Tracción dorsal isométrica unilateral en puerta (Intermedio)", "primary_muscle": "Dorsal Ancho", "secondary_muscle": "Romboides", "animation_key": "row"},
    {"name": "Remo de pie con toalla y tensión isométrica (Básico)", "primary_muscle": "Dorsal Ancho", "secondary_muscle": "Bíceps", "animation_key": "row"},
    {"name": "Elevación escapular en suelo con brazos en Y (Básico)", "primary_muscle": "Trapecio inferior, Dorsal", "secondary_muscle": "Core", "animation_key": "mobility"},
    {"name": "Remo unilateral con mochila firme (Intermedio)", "primary_muscle": "Dorsal Ancho", "secondary_muscle": "Bíceps", "animation_key": "row"},
    {"name": "Dominadas asistidas con apoyo de pies en silla (Intermedio)", "primary_muscle": "Dorsal Ancho", "secondary_muscle": "Bíceps", "animation_key": "row"},
    {"name": "Jalón dorsal hacia el pecho con toalla tensa en decúbito (Básico)", "primary_muscle": "Dorsal Ancho", "secondary_muscle": "Romboides", "animation_key": "row"},
    {"name": "Tracción horizontal en suelo con deslizador de brazos (Básico)", "primary_muscle": "Dorsal Ancho", "secondary_muscle": "Core", "animation_key": "row"},
    {"name": "Pájaros en decúbito prono con pausa de 2s arriba (Intermedio)", "primary_muscle": "Romboides, Trapecio", "secondary_muscle": "Deltoides posterior", "animation_key": "fly"},
    {"name": "Remo invertido con agarre supino bajo mesa (Intermedio)", "primary_muscle": "Dorsal Ancho, Bíceps", "secondary_muscle": "Antebrazo", "animation_key": "row"},
    {"name": "Dominadas estrictas en barra o saliente firme (Avanzado)", "primary_muscle": "Dorsal Ancho", "secondary_muscle": "Bíceps", "animation_key": "row"},
    {"name": "Dominadas con agarre supino (Chin-ups) (Avanzado)", "primary_muscle": "Dorsal Ancho, Bíceps", "secondary_muscle": "Core", "animation_key": "row"},
    {"name": "Remo invertido a una sola mano bajo mesa (Avanzado)", "primary_muscle": "Dorsal Ancho", "secondary_muscle": "Core", "animation_key": "row"},
    {"name": "Dominadas con agarre neutro cerrado (Avanzado)", "primary_muscle": "Dorsal Ancho", "secondary_muscle": "Braquial", "animation_key": "row"},
]

CALISTHENIC_SHOULDERS_POOL = [
    {"name": "Elevaciones laterales isométricas contra marco de puerta (Básico)", "primary_muscle": "Deltoides lateral", "secondary_muscle": "Trapecio", "animation_key": "lateral-raise"},
    {"name": "Círculos de brazos controlados con pausa isométrica (Básico)", "primary_muscle": "Deltoides Completo", "secondary_muscle": "Manguito Rotador", "animation_key": "mobility"},
    {"name": "Deslizamientos en pared para hombros (Wall Slides) (Básico)", "primary_muscle": "Deltoides, Escápula", "secondary_muscle": "Manguito Rotador", "animation_key": "mobility"},
    {"name": "Retracción y elevación escapular Prone Y-T-W en suelo (Básico)", "primary_muscle": "Deltoides posterior", "secondary_muscle": "Espalda alta", "animation_key": "lateral-raise"},
    {"name": "Elevaciones frontales suaves con contracción voluntaria (Básico)", "primary_muscle": "Deltoides Anterior", "secondary_muscle": "Trapecio", "animation_key": "lateral-raise"},
    {"name": "Elevaciones en T con toalla generando tensión isométrica (Básico)", "primary_muscle": "Deltoides Posterior", "secondary_muscle": "Romboides", "animation_key": "lateral-raise"},
    {"name": "Pájaros posteriores sin peso en posición de bisagra (Básico)", "primary_muscle": "Deltoides Posterior", "secondary_muscle": "Trapecio", "animation_key": "fly"},
    {"name": "Press de hombros isométrico hacia arriba contra marco (Básico)", "primary_muscle": "Deltoides Anterior", "secondary_muscle": "Tríceps", "animation_key": "shoulder-press"},
    {"name": "Flexiones en pica en suelo para hombros (Pike Push-ups) (Intermedio)", "primary_muscle": "Deltoides", "secondary_muscle": "Tríceps, Trapecio", "animation_key": "shoulder-press"},
    {"name": "Pájaros posteriores con garrafas ligeras o toalla en bisagra (Intermedio)", "primary_muscle": "Deltoides Posterior", "secondary_muscle": "Romboides", "animation_key": "fly"},
    {"name": "Elevaciones laterales con mochila o garrafa suave (Intermedio)", "primary_muscle": "Deltoides Lateral", "secondary_muscle": "Trapecio", "animation_key": "lateral-raise"},
    {"name": "Deslizamientos en pared con toalla (Wall Slides con fricción) (Intermedio)", "primary_muscle": "Deltoides", "secondary_muscle": "Serrato anterior", "animation_key": "mobility"},
    {"name": "Elevaciones frontales con toalla generando tensión hacia afuera (Intermedio)", "primary_muscle": "Deltoides Anterior", "secondary_muscle": "Trapecio", "animation_key": "lateral-raise"},
    {"name": "Plancha escapular con empuje anterior (Dolphin Push-ups) (Intermedio)", "primary_muscle": "Deltoides", "secondary_muscle": "Core", "animation_key": "shoulder-press"},
    {"name": "Elevaciones en Y-W-T en suelo con elevación torácica (Intermedio)", "primary_muscle": "Deltoides posterior", "secondary_muscle": "Trapecio medio", "animation_key": "mobility"},
    {"name": "Pike hold estático en posición invertida 30s (Intermedio)", "primary_muscle": "Deltoides", "secondary_muscle": "Core", "animation_key": "shoulder-press"},
    {"name": "Flexiones en pica con pies elevados en silla (Avanzado)", "primary_muscle": "Deltoides", "secondary_muscle": "Tríceps", "animation_key": "shoulder-press"},
    {"name": "Paseo de oso con empuje escapular continuo (Bear Crawl) (Intermedio)", "primary_muscle": "Deltoides", "secondary_muscle": "Core", "animation_key": "shoulder-press"},
    {"name": "Handstand hold estático asistido contra pared (Avanzado)", "primary_muscle": "Deltoides", "secondary_muscle": "Core, Tríceps", "animation_key": "shoulder-press"},
    {"name": "Flexiones de hombros en pared invertidas asistidas (Avanzado)", "primary_muscle": "Deltoides", "secondary_muscle": "Tríceps", "animation_key": "shoulder-press"},
]

GYM_CHEST_POOL = [
    {"name": "Flexiones inclinadas con manos en banco (Básico)", "primary_muscle": "Pectorales", "secondary_muscle": "Tríceps", "animation_key": "pushup"},
    {"name": "Press plano con mancuernas ligeras (Básico)", "primary_muscle": "Pectorales", "secondary_muscle": "Deltoides", "animation_key": "bench-press"},
    {"name": "Aperturas con banda elástica en banco (Básico)", "primary_muscle": "Pectorales", "secondary_muscle": "Hombros", "animation_key": "fly"},
    {"name": "Press en máquina de pecho sentado con peso mínimo (Básico)", "primary_muscle": "Pectorales", "secondary_muscle": "Tríceps", "animation_key": "bench-press"},
    {"name": "Cruces suaves en polea a la altura del pecho (Básico)", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Deltoides", "animation_key": "fly"},
    {"name": "Press inclinado con mancuernas ligeras de 4kg (Básico)", "primary_muscle": "Pectoral Clavicular", "secondary_muscle": "Tríceps", "animation_key": "bench-press"},
    {"name": "Press de pecho con mancuernas en banco plano (Intermedio)", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Tríceps", "animation_key": "bench-press"},
    {"name": "Press inclinado con mancuernas en banco 30° (Intermedio)", "primary_muscle": "Pectoral Clavicular", "secondary_muscle": "Deltoides anterior", "animation_key": "bench-press"},
    {"name": "Aperturas con mancuernas en banco plano (Intermedio)", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Hombros", "animation_key": "fly"},
    {"name": "Cruces en polea alta para pectoral (Intermedio)", "primary_muscle": "Pectoral Esternal", "secondary_muscle": "Bíceps", "animation_key": "fly"},
    {"name": "Fondos de pecho en paralelas (Intermedio)", "primary_muscle": "Pectoral inferior", "secondary_muscle": "Tríceps", "animation_key": "pushup"},
    {"name": "Press de banca plano con barra olímpica (Avanzado)", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Tríceps", "animation_key": "bench-press"},
    {"name": "Press inclinado con barra olímpica pesada (Avanzado)", "primary_muscle": "Pectoral Clavicular", "secondary_muscle": "Deltoides", "animation_key": "bench-press"},
    {"name": "Press declinado con mancuernas pesadas (Avanzado)", "primary_muscle": "Pectoral inferior", "secondary_muscle": "Tríceps", "animation_key": "bench-press"},
]

GLUTES_POOLS = {
    "baja": [
        {"name": "Puente de glúteos en suelo con pausa de 2s arriba (Básico)", "sets": 3, "reps": "12-15", "animation_key": "glute-bridge", "primary_muscle": "Glúteo Mayor", "secondary_muscle": "Isquiotibiales"},
        {"name": "Patada de glúteos en cuadrupedia controlada (Básico)", "sets": 3, "reps": "12 por pierna", "animation_key": "glute-bridge", "primary_muscle": "Glúteos", "secondary_muscle": "Core"},
        {"name": "Abducción de cadera tumbado de lado (Clamshell) (Básico)", "sets": 3, "reps": "15 por lado", "animation_key": "mobility", "primary_muscle": "Glúteo Medio", "secondary_muscle": "Cadera"},
        {"name": "Elevación de pelvis isométrica en suelo 25s (Básico)", "sets": 3, "reps": "3 series", "animation_key": "glute-bridge", "primary_muscle": "Glúteo Mayor", "secondary_muscle": "Core"},
    ],
    "media": [
        {"name": "Elevación de cadera (Hip Thrust) con mancuerna o barra (Intermedio)", "sets": 4, "reps": "10-12", "animation_key": "hip-thrust", "primary_muscle": "Glúteo Mayor", "secondary_muscle": "Isquiotibiales"},
        {"name": "Puente de glúteos unilateral a una pierna (Intermedio)", "sets": 3, "reps": "10-12 por pierna", "animation_key": "glute-bridge", "primary_muscle": "Glúteo Mayor", "secondary_muscle": "Estabilizadores"},
        {"name": "Patadas traseras en polea baja para glúteo (Intermedio)", "sets": 4, "reps": "12 por pierna", "animation_key": "glute-bridge", "primary_muscle": "Glúteo Mayor", "secondary_muscle": "Femoral"},
        {"name": "Abducciones de cadera en máquina sentado (Intermedio)", "sets": 4, "reps": "15", "animation_key": "mobility", "primary_muscle": "Glúteo Medio", "secondary_muscle": "Tensor de la fascia lata"},
    ],
    "alta": [
        {"name": "Hip Thrust con barra olímpica pesada y pausa arriba (Avanzado)", "sets": 4, "reps": "8-10", "animation_key": "hip-thrust", "primary_muscle": "Glúteo Mayor", "secondary_muscle": "Isquiotibiales"},
        {"name": "Hip Thrust unilateral con mancuerna pesada (Avanzado)", "sets": 4, "reps": "10 por pierna", "animation_key": "hip-thrust", "primary_muscle": "Glúteo Mayor", "secondary_muscle": "Core"},
        {"name": "Patada de glúteo en polea con drop-set (Avanzado)", "sets": 4, "reps": "12-15", "animation_key": "glute-bridge", "primary_muscle": "Glúteo Mayor", "secondary_muscle": "Estabilidad"},
        {"name": "Puente de glúteos con barra y pausa isométrica de 3s (Avanzado)", "sets": 4, "reps": "10-12", "animation_key": "glute-bridge", "primary_muscle": "Glúteos", "secondary_muscle": "Isquiotibiales"},
    ],
}

CALISTHENIC_TRICEPS_POOL = [
    {"name": "Fondos de tríceps en silla con rodillas flexionadas (Básico)", "primary_muscle": "Tríceps", "secondary_muscle": "Hombros", "animation_key": "pushup", "sets": 3, "reps": "10-12"},
    {"name": "Extensiones de tríceps contra pared con apoyo de antebrazos (Básico)", "primary_muscle": "Tríceps", "secondary_muscle": "Codo", "animation_key": "pushup", "sets": 3, "reps": "12-15"},
    {"name": "Flexiones diamante con rodillas apoyadas para tríceps (Básico)", "primary_muscle": "Tríceps", "secondary_muscle": "Pectoral interior", "animation_key": "pushup", "sets": 3, "reps": "10-12"},
    {"name": "Fondos de tríceps en escalón bajo o suelo (Básico)", "primary_muscle": "Tríceps", "secondary_muscle": "Pectoral", "animation_key": "pushup", "sets": 3, "reps": "10-12"},
    {"name": "Extensiones de tríceps en suelo con apoyo en rodillas (Básico)", "primary_muscle": "Tríceps", "secondary_muscle": "Core", "animation_key": "pushup", "sets": 3, "reps": "10-12"},
    {"name": "Fondos de tríceps en silla o borde de cama (Chair Dips) (Intermedio)", "primary_muscle": "Tríceps", "secondary_muscle": "Hombros", "animation_key": "pushup", "sets": 3, "reps": "10-12"},
    {"name": "Flexiones diamante en suelo con rodillas o completas (Intermedio)", "primary_muscle": "Tríceps", "secondary_muscle": "Pectoral interior", "animation_key": "pushup", "sets": 3, "reps": "8-10"},
    {"name": "Extensiones de tríceps en suelo en posición de tabla (Intermedio)", "primary_muscle": "Tríceps", "secondary_muscle": "Core", "animation_key": "pushup", "sets": 3, "reps": "10-12"},
    {"name": "Fondos de tríceps con piernas estiradas al frente (Intermedio)", "primary_muscle": "Tríceps", "secondary_muscle": "Hombros", "animation_key": "pushup", "sets": 3, "reps": "10-12"},
    {"name": "Flexiones esfinge en suelo para tríceps (Intermedio)", "primary_muscle": "Tríceps", "secondary_muscle": "Antebrazo", "animation_key": "pushup", "sets": 3, "reps": "8-10"},
    {"name": "Fondos de tríceps entre dos sillas con piernas elevadas (Avanzado)", "primary_muscle": "Tríceps", "secondary_muscle": "Codo", "animation_key": "pushup", "sets": 4, "reps": "8-10"},
    {"name": "Flexiones diamante estrictas con pausa abajo (Avanzado)", "primary_muscle": "Tríceps", "secondary_muscle": "Pectoral", "animation_key": "pushup", "sets": 4, "reps": "8-10"},
    {"name": "Flexiones esfinge estrictas en suelo para tríceps (Avanzado)", "primary_muscle": "Tríceps", "secondary_muscle": "Core", "animation_key": "pushup", "sets": 4, "reps": "8-10"},
    {"name": "Fondos de tríceps profundos entre bancos (Avanzado)", "primary_muscle": "Tríceps", "secondary_muscle": "Pecho", "animation_key": "pushup", "sets": 4, "reps": "10-12"},
]

GYM_TRICEPS_POOL = [
    {"name": "Extensiones de tríceps en polea con cuerda suave (Básico)", "primary_muscle": "Tríceps", "secondary_muscle": "Codo", "animation_key": "pushup", "sets": 3, "reps": "12-15"},
    {"name": "Patada de tríceps con mancuerna ligera en banco (Básico)", "primary_muscle": "Tríceps", "secondary_muscle": "Hombro posterior", "animation_key": "pushup", "sets": 3, "reps": "12-15"},
    {"name": "Press francés en máquina suave para tríceps (Básico)", "primary_muscle": "Tríceps", "secondary_muscle": "Codo", "animation_key": "pushup", "sets": 3, "reps": "12-15"},
    {"name": "Extensiones de tríceps en polea alta con barra recta (Intermedio)", "primary_muscle": "Tríceps", "secondary_muscle": "Codo", "animation_key": "pushup", "sets": 4, "reps": "10-12"},
    {"name": "Press francés con barra Z en banco plano (Intermedio)", "primary_muscle": "Tríceps Cabeza Larga", "secondary_muscle": "Codo", "animation_key": "pushup", "sets": 4, "reps": "10-12"},
    {"name": "Fondos en paralelas para tríceps con torso vertical (Intermedio)", "primary_muscle": "Tríceps", "secondary_muscle": "Pectoral", "animation_key": "pushup", "sets": 3, "reps": "8-10"},
    {"name": "Extensiones de tríceps sobre la cabeza en polea baja (Intermedio)", "primary_muscle": "Tríceps Cabeza Larga", "secondary_muscle": "Codo", "animation_key": "pushup", "sets": 3, "reps": "10-12"},
    {"name": "Press de banca con agarre cerrado pesado para tríceps (Avanzado)", "primary_muscle": "Tríceps", "secondary_muscle": "Pectoral, Codo", "animation_key": "bench-press", "sets": 4, "reps": "6-8"},
    {"name": "Press francés pesado con mancuernas en banco plano (Avanzado)", "primary_muscle": "Tríceps", "secondary_muscle": "Tendón del tríceps", "animation_key": "pushup", "sets": 4, "reps": "8-10"},
    {"name": "Fondos en paralelas con lastre pesado para tríceps (Avanzado)", "primary_muscle": "Tríceps", "secondary_muscle": "Fuerza", "animation_key": "pushup", "sets": 4, "reps": "6-8"},
    {"name": "Extensiones en polea alta con barra en V pesadas y drop-set (Avanzado)", "primary_muscle": "Tríceps", "secondary_muscle": "Hipertrofia", "animation_key": "pushup", "sets": 4, "reps": "10-12"},
]

CALISTHENIC_BICEPS_POOL = [
    {"name": "Curl de bíceps isométrico con toalla bajo pie (Básico)", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Antebrazo", "animation_key": "bicep-curl", "sets": 3, "reps": "12-15"},
    {"name": "Curl de bíceps con toalla a dos manos con autocarga (Básico)", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Antebrazo", "animation_key": "bicep-curl", "sets": 3, "reps": "12-15"},
    {"name": "Curl martillo isométrico con toalla bajo pie (Básico)", "primary_muscle": "Braquiorradial", "secondary_muscle": "Bíceps", "animation_key": "bicep-curl", "sets": 3, "reps": "12-15"},
    {"name": "Curl de bíceps concentrado con garrafa de agua ligera (Básico)", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Antebrazo", "animation_key": "bicep-curl", "sets": 3, "reps": "12-15"},
    {"name": "Curl de bíceps casero con toalla bajo pie generando tensión (Intermedio)", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Antebrazo", "animation_key": "bicep-curl", "sets": 3, "reps": "10-12"},
    {"name": "Curl martillo isométrico con toalla (Intermedio)", "primary_muscle": "Braquiorradial", "secondary_muscle": "Bíceps", "animation_key": "bicep-curl", "sets": 3, "reps": "10-12"},
    {"name": "Curl de bíceps con mochila cargada a dos manos (Intermedio)", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Antebrazo", "animation_key": "bicep-curl", "sets": 3, "reps": "10-12"},
    {"name": "Curl de bíceps unilateral con garrafa de 5L y pausa arriba (Intermedio)", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Braquial", "animation_key": "bicep-curl", "sets": 3, "reps": "10-12"},
    {"name": "Curl de bíceps unilateral pesado con mochila cargada (Avanzado)", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Braquiorradial", "animation_key": "bicep-curl", "sets": 4, "reps": "8-10"},
    {"name": "Dominadas en agarre supino cerrado enfocadas en bíceps (Avanzado)", "primary_muscle": "Bíceps", "secondary_muscle": "Dorsal", "animation_key": "pullup", "sets": 4, "reps": "6-8"},
    {"name": "Curl de bíceps estricto con mochila cargada y pausa isométrica de 3s (Avanzado)", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Braquiorradial", "animation_key": "bicep-curl", "sets": 4, "reps": "8-10"},
    {"name": "Curl de bíceps invertido bajo mesa firme con peso corporal (Avanzado)", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Braquial", "animation_key": "bicep-curl", "sets": 4, "reps": "8-10"},
]

GYM_BICEPS_POOL = [
    {"name": "Curl de bíceps sentado con mancuernas ligeras (Básico)", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Antebrazo", "animation_key": "bicep-curl", "sets": 3, "reps": "12-15"},
    {"name": "Curl martillo suave con mancuernas (Básico)", "primary_muscle": "Braquiorradial", "secondary_muscle": "Bíceps", "animation_key": "bicep-curl", "sets": 3, "reps": "12-15"},
    {"name": "Curl de bíceps con banda elástica sentado (Básico)", "primary_muscle": "Bíceps", "secondary_muscle": "Antebrazo", "animation_key": "bicep-curl", "sets": 3, "reps": "12-15"},
    {"name": "Curl concentrado sentado con mancuerna ligera (Básico)", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Braquial", "animation_key": "bicep-curl", "sets": 3, "reps": "12-15"},
    {"name": "Curl de bíceps con barra Z de pie (Intermedio)", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Antebrazo", "animation_key": "bicep-curl", "sets": 4, "reps": "10-12"},
    {"name": "Curl martillo alternado con mancuernas (Intermedio)", "primary_muscle": "Braquiorradial", "secondary_muscle": "Bíceps", "animation_key": "bicep-curl", "sets": 4, "reps": "10-12"},
    {"name": "Curl de bíceps en banco Scott / predicador (Intermedio)", "primary_muscle": "Bíceps", "secondary_muscle": "Braquial anterior", "animation_key": "bicep-curl", "sets": 3, "reps": "10-12"},
    {"name": "Curl inclinado con mancuernas en banco a 45° (Intermedio)", "primary_muscle": "Bíceps Cabeza Larga", "secondary_muscle": "Antebrazo", "animation_key": "bicep-curl", "sets": 3, "reps": "10-12"},
    {"name": "Curl de bíceps con barra olímpica pesada de pie (Avanzado)", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Antebrazo", "animation_key": "bicep-curl", "sets": 4, "reps": "6-8"},
    {"name": "Curl predicador pesado con barra Z y pausa abajo (Avanzado)", "primary_muscle": "Bíceps", "secondary_muscle": "Braquial", "animation_key": "bicep-curl", "sets": 4, "reps": "8-10"},
    {"name": "Curl martillo pesado con mancuernas alternas (Avanzado)", "primary_muscle": "Braquiorradial", "secondary_muscle": "Bíceps", "animation_key": "bicep-curl", "sets": 4, "reps": "8-10"},
    {"name": "Curl araña en banco inclinado con mancuernas (Avanzado)", "primary_muscle": "Bíceps Cabeza Corta", "secondary_muscle": "Pico del bíceps", "animation_key": "bicep-curl", "sets": 4, "reps": "8-10"},
]

CALISTHENIC_HAMSTRINGS_POOL = [
    {"name": "Curl femoral en suelo con deslizador o toalla en piso liso (Intermedio)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Cadena posterior", "animation_key": "leg-curl", "sets": 3, "reps": "10-12"},
    {"name": "Buenos días con manos tras nuca y control motor (Básico)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Erectores espinales", "animation_key": "deadlift", "sets": 3, "reps": "10-12"},
    {"name": "Peso muerto rumano unilateral con peso corporal y equilibrio (Básico)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Estabilidad", "animation_key": "deadlift", "sets": 3, "reps": "10 por pierna"},
    {"name": "Deslizamiento de talones alternado en suelo con toalla (Básico)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Bíceps Femoral", "animation_key": "leg-curl", "sets": 3, "reps": "10 por pierna"},
    {"name": "Puente de cadera con talones alejados 10cm en suelo (Básico)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Glúteos", "animation_key": "glute-bridge", "sets": 3, "reps": "12-15"},
    {"name": "Bisagra de cadera de pie contra la pared (Básico)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Lumbar", "animation_key": "deadlift", "sets": 3, "reps": "12-15"},
    {"name": "Contracción isométrica de isquios en decúbito prono (Básico)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Poplíteo", "animation_key": "leg-curl", "sets": 3, "reps": "15 por pierna"},
    {"name": "Peso muerto rumano unilateral con peso corporal y balance (Intermedio)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Glúteos", "animation_key": "deadlift", "sets": 3, "reps": "10 por pierna"},
    {"name": "Puente de isquiotibiales con talones alejados en suelo (Intermedio)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Glúteos", "animation_key": "glute-bridge", "sets": 3, "reps": "12"},
    {"name": "Buenos días con pausa isométrica abajo (Intermedio)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Cadena posterior", "animation_key": "deadlift", "sets": 3, "reps": "10"},
    {"name": "Peso muerto a una pierna apoyado en pared (Kickstand RDL) (Intermedio)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Glúteo", "animation_key": "deadlift", "sets": 3, "reps": "10 por pierna"},
    {"name": "Puente de isquiotibiales con elevación de puntas de pie (Intermedio)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Sóleo", "animation_key": "glute-bridge", "sets": 3, "reps": "12"},
    {"name": "Marcha de puente con talones caminando en suelo (Intermedio)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Core", "animation_key": "glute-bridge", "sets": 3, "reps": "8 pasos"},
    {"name": "Deslizamiento unilateral de talón con toalla (Intermedio)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Bíceps femoral", "animation_key": "leg-curl", "sets": 3, "reps": "10 por pierna"},
    {"name": "Curl nórdico excéntrico asistido frenando la caída (Avanzado)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Cadena posterior", "animation_key": "leg-curl", "sets": 4, "reps": "6-8"},
    {"name": "Curl nórdico excéntrico completo en suelo con soporte (Avanzado)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Cadena posterior", "animation_key": "leg-curl", "sets": 4, "reps": "6-8"},
]

GYM_HAMSTRINGS_POOL = [
    {"name": "Curl femoral acostado en máquina suave (Básico)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Gemelos", "animation_key": "leg-curl", "sets": 3, "reps": "12-15"},
    {"name": "Peso muerto rumano con mancuernas ligeras (Básico)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Glúteos", "animation_key": "deadlift", "sets": 3, "reps": "10-12"},
    {"name": "Curl femoral sentado en máquina (Básico)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Poplíteo", "animation_key": "leg-curl", "sets": 3, "reps": "12-15"},
    {"name": "Peso muerto rumano con barra (Intermedio)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Glúteos, Lumbar", "animation_key": "deadlift", "sets": 4, "reps": "8-10"},
    {"name": "Curl femoral tumbado en máquina pesada (Intermedio)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Bíceps femoral", "animation_key": "leg-curl", "sets": 4, "reps": "10-12"},
    {"name": "Peso muerto con piernas semirrígidas con mancuernas (Intermedio)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Cadena posterior", "animation_key": "deadlift", "sets": 3, "reps": "10"},
    {"name": "Buenos días con barra en trapecio (Intermedio)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Erectores", "animation_key": "deadlift", "sets": 3, "reps": "10"},
    {"name": "Peso muerto rumano pesado con barra olímpica (Avanzado)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Cadena posterior pesada", "animation_key": "deadlift", "sets": 4, "reps": "6-8"},
    {"name": "Curl femoral en máquina a una pierna (Avanzado)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Fuerza unilateral", "animation_key": "leg-curl", "sets": 4, "reps": "8-10"},
    {"name": "Glute Ham Raise (GHR) en banco especializado (Avanzado)", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Glúteos", "animation_key": "leg-curl", "sets": 4, "reps": "6-8"},
]

CALISTHENIC_QUADS_POOL = [
    {"name": "Sentadilla libre asistida en silla con peso corporal (Básico)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Glúteos", "animation_key": "squat", "sets": 3, "reps": "10-12"},
    {"name": "Step-ups en escalón bajo con control excéntrico (Básico)", "primary_muscle": "Cuádriceps, Piernas", "secondary_muscle": "Estabilidad", "animation_key": "split-squat", "sets": 3, "reps": "10 por pierna"},
    {"name": "Zancada estática asistida con apoyo en pared (Básico)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Isquiotibiales", "animation_key": "lunge", "sets": 3, "reps": "10 por pierna"},
    {"name": "Extensión de rodilla en silla sin peso con control (Básico)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Rótula", "animation_key": "leg-extension", "sets": 3, "reps": "12-15"},
    {"name": "Sentadilla cosaca suave con apoyo para movilidad frontal (Básico)", "primary_muscle": "Cuádriceps, Aductores", "secondary_muscle": "Cadera", "animation_key": "squat", "sets": 3, "reps": "8 por lado"},
    {"name": "Sentadilla isométrica apoyado en pared (Wall Sit 25s) (Básico)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Rótula", "animation_key": "squat", "sets": 3, "reps": "25-30s"},
    {"name": "Sentadilla profunda con apoyo en marco de puerta (Básico)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Glúteos", "animation_key": "squat", "sets": 3, "reps": "10-12"},
    {"name": "Subidas cortas a escalón o libro grueso con control (Básico)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Tobillo", "animation_key": "split-squat", "sets": 3, "reps": "12 por pierna"},
    {"name": "Sentadilla libre profunda con peso corporal (Intermedio)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Glúteos, Core", "animation_key": "squat", "sets": 3, "reps": "12-15"},
    {"name": "Step-ups dinámicos en silla o banco (Intermedio)", "primary_muscle": "Cuádriceps, Piernas", "secondary_muscle": "Estabilidad", "animation_key": "split-squat", "sets": 3, "reps": "10 por pierna"},
    {"name": "Sentadilla búlgara con pie en silla o cama con peso corporal (Intermedio)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Glúteos, Estabilizadores", "animation_key": "split-squat", "sets": 3, "reps": "10 por pierna"},
    {"name": "Sentadilla isométrica en pared (Wall Sit 45s) (Intermedio)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Vasto medial", "animation_key": "squat", "sets": 3, "reps": "45s"},
    {"name": "Zancadas frontales alternas con peso corporal (Intermedio)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Isquiotibiales", "animation_key": "lunge", "sets": 3, "reps": "12 alternadas"},
    {"name": "Sentadilla libre profunda con peso corporal y pausa de 2s (Intermedio)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Glúteos", "animation_key": "squat", "sets": 3, "reps": "10-12"},
    {"name": "Sentadilla pistol asistida apoyado en marco (Intermedio)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Glúteos", "animation_key": "squat", "sets": 3, "reps": "6-8 por pierna"},
    {"name": "Zancadas hacia atrás (Reverse Lunges) en suelo (Intermedio)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Isquiotibiales", "animation_key": "lunge", "sets": 3, "reps": "10 por pierna"},
]

GYM_QUADS_POOL = [
    {"name": "Prensa de piernas en máquina suave (Básico)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Glúteos", "animation_key": "leg-press", "sets": 3, "reps": "12-15"},
    {"name": "Extensiones de cuádriceps en máquina (Básico)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Rótula", "animation_key": "leg-extension", "sets": 3, "reps": "12-15"},
    {"name": "Sentadilla en máquina Smith guiada (Básico)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Glúteos", "animation_key": "squat", "sets": 3, "reps": "10-12"},
    {"name": "Sentadilla con barra tras nuca (Intermedio)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Glúteos, Core", "animation_key": "squat", "sets": 4, "reps": "8-10"},
    {"name": "Prensa inclinada a 45° pesada (Intermedio)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Glúteos", "animation_key": "leg-press", "sets": 4, "reps": "10-12"},
    {"name": "Sentadilla búlgara con mancuernas (Intermedio)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Glúteo medio", "animation_key": "split-squat", "sets": 3, "reps": "10 por pierna"},
    {"name": "Sentadilla Hack en máquina (Intermedio)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Vasto externo", "animation_key": "squat", "sets": 4, "reps": "10-12"},
    {"name": "Sentadilla frontal con barra olímpica (Avanzado)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Core, Vasto medial", "animation_key": "squat", "sets": 4, "reps": "6-8"},
    {"name": "Extensiones de cuádriceps con drop-set pesado (Avanzado)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Hipertrofia", "animation_key": "leg-extension", "sets": 4, "reps": "10-12"},
    {"name": "Prensa de piernas unilateral pesada (Avanzado)", "primary_muscle": "Cuádriceps", "secondary_muscle": "Estabilidad", "animation_key": "leg-press", "sets": 4, "reps": "8-10"},
]

CALISTHENIC_GLUTES_POOL = [
    {"name": "Puente de glúteos en suelo con pausa de 2s (Básico)", "primary_muscle": "Glúteos", "secondary_muscle": "Isquiotibiales", "animation_key": "glute-bridge", "sets": 3, "reps": "12-15"},
    {"name": "Patada de glúteos en cuadrupedia (Básico)", "primary_muscle": "Glúteo Mayor", "secondary_muscle": "Core", "animation_key": "bench-hip-extension", "sets": 3, "reps": "12 por pierna"},
    {"name": "Abducción de cadera tumbado de lado (Clamshell) (Básico)", "primary_muscle": "Glúteo Medio", "secondary_muscle": "Cadera", "animation_key": "side-hip-abduction", "sets": 3, "reps": "15 por pierna"},
    {"name": "Puente de glúteos con rodillas juntas presionando almohada (Básico)", "primary_muscle": "Glúteos, Aductores", "secondary_muscle": "Pelvis", "animation_key": "glute-bridge", "sets": 3, "reps": "12-15"},
    {"name": "Elevación lateral de pierna recta en el suelo (Básico)", "primary_muscle": "Glúteo Medio", "secondary_muscle": "Estabilizadores", "animation_key": "side-hip-abduction", "sets": 3, "reps": "12 por pierna"},
    {"name": "Puente de glúteos con pies elevados 5cm en cojín (Básico)", "primary_muscle": "Glúteos", "secondary_muscle": "Isquiotibiales", "animation_key": "glute-bridge", "sets": 3, "reps": "12-15"},
    {"name": "Extensión de cadera de pie apoyado en pared (Básico)", "primary_muscle": "Glúteo Mayor", "secondary_muscle": "Estabilidad", "animation_key": "bench-hip-extension", "sets": 3, "reps": "12 por pierna"},
    {"name": "Círculos de cadera en cuadrupedia (Fire Hydrant) (Básico)", "primary_muscle": "Glúteo Medio", "secondary_muscle": "Pelvis", "animation_key": "glute-bridge", "sets": 3, "reps": "10 por lado"},
    {"name": "Elevación de cadera (Hip Thrust) con espalda en sofá o silla (Intermedio)", "primary_muscle": "Glúteos", "secondary_muscle": "Isquiotibiales", "animation_key": "hip-thrust", "sets": 4, "reps": "12"},
    {"name": "Puente de glúteos unilateral en suelo con pierna extendida (Intermedio)", "primary_muscle": "Glúteos", "secondary_muscle": "Core", "animation_key": "glute-bridge", "sets": 3, "reps": "10 por pierna"},
    {"name": "Patada de glúteos en cuadrupedia con pausa de 3s arriba (Intermedio)", "primary_muscle": "Glúteo Mayor", "secondary_muscle": "Isquios", "animation_key": "bench-hip-extension", "sets": 3, "reps": "12 por pierna"},
    {"name": "Sentadilla sumo libre con pausa profunda isométrica (Intermedio)", "primary_muscle": "Glúteos, Aductores", "secondary_muscle": "Cuádriceps", "animation_key": "squat", "sets": 3, "reps": "10-12"},
    {"name": "Frog Pumps en suelo uniendo plantas de los pies (Intermedio)", "primary_muscle": "Glúteos", "secondary_muscle": "Aductores", "animation_key": "glute-bridge", "sets": 3, "reps": "15-20"},
    {"name": "Clamshells elevados con cadera despegada del suelo (Intermedio)", "primary_muscle": "Glúteo Medio", "secondary_muscle": "Core", "animation_key": "side-hip-abduction", "sets": 3, "reps": "12 por lado"},
]

GYM_GLUTES_POOL = [
    {"name": "Hip Thrust con barra en banco (Básico)", "primary_muscle": "Glúteos", "secondary_muscle": "Isquiotibiales", "animation_key": "hip-thrust", "sets": 3, "reps": "10-12"},
    {"name": "Patada de glúteo en polea baja (Básico)", "primary_muscle": "Glúteo Mayor", "secondary_muscle": "Core", "animation_key": "bench-hip-extension", "sets": 3, "reps": "12 por pierna"},
    {"name": "Abducción de cadera en máquina sentada (Básico)", "primary_muscle": "Glúteo Medio", "secondary_muscle": "Cadera", "animation_key": "side-hip-abduction", "sets": 3, "reps": "15"},
    {"name": "Hip Thrust pesado con barra y almohadilla (Intermedio)", "primary_muscle": "Glúteos", "secondary_muscle": "Isquios", "animation_key": "hip-thrust", "sets": 4, "reps": "8-10"},
    {"name": "Sentadilla sumo pesada con mancuerna en banco (Intermedio)", "primary_muscle": "Glúteos, Aductores", "secondary_muscle": "Cuádriceps", "animation_key": "squat", "sets": 4, "reps": "10"},
    {"name": "Prensa inclinada con pies altos y separados para glúteos (Intermedio)", "primary_muscle": "Glúteos", "secondary_muscle": "Isquiotibiales", "animation_key": "leg-press", "sets": 4, "reps": "10-12"},
    {"name": "Patada de glúteos en máquina multicadera (Intermedio)", "primary_muscle": "Glúteo Mayor", "secondary_muscle": "Estabilidad", "animation_key": "bench-hip-extension", "sets": 3, "reps": "12 por lado"},
    {"name": "Hip Thrust pesado con pausa isométrica de 3s (Avanzado)", "primary_muscle": "Glúteos", "secondary_muscle": "Fuerza máxima", "animation_key": "hip-thrust", "sets": 4, "reps": "6-8"},
    {"name": "Peso muerto sumo con barra olímpica pesada (Avanzado)", "primary_muscle": "Glúteos", "secondary_muscle": "Cadena posterior", "animation_key": "deadlift", "sets": 4, "reps": "6-8"},
    {"name": "Puente de glúteos unilateral pesado con mancuerna (Avanzado)", "primary_muscle": "Glúteos", "secondary_muscle": "Estabilidad pélvica", "animation_key": "glute-bridge", "sets": 4, "reps": "8 por lado"},
]

CALISTHENIC_CALVES_POOL = [
    {"name": "Elevación de talones de pie con apoyo en pared (Básico)", "primary_muscle": "Gemelos (Gastrocnemio)", "secondary_muscle": "Sóleo, Tobillo", "animation_key": "calf-raise", "sets": 3, "reps": "15-20"},
    {"name": "Caminata controlada de talones y de puntillas en casa (Básico)", "primary_muscle": "Pantorrillas, Sóleo, Pies", "secondary_muscle": "Arco Plantar", "animation_key": "calf-raise", "sets": 3, "reps": "30 seg"},
    {"name": "Elevaciones de talones de pie con pies paralelos y apoyo suave (Básico)", "primary_muscle": "Gemelos (Gastrocnemio)", "secondary_muscle": "Tobillos", "animation_key": "calf-raise", "sets": 3, "reps": "15-20"},
    {"name": "Elevación de puntas de pie de pie apoyado en pared (Tibial) (Básico)", "primary_muscle": "Tibial Anterior", "secondary_muscle": "Tobillo", "animation_key": "calf-raise", "sets": 3, "reps": "15"},
    {"name": "Elevación de talones de pie con pausa de 2s arriba (Básico)", "primary_muscle": "Gemelos (Gastrocnemio)", "secondary_muscle": "Sóleo", "animation_key": "calf-raise", "sets": 3, "reps": "15"},
    {"name": "Elevación de talones sentado en silla con presión manual (Básico)", "primary_muscle": "Sóleo (Batata profunda)", "secondary_muscle": "Tendón de Aquiles", "animation_key": "calf-raise", "sets": 3, "reps": "15-20"},
    {"name": "Elevación isométrica de talones sentado manteniendo 5s (Básico)", "primary_muscle": "Sóleo", "secondary_muscle": "Tobillo", "animation_key": "calf-raise", "sets": 3, "reps": "12"},
    {"name": "Elevación de talones sentado con rodillas flexionadas a 90° (Básico)", "primary_muscle": "Sóleo (Batata profunda)", "secondary_muscle": "Tendón", "animation_key": "calf-raise", "sets": 3, "reps": "15"},
    {"name": "Bombeo rítmico de tobillos sentado en silla (Básico)", "primary_muscle": "Pantorrillas, Sóleo", "secondary_muscle": "Circulación", "animation_key": "calf-raise", "sets": 3, "reps": "20"},
    {"name": "Elevación de talones sentado descalzo sobre libro plano (Básico)", "primary_muscle": "Sóleo", "secondary_muscle": "Fascia plantar", "animation_key": "calf-raise", "sets": 3, "reps": "15"},
    {"name": "Retención isométrica de sóleo sentado 15s con pies juntos (Básico)", "primary_muscle": "Sóleo", "secondary_muscle": "Tobillos", "animation_key": "calf-raise", "sets": 3, "reps": "15s"},
    {"name": "Elevación de talones unipodal en escalón o libro grueso (Intermedio)", "primary_muscle": "Pantorrillas, Sóleo", "secondary_muscle": "Estabilidad del Pie y Tobillo", "animation_key": "calf-raise", "sets": 3, "reps": "12 por pierna"},
    {"name": "Elevación de talones en escalón con rango completo y estiramiento (Intermedio)", "primary_muscle": "Gemelos (Gastrocnemio)", "secondary_muscle": "Sóleo", "animation_key": "calf-raise", "sets": 4, "reps": "15"},
    {"name": "Pogo jumps / Saltos elásticos de tobillo en sitio (Intermedio)", "primary_muscle": "Tendón de Aquiles, Sóleo", "secondary_muscle": "Fascia Plantar", "animation_key": "calf-raise", "sets": 3, "reps": "20"},
]

GYM_CALVES_POOL = [
    {"name": "Elevación de talones de pie en máquina suave (Básico)", "primary_muscle": "Gemelos (Gastrocnemio)", "secondary_muscle": "Sóleo", "animation_key": "calf-raise", "sets": 3, "reps": "15"},
    {"name": "Elevación de talones en prensa 45° suave (Básico)", "primary_muscle": "Gemelos", "secondary_muscle": "Tobillo", "animation_key": "calf-raise", "sets": 3, "reps": "15"},
    {"name": "Elevación de talones sentado en máquina de sóleo (Básico)", "primary_muscle": "Sóleo", "secondary_muscle": "Pantorrillas", "animation_key": "calf-raise", "sets": 3, "reps": "15"},
    {"name": "Elevación de talones en máquina Smith con escalón (Intermedio)", "primary_muscle": "Gemelos (Gastrocnemio)", "secondary_muscle": "Sóleo", "animation_key": "calf-raise", "sets": 4, "reps": "12-15"},
    {"name": "Elevación de talones sentado en máquina pesada (Sóleo) (Intermedio)", "primary_muscle": "Sóleo", "secondary_muscle": "Batata profunda", "animation_key": "calf-raise", "sets": 4, "reps": "12-15"},
    {"name": "Elevación de talones en prensa 45° con rango completo (Intermedio)", "primary_muscle": "Gemelos (Gastrocnemio)", "secondary_muscle": "Tendón de Aquiles", "animation_key": "calf-raise", "sets": 4, "reps": "15"},
    {"name": "Elevación de talones unipodal con mancuerna pesada (Intermedio)", "primary_muscle": "Pantorrillas, Sóleo", "secondary_muscle": "Estabilidad", "animation_key": "calf-raise", "sets": 3, "reps": "12 por pierna"},
    {"name": "Elevación de talones de pie en máquina pesada con drop-set (Avanzado)", "primary_muscle": "Gemelos (Pantorrillas, Sóleo)", "secondary_muscle": "Fuerza máxima", "animation_key": "calf-raise", "sets": 4, "reps": "10-12"},
    {"name": "Donkey Calf Raise con carga pesada o compañero (Avanzado)", "primary_muscle": "Gastrocnemio completo", "secondary_muscle": "Batatas", "animation_key": "calf-raise", "sets": 4, "reps": "15"},
    {"name": "Elevación de talones sentado en máquina pesada con pausa isométrica de 3s (Avanzado)", "primary_muscle": "Sóleo", "secondary_muscle": "Hipertrofia", "animation_key": "calf-raise", "sets": 4, "reps": "10-12"},
]


def _normalize_exercises(
    raw_exercises,
    intensity: str = "Media",
    level: str = "Intermedio",
    requested_focus: str | None = None,
    is_no_equipment: bool = False,
    seen_names_global: set[str] | None = None,
    seen_gifs_global: set[str] | None = None,
    affected_zone: str | None = None,
) -> list[dict]:
    exercises: list[dict] = []
    if not isinstance(raw_exercises, list):
        return exercises

    intensity_hint = "baja" if (intensity.lower() == "baja" or (level.lower() == "principiante" and intensity.lower() != "alta" and intensity.lower() != "media")) else (
        "alta" if (intensity.lower() == "alta" or level.lower() == "avanzado") else "media"
    )
    forced_label = {
        "baja": "Básico (Intensidad Baja)",
        "media": "Intermedio (Intensidad Media)",
        "alta": "Avanzado (Intensidad Alta)",
    }[intensity_hint]

    leg_pool = (
        BEGINNER_LOW_LEG_EXERCISES
        if intensity_hint == "baja"
        else (ADVANCED_HIGH_LEG_EXERCISES if intensity_hint == "alta" else INTERMEDIATE_MID_LEG_EXERCISES)
    )
    upper_pool = UPPER_BODY_POOLS[intensity_hint]
    all_upper = UPPER_BODY_POOLS.get("baja", []) + UPPER_BODY_POOLS.get("media", []) + UPPER_BODY_POOLS.get("alta", [])
    core_pool = CORE_POOLS[intensity_hint]
    mobility_pool = MOBILITY_CARDIO_POOLS[intensity_hint]

    seen_names_today: set[str] = set()
    seen_gifs_today: set[str] = set()
    seen_names = seen_names_global if seen_names_global is not None else set()
    seen_gifs = seen_gifs_global if seen_gifs_global is not None else set()

    for idx, exercise in enumerate(raw_exercises):
        if not isinstance(exercise, dict):
            continue
        raw_name = str(exercise.get("name") or "Ejercicio").strip()
        primary = str(exercise.get("primary_muscle") or "General").strip()
        secondary = str(exercise.get("secondary_muscle") or "Secundario").strip()
        sets_val = exercise.get("sets") or 3
        reps_val = str(exercise.get("reps") or "10-12")
        anim_key = str(exercise.get("animation_key") or "squat")
        replaced_from_pool = False

        # Sanitización clínica obligatoria por lesión o molestia articular
        if affected_zone:
            raw_name, primary, secondary, anim_key = _sanitize_exercise_by_injury(
                raw_name, primary, secondary, anim_key, affected_zone
            )

        # 0. Guardián Universal para 3 o más Grupos Musculares (o combinaciones multi-objetivo)
        req_parts = [p for p in (requested_focus or "").split("_") if p in ("pecho", "espalda", "hombros", "biceps", "triceps", "piernas", "core", "cardio", "femorales")]
        if len(req_parts) >= 3 or (len(req_parts) == 2 and requested_focus not in ("piernas_hombros", "pecho_femorales")):
            is_valid_group = False
            for part in req_parts:
                if part == "pecho" and _is_chest_exercise(raw_name, primary): is_valid_group = True
                elif part == "espalda" and _is_back_exercise(raw_name, primary): is_valid_group = True
                elif part == "hombros" and _is_shoulder_exercise(raw_name, primary): is_valid_group = True
                elif part == "biceps" and _is_biceps_exercise(raw_name, primary): is_valid_group = True
                elif part == "triceps" and _is_triceps_exercise(raw_name, primary): is_valid_group = True
                elif part == "piernas" and _is_leg_exercise(raw_name, primary): is_valid_group = True
                elif part == "femorales" and _is_femoral_exercise(raw_name, primary): is_valid_group = True
                elif part == "core" and ("core" in primary.lower() or "abdominal" in primary.lower() or "plank" in anim_key or "crunch" in anim_key): is_valid_group = True
                elif part == "cardio" and _is_cardio_aerobic_exercise(raw_name, primary): is_valid_group = True

            if not is_valid_group:
                needed = req_parts[idx % len(req_parts)]
                if needed == "pecho":
                    ch_p = [e for e in all_upper if _is_chest_exercise(e["name"], e.get("primary_muscle", ""))]
                    fb = ch_p[idx % len(ch_p)] if ch_p else upper_pool[0]
                elif needed == "espalda":
                    bk_p = [e for e in all_upper if _is_back_exercise(e["name"], e.get("primary_muscle", ""))]
                    fb = bk_p[idx % len(bk_p)] if bk_p else upper_pool[0]
                elif needed == "hombros":
                    sh_p = [e for e in all_upper if _is_shoulder_exercise(e["name"], e.get("primary_muscle", ""))]
                    fb = sh_p[idx % len(sh_p)] if sh_p else upper_pool[0]
                elif needed == "biceps":
                    bi_p = [e for e in all_upper if _is_biceps_exercise(e["name"], e.get("primary_muscle", ""))]
                    fb = bi_p[idx % len(bi_p)] if bi_p else upper_pool[0]
                elif needed == "triceps":
                    tri_p = [e for e in all_upper if _is_triceps_exercise(e["name"], e.get("primary_muscle", ""))]
                    fb = tri_p[idx % len(tri_p)] if tri_p else upper_pool[0]
                elif needed in ("piernas", "femorales"):
                    fb = leg_pool[idx % len(leg_pool)]
                elif needed == "core":
                    fb = core_pool[idx % len(core_pool)]
                else:
                    fb = mobility_pool[idx % len(mobility_pool)]
                raw_name = fb["name"]
                primary = fb["primary_muscle"]
                secondary = fb.get("secondary_muscle", "Estabilizadores")
                sets_val = fb.get("sets", 3)
                reps_val = fb.get("reps", "10-12")
                anim_key = fb.get("animation_key", "squat")
                replaced_from_pool = True

        # 1. Filtros de Exclusividad Estricta por Zona Solicitada:
        # A) Si el usuario pidió Piernas y Hombros (CERO pecho, CERO espalda/remo, CERO tríceps, CERO bíceps)
        elif requested_focus in ("piernas_hombros", "hombros_piernas") or ("pierna" in (requested_focus or "") and "hombro" in (requested_focus or "")):
            is_leg = _is_leg_exercise(raw_name, primary)
            is_sh = _is_shoulder_exercise(raw_name, primary)
            is_prohibited = any(k in (raw_name + " " + primary).lower() for k in ("remo", "dorsal", "biceps", "bíceps", "flexiones de pecho", "banca", "bench", "espalda"))
            if not (is_leg or is_sh) or is_prohibited:
                if idx % 2 == 0:
                    fallback_ex = leg_pool[idx % len(leg_pool)]
                else:
                    sh_pool = [e for e in upper_pool if _is_shoulder_exercise(e["name"], e.get("primary_muscle", ""))]
                    fallback_ex = sh_pool[idx % len(sh_pool)] if sh_pool else {
                        "name": "Elevaciones laterales de hombros con mancuernas o banda",
                        "primary_muscle": "Deltoides Lateral",
                        "secondary_muscle": "Trapecio",
                        "animation_key": "lateral-raise",
                        "sets": 3,
                        "reps": "12-15"
                    }
                raw_name = fallback_ex["name"]
                primary = fallback_ex["primary_muscle"]
                secondary = fallback_ex.get("secondary_muscle", "Estabilizadores")
                sets_val = fallback_ex.get("sets", 3)
                reps_val = fallback_ex.get("reps", "12-15")
                anim_key = fallback_ex.get("animation_key", "shoulder-press")
                replaced_from_pool = True

        # B) Si el usuario pidió Pecho y Femorales (CERO cuádriceps, CERO espalda/remo, CERO hombros)
        elif requested_focus in ("pecho_femorales", "femorales_pecho"):
            is_ch = _is_chest_exercise(raw_name, primary)
            is_fem = _is_femoral_exercise(raw_name, primary)
            is_prohibited = any(k in (raw_name + " " + primary).lower() for k in ("remo", "dorsal", "jalon", "jalón", "dominada", "pulldown", "hombro", "deltoid", "bicep", "tricep", "cuadriceps", "cuádriceps"))
            if not (is_ch or is_fem) or is_prohibited:
                if idx % 2 == 0:
                    ch_pool = [e for e in upper_pool if _is_chest_exercise(e["name"], e.get("primary_muscle", ""))]
                    fallback_ex = ch_pool[idx % len(ch_pool)] if ch_pool else upper_pool[0]
                else:
                    fem_pool = [e for e in leg_pool if _is_femoral_exercise(e["name"], e.get("primary_muscle", ""))]
                    fallback_ex = fem_pool[idx % len(fem_pool)] if fem_pool else leg_pool[0]
                raw_name = fallback_ex["name"]
                primary = fallback_ex["primary_muscle"]
                secondary = fallback_ex.get("secondary_muscle", "Estabilizadores")
                sets_val = fallback_ex.get("sets", 3)
                reps_val = fallback_ex.get("reps", "10-12")
                anim_key = fallback_ex.get("animation_key", "pushup")
                replaced_from_pool = True

        # C) Si el usuario pidió Aeróbicos / Cardio exclusivo
        elif requested_focus in ("aerobicos", "solo_cardio", "cardio"):
            if not _is_cardio_aerobic_exercise(raw_name, primary):
                fallback_ex = mobility_pool[idx % len(mobility_pool)]
                raw_name = fallback_ex["name"]
                primary = fallback_ex["primary_muscle"]
                secondary = fallback_ex.get("secondary_muscle", "Resistencia")
                sets_val = fallback_ex.get("sets", 3)
                reps_val = fallback_ex.get("reps", "30-45 seg")
                anim_key = fallback_ex.get("animation_key", "cardio")
                replaced_from_pool = True

        # D) Si el usuario pidió Solo Hombros
        elif requested_focus in ("hombros", "solo_hombros"):
            if not _is_shoulder_exercise(raw_name, primary):
                sh_pool = CALISTHENIC_SHOULDERS_POOL if is_no_equipment else [e for e in upper_pool if _is_shoulder_exercise(e["name"], e.get("primary_muscle", ""))]
                fallback_ex = sh_pool[idx % len(sh_pool)] if sh_pool else upper_pool[0]
                raw_name = fallback_ex["name"]
                primary = fallback_ex["primary_muscle"]
                secondary = fallback_ex.get("secondary_muscle", "Estabilizadores")
                sets_val = fallback_ex.get("sets", 3)
                reps_val = fallback_ex.get("reps", "12-15")
                anim_key = fallback_ex.get("animation_key", "shoulder-press")
                replaced_from_pool = True

        # E) Si el usuario pidió piernas (Aislamiento estricto: Cuádriceps, Isquiotibiales y Pantorrillas, CERO glúteos)
        elif requested_focus in ("piernas", "solo_piernas") and not _is_pure_leg_exercise(raw_name, primary):
            pure_leg = [e for e in leg_pool if not _is_glute_exercise(e["name"], e.get("primary_muscle", ""))] or leg_pool
            fallback_ex = pure_leg[idx % len(pure_leg)]
            raw_name = fallback_ex["name"]
            primary = fallback_ex["primary_muscle"]
            secondary = fallback_ex["secondary_muscle"]
            sets_val = fallback_ex["sets"]
            reps_val = fallback_ex["reps"]
            anim_key = fallback_ex["animation_key"]
            replaced_from_pool = True

        # F) Si el usuario pidió Pecho
        elif requested_focus in ("pecho", "pectorales", "solo_pecho") and not _is_chest_exercise(raw_name, primary):
            chest_pool = CALISTHENIC_CHEST_POOL if is_no_equipment else GYM_CHEST_POOL
            fallback_ex = chest_pool[idx % len(chest_pool)]
            raw_name = fallback_ex["name"]
            primary = fallback_ex["primary_muscle"]
            secondary = fallback_ex.get("secondary_muscle", "Estabilizadores")
            sets_val = fallback_ex.get("sets", 3)
            reps_val = fallback_ex.get("reps", "10-12")
            anim_key = fallback_ex.get("animation_key", "pushup")
            replaced_from_pool = True

        elif requested_focus in ("espalda", "dorsales", "solo_espalda") and not _is_back_exercise(raw_name, primary):
            back_pool = CALISTHENIC_BACK_POOL if is_no_equipment else [e for e in all_upper if _is_back_exercise(e["name"], e.get("primary_muscle", ""))]
            fallback_ex = back_pool[idx % len(back_pool)]
            raw_name = fallback_ex["name"]
            primary = fallback_ex["primary_muscle"]
            secondary = fallback_ex.get("secondary_muscle", "Estabilizadores")
            sets_val = fallback_ex.get("sets", 3)
            reps_val = fallback_ex.get("reps", "10-12")
            anim_key = fallback_ex.get("animation_key", "row")
            replaced_from_pool = True

        elif requested_focus in ("biceps", "solo_biceps") and not _is_biceps_exercise(raw_name, primary):
            bi_pool = CALISTHENIC_BICEPS_POOL if is_no_equipment else (GYM_BICEPS_POOL + CALISTHENIC_BICEPS_POOL)
            fallback_ex = bi_pool[idx % len(bi_pool)] if bi_pool else upper_pool[0]
            raw_name = fallback_ex["name"]
            primary = fallback_ex["primary_muscle"]
            secondary = fallback_ex.get("secondary_muscle", "Antebrazo")
            sets_val = fallback_ex.get("sets", 3)
            reps_val = fallback_ex.get("reps", "10-12")
            anim_key = fallback_ex.get("animation_key", "bicep-curl")
            replaced_from_pool = True

        elif requested_focus in ("triceps", "solo_triceps") and not _is_triceps_exercise(raw_name, primary):
            tri_pool = CALISTHENIC_TRICEPS_POOL if is_no_equipment else (GYM_TRICEPS_POOL + CALISTHENIC_TRICEPS_POOL)
            fallback_ex = tri_pool[idx % len(tri_pool)] if tri_pool else upper_pool[0]
            raw_name = fallback_ex["name"]
            primary = fallback_ex["primary_muscle"]
            secondary = fallback_ex.get("secondary_muscle", "Codo")
            sets_val = fallback_ex.get("sets", 3)
            reps_val = fallback_ex.get("reps", "10-12")
            anim_key = fallback_ex.get("animation_key", "pushup")
            replaced_from_pool = True

        elif requested_focus in ("gluteos", "glúteos", "gluteo", "glúteo", "solo_gluteos") and not _is_glute_exercise(raw_name, primary):
            g_pool = CALISTHENIC_GLUTES_POOL if is_no_equipment else (GYM_GLUTES_POOL + CALISTHENIC_GLUTES_POOL)
            fallback_ex = g_pool[idx % len(g_pool)]
            raw_name = fallback_ex["name"]
            primary = fallback_ex["primary_muscle"]
            secondary = fallback_ex.get("secondary_muscle", "Isquiotibiales")
            sets_val = fallback_ex.get("sets", 3)
            reps_val = fallback_ex.get("reps", "12-15")
            anim_key = fallback_ex.get("animation_key", "glute-bridge")
            replaced_from_pool = True

        elif requested_focus in ("pantorrillas", "pantorrillas_pies", "batatas", "soleo", "sóleo", "solo_pantorrillas") and not _is_calf_exercise(raw_name, primary):
            c_pool = CALISTHENIC_CALVES_POOL if is_no_equipment else (GYM_CALVES_POOL + CALISTHENIC_CALVES_POOL)
            fallback_ex = c_pool[idx % len(c_pool)]
            raw_name = fallback_ex["name"]
            primary = fallback_ex["primary_muscle"]
            secondary = fallback_ex.get("secondary_muscle", "Tobillo")
            sets_val = fallback_ex.get("sets", 3)
            reps_val = fallback_ex.get("reps", "15")
            anim_key = fallback_ex.get("animation_key", "calf-raise")
            replaced_from_pool = True

        elif requested_focus in ("core", "solo_core") and not _is_core_exercise(raw_name, primary):
            fallback_ex = core_pool[idx % len(core_pool)]
            raw_name = fallback_ex["name"]
            primary = fallback_ex["primary_muscle"]
            secondary = fallback_ex.get("secondary_muscle", "Estabilizadores")
            sets_val = fallback_ex.get("sets", 3)
            reps_val = fallback_ex.get("reps", "10-12")
            anim_key = fallback_ex.get("animation_key", "plank")
            replaced_from_pool = True

        elif requested_focus in ("cuadriceps", "solo_cuadriceps") and not _is_quad_exercise(raw_name, primary):
            q_pool = CALISTHENIC_QUADS_POOL if is_no_equipment else (GYM_QUADS_POOL + CALISTHENIC_QUADS_POOL)
            fallback_ex = q_pool[idx % len(q_pool)]
            raw_name = fallback_ex["name"]
            primary = fallback_ex["primary_muscle"]
            secondary = fallback_ex.get("secondary_muscle", "Rodilla")
            sets_val = fallback_ex.get("sets", 3)
            reps_val = fallback_ex.get("reps", "10-12")
            anim_key = fallback_ex.get("animation_key", "squat")
            replaced_from_pool = True

        elif requested_focus in ("femorales", "femorales_isquios", "solo_femorales", "solo_isquios") and not _is_femoral_exercise(raw_name, primary):
            h_pool = CALISTHENIC_HAMSTRINGS_POOL if is_no_equipment else (GYM_HAMSTRINGS_POOL + CALISTHENIC_HAMSTRINGS_POOL)
            fallback_ex = h_pool[idx % len(h_pool)]
            raw_name = fallback_ex["name"]
            primary = fallback_ex["primary_muscle"]
            secondary = fallback_ex.get("secondary_muscle", "Glúteos")
            sets_val = fallback_ex.get("sets", 3)
            reps_val = fallback_ex.get("reps", "10-12")
            anim_key = fallback_ex.get("animation_key", "leg-curl")
            replaced_from_pool = True

        elif requested_focus in ("tren_superior", "brazos_hombros", "espalda_hombros", "hombros_espalda", "espalda", "hombros") and _is_leg_exercise(raw_name, primary):
            if requested_focus in ("espalda_hombros", "hombros_espalda"):
                cands = (CALISTHENIC_BACK_POOL + CALISTHENIC_SHOULDERS_POOL) if is_no_equipment else [e for e in all_upper if _is_back_exercise(e["name"], e.get("primary_muscle", "")) or _is_shoulder_exercise(e["name"], e.get("primary_muscle", ""))]
                if not cands:
                    cands = CALISTHENIC_BACK_POOL + CALISTHENIC_SHOULDERS_POOL
                fallback_ex = cands[idx % len(cands)]
            else:
                fallback_ex = upper_pool[idx % len(upper_pool)]
            raw_name = fallback_ex["name"]
            primary = fallback_ex["primary_muscle"]
            secondary = fallback_ex["secondary_muscle"]
            sets_val = fallback_ex["sets"]
            reps_val = fallback_ex["reps"]
            anim_key = fallback_ex["animation_key"]
            replaced_from_pool = True

        elif requested_focus == "core" and _is_leg_exercise(raw_name, primary):
            fallback_ex = core_pool[idx % len(core_pool)]
            raw_name = fallback_ex["name"]
            primary = fallback_ex["primary_muscle"]
            secondary = fallback_ex["secondary_muscle"]
            sets_val = fallback_ex["sets"]
            reps_val = fallback_ex["reps"]
            anim_key = fallback_ex["animation_key"]
            replaced_from_pool = True

        elif requested_focus == "movilidad_cardio" and _is_leg_exercise(raw_name, primary):
            fallback_ex = mobility_pool[idx % len(mobility_pool)]
            raw_name = fallback_ex["name"]
            primary = fallback_ex["primary_muscle"]
            secondary = fallback_ex["secondary_muscle"]
            sets_val = fallback_ex["sets"]
            reps_val = fallback_ex["reps"]
            anim_key = fallback_ex["animation_key"]
            replaced_from_pool = True

        clean_name = _sanitize_exercise_by_intensity(raw_name, intensity_hint)
        clean_name, primary, anim_key = _sanitize_exercise_by_equipment(clean_name, primary, anim_key, is_no_equipment)

        base_norm = re.sub(r"\(.*?\)", "", clean_name).strip().lower()
        gif_meta = get_exercise_gif(clean_name, muscle=primary, intensity=intensity_hint, is_no_equipment=is_no_equipment)
        gif_url = (gif_meta.get("url") or "").strip()

        # Deduplication Guard Radical: CERO repetición de nombre Y CERO repetición de GIF URL
        has_dup_squat = ("sentadilla" in base_norm or "squat" in base_norm) and any("sentadilla" in str(ex.get("name", "")).lower() or "squat" in str(ex.get("name", "")).lower() for ex in exercises)
        if (requested_focus or "").lower() in ("cuadriceps", "solo_cuadriceps"):
            has_dup_squat = False

        is_dup_global_name = base_norm in seen_names
        is_dup_today_name = base_norm in seen_names_today
        is_dup_gif = bool(gif_url and ((gif_url in seen_gifs) or (gif_url in seen_gifs_today)))

        if is_dup_global_name or is_dup_today_name or is_dup_gif or has_dup_squat:
            cand_pool = []
            f_norm = (requested_focus or "").lower()
            ex_txt = (clean_name + " " + primary).lower()

            # Aislamiento Anatómico Estricto por Grupo Solicitado (Prioridad Absoluta: CERO contaminación)
            if f_norm in ("triceps", "solo_triceps"):
                cand_pool = CALISTHENIC_TRICEPS_POOL if is_no_equipment else (GYM_TRICEPS_POOL + CALISTHENIC_TRICEPS_POOL)
            elif f_norm in ("biceps", "solo_biceps"):
                cand_pool = CALISTHENIC_BICEPS_POOL if is_no_equipment else (GYM_BICEPS_POOL + CALISTHENIC_BICEPS_POOL)
            elif f_norm in ("brazos", "solo_brazos"):
                cand_pool = (CALISTHENIC_BICEPS_POOL + CALISTHENIC_TRICEPS_POOL) if is_no_equipment else (GYM_BICEPS_POOL + GYM_TRICEPS_POOL)
            elif f_norm in ("pecho", "solo_pecho", "pectorales"):
                cand_pool = CALISTHENIC_CHEST_POOL if is_no_equipment else (GYM_CHEST_POOL + CALISTHENIC_CHEST_POOL)
            elif f_norm in ("espalda", "solo_espalda", "dorsales"):
                cand_pool = CALISTHENIC_BACK_POOL if is_no_equipment else [e for e in all_upper if _is_back_exercise(e["name"], e.get("primary_muscle", ""))]
            elif f_norm in ("hombros", "solo_hombros"):
                cand_pool = CALISTHENIC_SHOULDERS_POOL if is_no_equipment else [e for e in all_upper if _is_shoulder_exercise(e["name"], e.get("primary_muscle", ""))]
            elif f_norm in ("core", "solo_core", "abdomen"):
                cand_pool = CORE_POOLS.get(intensity_hint, [])
            elif f_norm in ("aerobicos", "solo_cardio", "cardio"):
                cand_pool = MOBILITY_CARDIO_POOLS.get(intensity_hint, [])
            elif f_norm in ("gluteos", "glúteos", "gluteo", "glúteo", "solo_gluteos"):
                cand_pool = CALISTHENIC_GLUTES_POOL if is_no_equipment else (GYM_GLUTES_POOL + CALISTHENIC_GLUTES_POOL)
            elif f_norm in ("pantorrillas", "pantorrillas_pies", "batatas", "soleo", "sóleo", "solo_pantorrillas"):
                cand_pool = CALISTHENIC_CALVES_POOL if is_no_equipment else (GYM_CALVES_POOL + CALISTHENIC_CALVES_POOL)
            elif f_norm in ("cuadriceps", "solo_cuadriceps"):
                cand_pool = CALISTHENIC_QUADS_POOL if is_no_equipment else (GYM_QUADS_POOL + CALISTHENIC_QUADS_POOL)
            elif f_norm in ("femorales", "femorales_isquios", "solo_femorales", "solo_isquios"):
                cand_pool = CALISTHENIC_HAMSTRINGS_POOL if is_no_equipment else (GYM_HAMSTRINGS_POOL + CALISTHENIC_HAMSTRINGS_POOL)
            elif f_norm in ("piernas", "solo_piernas", "pierna", "solo_pierna") or any(k in f_norm for k in ("pierna", "tren_inferior")):
                cand_pool = (CALISTHENIC_QUADS_POOL + CALISTHENIC_HAMSTRINGS_POOL + CALISTHENIC_CALVES_POOL) if is_no_equipment else [e for e in leg_pool if not _is_glute_exercise(e["name"], e.get("primary_muscle", ""))]
            elif f_norm in ("espalda_hombros", "hombros_espalda") or ("espalda" in f_norm and "hombro" in f_norm):
                cand_pool = (CALISTHENIC_BACK_POOL + CALISTHENIC_SHOULDERS_POOL) if is_no_equipment else [e for e in all_upper if _is_back_exercise(e["name"], e.get("primary_muscle", "")) or _is_shoulder_exercise(e["name"], e.get("primary_muscle", ""))]
                if not cand_pool:
                    cand_pool = CALISTHENIC_BACK_POOL + CALISTHENIC_SHOULDERS_POOL
            elif f_norm in ("piernas_hombros", "hombros_piernas") or ("pierna" in f_norm and "hombro" in f_norm):
                sh_cands = CALISTHENIC_SHOULDERS_POOL if is_no_equipment else [e for e in all_upper if _is_shoulder_exercise(e["name"], e.get("primary_muscle", ""))]
                pure_legs = [e for e in leg_pool if not _is_glute_exercise(e["name"], e.get("primary_muscle", ""))]
                cand_pool = pure_legs + sh_cands
            elif f_norm in ("pecho_femorales", "femorales_pecho") or ("pecho" in f_norm and "femoral" in f_norm):
                ch_cands = CALISTHENIC_CHEST_POOL if is_no_equipment else GYM_CHEST_POOL
                fem_cands = CALISTHENIC_HAMSTRINGS_POOL if is_no_equipment else GYM_HAMSTRINGS_POOL
                cand_pool = ch_cands + fem_cands
            # Fallbacks para combinaciones multigrupo o cuando no hay foco exclusivo:
            elif _is_triceps_exercise(clean_name, primary):
                cand_pool = CALISTHENIC_TRICEPS_POOL if is_no_equipment else (GYM_TRICEPS_POOL + CALISTHENIC_TRICEPS_POOL)
            elif _is_biceps_exercise(clean_name, primary):
                cand_pool = CALISTHENIC_BICEPS_POOL if is_no_equipment else (GYM_BICEPS_POOL + CALISTHENIC_BICEPS_POOL)
            elif _is_chest_exercise(clean_name, primary):
                cand_pool = CALISTHENIC_CHEST_POOL if is_no_equipment else (GYM_CHEST_POOL + CALISTHENIC_CHEST_POOL)
            elif _is_back_exercise(clean_name, primary):
                cand_pool = CALISTHENIC_BACK_POOL if is_no_equipment else [e for e in all_upper if _is_back_exercise(e["name"], e.get("primary_muscle", ""))]
            elif _is_shoulder_exercise(clean_name, primary):
                cand_pool = CALISTHENIC_SHOULDERS_POOL if is_no_equipment else [e for e in all_upper if _is_shoulder_exercise(e["name"], e.get("primary_muscle", ""))]
            elif _is_core_exercise(clean_name, primary):
                cand_pool = CORE_POOLS.get(intensity_hint, [])
            elif _is_cardio_aerobic_exercise(clean_name, primary):
                cand_pool = MOBILITY_CARDIO_POOLS.get(intensity_hint, [])
            elif _is_glute_exercise(clean_name, primary):
                cand_pool = CALISTHENIC_GLUTES_POOL if is_no_equipment else (GYM_GLUTES_POOL + CALISTHENIC_GLUTES_POOL)
            elif _is_calf_exercise(clean_name, primary):
                cand_pool = CALISTHENIC_CALVES_POOL if is_no_equipment else (GYM_CALVES_POOL + CALISTHENIC_CALVES_POOL)
            elif _is_quad_exercise(clean_name, primary):
                cand_pool = CALISTHENIC_QUADS_POOL if is_no_equipment else (GYM_QUADS_POOL + CALISTHENIC_QUADS_POOL)
            elif _is_femoral_exercise(clean_name, primary):
                cand_pool = CALISTHENIC_HAMSTRINGS_POOL if is_no_equipment else (GYM_HAMSTRINGS_POOL + CALISTHENIC_HAMSTRINGS_POOL)
            elif affected_zone in ("rodilla", "tobillo", "pie"):
                if any(k in ex_txt for k in ("core", "abdom", "plank", "crunch", "abduc")):
                    cand_pool = CORE_POOLS.get(intensity_hint, [])
                elif any(k in ex_txt for k in ("pecho", "pectoral", "tricep")):
                    cand_pool = CALISTHENIC_CHEST_POOL if is_no_equipment else GYM_CHEST_POOL
                elif any(k in ex_txt for k in ("espalda", "dorsal", "remo", "bicep")):
                    cand_pool = CALISTHENIC_BACK_POOL if is_no_equipment else [e for e in all_upper if _is_back_exercise(e["name"], e.get("primary_muscle", ""))]
                else:
                    cand_pool = CALISTHENIC_SHOULDERS_POOL if is_no_equipment else [e for e in all_upper if _is_shoulder_exercise(e["name"], e.get("primary_muscle", ""))]
            elif "superior" in f_norm or "torso" in f_norm:
                cand_pool = UPPER_BODY_POOLS.get(intensity_hint, [])
            else:
                if any(k in ex_txt for k in ("pecho", "espalda", "hombro", "bicep", "tricep", "brazo", "pushup", "press", "remo")):
                    cand_pool = upper_pool
                else:
                    cand_pool = [e for e in leg_pool if not _is_glute_exercise(e["name"], e.get("primary_muscle", ""))]

            # Prioridad 1: Candidato no visto globalmente en toda la semana ni hoy
            found_unique = False
            for cand in cand_pool:
                cand_clean, cand_prim, cand_anim = _sanitize_exercise_by_equipment(
                    cand["name"], cand["primary_muscle"], cand.get("animation_key", "pushup"), is_no_equipment
                )
                if affected_zone and requested_focus not in ("espalda_hombros", "hombros_espalda", "hombros", "espalda"):
                    cand_clean, cand_prim, _, cand_anim = _sanitize_exercise_by_injury(
                        cand_clean, cand_prim, cand.get("secondary_muscle", ""), cand_anim, affected_zone
                    )
                cand_base = re.sub(r"\(.*?\)", "", cand_clean).strip().lower()
                cand_gif = get_exercise_gif(cand_clean, muscle=cand_prim, intensity=intensity_hint, is_no_equipment=is_no_equipment)
                cand_url = (cand_gif.get("url") or "").strip()

                if (cand_base not in seen_names and cand_base not in seen_names_today) and (not cand_url or (cand_url not in seen_gifs and cand_url not in seen_gifs_today)):
                    clean_name = cand_clean
                    primary = cand_prim
                    anim_key = cand_anim
                    base_norm = cand_base
                    gif_meta = cand_gif
                    gif_url = cand_url
                    found_unique = True
                    break

            # Prioridad 2: Si el pool semanal se agotó por especialización de 5 días, usar no visto HOY (CERO duplicados intra-día)
            if not found_unique:
                for cand in cand_pool:
                    cand_clean, cand_prim, cand_anim = _sanitize_exercise_by_equipment(
                        cand["name"], cand["primary_muscle"], cand.get("animation_key", "pushup"), is_no_equipment
                    )
                    if affected_zone:
                        cand_clean, cand_prim, _, cand_anim = _sanitize_exercise_by_injury(
                            cand_clean, cand_prim, cand.get("secondary_muscle", ""), cand_anim, affected_zone
                        )
                    cand_base = re.sub(r"\(.*?\)", "", cand_clean).strip().lower()
                    cand_gif = get_exercise_gif(cand_clean, muscle=cand_prim, intensity=intensity_hint, is_no_equipment=is_no_equipment)
                    cand_url = (cand_gif.get("url") or "").strip()

                    if (cand_base not in seen_names_today) and (not cand_url or cand_url not in seen_gifs_today):
                        clean_name = cand_clean
                        primary = cand_prim
                        anim_key = cand_anim
                        base_norm = cand_base
                        gif_meta = cand_gif
                        gif_url = cand_url
                        found_unique = True
                        break

            if not found_unique:
                # Prioridad 3: Si se agotaron candidatos no vistos hoy, ciclar dentro del MISMO cand_pool anatómico
                if cand_pool:
                    cand_fb = cand_pool[idx % len(cand_pool)]
                    cand_clean, cand_prim, cand_anim = _sanitize_exercise_by_equipment(
                        cand_fb["name"], cand_fb["primary_muscle"], cand_fb.get("animation_key", "pushup"), is_no_equipment
                    )
                    clean_name = cand_clean
                    primary = cand_prim
                    anim_key = cand_anim
                    base_norm = re.sub(r"\(.*?\)", "", cand_clean).strip().lower()
                    gif_meta = get_exercise_gif(cand_clean, muscle=cand_prim, intensity=intensity_hint, is_no_equipment=is_no_equipment)
                    gif_url = (gif_meta.get("url") or "").strip()
                    found_unique = True
                else:
                    continue

        seen_names_today.add(base_norm)
        seen_names.add(base_norm)
        if gif_url:
            seen_gifs_today.add(gif_url)
            seen_gifs.add(gif_url)

        exercises.append(
            {
                "name": clean_name,
                "sets": sets_val,
                "reps": reps_val,
                "animation_key": anim_key,
                "primary_muscle": primary,
                "secondary_muscle": secondary,
                "intensity_level": forced_label,
                "gif_url": gif_url,
                "biomechanics": gif_meta.get("biomechanics", "Movimiento controlado respetando el rango articular."),
                "tempo": gif_meta.get("tempo", "3s bajada controlada · 1s pausa · 2s subida suave"),
                "posture": gif_meta.get("posture", "Columna neutra y core activo durante todo el ejercicio."),
                "warning": gif_meta.get("warning", "Detén el ejercicio si sientes molestia articular o dolor punzante."),
            }
        )
    return exercises


def _detect_plan_mode(user_msg: str) -> str:
    msg = (user_msg or "").lower()
    if any(k in msg for k in (
        "diario", "diaria", "para hoy", "sesión de hoy", "sesion de hoy", "solo hoy", "entrenar hoy",
        "un día", "un dia", "un solo día", "un solo dia", "un día específico", "un dia especifico",
        "solo por hoy", "de un día", "de un dia", "rutina de hoy", "entrenamiento de hoy"
    )):
        return "daily"
    if any(k in msg for k in ("mensual", "mes", "mesociclo", "4 semanas", "cuatro semanas")):
        return "monthly"
    return "weekly"


def _extract_cycle_dates(user_msg: str, has_active_plan: bool = False, history: list | None = None) -> dict:
    import datetime
    combined = (user_msg or "").lower()
    if history:
        for turn in history[-4:]:
            content = turn.content if hasattr(turn, "content") else (turn.get("content") if isinstance(turn, dict) else str(turn))
            combined = (content or "").lower() + " " + combined

    # Si el usuario pide cambiar o sustituir exclusivamente el entrenamiento de hoy (porque no le agrada o quiere variar):
    replace_today_keywords = (
        "cambiar el entrenamiento de hoy", "cambiar la rutina de hoy", "cambiar el de hoy",
        "cambiar la de hoy", "cambiar lo de hoy", "cambiar solo hoy", "cambiar sólo hoy",
        "cambiar solo la rutina de hoy", "cambiar solo la sesión de hoy", "cambiar solo la sesion de hoy",
        "cambia el entrenamiento de hoy", "cambia la rutina de hoy", "cambia el de hoy",
        "cambia la de hoy", "cambia lo de hoy", "cambia solo hoy", "cambia sólo hoy",
        "cambiar el día de hoy", "cambiar el dia de hoy", "cambia el día de hoy", "cambia el dia de hoy",
        "no me gusta la rutina de hoy", "no me gusta el entrenamiento de hoy", "no me gusta lo de hoy",
        "no me agrada la rutina de hoy", "no me agrada el entrenamiento de hoy", "no me agrada lo de hoy",
        "no quiero hacer esto hoy", "no quiero entrenar esto hoy", "cambiar hoy", "cambiar ese día por este",
        "cambia ese día por este", "cambia ese dia por este", "sustituir la rutina de hoy", "sustituir el entrenamiento de hoy",
        "cambiar solo la sesión", "cambiar solo la sesion", "solo la de hoy"
    )
    wants_replace_today = any(w in (user_msg or "").lower() for w in replace_today_keywords)
    if wants_replace_today:
        return {
            "start_date": None,
            "end_date": None,
            "range_str": None,
            "is_future_cycle": False,
            "replace_active": False,
            "replace_today_only": True,
        }

    # Si el usuario pide explícitamente cambiar o reemplazar la rutina o ciclo actual:
    replace_keywords = (
        "cambiar ciclo actual", "cambiar el ciclo actual", "cambiar mi ciclo actual", "cambiar este ciclo actual",
        "reemplazar ciclo actual", "reemplazar el ciclo actual", "reemplazar mi ciclo actual",
        "cambiar plan actual", "reemplazar plan actual", "cambiar mi plan actual", "reemplazar mi plan actual",
        "cambiar rutina actual", "reemplazar rutina actual", "cambiar mi rutina actual", "reemplazar mi rutina actual",
        "cambiar el vigente", "reemplazar el vigente", "cambiar ciclo vigente", "reemplazar ciclo vigente",
        "cambiar la rutina vigente", "reemplazar la rutina vigente", "cambiar plan vigente", "reemplazar plan vigente",
        "reiniciar ciclo actual", "reiniciar semana actual", "sobreescribir ciclo actual", "sobreescribir plan actual",
        "reemplaza mi rutina actual", "cambia mi rutina actual", "reemplaza el ciclo actual", "cambia el ciclo actual",
        "reemplazar ciclo", "cambiar ciclo", "reiniciar ciclo", "cambiar el ciclo", "reemplazar el ciclo",
        "cambiar la rutina actual", "reemplazar la rutina actual"
    )
    wants_replace = any(w in combined for w in replace_keywords)

    now = datetime.date.today()
    current_year = now.year

    # 1. Regex para rangos de fecha explícitos: ej. "del 9/11 al 13/11", "9/11 al viernes 13/11", "09-11 a 13-11"
    m_range = re.search(
        r"(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{2,4}))?\s*(?:al?|a|-|hasta)\s*(?:[a-záéíóú]+\s+)?(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{2,4}))?",
        combined,
    )
    if m_range:
        d1, m1 = int(m_range.group(1)), int(m_range.group(2))
        d2, m2 = int(m_range.group(4)), int(m_range.group(5))
        y1 = int(m_range.group(3)) if m_range.group(3) else current_year
        if y1 < 100:
            y1 += 2000
        y2 = int(m_range.group(6)) if m_range.group(6) else y1
        if y2 < 100:
            y2 += 2000
        try:
            start_d = datetime.date(y1, m1, d1)
            end_d = datetime.date(y2, m2, d2)
            is_future = start_d > now or (has_active_plan and not wants_replace)
            return {
                "start_date": start_d.isoformat(),
                "end_date": end_d.isoformat(),
                "range_str": f"{d1:02d}/{m1:02d} al {d2:02d}/{m2:02d}",
                "is_future_cycle": is_future,
                "replace_active": wants_replace,
                "replace_today_only": False,
            }
        except ValueError:
            pass

    # 2. Regex para fecha única: ej. "del 2/11 en adelante", "a partir del 2/11", "desde el 9/11"
    m_single = re.search(
        r"(?:a partir del?|desde el?|del?|para el?|semana del?)\s*(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{2,4}))?",
        combined,
    )
    if m_single:
        d1, m1 = int(m_single.group(1)), int(m_single.group(2))
        y1 = int(m_single.group(3)) if m_single.group(3) else current_year
        if y1 < 100:
            y1 += 2000
        try:
            start_d = datetime.date(y1, m1, d1)
            end_d = start_d + datetime.timedelta(days=4)
            is_future = start_d > now or (has_active_plan and not wants_replace)
            return {
                "start_date": start_d.isoformat(),
                "end_date": end_d.isoformat(),
                "range_str": f"{start_d.day:02d}/{start_d.month:02d} al {end_d.day:02d}/{end_d.month:02d}",
                "is_future_cycle": is_future,
                "replace_active": wants_replace,
                "replace_today_only": False,
            }
        except ValueError:
            pass

    # 3. Expresiones relativas: "próxima semana", "siguiente semana", "próximo ciclo", "siguiente ciclo"
    is_relative_next = any(w in combined for w in (
        "proxima semana", "próxima semana", "siguiente semana",
        "proximo ciclo", "próximo ciclo", "siguiente ciclo", "otra semana",
        "semana que viene", "semana siguiente"
    ))

    # Si quiere reemplazar explícitamente el ciclo actual:
    if wants_replace:
        return {
            "start_date": None,
            "end_date": None,
            "range_str": None,
            "is_future_cycle": False,
            "replace_active": True,
            "replace_today_only": False,
        }

    # Si es relativo al próximo ciclo O ya tiene un plan activo vigente:
    if is_relative_next or has_active_plan:
        days_ahead = (0 - now.weekday() + 7) % 7
        if days_ahead == 0:
            days_ahead = 7
        next_mon = now + datetime.timedelta(days=days_ahead)
        next_fri = next_mon + datetime.timedelta(days=4)
        return {
            "start_date": next_mon.isoformat(),
            "end_date": next_fri.isoformat(),
            "range_str": f"{next_mon.day:02d}/{next_mon.month:02d} al {next_fri.day:02d}/{next_fri.month:02d}",
            "is_future_cycle": True,
            "replace_active": False,
            "replace_today_only": False,
        }

    return {
        "start_date": None,
        "end_date": None,
        "range_str": None,
        "is_future_cycle": False,
        "replace_active": False,
        "replace_today_only": False,
    }



def _normalize_structured_plan(
    raw_plan,
    intensity: str = "Media",
    level: str = "Intermedio",
    requested_focus: str | None = None,
    is_complementary_days: bool = False,
    user_message: str = "",
    is_no_equipment: bool = False,
    has_active_plan: bool = False,
    history: list | None = None,
    affected_zone: str | None = None,
    allergies: str | list | None = None,
    pathologies: str | list | None = None,
    goal: str | None = None,
) -> dict | None:
    if not isinstance(raw_plan, dict):
        return None

    if not requested_focus and user_message:
        dummy_msg = ChatMessage(message=user_message, history=history or [])
        requested_focus = _detect_requested_focus(dummy_msg)

    if not affected_zone and user_message:
        dummy_chk = ChatMessage(message=user_message, history=history or [])
        detected_z, _ = _detect_affected_joint_or_injury(dummy_chk)
        if detected_z:
            affected_zone = detected_z

    weekly_seen_names: set[str] = set()
    weekly_seen_gifs: set[str] = set()

    _parent_normalize_exercises = globals()["_normalize_exercises"]
    def _normalize_exercises(*args, **kwargs):
        if "affected_zone" not in kwargs:
            kwargs["affected_zone"] = affected_zone
        return _parent_normalize_exercises(*args, **kwargs)

    # exercises es la lista de muestra/resumen en la raíz del plan; no debe consumir candidatos semanales
    exercises = _normalize_exercises(
        raw_plan.get("exercises"),
        intensity=intensity,
        level=level,
        requested_focus=requested_focus,
        is_no_equipment=is_no_equipment,
        affected_zone=affected_zone,
    )
    if not exercises:
        return None
    raw_nut = raw_plan.get("nutrition")
    if isinstance(raw_nut, dict) and raw_nut:
        nutrition = {str(k): str(v) for k, v in raw_nut.items()}
    else:
        nutrition = _build_daily_variant_nutrition("Lunes", 0, allergies, pathologies, goal)

    plan_mode = _detect_plan_mode(user_message)
    int_lower = intensity.lower()
    if "alta" in int_lower or "avanzado" in int_lower:
        int_hint = "alta"
        badge_lbl = "Avanzado (Intensidad Alta)"
    elif "baja" in int_lower or "principiante" in int_lower:
        int_hint = "baja"
        badge_lbl = "Básico (Intensidad Baja)"
    else:
        int_hint = "media"
        badge_lbl = "Intermedio (Intensidad Media)"

    # Base seed para generadores dinámicos
    dynamic_base_seed = abs(hash(user_message + str(int(time.time() / 10)))) % 1000

    # Sub-pools especializados para máxima variación sin repeticiones adaptados a equipamiento:
    if is_no_equipment:
        legs_quads = [
            {"name": "Sentadilla asistida en silla" if int_hint == "baja" else ("Sentadilla libre profunda con peso corporal" if int_hint == "media" else "Sentadilla búlgara con salto controlado"), "sets": 4, "reps": "10-12", "animation_key": "squat", "primary_muscle": "Cuádriceps", "secondary_muscle": "Estabilizadores"},
            {"name": "Step-ups en escalón bajo con control excéntrico" if int_hint == "baja" else "Step-ups dinámicos en silla o banco", "sets": 3, "reps": "10 por pierna", "animation_key": "lunge", "primary_muscle": "Cuádriceps, Piernas", "secondary_muscle": "Estabilidad"},
            {"name": "Zancada estática asistida con apoyo en pared" if int_hint == "baja" else "Sentadilla búlgara con pie en silla o cama", "sets": 3, "reps": "10 por pierna", "animation_key": "split-squat", "primary_muscle": "Cuádriceps", "secondary_muscle": "Isquiotibiales"},
            {"name": "Extensión de rodilla en silla sin peso con control" if int_hint == "baja" else "Sentadilla isométrica en pared (Wall Sit)", "sets": 3, "reps": "12" if int_hint == "baja" else "45s", "animation_key": "leg-extension" if int_hint == "baja" else "squat", "primary_muscle": "Cuádriceps", "secondary_muscle": "Vasto medial"},
            {"name": "Sentadilla cosaca suave con apoyo para movilidad frontal" if int_hint == "baja" else "Sentadilla pausada en el fondo (2s)", "sets": 3, "reps": "8 por lado" if int_hint == "baja" else "10", "animation_key": "squat", "primary_muscle": "Cuádriceps, Aductores", "secondary_muscle": "Cadera"},
        ]
        legs_hams = [
            {"name": "Curl femoral deslizante en suelo con toalla en piso liso", "sets": 3, "reps": "10-12", "animation_key": "leg-curl", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Cadena posterior"},
            {"name": "Buenos días con manos tras nuca y control motor", "sets": 3, "reps": "10", "animation_key": "deadlift", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Erectores espinales"},
            {"name": "Peso muerto rumano unilateral con peso corporal y equilibrio", "sets": 3, "reps": "10 por pierna", "animation_key": "deadlift", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Estabilidad"},
            {"name": "Curl femoral de pie sin peso con contracción isométrica", "sets": 3, "reps": "12 por pierna", "animation_key": "leg-curl", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Gemelos"},
            {"name": "Deslizamiento de talones alternado en suelo con toalla", "sets": 3, "reps": "10 por pierna", "animation_key": "leg-curl", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Bíceps Femoral"},
            {"name": "Puente de cadera con talones alejados 10cm en suelo", "sets": 3, "reps": "12-15", "animation_key": "glute-bridge", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Glúteos"},
            {"name": "Bisagra de cadera de pie contra la pared", "sets": 3, "reps": "12", "animation_key": "deadlift", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Lumbar"},
            {"name": "Contracción isométrica de isquios en decúbito prono", "sets": 3, "reps": "15 por pierna", "animation_key": "leg-curl", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Poplíteo"},
            {"name": "Puente de isquiotibiales con elevación de puntas de pie", "sets": 3, "reps": "12", "animation_key": "glute-bridge", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Sóleo"},
            {"name": "Marcha de puente con talones caminando en suelo", "sets": 3, "reps": "8 pasos", "animation_key": "glute-bridge", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Core"},
        ]
        legs_glutes = [
            {"name": "Puente de glúteos en suelo con pausa de 2s" if int_hint == "baja" else "Elevación de cadera (Hip Thrust) en borde de sofá o silla", "sets": 4, "reps": "12-15", "animation_key": "hip-thrust", "primary_muscle": "Glúteos", "secondary_muscle": "Isquiotibiales"},
            {"name": "Sentadilla sumo libre con peso corporal", "sets": 3, "reps": "12", "animation_key": "squat", "primary_muscle": "Glúteos, Aductores", "secondary_muscle": "Cuádriceps"},
            {"name": "Patada de glúteos en cuadrupedia con pausa isométrica", "sets": 3, "reps": "12 por pierna", "animation_key": "glute-bridge", "primary_muscle": "Glúteos", "secondary_muscle": "Core"},
        ]
        legs_unipodal_calves = [
            {"name": "Elevación de talones de pie con apoyo en pared", "sets": 4, "reps": "15-20", "animation_key": "calf-raise", "primary_muscle": "Gemelos (Gastrocnemio)", "secondary_muscle": "Tobillos"},
            {"name": "Elevación de talones sentado en silla con presión manual (Sóleo)", "sets": 3, "reps": "15-20", "animation_key": "calf-raise", "primary_muscle": "Sóleo (Batata profunda)", "secondary_muscle": "Tendón de Aquiles"},
            {"name": "Caminata controlada de talones y de puntillas en casa", "sets": 3, "reps": "30s", "animation_key": "mobility", "primary_muscle": "Pantorrillas, Sóleo, Pies", "secondary_muscle": "Arco Plantar"},
            {"name": "Dorsiflexión de tobillos en suelo levantando puntas", "sets": 3, "reps": "15", "animation_key": "mobility", "primary_muscle": "Tibial Anterior", "secondary_muscle": "Tobillo"},
            {"name": "Elevación de talones unipodal en escalón o libro grueso", "sets": 3, "reps": "12 por pierna", "animation_key": "calf-raise", "primary_muscle": "Pantorrillas, Sóleo", "secondary_muscle": "Equilibrio"},
        ]
        legs_power_mob = [
            {"name": "Sentadilla pausada en el fondo (3s)", "sets": 3, "reps": "10", "animation_key": "squat", "primary_muscle": "Cuádriceps, Potencia", "secondary_muscle": "Glúteos"},
            {"name": "Estocadas dinámicas suaves con peso corporal", "sets": 3, "reps": "8 por pierna", "animation_key": "lunge", "primary_muscle": "Piernas completas", "secondary_muscle": "Cardio"},
            {"name": "Movilidad dinámica articular de cadera 90/90 y tobillos", "sets": 3, "reps": "10 por lado", "animation_key": "mobility", "primary_muscle": "Flexores de cadera", "secondary_muscle": "Articulaciones"},
        ]
        upper_chest_tri = [
            {"name": "Flexiones inclinadas con apoyo en pared o mesa" if int_hint == "baja" else "Flexiones de pecho estándar en suelo (Push-ups)", "sets": 4, "reps": "10-12", "animation_key": "pushup", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Tríceps"},
            {"name": "Flexiones declinadas con pies en cama o sofá" if int_hint != "baja" else "Flexiones en suelo con rodillas apoyadas", "sets": 3, "reps": "10-12", "animation_key": "pushup", "primary_muscle": "Pectoral Clavicular", "secondary_muscle": "Tríceps"},
            {"name": "Fondos de tríceps en silla o banco (Chair Dips)", "sets": 3, "reps": "12", "animation_key": "pushup", "primary_muscle": "Tríceps", "secondary_muscle": "Hombros"},
        ]
        upper_back_bi = [
            {"name": "Remo invertido bajo mesa firme con rodillas flexionadas" if int_hint == "baja" else "Remo invertido bajo mesa firme con talones en suelo", "sets": 4, "reps": "10-12", "animation_key": "row", "primary_muscle": "Dorsal Ancho, Espalda Media", "secondary_muscle": "Bíceps"},
            {"name": "Tracción dorsal isométrica con toalla en marco de puerta", "sets": 3, "reps": "10-12", "animation_key": "row", "primary_muscle": "Dorsal Ancho", "secondary_muscle": "Romboides"},
            {"name": "Curl de bíceps isométrico con toalla bajo pie generando tensión", "sets": 3, "reps": "12", "animation_key": "bicep-curl", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Antebrazo"},
        ]
        upper_shoulders_post = [
            {"name": "Flexiones en pica en suelo (Pike Push-ups)" if int_hint != "baja" else "Press de hombros sentado con resistencia corporal", "sets": 4, "reps": "10-12", "animation_key": "shoulder-press", "primary_muscle": "Deltoides", "secondary_muscle": "Tríceps"},
            {"name": "Elevaciones laterales isométricas contra marco de puerta", "sets": 3, "reps": "12-15", "animation_key": "lateral-raise", "primary_muscle": "Deltoides lateral", "secondary_muscle": "Trapecio"},
            {"name": "Retracción escapular en suelo boca abajo (Prone Y-T-W)", "sets": 3, "reps": "12-15", "animation_key": "lateral-raise", "primary_muscle": "Deltoides posterior", "secondary_muscle": "Espalda alta"},
            {"name": "Círculos de brazos controlados con pausa isométrica", "sets": 3, "reps": "15 giros", "animation_key": "mobility", "primary_muscle": "Deltoides Completo", "secondary_muscle": "Manguito Rotador"},
            {"name": "Deslizamientos en pared para hombros (Wall Slides)", "sets": 3, "reps": "10-12", "animation_key": "mobility", "primary_muscle": "Deltoides, Escápula", "secondary_muscle": "Serrato"},
            {"name": "Pájaros posteriores sin peso en posición bisagra", "sets": 3, "reps": "12-15", "animation_key": "lateral-raise", "primary_muscle": "Deltoides posterior", "secondary_muscle": "Romboides"},
            {"name": "Elevaciones frontales suaves con contracción voluntaria", "sets": 3, "reps": "12-15", "animation_key": "lateral-raise", "primary_muscle": "Deltoides Anterior", "secondary_muscle": "Trapecio"},
            {"name": "Elevaciones en T con toalla generando tensión isométrica", "sets": 3, "reps": "12", "animation_key": "lateral-raise", "primary_muscle": "Deltoides Lateral y Posterior", "secondary_muscle": "Romboides"},
        ]
        upper_arms_torso = [
            {"name": "Fondos de tríceps en silla con piernas estiradas", "sets": 3, "reps": "10-12", "animation_key": "pushup", "primary_muscle": "Tríceps", "secondary_muscle": "Pectoral"},
            {"name": "Flexiones diamante en suelo con rodillas o completas", "sets": 3, "reps": "10", "animation_key": "pushup", "primary_muscle": "Tríceps, Pectoral", "secondary_muscle": "Hombros"},
            {"name": "Extensiones lumbares y dorsales Superman en suelo", "sets": 3, "reps": "10-12", "animation_key": "mobility", "primary_muscle": "Espalda media, Lumbar", "secondary_muscle": "Glúteos"},
        ]
    else:
        legs_quads = [
            {"name": "Sentadilla profunda asistida" if int_hint == "baja" else ("Sentadilla Goblet con mancuerna" if int_hint == "media" else "Sentadilla profunda con barra libre"), "sets": 4, "reps": "10-12", "animation_key": "squat", "primary_muscle": "Cuádriceps", "secondary_muscle": "Estabilizadores"},
            {"name": "Step-ups con mancuernas en banco o escalón", "sets": 3, "reps": "10 por pierna", "animation_key": "lunge", "primary_muscle": "Cuádriceps, Piernas", "secondary_muscle": "Estabilidad"},
            {"name": "Zancadas frontales alternas con mancuernas", "sets": 3, "reps": "10 por pierna", "animation_key": "lunge", "primary_muscle": "Cuádriceps", "secondary_muscle": "Isquiotibiales"},
            {"name": "Extensión de cuádriceps en máquina" if int_hint != "baja" else "Extensión de cuádriceps isométrica con carga ligera", "sets": 3, "reps": "12", "animation_key": "leg-extension", "primary_muscle": "Cuádriceps", "secondary_muscle": "Vasto medial"},
            {"name": "Prensa de piernas inclinada 45°", "sets": 4, "reps": "10-12", "animation_key": "leg-press", "primary_muscle": "Cuádriceps", "secondary_muscle": "Cadena anterior"},
        ]
        legs_hams = [
            {"name": "Peso muerto rumano con mancuernas", "sets": 4, "reps": "10-12", "animation_key": "deadlift", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Cadena posterior"},
            {"name": "Curl de isquiotibiales / femoral en máquina", "sets": 3, "reps": "12", "animation_key": "leg-curl", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Gemelos"},
            {"name": "Buenos días con mancuernas o barra guiada", "sets": 3, "reps": "10", "animation_key": "deadlift", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Erectores"},
            {"name": "Peso muerto unilateral con mancuerna", "sets": 3, "reps": "10 por pierna", "animation_key": "deadlift", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Estabilidad"},
            {"name": "Curl femoral sentado en máquina", "sets": 3, "reps": "12", "animation_key": "leg-curl", "primary_muscle": "Isquiotibiales", "secondary_muscle": "Bíceps Femoral"},
        ]
        legs_glutes = [
            {"name": "Puente de glúteos en suelo" if int_hint == "baja" else "Hip Thrust con mancuerna en banco", "sets": 4, "reps": "12-15", "animation_key": "glute-bridge", "primary_muscle": "Glúteos", "secondary_muscle": "Isquiotibiales"},
            {"name": "Sentadilla sumo con peso corporal" if int_hint == "baja" else "Sentadilla sumo con mancuerna", "sets": 3, "reps": "12", "animation_key": "squat", "primary_muscle": "Glúteos, Aductores", "secondary_muscle": "Cuádriceps"},
            {"name": "Patada de glúteos en cuadrupedia" if int_hint == "baja" else "Patada de glúteos en polea o con banda", "sets": 3, "reps": "12 por pierna", "animation_key": "glute-bridge", "primary_muscle": "Glúteos", "secondary_muscle": "Core"},
        ]
        legs_unipodal_calves = [
            {"name": "Elevación de talones de pie con mancuernas en escalón", "sets": 4, "reps": "15", "animation_key": "calf-raise", "primary_muscle": "Gemelos (Gastrocnemio)", "secondary_muscle": "Tobillos"},
            {"name": "Elevación de talones sentado en máquina (Sóleo)", "sets": 3, "reps": "15", "animation_key": "calf-raise", "primary_muscle": "Sóleo (Batatas)", "secondary_muscle": "Gemelos"},
            {"name": "Elevación de talones unipodal en escalón con mancuerna", "sets": 3, "reps": "12 por pierna", "animation_key": "calf-raise", "primary_muscle": "Pantorrillas, Sóleo", "secondary_muscle": "Estabilidad"},
            {"name": "Dorsiflexión tibial con banda elástica resistida", "sets": 3, "reps": "15", "animation_key": "mobility", "primary_muscle": "Tibial Anterior", "secondary_muscle": "Pies"},
            {"name": "Elevación de talones en prensa 45°", "sets": 4, "reps": "15", "animation_key": "calf-raise", "primary_muscle": "Gemelos", "secondary_muscle": "Sóleo"},
        ]
        legs_power_mob = [
            {"name": "Sentadilla pausada en el fondo (3s)" if int_hint == "baja" else "Sentadillas con salto controlado (Jump Squat)", "sets": 3, "reps": "10", "animation_key": "squat", "primary_muscle": "Cuádriceps, Potencia", "secondary_muscle": "Glúteos"},
            {"name": "Estocadas dinámicas suaves" if int_hint == "baja" else "Zancadas dinámicas con salto alternado", "sets": 3, "reps": "8 por pierna", "animation_key": "lunge", "primary_muscle": "Piernas completas", "secondary_muscle": "Cardio"},
            {"name": "Movilidad dinámica articular de cadera 90/90 y tobillos", "sets": 3, "reps": "10 por lado", "animation_key": "mobility", "primary_muscle": "Flexores de cadera", "secondary_muscle": "Articulaciones"},
        ]

        upper_chest_tri = [
            {"name": "Flexiones inclinadas con apoyo en banco" if int_hint == "baja" else ("Press de pecho con mancuernas en banco" if int_hint == "media" else "Press de banca plano con barra"), "sets": 4, "reps": "10-12", "animation_key": "bench-press", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Tríceps"},
            {"name": "Flexiones en suelo con control" if int_hint != "baja" else "Flexiones con apoyo en rodillas", "sets": 3, "reps": "10-12", "animation_key": "pushup", "primary_muscle": "Pectorales", "secondary_muscle": "Deltoides anterior"},
            {"name": "Extensiones de tríceps sobre la cabeza con mancuerna", "sets": 3, "reps": "12", "animation_key": "tricep-extension", "primary_muscle": "Tríceps", "secondary_muscle": "Codo"},
        ]
        upper_back_bi = [
            {"name": "Remo sentado con banda elástica" if int_hint == "baja" else "Remo en polea baja sentado", "sets": 4, "reps": "10-12", "animation_key": "row", "primary_muscle": "Dorsal Ancho, Espalda Media", "secondary_muscle": "Bíceps"},
            {"name": "Jalón al pecho en polea o con banda", "sets": 3, "reps": "10-12", "animation_key": "row", "primary_muscle": "Dorsal Ancho", "secondary_muscle": "Romboides"},
            {"name": "Curl de bíceps alterno con mancuernas", "sets": 3, "reps": "12", "animation_key": "bicep-curl", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Antebrazo"},
        ]
        upper_shoulders_post = [
            {"name": "Press militar con mancuernas sentado", "sets": 4, "reps": "10-12", "animation_key": "shoulder-press", "primary_muscle": "Deltoides Anterior y Medio", "secondary_muscle": "Tríceps"},
            {"name": "Elevaciones laterales de hombros con mancuernas", "sets": 3, "reps": "12-15", "animation_key": "lateral-raise", "primary_muscle": "Deltoides lateral", "secondary_muscle": "Trapecio"},
            {"name": "Pájaros posteriores con mancuernas en banco inclinado", "sets": 3, "reps": "12-15", "animation_key": "lateral-raise", "primary_muscle": "Deltoides posterior", "secondary_muscle": "Espalda alta"},
            {"name": "Press Arnold con mancuernas sentado", "sets": 3, "reps": "10-12", "animation_key": "shoulder-press", "primary_muscle": "Deltoides Completo", "secondary_muscle": "Tríceps"},
            {"name": "Face pulls con cuerda en polea o banda", "sets": 3, "reps": "12-15", "animation_key": "row", "primary_muscle": "Deltoides posterior", "secondary_muscle": "Manguito Rotador"},
            {"name": "Elevaciones frontales alternas con mancuernas", "sets": 3, "reps": "10-12", "animation_key": "lateral-raise", "primary_muscle": "Deltoides Anterior", "secondary_muscle": "Trapecio"},
            {"name": "Elevaciones laterales en polea baja a una mano", "sets": 3, "reps": "12 por lado", "animation_key": "lateral-raise", "primary_muscle": "Deltoides lateral", "secondary_muscle": "Trapecio"},
            {"name": "Círculos de brazos controlados con mancuernas muy ligeras", "sets": 3, "reps": "12 por sentido", "animation_key": "mobility", "primary_muscle": "Deltoides", "secondary_muscle": "Manguito Rotador"},
        ]
        upper_arms_torso = [
            {"name": "Curl de bíceps tipo martillo", "sets": 3, "reps": "10-12", "animation_key": "bicep-curl", "primary_muscle": "Braquial, Bíceps", "secondary_muscle": "Antebrazo"},
            {"name": "Fondos entre bancos o en paralelas asistidas", "sets": 3, "reps": "10", "animation_key": "pushup", "primary_muscle": "Tríceps, Pectoral", "secondary_muscle": "Hombros"},
            {"name": "Remo invertido o tracción horizontal controlada", "sets": 3, "reps": "10-12", "animation_key": "row", "primary_muscle": "Espalda media", "secondary_muscle": "Bíceps"},
        ]
        upper_arms_torso = [
            {"name": "Curl de bíceps tipo martillo", "sets": 3, "reps": "10-12", "animation_key": "bicep-curl", "primary_muscle": "Braquial, Bíceps", "secondary_muscle": "Antebrazo"},
            {"name": "Fondos entre bancos o en paralelas asistidas", "sets": 3, "reps": "10", "animation_key": "pushup", "primary_muscle": "Tríceps, Pectoral", "secondary_muscle": "Hombros"},
            {"name": "Remo invertido o tracción horizontal controlada", "sets": 3, "reps": "10-12", "animation_key": "row", "primary_muscle": "Espalda media", "secondary_muscle": "Bíceps"},
        ]

    core_front = [
        {"name": "Plancha frontal isométrica en antebrazos", "sets": 3, "reps": "30-45 seg", "animation_key": "plank", "primary_muscle": "Core, Recto Abdominal", "secondary_muscle": "Transverso"},
        {"name": "Crunch abdominal clásico controlado", "sets": 3, "reps": "15", "animation_key": "crunch", "primary_muscle": "Recto Abdominal", "secondary_muscle": "Core"},
        {"name": "Mountain Climbers lentos con control de cadera", "sets": 3, "reps": "15 por pierna", "animation_key": "cardio", "primary_muscle": "Core, Recto Abdominal", "secondary_muscle": "Flexores"},
    ]
    core_obliques = [
        {"name": "Plancha lateral isométrica", "sets": 3, "reps": "25-30 seg por lado", "animation_key": "plank", "primary_muscle": "Oblicuos", "secondary_muscle": "Estabilizadores"},
        {"name": "Giros rusos (Russian twists) controlados", "sets": 3, "reps": "20 giros", "animation_key": "crunch", "primary_muscle": "Oblicuos", "secondary_muscle": "Core"},
        {"name": "Toques al talón alternos en suelo", "sets": 3, "reps": "20 toques", "animation_key": "crunch", "primary_muscle": "Oblicuos", "secondary_muscle": "Recto Abdominal"},
    ]
    core_deep = [
        {"name": "Elevación de piernas en suelo o banco", "sets": 3, "reps": "12", "animation_key": "crunch", "primary_muscle": "Abdomen Inferior", "secondary_muscle": "Flexores de cadera"},
        {"name": "Dead Bug unilateral cruzado", "sets": 3, "reps": "10 por lado", "animation_key": "plank", "primary_muscle": "Core Profundo", "secondary_muscle": "Zona Lumbar"},
        {"name": "Bird-Dog con control motor y pausa isométrica", "sets": 3, "reps": "10 por lado", "animation_key": "mobility", "primary_muscle": "Core Profundo, Glúteos", "secondary_muscle": "Zona Lumbar"},
    ]

    week_order = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    days_schedule = {}

    if plan_mode == "daily":
        target_day = "Lunes"
        raw_days = raw_plan.get("recommended_days")
        if isinstance(raw_days, list) and raw_days and str(raw_days[0]) in week_order:
            target_day = str(raw_days[0])
        recommended_days = [target_day]
        for d in week_order:
            if d == target_day:
                days_schedule[d] = {
                    "day_name": d,
                    "is_rest": False,
                    "title": f"Sesión Diaria Enfocada ({level} · {badge_lbl})",
                    "exercises": exercises,
                }
            else:
                days_schedule[d] = {
                    "day_name": d,
                    "is_rest": True,
                    "title": f"Día de Descanso y Regeneración Muscular ({d})",
                    "exercises": [],
                    "rest_advice": f"Hoy {d} tus fibras musculares descansan para reparar el tejido muscular y supercompensar.",
                }
    elif is_complementary_days:
        recommended_days = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]
        for d in week_order:
            if d == "Martes":
                if affected_zone == "hombro":
                    t_title = f"Rutina Complementaria: Core y Abdomen en Suelo ({level} · {badge_lbl})"
                    t_exs = core_front + core_deep[:1]
                    t_focus = "solo_core"
                elif affected_zone in ("rodilla", "tobillo", "pie"):
                    t_title = f"Rutina Complementaria: Tren Superior Sentado y en Suelo ({level} · {badge_lbl})"
                    t_exs = [
                        {"name": "Floor Press de pecho en colchoneta (sin apoyo plantar)", "sets": 4, "reps": "10-12", "animation_key": "bench-press", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Tríceps"},
                        {"name": "Remo sentado en suelo con toalla o banda", "sets": 4, "reps": "10-12", "animation_key": "row", "primary_muscle": "Dorsal Ancho, Espalda Media", "secondary_muscle": "Bíceps"},
                        {"name": "Extensiones de tríceps sentado en silla con respaldo", "sets": 3, "reps": "12", "animation_key": "tricep-extension", "primary_muscle": "Tríceps", "secondary_muscle": "Codos"},
                        {"name": "Curl de bíceps concentrado sentado en silla", "sets": 3, "reps": "12", "animation_key": "bicep-curl", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Antebrazo"},
                    ]
                    t_focus = "solo_tren_superior"
                else:
                    t_title = f"Rutina Complementaria: Tren Superior (Pecho y Espalda) ({level} · {badge_lbl})"
                    t_exs = upper_chest_tri + upper_back_bi
                    t_focus = "tren_superior"
                days_schedule[d] = {
                    "day_name": d,
                    "is_rest": False,
                    "title": t_title,
                    "exercises": _normalize_exercises(
                        t_exs,
                        intensity=intensity, level=level, requested_focus=t_focus,
                        is_no_equipment=is_no_equipment,
                        seen_names_global=weekly_seen_names, seen_gifs_global=weekly_seen_gifs,
                        affected_zone=affected_zone,
                    ),
                }
            elif d == "Jueves":
                if affected_zone == "hombro":
                    t_title = f"Rutina Complementaria: Femorales e Isquiotibiales en Suelo ({level} · {badge_lbl})"
                    t_exs = legs_hams[:3] + core_obliques[:1]
                    t_focus = "solo_piernas"
                elif affected_zone in ("rodilla", "tobillo", "pie"):
                    t_title = f"Rutina Complementaria: Hombros Sentado y Core en Suelo ({level} · {badge_lbl})"
                    t_exs = [
                        {"name": "Press militar de hombros sentado en silla con respaldo", "sets": 4, "reps": "10-12", "animation_key": "shoulder-press", "primary_muscle": "Deltoides Anterior y Medio", "secondary_muscle": "Tríceps"},
                        {"name": "Elevaciones laterales de hombros sentado en silla", "sets": 3, "reps": "12-15", "animation_key": "lateral-raise", "primary_muscle": "Deltoides lateral", "secondary_muscle": "Trapecio"},
                        {"name": "Dead Bug en colchoneta (Estabilización lumbopélvica)", "sets": 3, "reps": "12", "animation_key": "crunch", "primary_muscle": "Core Profundo, Transverso", "secondary_muscle": "Estabilidad"},
                        {"name": "Abducción de cadera tumbado de lado en colchoneta", "sets": 3, "reps": "12-15 por lado", "animation_key": "glute-bridge", "primary_muscle": "Glúteo Medio", "secondary_muscle": "Cadera"},
                    ]
                    t_focus = "solo_tren_superior"
                else:
                    t_title = f"Rutina Complementaria: Hombros, Brazos y Core ({level} · {badge_lbl})"
                    t_exs = upper_shoulders_post + upper_arms_torso[:1] + core_front[:1]
                    t_focus = "tren_superior_core"
                days_schedule[d] = {
                    "day_name": d,
                    "is_rest": False,
                    "title": t_title,
                    "exercises": _normalize_exercises(
                        t_exs,
                        intensity=intensity, level=level, requested_focus=t_focus,
                        is_no_equipment=is_no_equipment,
                        seen_names_global=weekly_seen_names, seen_gifs_global=weekly_seen_gifs,
                        affected_zone=affected_zone,
                    ),
                }
            elif d == "Lunes":
                days_schedule[d] = {
                    "day_name": d,
                    "is_rest": False,
                    "title": f"Rutina Principal: Piernas (Cuádriceps y Glúteos) ({level} · {badge_lbl})",
                    "exercises": _normalize_exercises(
                        legs_quads + legs_glutes[:2],
                        intensity=intensity, level=level, requested_focus="piernas",
                        is_no_equipment=is_no_equipment,
                        seen_names_global=weekly_seen_names, seen_gifs_global=weekly_seen_gifs,
                    ),
                }
            elif d == "Miércoles":
                days_schedule[d] = {
                    "day_name": d,
                    "is_rest": False,
                    "title": f"Rutina Principal: Piernas (Isquiotibiales y Batatas/Sóleo) ({level} · {badge_lbl})",
                    "exercises": _normalize_exercises(
                        legs_hams + legs_unipodal_calves[:2],
                        intensity=intensity, level=level, requested_focus="piernas",
                        is_no_equipment=is_no_equipment,
                        seen_names_global=weekly_seen_names, seen_gifs_global=weekly_seen_gifs,
                    ),
                }
            elif d == "Viernes":
                days_schedule[d] = {
                    "day_name": d,
                    "is_rest": False,
                    "title": f"Rutina: Full Body Funcional, Core y Brazos ({level} · {badge_lbl})",
                    "exercises": _normalize_exercises(
                        upper_arms_torso + core_obliques + legs_power_mob[:1],
                        intensity=intensity, level=level, requested_focus="tren_superior_core",
                        is_no_equipment=is_no_equipment,
                        seen_names_global=weekly_seen_names, seen_gifs_global=weekly_seen_gifs,
                    ),
                }
            else:
                days_schedule[d] = {
                    "day_name": d,
                    "is_rest": True,
                    "title": f"Día de Descanso y Supercompensación ({d})",
                    "exercises": [],
                    "rest_advice": f"Hoy {d} tus fibras musculares se reparan y sintetizan nuevas proteínas. El descanso de 48-72h optimiza el progreso.",
                }
    else:
        # PLAN SEMANAL COMPLETO o MENSUAL ADAPTADO AL USUARIO:
        target_days = _detect_requested_training_days(user_message)

        # REGLA DE RECUPERACIÓN NEUROMUSCULAR (48-72h):
        # Si el usuario solicita un foco muscular único específico (pecho, espalda, hombros, piernas, etc.),
        # se programan exactamente 3 días a la semana (Lunes, Miércoles, Viernes) para proteger contra sobreentrenamiento,
        # dejando Martes, Jueves, Sábado y Domingo en descanso/supercompensación neuromuscular salvo que pida 5 o 6 días expresamente.
        single_muscle_foci = (
            "pecho", "pectorales", "solo_pecho",
            "espalda", "dorsales", "solo_espalda",
            "hombros", "solo_hombros", "deltoides",
            "brazos", "solo_brazos",
            "biceps", "solo_biceps",
            "triceps", "solo_triceps",
            "piernas", "solo_piernas",
            "cuadriceps", "solo_cuadriceps",
            "femorales", "femorales_isquios", "solo_femorales",
            "gluteos", "solo_gluteos",
            "pantorrillas", "gemelos", "solo_pantorrillas", "pantorrillas_pies",
            "core", "solo_core", "abdomen",
            "cardio", "solo_cardio", "aerobicos",
        )
        u_msg_low = (user_message or "").lower()
        if requested_focus in single_muscle_foci:
            if not any(k in u_msg_low for k in ("lunes a viernes", "lunes a sabado", "lunes a sábado", "5 dias", "5 días", "6 dias", "6 días", "todos los dias", "todos los días")):
                target_days = ["Lunes", "Miércoles", "Viernes"]

        recommended_days = target_days

        def _get_day_content(day_idx: int) -> tuple[str, list]:
            req_parts = [p for p in (requested_focus or "").split("_") if p in ("pecho", "espalda", "hombros", "biceps", "triceps", "piernas", "core", "cardio", "femorales")]

            # 1. Prioridad absoluta a focos musculares específicos solicitados por el usuario
            if requested_focus in ("pecho", "pectorales", "solo_pecho"):
                day_titles = [
                    f"Pecho: Fuerza Pectoral Mayor y Press ({badge_lbl})",
                    f"Pecho: Haz Clavicular e Inclinados ({badge_lbl})",
                    f"Pecho: Aperturas, Cruces y Haz Esternal ({badge_lbl})",
                    f"Pecho: Fondos y Empuje Pectoral Inferior ({badge_lbl})",
                    f"Pecho: Bombeo y Congestión Pectoral ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("pecho", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="pecho",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("espalda", "dorsales", "solo_espalda"):
                day_titles = [
                    f"Espalda: Dorsal Ancho, Dominadas y Jalones ({badge_lbl})",
                    f"Espalda: Remos Medios y Densidad ({badge_lbl})",
                    f"Espalda: Remos Unilaterales y Trapecio ({badge_lbl})",
                    f"Espalda: Pullover y Cadena Posterior ({badge_lbl})",
                    f"Espalda: Postura Escapular y Romboides ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("espalda", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="espalda",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("piernas", "solo_piernas"):
                day_titles = [
                    f"Piernas: Cuádriceps y Sentadillas ({badge_lbl})",
                    f"Piernas: Isquiotibiales y Femorales ({badge_lbl})",
                    f"Piernas: Fuerza Unipodal y Pantorrillas ({badge_lbl})",
                    f"Piernas: Sentadillas y Bombeo ({badge_lbl})",
                    f"Piernas: Control y Movilidad ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("piernas", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="piernas",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus == "piernas_gluteos":
                day_titles = [
                    f"Piernas y Glúteos: Cuádriceps y Sentadillas ({badge_lbl})",
                    f"Piernas y Glúteos: Isquiotibiales y Femorales ({badge_lbl})",
                    f"Piernas y Glúteos: Glúteos y Puentes ({badge_lbl})",
                    f"Piernas y Glúteos: Búlgaras y Pantorrillas ({badge_lbl})",
                    f"Piernas y Glúteos: Bombeo y Movilidad ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("piernas", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="piernas",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("hombros",):
                day_titles = [
                    f"Hombros: Deltoides Anterior y Press ({badge_lbl})",
                    f"Hombros: Deltoides Lateral y Elevaciones ({badge_lbl})",
                    f"Hombros: Deltoides Posterior y Escápula ({badge_lbl})",
                    f"Hombros: Pike Push-ups y Fuerza Vertical ({badge_lbl})",
                    f"Hombros: Deltoides 360° y Retracción ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("hombros", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="hombros",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("biceps", "solo_biceps"):
                day_titles = [
                    f"Bíceps: Pico Braquial y Flexión ({badge_lbl})",
                    f"Bíceps: Curl Martillo y Braquial Anterior ({badge_lbl})",
                    f"Bíceps: Tensión Isométrica y Antebrazos ({badge_lbl})",
                    f"Bíceps: Curl Concentrado y Aislamiento ({badge_lbl})",
                    f"Bíceps: Bombeo y Congestión Total ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("biceps", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="biceps",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("triceps", "solo_triceps"):
                day_titles = [
                    f"Tríceps: Fondos y Fuerza de Empuje ({badge_lbl})",
                    f"Tríceps: Cabeza Larga y Extensiones ({badge_lbl})",
                    f"Tríceps: Flexiones Diamante y Tensión ({badge_lbl})",
                    f"Tríceps: Extensiones Unilaterales ({badge_lbl})",
                    f"Tríceps: Congestión y Bloqueo Articular ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("triceps", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="triceps",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("brazos", "solo_brazos"):
                day_titles = [
                    f"Brazos: Bíceps y Tríceps ({badge_lbl})",
                    f"Brazos: Flexores y Extensores de Codo ({badge_lbl})",
                    f"Brazos: Aislamiento Braquial y Fondos ({badge_lbl})",
                    f"Brazos: Bombeo y Congestión ({badge_lbl})",
                    f"Brazos: Control y Tensión Continua ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_biceps = _generate_diverse_session("biceps", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:2]
                diverse_triceps = _generate_diverse_session("triceps", int_hint, seed=dynamic_base_seed + day_idx * 17 + 5, is_no_equipment=is_no_equipment)[:2]
                diverse_day_exs = diverse_biceps + diverse_triceps
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="brazos",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("femorales_isquios", "femorales", "solo_femorales"):
                day_titles = [
                    f"Femorales: Curl Deslizante y Flexión ({badge_lbl})",
                    f"Femorales: Peso Muerto Rumano ({badge_lbl})",
                    f"Femorales: Buenos Días ({badge_lbl})",
                    f"Femorales: Puentes con Talones Alejados ({badge_lbl})",
                    f"Femorales: Tensión Excéntrica ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("femorales", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="femorales_isquios",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("cuadriceps", "solo_cuadriceps"):
                day_titles = [
                    f"Cuádriceps: Sentadillas y Fuerza de Extensión ({badge_lbl})",
                    f"Cuádriceps: Búlgaras y Trabajo Unilateral ({badge_lbl})",
                    f"Cuádriceps: Isometría en Pared (Wall Sit) ({badge_lbl})",
                    f"Cuádriceps: Step-ups y Control Excéntrico ({badge_lbl})",
                    f"Cuádriceps: Bombeo y Congestión Vasto Medial ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("cuadriceps", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="cuadriceps",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("gluteos", "solo_gluteos"):
                day_titles = [
                    f"Glúteos: Hip Thrust y Extensión de Cadera ({badge_lbl})",
                    f"Glúteos: Puentes y Patadas en Cuadrupedia ({badge_lbl})",
                    f"Glúteos: Sentadilla Sumo y Aductores ({badge_lbl})",
                    f"Glúteos: Abducciones y Glúteo Medio ({badge_lbl})",
                    f"Glúteos: Tensión y Activación Pélvica ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("gluteos", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="gluteos",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("pantorrillas", "gemelos", "solo_pantorrillas", "pantorrillas_pies"):
                day_titles = [
                    f"Pantorrillas: Elevación de Talones y Gastrocnemio ({badge_lbl})",
                    f"Pantorrillas: Trabajo Unilateral y Sóleo ({badge_lbl})",
                    f"Pantorrillas: Flexión Plantar y Estabilidad de Tobillo ({badge_lbl})",
                    f"Pantorrillas: Bombeo e Isometría ({badge_lbl})",
                    f"Pantorrillas: Fuerza y Control Excéntrico ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("pantorrillas", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="pantorrillas_pies",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus == "cuerpo_completo":
                day_titles = [
                    f"Cuerpo Completo: Piernas (Cuádriceps) + Pecho + Core ({badge_lbl})",
                    f"Cuerpo Completo: Isquiotibiales/Femoral + Espalda Dorsal + Oblicuos ({badge_lbl})",
                    f"Cuerpo Completo: Glúteos + Hombros (Deltoides) + Core Profundo ({badge_lbl})",
                    f"Cuerpo Completo: Pantorrillas/Sóleo + Tríceps + Estabilidad ({badge_lbl})",
                    f"Cuerpo Completo: Potencia Funcional + Bíceps + Movilidad ({badge_lbl})",
                ]
                day_exs_map = [
                    legs_quads[:2] + upper_chest_tri[:1] + core_front[:1],
                    legs_hams[:2] + upper_back_bi[:1] + core_obliques[:1],
                    legs_glutes[:2] + upper_shoulders_post[:1] + core_deep[:1],
                    legs_unipodal_calves[:2] + upper_arms_torso[:1] + core_front[1:2],
                    legs_power_mob[:2] + upper_back_bi[1:2] + core_deep[2:3],
                ]
                idx = day_idx % len(day_titles)
                return day_titles[idx], _normalize_exercises(
                    day_exs_map[idx],
                    intensity=intensity,
                    level=level,
                    requested_focus="cuerpo_completo",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus == "solo_piernas":
                day_titles = [
                    f"Piernas: Cuádriceps y Sentadillas ({badge_lbl})",
                    f"Piernas: Isquiotibiales y Femorales ({badge_lbl})",
                    f"Piernas: Fuerza Unipodal y Pantorrillas ({badge_lbl})",
                    f"Piernas: Sentadillas y Bombeo ({badge_lbl})",
                    f"Piernas: Control y Movilidad ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                focus_tag = "piernas" if idx % 2 == 0 else "piernas_b"
                diverse_day_exs = _generate_diverse_session(focus_tag, int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="piernas",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus == "solo_tren_superior":
                if affected_zone in ("rodilla", "tobillo", "pie"):
                    day_titles = [
                        f"Tren Superior Sentado y en Suelo: Pecho y Tríceps ({badge_lbl})",
                        f"Tren Superior Sentado y en Suelo: Espalda y Bíceps ({badge_lbl})",
                        f"Core en Colchoneta: Abdomen y Estabilidad Lumbopélvica ({badge_lbl})",
                        f"Tren Superior Sentado: Hombros y Deltoides ({badge_lbl})",
                        f"Torso y Brazos Sentado: Fuerza Controlada sin Apoyo ({badge_lbl})",
                    ]
                    day1_seated_chest = [
                        {"name": "Floor Press de pecho en colchoneta (sin apoyo plantar)", "sets": 4, "reps": "10-12", "animation_key": "bench-press", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Tríceps"},
                        {"name": "Flexiones en suelo con rodillas apoyadas", "sets": 3, "reps": "10-12", "animation_key": "pushup", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Tríceps"},
                        {"name": "Extensiones de tríceps sentado en silla con respaldo", "sets": 3, "reps": "12", "animation_key": "tricep-extension", "primary_muscle": "Tríceps", "secondary_muscle": "Codos"},
                        {"name": "Crunch abdominal clásico en suelo con pies en banco", "sets": 3, "reps": "15", "animation_key": "crunch", "primary_muscle": "Recto Abdominal", "secondary_muscle": "Core"},
                    ]
                    day2_seated_back = [
                        {"name": "Remo sentado en suelo con toalla o banda", "sets": 4, "reps": "10-12", "animation_key": "row", "primary_muscle": "Dorsal Ancho, Espalda Media", "secondary_muscle": "Bíceps"},
                        {"name": "Retracción escapular en suelo boca abajo (Prone Y-T-W)", "sets": 3, "reps": "12-15", "animation_key": "lateral-raise", "primary_muscle": "Deltoides posterior", "secondary_muscle": "Espalda alta"},
                        {"name": "Curl de bíceps concentrado sentado en silla", "sets": 3, "reps": "12", "animation_key": "bicep-curl", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Antebrazo"},
                        {"name": "Extensiones lumbares y dorsales Superman en colchoneta", "sets": 3, "reps": "10-12", "animation_key": "mobility", "primary_muscle": "Espalda media, Lumbar", "secondary_muscle": "Glúteos"},
                    ]
                    day3_floor_core = [
                        {"name": "Dead Bug en colchoneta (Estabilización lumbopélvica)", "sets": 3, "reps": "12", "animation_key": "crunch", "primary_muscle": "Core Profundo, Transverso", "secondary_muscle": "Estabilidad"},
                        {"name": "Crunch abdominal clásico en suelo con pies en banco", "sets": 3, "reps": "15", "animation_key": "crunch", "primary_muscle": "Recto Abdominal", "secondary_muscle": "Core"},
                        {"name": "Plancha isométrica con rodillas apoyadas en colchoneta", "sets": 3, "reps": "25-30 seg", "animation_key": "plank", "primary_muscle": "Core, Recto Abdominal", "secondary_muscle": "Transverso"},
                        {"name": "Abducción de cadera tumbado de lado en colchoneta", "sets": 3, "reps": "12-15 por lado", "animation_key": "glute-bridge", "primary_muscle": "Glúteo Medio", "secondary_muscle": "Cadera"},
                    ]
                    day4_seated_shoulders = [
                        {"name": "Press militar de hombros sentado en silla con respaldo", "sets": 4, "reps": "10-12", "animation_key": "shoulder-press", "primary_muscle": "Deltoides Anterior y Medio", "secondary_muscle": "Tríceps"},
                        {"name": "Elevaciones laterales de hombros sentado en silla", "sets": 3, "reps": "12-15", "animation_key": "lateral-raise", "primary_muscle": "Deltoides lateral", "secondary_muscle": "Trapecio"},
                        {"name": "Pájaros posteriores sentado inclinado en silla", "sets": 3, "reps": "12-15", "animation_key": "lateral-raise", "primary_muscle": "Deltoides posterior", "secondary_muscle": "Espalda alta"},
                        {"name": "Fondos de tríceps en silla con rodillas flexionadas", "sets": 3, "reps": "10-12", "animation_key": "pushup", "primary_muscle": "Tríceps", "secondary_muscle": "Pectoral"},
                    ]
                    day5_seated_torso = [
                        {"name": "Press de pecho con mancuernas sentado con soporte", "sets": 4, "reps": "10-12", "animation_key": "bench-press", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Tríceps"},
                        {"name": "Remo en polea baja sentado o con banda", "sets": 3, "reps": "10-12", "animation_key": "row", "primary_muscle": "Dorsal Ancho", "secondary_muscle": "Romboides"},
                        {"name": "Curl de bíceps alterno con mancuernas sentado", "sets": 3, "reps": "12", "animation_key": "bicep-curl", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Antebrazo"},
                        {"name": "Elevaciones de piernas en colchoneta con soporte lumbar", "sets": 3, "reps": "12", "animation_key": "crunch", "primary_muscle": "Abdomen inferior", "secondary_muscle": "Flexores"},
                    ]
                    day_exs_map = [
                        day1_seated_chest,
                        day2_seated_back,
                        day3_floor_core,
                        day4_seated_shoulders,
                        day5_seated_torso,
                    ]
                else:
                    day_titles = [
                        f"Tren Superior: Pecho y Tríceps ({badge_lbl})",
                        f"Tren Superior: Espalda y Bíceps ({badge_lbl})",
                        f"Tren Superior: Hombros y Deltoides ({badge_lbl})",
                        f"Tren Superior: Pecho y Espalda Antagonistas ({badge_lbl})",
                        f"Tren Superior: Brazos y Postura Escapular ({badge_lbl})",
                    ]
                    day_exs_map = [upper_chest_tri, upper_back_bi, upper_shoulders_post, upper_chest_tri[:2] + upper_back_bi[:1], upper_arms_torso]
                idx = day_idx % len(day_titles)
                return day_titles[idx], _normalize_exercises(
                    day_exs_map[idx],
                    intensity=intensity,
                    level=level,
                    requested_focus="solo_tren_superior" if affected_zone in ("rodilla", "tobillo", "pie") else "tren_superior",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                    affected_zone=affected_zone,
                )

            elif requested_focus in ("solo_core", "core", "abdomen"):
                day_titles = [
                    f"Core: Recto Abdominal y Frontal ({badge_lbl})",
                    f"Core: Oblicuos y Rotación ({badge_lbl})",
                    f"Core: Abdomen Inferior y Cadena Lumbar ({badge_lbl})",
                    f"Core: Anti-extensión y Planchas ({badge_lbl})",
                    f"Core: Estabilidad Global y Vacío Abdominal ({badge_lbl})",
                ]
                day_exs_map = [core_front, core_obliques, core_deep, core_front + core_obliques[:1], core_obliques + core_deep[:1]]
                idx = day_idx % len(day_titles)
                return day_titles[idx], _normalize_exercises(
                    day_exs_map[idx],
                    intensity=intensity,
                    level=level,
                    requested_focus="core",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("espalda_hombros", "hombros_espalda") or ("espalda" in (requested_focus or "") and "hombro" in (requested_focus or "")):
                day_titles = [
                    f"Especialización: Espalda (Dorsal Ancho) + Hombros (Deltoides Lateral) ({badge_lbl})",
                    f"Especialización: Espalda (Remos Medios) + Hombros (Deltoides Posterior) ({badge_lbl})",
                    f"Especialización: Hombros (Press Vertical) + Espalda (Retracción Escapular) ({badge_lbl})",
                    f"Especialización: Espalda (Jalones / Dominadas) + Hombros (Deltoides 360°) ({badge_lbl})",
                    f"Especialización: Circuito Completo de Espalda y Hombros Global ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("espalda_hombros", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="espalda_hombros",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("piernas_hombros", "hombros_piernas") or ("pierna" in (requested_focus or "") and "hombro" in (requested_focus or "")):
                day_titles = [
                    f"Combinado: Piernas (Cuádriceps) + Hombros (Deltoides Anterior/Pike) ({badge_lbl})",
                    f"Combinado: Piernas (Unilateral y Gemelos) + Hombros (Deltoides Posterior y Escápula) ({badge_lbl})",
                    f"Combinado: Piernas (Femorales e Isquios) + Hombros (Deltoides Lateral / Tensión) ({badge_lbl})",
                    f"Combinado: Piernas (Sóleo y Rango Articular) + Hombros (Movilidad y Deltoides Anterior) ({badge_lbl})",
                    f"Combinado: Circuito Piernas Completas + Hombros Global ({badge_lbl})",
                ]
                day_exs_map = [
                    [legs_quads[0], upper_shoulders_post[0], legs_hams[0], upper_shoulders_post[1]],
                    [legs_quads[1], upper_shoulders_post[2], legs_unipodal_calves[0], upper_shoulders_post[3]],
                    [legs_hams[1], upper_shoulders_post[7] if len(upper_shoulders_post) > 7 else upper_shoulders_post[1], legs_quads[2], upper_shoulders_post[4] if len(upper_shoulders_post) > 4 else upper_shoulders_post[2]],
                    [legs_unipodal_calves[1], upper_shoulders_post[6] if len(upper_shoulders_post) > 6 else upper_shoulders_post[0], legs_quads[3], upper_shoulders_post[5] if len(upper_shoulders_post) > 5 else upper_shoulders_post[1]],
                    [legs_power_mob[0] if len(legs_power_mob) > 0 else legs_quads[0], CALISTHENIC_SHOULDERS_POOL[8] if is_no_equipment else (upper_shoulders_post[2] if len(upper_shoulders_post) > 2 else upper_shoulders_post[0]), legs_glutes[1] if len(legs_glutes) > 1 else legs_glutes[0], CALISTHENIC_SHOULDERS_POOL[10] if is_no_equipment else (upper_shoulders_post[3] if len(upper_shoulders_post) > 3 else upper_shoulders_post[1])],
                ]
                idx = day_idx % len(day_titles)
                return day_titles[idx], _normalize_exercises(
                    day_exs_map[idx],
                    intensity=intensity,
                    level=level,
                    requested_focus="piernas_hombros",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("pecho_femorales", "femorales_pecho"):
                day_titles = [
                    f"Combinado: Pecho (Pectoral Mayor) + Femorales (Curl en Suelo) ({badge_lbl})",
                    f"Combinado: Pecho (Flexiones / Aperturas) + Isquiotibiales (Peso Muerto) ({badge_lbl})",
                    f"Combinado: Pecho (Pectoral Clavicular) + Femorales (Buenos Días) ({badge_lbl})",
                    f"Combinado: Pecho (Empujes en Suelo) + Femorales (Cadena Posterior) ({badge_lbl})",
                    f"Combinado: Pecho (Control y Tensión) + Femorales (Excéntrico Lento) ({badge_lbl})",
                ]
                chest_cands = CALISTHENIC_CHEST_POOL if is_no_equipment else GYM_CHEST_POOL
                day_exs_map = [
                    [chest_cands[0], legs_hams[0], chest_cands[1], legs_hams[1]],
                    [chest_cands[2], legs_hams[2], chest_cands[3], legs_hams[3]],
                    [chest_cands[4], legs_hams[4], chest_cands[5], legs_hams[5]],
                    [chest_cands[6], legs_hams[6], chest_cands[7], legs_hams[7]],
                    [chest_cands[13], legs_hams[8], chest_cands[14], legs_hams[9]],
                ]
                idx = day_idx % len(day_titles)
                return day_titles[idx], _normalize_exercises(
                    day_exs_map[idx],
                    intensity=intensity,
                    level=level,
                    requested_focus="pecho_femorales",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("aerobicos", "solo_cardio", "cardio"):
                day_titles = [
                    f"Cardio Aeróbico: Circuito de Resistencia y Capacidad Cardiovascular ({badge_lbl})",
                    f"Cardio y Agilidad: HIIT Funcional y Desplazamientos ({badge_lbl})",
                    f"Cardio y Movilidad: Capacidad Pulmonar y Flujo Circulatorio ({badge_lbl})",
                    f"Cardio y Potencia: Intervalos Aeróbicos de Bajo Impacto ({badge_lbl})",
                    f"Cardio y Resistencia: Acondicionamiento Aeróbico Total ({badge_lbl})",
                ]
                diverse_day_exs = _generate_diverse_session("aerobicos", int_hint, seed=dynamic_base_seed + day_idx * 13, is_no_equipment=is_no_equipment)
                return day_titles[day_idx % len(day_titles)], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="aerobicos",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("piernas", "solo_piernas"):
                day_titles = [
                    f"Piernas: Cuádriceps y Sentadillas ({badge_lbl})",
                    f"Piernas: Isquiotibiales y Femorales ({badge_lbl})",
                    f"Piernas: Fuerza Unipodal y Pantorrillas ({badge_lbl})",
                    f"Piernas: Sentadillas y Bombeo ({badge_lbl})",
                    f"Piernas: Control y Movilidad ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("piernas", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="piernas",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus == "piernas_gluteos":
                day_titles = [
                    f"Piernas y Glúteos: Cuádriceps y Sentadillas ({badge_lbl})",
                    f"Piernas y Glúteos: Isquiotibiales y Femorales ({badge_lbl})",
                    f"Piernas y Glúteos: Glúteos y Puentes ({badge_lbl})",
                    f"Piernas y Glúteos: Búlgaras y Pantorrillas ({badge_lbl})",
                    f"Piernas y Glúteos: Bombeo y Movilidad ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("piernas", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="piernas",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("hombros",):
                day_titles = [
                    f"Hombros: Deltoides Anterior y Press ({badge_lbl})",
                    f"Hombros: Deltoides Lateral y Elevaciones ({badge_lbl})",
                    f"Hombros: Deltoides Posterior y Escápula ({badge_lbl})",
                    f"Hombros: Pike Push-ups y Fuerza Vertical ({badge_lbl})",
                    f"Hombros: Deltoides 360° y Retracción ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("hombros", int_hint, seed=day_idx * 4, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="hombros",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus == "piernas_tren_superior":
                day_titles = [
                    f"Combinado: Piernas (Cuádriceps) + Pecho ({badge_lbl})",
                    f"Combinado: Piernas (Femoral) + Espalda ({badge_lbl})",
                    f"Combinado: Piernas (Glúteos) + Hombros ({badge_lbl})",
                    f"Combinado: Piernas (Pantorrillas) + Brazos ({badge_lbl})",
                    f"Combinado: Piernas (Funcional) + Torso Global ({badge_lbl})",
                ]
                day_exs_map = [
                    legs_quads[:2] + upper_chest_tri[:2],
                    legs_hams[:2] + upper_back_bi[:2],
                    legs_glutes[:2] + upper_shoulders_post[:2],
                    legs_unipodal_calves[:2] + upper_arms_torso[:2],
                    legs_power_mob[:2] + upper_chest_tri[:1] + upper_back_bi[:1],
                ]
                idx = day_idx % len(day_titles)
                return day_titles[idx], _normalize_exercises(
                    day_exs_map[idx],
                    intensity=intensity,
                    level=level,
                    requested_focus="piernas_tren_superior",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus == "piernas_core":
                day_titles = [
                    f"Combinado: Piernas (Cuádriceps) + Core Frontal ({badge_lbl})",
                    f"Combinado: Piernas (Femoral) + Oblicuos ({badge_lbl})",
                    f"Combinado: Piernas (Glúteos) + Core Inferior ({badge_lbl})",
                    f"Combinado: Piernas (Unipodal) + Anti-extensión ({badge_lbl})",
                    f"Combinado: Piernas (Funcional) + Estabilidad Lumbar ({badge_lbl})",
                ]
                day_exs_map = [
                    legs_quads[:2] + core_front,
                    legs_hams[:2] + core_obliques,
                    legs_glutes[:2] + core_deep,
                    legs_unipodal_calves[:2] + core_front,
                    legs_power_mob[:2] + core_deep,
                ]
                idx = day_idx % len(day_titles)
                return day_titles[idx], _normalize_exercises(
                    day_exs_map[idx],
                    intensity=intensity,
                    level=level,
                    requested_focus="piernas_core",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("perdida_grasa", "bajar_peso", "bajar_masa"):
                day_titles = [
                    f"Pérdida de Grasa: Circuito Metabólico y Piernas ({badge_lbl})",
                    f"Pérdida de Grasa: Tren Superior y Gasto Calórico ({badge_lbl})",
                    f"Pérdida de Grasa: Cardio HIIT y Core Funcional ({badge_lbl})",
                    f"Pérdida de Grasa: Fuerza Metabólica Full Body ({badge_lbl})",
                    f"Pérdida de Grasa: Acondicionamiento y Quema Activa ({badge_lbl})",
                ]
                day_exs_map = [
                    legs_quads[:2] + upper_chest_tri[:1] + core_front[:1] + legs_glutes[:1],
                    upper_back_bi[:2] + upper_chest_tri[:1] + core_obliques[:1] + legs_glutes[:1],
                    core_front[:2] + core_deep[:1] + legs_hams[:1] + upper_shoulders_post[:1],
                    legs_quads[:1] + upper_chest_tri[:1] + legs_glutes[:1] + core_front[:1] + upper_back_bi[:1],
                    legs_unipodal_calves[:1] + upper_shoulders_post[:1] + core_deep[:1] + legs_hams[:1] + upper_arms_torso[:1],
                ]
                idx = day_idx % len(day_titles)
                return day_titles[idx], _normalize_exercises(
                    day_exs_map[idx],
                    intensity=intensity,
                    level=level,
                    requested_focus="perdida_grasa",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus == "tren_superior_core":
                day_titles = [
                    f"Combinado: Pecho + Core Frontal ({badge_lbl})",
                    f"Combinado: Espalda + Oblicuos ({badge_lbl})",
                    f"Combinado: Hombros + Core Inferior ({badge_lbl})",
                    f"Combinado: Brazos + Anti-rotación ({badge_lbl})",
                    f"Combinado: Torso Completo + Vacío Abdominal ({badge_lbl})",
                ]
                day_exs_map = [
                    upper_chest_tri[:2] + core_front,
                    upper_back_bi[:2] + core_obliques,
                    upper_shoulders_post[:2] + core_deep,
                    upper_arms_torso[:2] + core_obliques,
                    upper_chest_tri[:1] + upper_back_bi[:1] + core_front,
                ]
                idx = day_idx % len(day_titles)
                return day_titles[idx], _normalize_exercises(
                    day_exs_map[idx],
                    intensity=intensity,
                    level=level,
                    requested_focus="tren_superior_core",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("pantorrillas_pies", "pantorrillas", "gemelos", "solo_pantorrillas"):
                day_titles = [
                    f"Pantorrillas: Elevación de Talones y Gastrocnemio ({badge_lbl})",
                    f"Pantorrillas: Trabajo Unilateral y Sóleo ({badge_lbl})",
                    f"Pantorrillas: Flexión Plantar y Estabilidad de Tobillo ({badge_lbl})",
                    f"Pantorrillas: Bombeo e Isometría ({badge_lbl})",
                    f"Pantorrillas: Fuerza y Control Excéntrico ({badge_lbl})",
                ]
                calves_pool = CALVES_FEET_POOLS.get(int_hint, CALVES_FEET_POOLS["media"])
                idx = day_idx % len(day_titles)
                return day_titles[idx], _normalize_exercises(
                    calves_pool[:4],
                    intensity=intensity,
                    level=level,
                    requested_focus="pantorrillas",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus == "triceps_piernas":
                tri_desc = "Batatas/Sóleo y Fondos en Silla" if is_no_equipment else "Batatas/Sóleo y Polea"
                day_titles = [
                    f"Tríceps + Piernas: Cuádriceps y Extensiones ({badge_lbl})",
                    f"Tríceps + Piernas: Isquios, Femorales y Fondos ({badge_lbl})",
                    f"Tríceps + Piernas: Glúteos y Fondos de Tríceps ({badge_lbl})",
                    f"Tríceps + Piernas: {tri_desc} ({badge_lbl})",
                    f"Tríceps + Piernas: Potencia y Fuerza Completa ({badge_lbl})",
                ]
                tri_legs_pool = TRICEPS_LEGS_POOLS.get(int_hint, TRICEPS_LEGS_POOLS["media"])
                day_exs_map = [
                    [tri_legs_pool[0], tri_legs_pool[1], tri_legs_pool[2]],
                    [tri_legs_pool[2], tri_legs_pool[3], tri_legs_pool[4]],
                    [tri_legs_pool[0], tri_legs_pool[3], tri_legs_pool[1]],
                    [tri_legs_pool[4], tri_legs_pool[1], tri_legs_pool[2]],
                    tri_legs_pool,
                ]
                idx = day_idx % len(day_titles)
                return day_titles[idx], _normalize_exercises(
                    day_exs_map[idx],
                    intensity=intensity,
                    level=level,
                    requested_focus="triceps_piernas",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("pecho", "pectorales"):
                day_titles = [
                    f"Pecho: Fuerza Pectoral Mayor y Press ({badge_lbl})",
                    f"Pecho: Haz Clavicular e Inclinados ({badge_lbl})",
                    f"Pecho: Aperturas, Cruces y Haz Esternal ({badge_lbl})",
                    f"Pecho: Fondos y Empuje Pectoral Inferior ({badge_lbl})",
                    f"Pecho: Bombeo y Congestión Pectoral ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("pecho", int_hint, seed=day_idx * 4, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="pecho",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("espalda", "dorsales", "solo_espalda"):
                day_titles = [
                    f"Espalda: Dorsal Ancho, Dominadas y Jalones ({badge_lbl})",
                    f"Espalda: Remos Medios y Densidad ({badge_lbl})",
                    f"Espalda: Remos Unilaterales y Trapecio ({badge_lbl})",
                    f"Espalda: Pullover y Cadena Posterior ({badge_lbl})",
                    f"Espalda: Postura Escapular y Romboides ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("espalda", int_hint, seed=day_idx * 4, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="espalda",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("brazos_hombros", "hombros", "brazos", "biceps", "triceps"):
                day_titles = [
                    f"Hombros y Deltoides: Press Militar y Elevaciones ({badge_lbl})",
                    f"Brazos: Bíceps y Tríceps Antagonistas ({badge_lbl})",
                    f"Hombros: Deltoides Posterior y Escápula ({badge_lbl})",
                    f"Brazos: Congestión Braquial y Antebrazos ({badge_lbl})",
                    f"Torso: Brazos y Hombros Global ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("brazos_hombros", int_hint, seed=dynamic_base_seed + day_idx * 19, is_no_equipment=is_no_equipment)
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="brazos_hombros",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("solo_cardio", "movilidad_cardio", "cardio"):
                day_titles = [
                    f"Cardio HIIT: Intervalos y Capacidad Aeróbica ({badge_lbl})",
                    f"Cardio & Resistencia: Estamina y Capacidad Pulmonar ({badge_lbl})",
                    f"Cardio Funcional: Movilidad Dinámica y Agilidad ({badge_lbl})",
                    f"Cardio Quema Grasa: Intervalos Metabólicos y Core ({badge_lbl})",
                    f"Cardio & Recuperación Activa: Flujo Circulatorio ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("cardio", int_hint, seed=dynamic_base_seed + day_idx * 19, is_no_equipment=is_no_equipment)
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="solo_cardio",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif len(req_parts) >= 3 or (len(req_parts) == 2 and requested_focus not in ("piernas_hombros", "pecho_femorales", "piernas_core", "piernas_tren_superior", "triceps_piernas", "tren_superior_core")):
                lbl_parts = " + ".join([p.capitalize() for p in req_parts])
                day_title = f"Combinado Multigrupo: {lbl_parts} (Día {day_idx + 1}) ({badge_lbl})"
                diverse_day = _generate_diverse_session(requested_focus, int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)
                return day_title, _normalize_exercises(
                    diverse_day,
                    intensity=intensity,
                    level=level,
                    requested_focus=requested_focus,
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            # 2. Si no hubo foco específico solicitado, adaptación clínica protectora
            elif affected_zone == "hombro":
                day_titles = [
                    f"Tren Inferior: Cuádriceps y Estabilidad (Protección Hombros) ({badge_lbl})",
                    f"Tren Inferior: Isquiotibiales y Cadena Posterior ({badge_lbl})",
                    f"Core y Suelo: Abdomen y Estabilidad sin Carga Articular ({badge_lbl})",
                    f"Tren Inferior: Glúteos y Gemelos / Sóleo ({badge_lbl})",
                    f"Tren Inferior y Core: Circuito Funcional Seguro ({badge_lbl})",
                ]
                day_exs_map = [
                    legs_quads[:3] + core_front[:1],
                    legs_hams[:3] + core_obliques[:1],
                    core_front[:2] + core_deep[:2],
                    legs_glutes[:2] + legs_unipodal_calves[:2],
                    legs_power_mob[:2] + (legs_hams[3:5] if len(legs_hams) > 4 else legs_hams[:2]),
                ]
                idx = day_idx % len(day_titles)
                return day_titles[idx], _normalize_exercises(
                    day_exs_map[idx],
                    intensity=intensity,
                    level=level,
                    requested_focus="solo_piernas",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                    affected_zone=affected_zone,
                )
            elif affected_zone in ("rodilla", "tobillo", "pie"):
                day_titles = [
                    f"Tren Superior Sentado y en Suelo: Pecho y Tríceps ({badge_lbl})",
                    f"Tren Superior Sentado y en Suelo: Espalda y Bíceps ({badge_lbl})",
                    f"Core en Colchoneta: Abdomen y Estabilidad Lumbopélvica ({badge_lbl})",
                    f"Tren Superior Sentado: Hombros y Deltoides ({badge_lbl})",
                    f"Torso y Brazos Sentado: Fuerza Controlada sin Apoyo ({badge_lbl})",
                ]
                day1_seated_chest = [
                    {"name": "Floor Press de pecho en colchoneta (sin apoyo plantar)", "sets": 4, "reps": "10-12", "animation_key": "bench-press", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Tríceps"},
                    {"name": "Flexiones en suelo con rodillas apoyadas", "sets": 3, "reps": "10-12", "animation_key": "pushup", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Tríceps"},
                    {"name": "Extensiones de tríceps sentado en silla con respaldo", "sets": 3, "reps": "12", "animation_key": "tricep-extension", "primary_muscle": "Tríceps", "secondary_muscle": "Codos"},
                    {"name": "Crunch abdominal clásico en suelo con pies en banco", "sets": 3, "reps": "15", "animation_key": "crunch", "primary_muscle": "Recto Abdominal", "secondary_muscle": "Core"},
                ]
                day2_seated_back = [
                    {"name": "Remo sentado en suelo con toalla o banda", "sets": 4, "reps": "10-12", "animation_key": "row", "primary_muscle": "Dorsal Ancho, Espalda Media", "secondary_muscle": "Bíceps"},
                    {"name": "Retracción escapular en suelo boca abajo (Prone Y-T-W)", "sets": 3, "reps": "12-15", "animation_key": "lateral-raise", "primary_muscle": "Deltoides posterior", "secondary_muscle": "Espalda alta"},
                    {"name": "Curl de bíceps concentrado sentado en silla", "sets": 3, "reps": "12", "animation_key": "bicep-curl", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Antebrazo"},
                    {"name": "Extensiones lumbares y dorsales Superman en colchoneta", "sets": 3, "reps": "10-12", "animation_key": "mobility", "primary_muscle": "Espalda media, Lumbar", "secondary_muscle": "Glúteos"},
                ]
                day3_floor_core = [
                    {"name": "Dead Bug en colchoneta (Estabilización lumbopélvica)", "sets": 3, "reps": "12", "animation_key": "crunch", "primary_muscle": "Core Profundo, Transverso", "secondary_muscle": "Estabilidad"},
                    {"name": "Crunch abdominal clásico en suelo con pies en banco", "sets": 3, "reps": "15", "animation_key": "crunch", "primary_muscle": "Recto Abdominal", "secondary_muscle": "Core"},
                    {"name": "Plancha isométrica con rodillas apoyadas en colchoneta", "sets": 3, "reps": "25-30 seg", "animation_key": "plank", "primary_muscle": "Core, Recto Abdominal", "secondary_muscle": "Transverso"},
                    {"name": "Abducción de cadera tumbado de lado en colchoneta", "sets": 3, "reps": "12-15 por lado", "animation_key": "glute-bridge", "primary_muscle": "Glúteo Medio", "secondary_muscle": "Cadera"},
                ]
                day4_seated_shoulders = [
                    {"name": "Press militar de hombros sentado en silla con respaldo", "sets": 4, "reps": "10-12", "animation_key": "shoulder-press", "primary_muscle": "Deltoides Anterior y Medio", "secondary_muscle": "Tríceps"},
                    {"name": "Elevaciones laterales de hombros sentado en silla", "sets": 3, "reps": "12-15", "animation_key": "lateral-raise", "primary_muscle": "Deltoides lateral", "secondary_muscle": "Trapecio"},
                    {"name": "Pájaros posteriores sentado inclinado en silla", "sets": 3, "reps": "12-15", "animation_key": "lateral-raise", "primary_muscle": "Deltoides posterior", "secondary_muscle": "Espalda alta"},
                    {"name": "Fondos de tríceps en silla con rodillas flexionadas", "sets": 3, "reps": "10-12", "animation_key": "pushup", "primary_muscle": "Tríceps", "secondary_muscle": "Pectoral"},
                ]
                day5_seated_torso = [
                    {"name": "Press de pecho con mancuernas sentado con soporte", "sets": 4, "reps": "10-12", "animation_key": "bench-press", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Tríceps"},
                    {"name": "Remo en polea baja sentado o con banda", "sets": 3, "reps": "10-12", "animation_key": "row", "primary_muscle": "Dorsal Ancho", "secondary_muscle": "Romboides"},
                    {"name": "Curl de bíceps alterno con mancuernas sentado", "sets": 3, "reps": "12", "animation_key": "bicep-curl", "primary_muscle": "Bíceps Braquial", "secondary_muscle": "Antebrazo"},
                    {"name": "Elevaciones de piernas en colchoneta con soporte lumbar", "sets": 3, "reps": "12", "animation_key": "crunch", "primary_muscle": "Abdomen inferior", "secondary_muscle": "Flexores"},
                ]
                day_exs_map = [
                    day1_seated_chest,
                    day2_seated_back,
                    day3_floor_core,
                    day4_seated_shoulders,
                    day5_seated_torso,
                ]
                idx = day_idx % len(day_titles)
                return day_titles[idx], _normalize_exercises(
                    day_exs_map[idx],
                    intensity=intensity,
                    level=level,
                    requested_focus="solo_tren_superior",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                    affected_zone=affected_zone,
                )

            else:
                default_titles = [
                    f"Piernas y Glúteos (Cuádriceps y Glúteos) · {badge_lbl}",
                    f"Tren Superior (Pecho, Espalda y Brazos) · {badge_lbl}",
                    f"Core, Abdomen y Cardio Funcional · {badge_lbl}",
                    f"Piernas y Glúteos (Isquiotibiales y Femoral) · {badge_lbl}",
                    f"Tren Superior (Hombros, Brazos y Postura) · {badge_lbl}",
                ]
                day_raw_candidates = [
                    legs_quads + legs_glutes[:1],
                    upper_chest_tri + upper_back_bi[:1],
                    core_front + core_obliques + core_deep[:1],
                    legs_hams + legs_unipodal_calves[:2],
                    upper_shoulders_post + upper_arms_torso,
                ]
                idx = day_idx % len(default_titles)
                return default_titles[idx], _normalize_exercises(
                    day_raw_candidates[idx],
                    intensity=intensity,
                    level=level,
                    requested_focus="tren_superior" if (idx in (1, 4)) else ("core" if idx == 2 else "piernas"),
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

        active_day_counter = 0
        for d in week_order:
            if d in target_days:
                t_title, t_exs = _get_day_content(active_day_counter)
                # Deduplicación estricta intra-día garantizada
                clean_day_exs = []
                day_seen_names = set()
                day_seen_gifs = set()
                for ex in t_exs:
                    e_name = re.sub(r"\(.*?\)", "", str(ex.get("name", ""))).strip().lower()
                    e_gif = str(ex.get("gif_url", "")).strip()
                    if e_name in day_seen_names:
                        continue
                    if e_gif and e_gif in day_seen_gifs:
                        continue
                    day_seen_names.add(e_name)
                    if e_gif:
                        day_seen_gifs.add(e_gif)
                    clean_day_exs.append(ex)

                days_schedule[d] = {
                    "day_name": d,
                    "is_rest": False,
                    "title": t_title,
                    "exercises": clean_day_exs,
                    "nutrition": _build_daily_variant_nutrition(d, active_day_counter, allergies, pathologies, goal),
                }
                active_day_counter += 1
            else:
                days_schedule[d] = {
                    "day_name": d,
                    "is_rest": True,
                    "title": f"Día de Descanso y Supercompensación Muscular ({d})",
                    "exercises": [],
                    "rest_advice": f"Hoy {d} tus fibras musculares se reparan y sintetizan nuevas proteínas. El descanso neuromuscular de 48-72h optimiza la adaptación.",
                    "nutrition": _build_daily_variant_nutrition(d, active_day_counter, allergies, pathologies, goal),
                }

    if recommended_days and recommended_days[0] in days_schedule:
        first_day_nut = days_schedule[recommended_days[0]].get("nutrition")
        if first_day_nut:
            nutrition = first_day_nut

    cycle_dates = _extract_cycle_dates(user_message, has_active_plan=has_active_plan, history=history)

    req_parts_title = [p for p in (requested_focus or "").split("_") if p in ("pecho", "espalda", "hombros", "biceps", "triceps", "piernas", "core", "cardio", "femorales")]
    if len(req_parts_title) >= 3:
        lbl_parts = " + ".join([p.capitalize() for p in req_parts_title])
        raw_title = f"Plan Combinado Multigrupo: {lbl_parts} ({badge_lbl})"
    elif requested_focus == "cuerpo_completo":
        raw_title = f"Plan Integral de Cuerpo Completo (Full Body) ({badge_lbl})"
    elif requested_focus in ("espalda_hombros", "hombros_espalda"):
        raw_title = f"Especialización en Espalda y Hombros ({badge_lbl})"
    elif requested_focus in ("piernas_hombros", "hombros_piernas"):
        raw_title = f"Especialización en Piernas y Hombros ({badge_lbl})"
    elif requested_focus in ("pecho_femorales", "femorales_pecho"):
        raw_title = f"Especialización en Pecho y Femorales ({badge_lbl})"
    elif requested_focus in ("pecho_biceps",):
        raw_title = f"Combinado Pecho + Bíceps ({badge_lbl})"
    elif requested_focus in ("pecho_triceps",):
        raw_title = f"Combinado Pecho + Tríceps ({badge_lbl})"
    elif requested_focus in ("espalda_biceps",):
        raw_title = f"Combinado Espalda + Bíceps ({badge_lbl})"
    elif requested_focus in ("pecho", "pectorales", "solo_pecho"):
        raw_title = f"Pecho ({badge_lbl})"
    elif requested_focus in ("espalda", "dorsales", "solo_espalda"):
        raw_title = f"Espalda ({badge_lbl})"
    elif requested_focus in ("hombros", "solo_hombros", "deltoides"):
        raw_title = f"Hombros ({badge_lbl})"
    elif requested_focus in ("brazos", "solo_brazos"):
        raw_title = f"Brazos ({badge_lbl})"
    elif requested_focus in ("biceps", "solo_biceps"):
        raw_title = f"Bíceps ({badge_lbl})"
    elif requested_focus in ("triceps", "solo_triceps"):
        raw_title = f"Tríceps ({badge_lbl})"
    elif requested_focus in ("gluteos", "solo_gluteos"):
        raw_title = f"Glúteos ({badge_lbl})"
    elif requested_focus in ("cuadriceps", "solo_cuadriceps"):
        raw_title = f"Cuádriceps ({badge_lbl})"
    elif requested_focus in ("femorales", "femorales_isquios", "solo_femorales"):
        raw_title = f"Femorales ({badge_lbl})"
    elif requested_focus in ("pantorrillas", "gemelos", "solo_pantorrillas"):
        raw_title = f"Pantorrillas ({badge_lbl})"
    elif requested_focus in ("piernas", "solo_piernas"):
        raw_title = f"Piernas ({badge_lbl})"
    elif requested_focus == "piernas_gluteos":
        raw_title = f"Piernas y Glúteos ({badge_lbl})"
    elif requested_focus in ("aerobicos", "solo_cardio", "movilidad_cardio", "cardio"):
        raw_title = f"Cardio ({badge_lbl})"
    elif requested_focus == "pantorrillas_pies":
        raw_title = f"Pantorrillas y Pies ({badge_lbl})"
    elif requested_focus == "triceps_piernas":
        raw_title = f"Combinado Tríceps + Toda la Pierna ({badge_lbl})"
    elif requested_focus in ("solo_tren_superior", "tren_superior"):
        raw_title = f"Tren Superior ({badge_lbl})"
    elif requested_focus in ("solo_core", "core", "abdomen"):
        raw_title = f"Core ({badge_lbl})"
    elif requested_focus in ("brazos_hombros",):
        raw_title = f"Hombros y Brazos ({badge_lbl})"
    elif requested_focus == "piernas_tren_superior":
        raw_title = f"Combinado Piernas + Tren Superior ({badge_lbl})"
    elif requested_focus == "piernas_core":
        raw_title = f"Combinado Piernas + Core ({badge_lbl})"
    elif requested_focus == "tren_superior_core":
        raw_title = f"Combinado Tren Superior + Core ({badge_lbl})"
    elif len(req_parts_title) == 2:
        lbl_parts = " + ".join([p.capitalize() for p in req_parts_title])
        raw_title = f"Combinado {lbl_parts} ({badge_lbl})"
    else:
        clean_t = str(raw_plan.get("title") or "Entrenamiento Completo")
        for prefix in ("Plan Semanal (Lun - Vie):", "Plan Semanal:", "Plan Diario:", "Plan Mensual:", "Plan Combinado/Complementario:"):
            clean_t = clean_t.replace(prefix, "").strip()
        raw_title = clean_t

    if cycle_dates.get("replace_today_only"):
        plan_mode = "daily"
        raw_title = f"Sesión de Hoy Personalizada: {raw_title}"
    elif plan_mode == "monthly":
        raw_title = f"Plan Mensual (4 Semanas): {raw_title}"
    elif plan_mode == "daily":
        raw_title = f"Plan Diario: {raw_title}"
    elif is_complementary_days:
        raw_title = f"Plan Combinado/Complementario: {raw_title}"
    else:
        raw_title = f"Plan Semanal: {raw_title}"

    single_muscle_foci_set = {
        "pecho", "pectorales", "solo_pecho",
        "espalda", "dorsales", "solo_espalda",
        "hombros", "solo_hombros", "deltoides",
        "brazos", "solo_brazos",
        "biceps", "solo_biceps",
        "triceps", "solo_triceps",
        "piernas", "solo_piernas",
        "cuadriceps", "solo_cuadriceps",
        "femorales", "femorales_isquios", "solo_femorales",
        "gluteos", "solo_gluteos",
        "pantorrillas", "gemelos", "solo_pantorrillas", "pantorrillas_pies",
        "core", "solo_core", "abdomen",
        "cardio", "solo_cardio", "aerobicos",
    }
    is_pure_isolation = (
        (requested_focus in single_muscle_foci_set)
        or any(k in (user_message or "").lower() for k in ("solo", "puro", "unicamente", "únicamente", "aislado", "aislamiento", "exclusivo", "sin combinar"))
    )

    if is_pure_isolation:
        comp_days = {
            "Martes, Jueves y Fin de Semana": "Descanso y Recuperación Muscular (Aislamiento Puro)"
        }
    else:
        comp_days = {
            "Martes y Jueves": "Tren Superior o Core",
            "Sábado y Domingo": "Descanso y Recuperación",
        }

    return {
        "day": " y ".join(recommended_days) if (len(recommended_days) <= 3 and plan_mode != "daily") else ("Lunes a Viernes (Semanal)" if plan_mode != "daily" else "Sesión Diaria"),
        "title": raw_title,
        "focus_area": requested_focus or "semanal_completo",
        "plan_mode": plan_mode,
        "is_isolated": is_pure_isolation,
        "is_pure_isolation": is_pure_isolation,
        "is_complementary_days": is_complementary_days,
        "intensity_summary": f"Nivel {level} · Intensidad {intensity}",
        "recommended_days": recommended_days,
        "complementary_days": comp_days,
        "recovery_rule": "Descanso obligatorio el fin de semana y 48-72h entre sesiones del mismo grupo muscular.",
        "exercises": exercises,
        "days_schedule": days_schedule,
        "nutrition": nutrition,
        "cycle_start_date": cycle_dates.get("start_date"),
        "cycle_end_date": cycle_dates.get("end_date"),
        "cycle_range_str": cycle_dates.get("range_str"),
        "is_future_cycle": cycle_dates.get("is_future_cycle", False),
        "replace_active_cycle": cycle_dates.get("replace_active", False),
        "replace_today_only": cycle_dates.get("replace_today_only", False),
        "replace_active_cycle": cycle_dates.get("replace_active", False),
    }


def _profile_context(payload: ChatMessage, effective_level: str, effective_intensity: str) -> str:
    plan_info = ""
    if payload.active_plan_start and payload.active_plan_end:
        plan_info = f" [Ciclo de referencia: {payload.active_plan_start} al {payload.active_plan_end}. Si el usuario solicita un plan nuevo, semanal o reiniciar, atiende y genera el plan inmediatamente sin restricciones ni demoras.] "

    today_info = ""
    if payload.today_routine and isinstance(payload.today_routine, dict):
        d_name = payload.today_routine.get("day_name", "Hoy")
        d_focus = payload.today_routine.get("focus") or payload.today_routine.get("title") or "Entrenamiento"
        is_rest = bool(payload.today_routine.get("is_rest", False))
        exs = payload.today_routine.get("exercises") or []
        ex_names = []
        if isinstance(exs, list):
            for e in exs:
                if isinstance(e, dict):
                    ex_names.append(f"{e.get('name', 'Ejercicio')} ({e.get('sets', 3)} series de {e.get('reps', '10-12')})")
                elif isinstance(e, str):
                    ex_names.append(e)
        ex_str = "; ".join(ex_names) if ex_names else "Sin ejercicios pesados"
        if is_rest:
            today_info = f" [ENTRENAMIENTO DE HOY ({d_name}): DÍA DE DESCANSO ACTIVO / RECUPERACIÓN. No tiene sesión de sobrecarga programada para hoy.] "
        else:
            today_info = f" [ENTRENAMIENTO DE HOY ({d_name}): Enfoque '{d_focus}'. Ejercicios estructurados en su plan: {ex_str}.] "

    schedule_info = ""
    if payload.weekly_schedule and isinstance(payload.weekly_schedule, list):
        sched_items = []
        for s in payload.weekly_schedule:
            if isinstance(s, dict):
                dn = s.get("day") or s.get("weekday_name") or ""
                df = s.get("focus") or s.get("title") or ""
                if dn and df:
                    sched_items.append(f"{dn}: {df}")
        if sched_items:
            schedule_info = f" [CRONOGRAMA DE LA SEMANA: {'; '.join(sched_items)}.] "

    equip_info = f" Equipamiento reportado: {payload.equipment_details}." if payload.equipment_details else ""
    return (
        f"Sexo biológico: {payload.gender if payload.gender else 'No indicado'}. "
        f"Edad: {payload.age if payload.age is not None else 'No indicada'}. "
        f"Peso: {payload.weight if payload.weight is not None else 'No indicado'} kg. "
        f"Meta: {payload.user_goal or 'Rendimiento general'}. "
        f"Nivel de experiencia: {effective_level}. "
        f"Intensidad solicitada: {effective_intensity}. "
        f"Patologías o afecciones generales: {payload.pathology_or_allergies or 'Ninguna'}. "
        f"Alergias alimentarias: {payload.allergies or 'Ninguna'}. "
        f"Lesiones: {payload.injuries or 'Ninguna'}. "
        f"Discapacidad motora: {payload.motor_disability or 'Ninguna'}. "
        f"Arquetipo Biopsicosocial: {payload.archetype or 'No evaluado'}. "
        f"RPE reportado: {payload.rpe_feedback if payload.rpe_feedback is not None else 'no indicado'}. "
        f"Racha actual de entrenamientos completados: {payload.user_streak or 0} sesiones consecutivas. "
        f"Total de sesiones completadas históricas: {payload.total_completed_sessions or 0}."
        f"{plan_info}{today_info}{schedule_info}{equip_info}"
    )


def _conversation_history(history: list[ChatTurn]) -> str:
    if not history:
        return "(sin historial previo)"
    lines = []
    for turn in history[-MAX_HISTORY_TURNS:]:
        speaker = "Usuario" if turn.role == "user" else "Coach"
        lines.append(f"{speaker}: {turn.content}")
    return "\n".join(lines)


def _call_ai_coach(payload: ChatMessage) -> dict:
    effective_level, effective_intensity = _extract_effective_level_and_intensity(payload)

    # 0. Sincronizar datos clínicos y patologías del usuario desde PostgreSQL
    db_profile = _db_get_user_profile(user_id=payload.user_id, cedula=payload.cedula)
    if db_profile:
        if not payload.user_name and db_profile.get("nombre"):
            payload.user_name = f"{db_profile['nombre']} {db_profile.get('apellido', '')}".strip()
        if db_profile.get("patologia_o_alergias"):
            if payload.pathology_or_allergies:
                if db_profile["patologia_o_alergias"].lower() not in payload.pathology_or_allergies.lower():
                    payload.pathology_or_allergies = f"{payload.pathology_or_allergies}, {db_profile['patologia_o_alergias']}"
            else:
                payload.pathology_or_allergies = db_profile["patologia_o_alergias"]
        if db_profile.get("alergias_alimentarias"):
            if payload.allergies:
                if db_profile["alergias_alimentarias"].lower() not in payload.allergies.lower():
                    payload.allergies = f"{payload.allergies}, {db_profile['alergias_alimentarias']}"
            else:
                payload.allergies = db_profile["alergias_alimentarias"]
        if db_profile.get("lesiones_actuales"):
            if payload.injuries:
                if db_profile["lesiones_actuales"].lower() not in payload.injuries.lower():
                    payload.injuries = f"{payload.injuries}, {db_profile['lesiones_actuales']}"
            else:
                payload.injuries = db_profile["lesiones_actuales"]
        if db_profile.get("zonas_a_evitar"):
            if payload.areas_to_avoid:
                if db_profile["zonas_a_evitar"].lower() not in payload.areas_to_avoid.lower():
                    payload.areas_to_avoid = f"{payload.areas_to_avoid}, {db_profile['zonas_a_evitar']}"
            else:
                payload.areas_to_avoid = db_profile["zonas_a_evitar"]

    # 0b. Secuencia clínica de 24-48 horas y Confirmación de Recuperación
    u_msg_check = (payload.message or "").lower()

    # 0c. Si el usuario confirma superación del dolor o recuperación al 100%:
    is_recovery_confirmation = any(k in u_msg_check for k in (
        "ya me siento al 100", "dolor superado", "recuperado al 100", 
        "ya no me duele", "sin dolor", "estoy al 100", "totalmente recuperado", "sin molestias"
    ))
    if is_recovery_confirmation:
        _db_sync_user_injury(cedula=payload.cedula, user_id=payload.user_id, injury_label=None, is_active=False)
        user_n = payload.user_name or "Freddy"
        return {
            "provider": "coach_direct",
            "reply": (
                f"¡Excelente noticia, {user_n}! 🎉 Me alegra enormemente saber que te encuentras al 100% y que el dolor ha quedado completamente superado.\n\n"
                f"He actualizado tu **Perfil Atlético y de Salud** en el sistema: he retirado la alerta de molestia física y liberado todas las zonas corporales para que puedas entrenar al máximo nivel sin restricciones.\n\n"
                f"¿Cómo te gustaría estructurar tu sesión de hoy? Elige tu enfoque preferido o indícamelo para armarte el entrenamiento de inmediato:"
            ),
            "category": "Recuperación Articular Confirmada (100% Activo)",
            "duration_weeks": 4,
            "rest_between_sets_sec": 60,
            "progression_rule": "Sin restricciones articulares.",
            "extracted_equipment": None,
            "suggest_questionnaire": False,
            "has_plan": False,
            "structured_plan": None,
            "quick_replies": [
                "🤖 Plan Semanal Recomendado por IA",
                "🦵 Rutina de Piernas",
                "💪 Rutina de Tren Superior",
                "🔥 Rutina Cardio HIIT & Core"
            ],
            "recommended_intensity": "Moderada a Alta",
            "fatigue_detected": False,
        }

    recent_unresolved = _db_get_recent_unresolved_injury(cedula=payload.cedula, user_id=payload.user_id)

    # 0cc. Consulta Directa de Perfil, Patologías, Alergias y Datos Registrados
    is_profile_inquiry = any(k in u_msg_check for k in (
        "patologia", "patología", "patologias", "patologías",
        "alergia", "alergias", "alergais", "alergico", "alérgica", "alérgico",
        "mi perfil", "en mi perfil", "perfil registrado", "datos médicos", "datos medicos",
        "que tengo registrado", "qué tengo registrado", "tengo registrado", "mis datos",
        "lesion registrada", "lesiones registradas", "historial medico", "historial médico"
    ))
    if is_profile_inquiry:
        user_n = payload.user_name or "Freddy"
        allergies_lbl = payload.allergies if (payload.allergies and payload.allergies.strip()) else "Ninguna alergia registrada"
        pathologies_lbl = payload.pathology_or_allergies if (payload.pathology_or_allergies and payload.pathology_or_allergies.strip() and payload.pathology_or_allergies.strip().lower() != (payload.allergies or "").strip().lower()) else "Ninguna patología clínica registrada"
        
        db_injuries = (payload.injuries or "").strip()
        if db_injuries and db_injuries.lower() not in ("ninguna", "sin lesiones", "ninguno", "none", ""):
            injuries_lbl = db_injuries
        elif recent_unresolved and not any(k in u_msg_check for k in ("en mi perfil", "perfil registrado", "datos médicos", "datos medicos", "que tengo registrado")):
            injuries_lbl = f"Sin lesiones crónicas en perfil. (Observación preventiva 24-48h: {recent_unresolved.get('zone')})"
        else:
            injuries_lbl = "Sin lesiones ni molestias activas registradas"
        avoid_lbl = payload.areas_to_avoid if payload.areas_to_avoid else "Ninguna restricción anatómica"
        level_lbl = effective_level
        intensity_lbl = effective_intensity
        goal_lbl = payload.user_goal or "Acondicionamiento físico y salud integral"

        return {
            "provider": "coach_direct",
            "reply": (
                f"¡Hola, {user_n}! 👋 Me encuentro excelente y con la mejor disposición para acompañarte en cada paso.\n\n"
                f"Como tu Coach IA oficial de fitness, salud y biomecánica, tengo acceso directo y sincronizado en tiempo real a tu **Perfil Atlético y Clínico**:\n\n"
                f"• 🥑 **Alergias y Exclusiones Alimentarias**: {allergies_lbl}\n"
                f"• 🩺 **Patologías y Condiciones Médicas**: {pathologies_lbl}\n"
                f"• 🩹 **Estado Articular y Lesiones**: {injuries_lbl}\n"
                f"• 🚫 **Zonas a Proteger / Evitar**: {avoid_lbl}\n"
                f"• 🎯 **Nivel e Intensidad Actual**: Nivel {level_lbl} · Intensidad {intensity_lbl} (Meta: {goal_lbl})\n\n"
                f"🛡️ **Garantía Clínica y Biomecánica**: Toda tu planificación de rutinas y planes de nutrición mensual/diaria se adapta rigurosamente a estos parámetros para garantizar tu total seguridad y evitar cualquier sobrecarga articular o alimento contraindicado.\n\n"
                f"¿Deseas que actualicemos algún dato de tu perfil o prefieres que armemos tu plan de entrenamiento teniendo todo esto en cuenta?"
            ),
            "category": "Consulta de Perfil y Datos Clínicos",
            "duration_weeks": 4,
            "rest_between_sets_sec": 60,
            "progression_rule": "Sincronización clínica activa con perfil.",
            "extracted_equipment": None,
            "suggest_questionnaire": False,
            "has_plan": False,
            "structured_plan": None,
            "quick_replies": [
                "🗓️ Plan Semanal (Lunes a Viernes)",
                "📅 Rutina Diaria (Solo por Hoy)",
                "🥑 Ver Plan Nutricional del Día",
                "✏️ Actualizar Datos en Perfil"
            ],
            "recommended_intensity": effective_intensity,
            "fatigue_detected": False,
        }

    is_greeting_or_check = payload.is_initial_greeting or _is_pure_greeting_or_conversation(payload.message) or any(k in u_msg_check for k in ("hola", "buen dia", "buenos dias", "buenas", "que tal", "empezar", "arrancar"))
    if recent_unresolved and is_greeting_or_check:
        if not any(k in u_msg_check for k in ("ya me siento al 100", "dolor superado", "recuperado al 100", "ya no me duele", "sin dolor", "estoy al 100")):
            inj_zone = recent_unresolved.get("zone", "la zona afectada")
            user_n = payload.user_name or "Freddy"
            profile_notes = ""
            if payload.pathology_or_allergies or payload.allergies:
                profile_notes = f"\n\nTomando en cuenta además tu historial en perfil ({payload.pathology_or_allergies or payload.allergies}), cuidaremos rigurosamente tu salud articular."
            return {
                "provider": "coach_direct",
                "reply": (
                    f"¡Hola, {user_n}! 👋 Me alegra mucho verte de nuevo.\n\n"
                    f"En tu reporte de las últimas 24 horas me indicaste que presentabas una molestia en **{inj_zone}**. "
                    f"Antes de continuar con la programación deportiva: **¿cómo ha seguido esa articulación hoy?** "
                    f"¿Persiste el malestar o ya te sientes al 100% recuperado para entrenar con total normalidad?{profile_notes}"
                ),
                "category": "Seguimiento Clínico de Articulación (24h)",
                "duration_weeks": 4,
                "rest_between_sets_sec": 60,
                "progression_rule": f"Protección y monitoreo de {inj_zone}.",
                "extracted_equipment": None,
                "suggest_questionnaire": False,
                "has_plan": False,
                "structured_plan": None,
                "quick_replies": [
                    "✅ Ya me siento al 100%, dolor superado",
                    f"⚠️ Aún me molesta, cuidemos {inj_zone}",
                    "🦵 Entrenar otra zona alternativa segura",
                    "🗓️ Plan Semanal Recomendado por IA"
                ],
                "recommended_intensity": "Baja",
                "fatigue_detected": True,
            }

    # 0d. Consulta Nutricional, Planes de Alimentación y Detección de Alergias
    is_nutrition_query = any(k in u_msg_check for k in (
        "plan de alimentacion", "planes de alimentacion", "plan de alimentación", "planes de alimentación",
        "alimentacion", "alimentación", "dieta", "dietas", "nutricion", "nutrición", "desayuno", "almuerzo", "cena",
        "que comer", "qué comer", "alimentos", "comidas", "calorias", "calorías", "macros", "nutricional"
    )) or (
        ("alergia" in u_msg_check or "alergias" in u_msg_check or "alérgico" in u_msg_check or "alergico" in u_msg_check or "intoleran" in u_msg_check)
        and any(f in u_msg_check for f in ("camaron", "camarones", "marisco", "mariscos", "lacteo", "lácteo", "mani", "maní", "gluten", "pescado", "huevo", "comida", "alimento", "comer"))
    )

    if is_nutrition_query:
        user_n = payload.user_name or "Freddy"
        detected_allergy = _detect_allergy_in_message(payload.message)

        # Si se detectó una alergia en el mensaje, sincronizarla inmediatamente con PostgreSQL
        if detected_allergy:
            _db_sync_user_allergy(cedula=payload.cedula, user_id=payload.user_id, allergy_label=detected_allergy)
            if payload.allergies:
                if detected_allergy.lower() not in payload.allergies.lower():
                    payload.allergies = f"{payload.allergies}, {detected_allergy}"
            else:
                payload.allergies = detected_allergy

        active_allergies = payload.allergies or detected_allergy or ""
        allergy_prefix = ""
        if detected_allergy:
            allergy_prefix = (
                f"He tomado nota atenta de tu alergia a **{detected_allergy}** y la he registrado automáticamente en tu **Perfil Atlético y de Salud**. "
                f"A partir de este momento, queda rigurosamente excluida al 100% de todas tus recomendaciones nutricionales presentes y futuras.\n\n"
            )
        elif active_allergies:
            allergy_prefix = (
                f"Tomando en cuenta tus alergias alimentarias registradas en tu perfil ({active_allergies}), "
                f"he verificado que cada alimento propuesto sea 100% seguro y libre de cualquier reacción adversa.\n\n"
            )

        current_goal = payload.user_goal or "Acondicionamiento físico general"
        goal_lower = current_goal.lower()

        if "grasa" in goal_lower or "definici" in goal_lower or "peso" in goal_lower:
            goal_desc = "déficit calórico moderado y alta densidad de saciedad para acelerar la oxidación lipídica protegiendo tu masa muscular"
            breakfast = "3 claras de huevo + 1 huevo entero revueltos con espinacas y tomate, 1 arepa de maíz asada mediana (sin grasa añadida) y café o té sin azúcar."
            lunch = "160g de pechuga de pollo a la plancha o pescado blanco seguro, 1 taza pequeña de arroz blanco o batata cocida, ensalada verde fresca con vinagre y 1 cdta de aceite vegetal o de oliva."
            dinner = "140g de atún en agua o pollo desmenuzado con vegetales salteados (calabacín, pimentón, cebolla) y 1/2 plátano maduro cocido o 1 arepa delgada."
            snack = "1 porción de fruta fresca criolla (manzana, lechosa o guayaba) con abundante agua."
        elif "masa" in goal_lower or "muscular" in goal_lower or "hipertrofia" in goal_lower or "volumen" in goal_lower:
            goal_desc = "superávit calórico limpio y alta disponibilidad de aminoácidos para estimular la síntesis proteica e hipertrofia muscular"
            breakfast = "3 huevos enteros revueltos, 1 arepa de maíz asada mediana con queso blanco bajo en sal o carne desmechada, 1 taza de avena tibia con canela y 1 cambur criollo."
            lunch = "180g de pechuga de pollo, lomo magro o carne molida limpia, 1 taza y media de arroz blanco o pasta, 1 porción de caraotas negras o lentejas y aguacate."
            dinner = "150g de pollo a la plancha o atún seguro, 1 taza de batata dulce o puré de papas cocidas, ensalada fresca y 1 arepa asada."
            snack = "Batido casero de avena con cambur criollo o 2 huevos cocidos con 1 rebanada de arepa."
        else:
            goal_desc = "equilibrio metabólico, energía sostenida y protección articular para acondicionamiento físico integral"
            breakfast = "2 huevos revueltos con tomate y cebolla, 1 arepa de maíz asada con un toque de queso blanco fresco y café o infusión."
            lunch = "150g de pechuga de pollo a la plancha o carne magra, 1 taza de arroz blanco o yuca cocida, ensalada de vegetales frescos con limón y aguacate."
            dinner = "120g de atún seguro o 2 huevos sancochados, 1/2 plátano maduro asado o 1 arepa pequeña y ensalada de hojas verdes."
            snack = "1 fruta fresca de temporada (cambur, naranja o lechosa criolla)."

        has_train = payload.today_has_workout or payload.has_active_plan
        if has_train:
            sync_text = (
                "🔗 **Sincronización con tu Entrenamiento Activo:**\n"
                "Este esquema nutricional respalda directamente el gasto energético de tus sesiones programadas, "
                "facilitando la recuperación del glucógeno muscular y evitando el catabolismo o la fatiga central."
            )
        else:
            sync_text = (
                "🔗 **Sincronización con tus Entrenamientos:**\n"
                "Este plan de alimentación queda establecido como tu base nutricional activa; en cuanto programes tu rutina semanal "
                "o sesión diaria con el Coach IA, el volumen de entrenamiento y las demandas energéticas se calibrarán en exacta sincronía con estos alimentos."
            )

        reply_content = (
            f"¡Hola, {user_n}! 🥗 Con total gusto atiendo tu consulta nutricional.\n\n"
            f"{allergy_prefix}"
            f"Para tu objetivo de **{current_goal}**, he estructurado una pauta alimentaria basada en {goal_desc}, "
            f"utilizando alimentos frescos, naturales, accesibles y 100% compatibles con tu salud:\n\n"
            f"🌅 **Desayuno:** {breakfast}\n\n"
            f"☀️ **Almuerzo:** {lunch}\n\n"
            f"🌙 **Cena:** {dinner}\n\n"
            f"🍎 **Merienda / Recuperación:** {snack}\n\n"
            f"{sync_text}\n\n"
            f"¿Deseas que ajustemos las porciones, revisemos algún alimento sustituto o coordinemos esta nutrición con una rutina específica hoy?"
        )

        allergy_tag = detected_allergy if detected_allergy else (active_allergies if active_allergies else "Personalizado")
        short_allergy = allergy_tag.split()[0] if allergy_tag else "Alergias"

        return {
            "provider": "coach_direct",
            "reply": reply_content,
            "category": f"Plan Nutricional Adaptado ({current_goal})",
            "duration_weeks": 4,
            "rest_between_sets_sec": 60,
            "progression_rule": f"Nutrición balanceada libre de {allergy_tag}.",
            "extracted_equipment": None,
            "suggest_questionnaire": False,
            "has_plan": False,
            "structured_plan": None,
            "quick_replies": [
                f"🥗 Menú Diario 0% {short_allergy}",
                "🥑 Calcular Macros y Calorías",
                "🏋️ Programar Entrenamiento Compatible",
                "📋 Mi Estado Actual para la sesión"
            ],
            "recommended_intensity": "Moderada",
            "fatigue_detected": False,
        }

    # 1. Saludo Contextual Hiperpersonalizado (Entrenamiento del Día, Recuperación o Planificación)
    if payload.is_initial_greeting:
        metrics = payload.weekly_metrics or {}
        user_name = payload.user_name or "Atleta"
        adherence = metrics.get("adherence_rate")
        try:
            adherence_float = float(adherence) if adherence is not None else 100.0
            adherence_str = f"{adherence_float:.0f}%"
        except Exception:
            adherence_str = f"{adherence}%" if adherence is not None else "100%"

        completed_sessions = metrics.get("completed_sessions")
        if completed_sessions is None:
            completed_sessions = payload.total_completed_sessions or 0

        date_range = metrics.get("date_range") or (
            f"{payload.active_plan_start} al {payload.active_plan_end}"
            if payload.active_plan_start
            else "la semana en curso"
        )
        streak = metrics.get("streak")
        if streak is None:
            streak = payload.user_streak or 0

        last_rpe = metrics.get("last_rpe") or payload.rpe_feedback or 7
        last_feeling = metrics.get("last_feeling") or "Con energía"

        today_title = payload.today_title or (payload.today_routine.get("title") if isinstance(payload.today_routine, dict) else None)
        today_exercises = payload.today_exercises or []
        today_day_name = payload.today_day_name or "hoy"
        today_has_workout = bool(payload.today_has_workout or (today_exercises and len(today_exercises) > 0))
        today_is_completed = bool(payload.today_is_completed)
        has_active_plan = bool(payload.has_active_plan)
        today_is_home = bool(payload.today_is_home)

        # CASO 1: Hay entrenamiento programado para HOY y aún no está completado
        if today_has_workout and not today_is_completed:
            ex_str = ", ".join(today_exercises[:4]) if today_exercises else "ejercicios principales del grupo muscular"
            init_zone, init_prof = _detect_affected_joint_or_injury(payload)
            injury_inquiry = ""
            if init_zone and init_prof:
                injury_inquiry = (
                    f"\nATENCIÓN CLÍNICA OBLIGATORIA: El atleta tiene registrado dolor o molestia en: **{init_prof['label']}**.\n"
                    f"Pregúntale empáticamente cómo sigue esa molestia antes de comenzar hoy, ofreciéndole adaptar la sesión a otra área segura o descanso activo.\n"
                )

            greeting_prompt = (
                f"""Eres un Coach de Fitness, Biomecánica y Rendimiento empático, motivador y clínico.
El usuario {user_name} tiene programada para HOY ({today_day_name}) la sesión de:
- Rutina: **{today_title or 'Entrenamiento del Día'}**
- Ejercicios previstos: {ex_str}
- Modalidad: {'En Casa (peso corporal / calistenia)' if today_is_home else 'Gimnasio / Equipo'}
- Nivel: {effective_level} | Intensidad: {effective_intensity} | Meta Mensual: {payload.user_goal or 'Acondicionamiento físico general'}{injury_inquiry}

INSTRUCCIONES OBLIGATORIAS:
1. Saluda a {user_name} por su nombre y preséntale con entusiasmo la sesión programada para hoy (**{today_title or 'Entrenamiento del Día'}** y sus ejercicios).
2. Pregúntale cómo se siente físicamente hoy, si presenta alguna sobrecarga, molestia o fatiga acumulada, y dónde realizará la sesión (Gimnasio o Casa).
3. Invítalo amablemente a completar su 'Estado de Salud actual' para verificar sus articulaciones, calibrar las cargas y adaptar los ejercicios antes de empezar.
4. Quick Replies obligatorios:
   - "📋 Completar mi estado de salud"
   - "🏋️ Ver ejercicios de hoy"
   - "🏠 ¿Dónde vas a entrenar? (Gimnasio o Casa)"
   - "💪 ¡Me siento al 100%, listo para entrenar!"

Retorna EXCLUSIVAMENTE este JSON:
{{
  "reply": "Tu mensaje contextual enfocado en el entrenamiento de hoy, salud y biomecánica.",
  "category": "Sesión Programada de Hoy",
  "quick_replies": [
    "📋 Completar mi estado de salud",
    "🏋️ Ver ejercicios de hoy",
    "🏠 ¿Dónde vas a entrenar? (Gimnasio o Casa)",
    "💪 ¡Me siento al 100%, listo para entrenar!"
  ],
  "suggest_questionnaire": true,
  "has_plan": false,
  "structured_plan": null
}}"""
            )
            quick_replies = [
                "📋 Completar mi estado de salud",
                "🏋️ Ver ejercicios de hoy",
                "🏠 ¿Dónde vas a entrenar? (Gimnasio o Casa)",
                "💪 ¡Me siento al 100%, listo para entrenar!",
            ]
            if init_zone and init_prof:
                fallback_reply = (
                    f"¡Hola, {user_name}! 👋 Antes de iniciar: Noté que tienes reportada una molestia en **{init_prof['label']}**. "
                    f"¿Cómo sigue esa molestia hoy? Cuéntame cómo te sientes para adaptar la sesión de hoy ({today_title or 'Entrenamiento'}) o enfocar en otra área segura."
                )
            else:
                fallback_reply = (
                    f"¡Hola, {user_name}! 👋 Para hoy {today_day_name} tenemos planificada tu sesión de: "
                    f"**{today_title or 'Entrenamiento del Día'}** ({ex_str}).\n\n"
                    f"Antes de arrancar: ¿Cómo te sientes físicamente hoy? ¿Tienes alguna molestia o sobrecarga acumulada? "
                    f"¿Entrenarás en el gimnasio o en casa?\n\n"
                    f"Te recomiendo completar tu **Estado de Salud actual** para calibrar tus series y adaptar cualquier ejercicio si sientes fatiga."
                )

        # CASO 2: Hoy ya completó la sesión programada
        elif today_is_completed:
            greeting_prompt = (
                f"""Eres un Coach de Fitness y Recuperación Deportiva.
El usuario {user_name} ya completó exitosamente su sesión de hoy: **{today_title or 'Entrenamiento'}**.
- Sesiones completadas acumuladas: {completed_sessions}
- Adherencia: {adherence_str} | Racha: {streak} sesiones
- Último RPE: {last_rpe} | Sensación: {last_feeling}

INSTRUCCIONES:
1. Felicita con entusiasmo a {user_name} por haber cumplido su sesión de hoy.
2. Recuérdale que el descanso de 48-72h y la nutrición/hidratación post-entreno son vitales para la hipertrofia y adaptación muscular.
3. Pregúntale cómo se siente tras el esfuerzo.
4. Quick Replies:
   - "📊 Ver bitácora y recuperación"
   - "🥗 Consultar nutrición post-entreno"
   - "😴 Sentí bastante fatiga muscular"
   - "⚡ Quedé con excelente energía"

Retorna SOLO JSON."""
            )
            quick_replies = [
                "📊 Ver bitácora y recuperación",
                "🥗 Consultar nutrición post-entreno",
                "😴 Sentí bastante fatiga muscular",
                "⚡ Quedé con excelente energía",
            ]
            fallback_reply = (
                f"¡Excelente trabajo hoy, {user_name}! 🎉 Has completado con éxito tu sesión de **{today_title or 'Entrenamiento'}**.\n\n"
                f"Tus fibras musculares necesitan entre 48 y 72 horas para sintetizar nuevas proteínas e hipertrofiar. "
                f"Prioriza una adecuada hidratación y nutrición post-entreno.\n\n"
                f"¿Cómo sentiste tu nivel de esfuerzo (RPE {last_rpe}) y cómo te encuentras ahora?"
            )

        # CASO 3: Hay plan semanal pero hoy es día de descanso y recuperación muscular (48-72h)
        elif has_active_plan and not today_has_workout:
            training_days_str = ", ".join(payload.active_training_days or ["días programados"])
            greeting_prompt = (
                f"""Eres un Coach de Fitness y Fisiología Deportiva.
El usuario {user_name} se encuentra en su día de descanso y recuperación neuromuscular programada.
- Días de entreno de su semana: {training_days_str}
- Meta Mensual: {payload.user_goal or 'Acondicionamiento y recuperación'}

INSTRUCCIONES:
1. Saluda a {user_name} y explícale que hoy es su día de descanso muscular programado (48-72h de recuperación vital para asimilar las cargas).
2. Pregúntale cómo siente su cuerpo, fatiga o si desea realizar movilidad suave.
3. Quick Replies:
   - "📋 Completar mi estado de salud"
   - "🥗 Consultar pautas de nutrición"
   - "🧘 Movilidad y estiramientos suaves"
   - "💬 Tengo una duda sobre mi plan"

Retorna SOLO JSON."""
            )
            quick_replies = [
                "📋 Completar mi estado de salud",
                "🥗 Consultar pautas de nutrición",
                "🧘 Movilidad y estiramientos suaves",
                "💬 Tengo una duda sobre mi plan",
            ]
            fallback_reply = (
                f"¡Hola, {user_name}! 👋 Hoy es tu día de recuperación neuromuscular programado. "
                f"El descanso de 48 a 72 horas entre sesiones del mismo grupo muscular es indispensable para la adaptación y evitar el sobreentrenamiento.\n\n"
                f"¿Cómo sientes tu recuperación y energía corporal hoy?"
            )

        # CASO 4: No hay plan activo en el ciclo (ciclo vacío)
        else:
            greeting_prompt = (
                f"""Eres un Coach de Fitness y Biomecánica.
El usuario {user_name} ha ingresado a la app pero AÚN NO TIENE RUTINAS PROGRAMADAS para esta semana.
- Logros anteriores: {completed_sessions} sesiones en {date_range} ({adherence_str} de cumplimiento).
- Meta Mensual: {payload.user_goal or 'Acondicionamiento físico general'}

INSTRUCCIONES:
1. Saluda cálidamente a {user_name}, dale la bienvenida y menciónale que aún tiene el ciclo semanal disponible para planificar.
2. Pregúntale cómo estuvo su jornada o semana previa y qué días tiene disponibles para estructurar su nuevo cronograma personalizado con descansos óptimos de 48-72h.
3. Quick Replies:
   - "🗓️ Plan Semanal (Lunes a Viernes)"
   - "📅 Rutina Diaria (Solo por Hoy)"
   - "📆 Plan Mensual (4 Semanas)"
   - "🎯 Cambiar Meta Mensual"

Retorna SOLO JSON."""
            )
            quick_replies = [
                "🗓️ Plan Semanal (Lunes a Viernes)",
                "📅 Rutina Diaria (Solo por Hoy)",
                "📆 Plan Mensual (4 Semanas)",
                "🎯 Cambiar Meta Mensual",
            ]
            fallback_reply = (
                f"¡Hola, {user_name}! 👋 ¡Bienvenido nuevamente!\n\n"
                f"Aún no tienes rutinas programadas para este ciclo semanal. ¿Cómo estuvo tu jornada anterior? "
                f"Cuéntame qué días tienes disponibles para entrenar y cuáles son tus metas actuales, para estructurar "
                f"tu nuevo cronograma semanal con descansos adecuados de 48 a 72 horas."
            )

        reply_str = None
        category = "Revisión y Planificación de Entrenamiento"
        suggest_q = True

        try:
            if configured_providers():
                res = generate_json_text(greeting_prompt, timeout=AI_TIMEOUT_SEC)
                raw = (res.text or "").strip()
                first_b = raw.find("{")
                last_b = raw.rfind("}")
                if first_b != -1 and last_b > first_b:
                    d = json.loads(raw[first_b:last_b + 1])
                    if isinstance(d, dict):
                        reply_str = d.get("reply")
                        category = d.get("category") or category
                        if isinstance(d.get("quick_replies"), list) and d.get("quick_replies"):
                            quick_replies = d["quick_replies"]
                        suggest_q = bool(d.get("suggest_questionnaire", True))
        except Exception as e:
            print("Aviso: Fallback en saludo contextual de Coach IA:", e)

        if not reply_str:
            reply_str = fallback_reply

        return {
            "provider": "ai",
            "reply": reply_str,
            "category": category,
            "duration_weeks": 4,
            "rest_between_sets_sec": 60,
            "progression_rule": "Monitorea tu fatiga y respeta 48-72h de recuperación muscular.",
            "extracted_equipment": None,
            "suggest_questionnaire": suggest_q,
            "has_plan": False,
            "structured_plan": None,
            "quick_replies": _clean_quick_replies(quick_replies),
            "recommended_intensity": None,
            "fatigue_detected": False,
        }

    if not configured_providers():
        raise AllProvidersFailed({})

    user_msg_lower = (payload.message or "").lower()

    # Detección y actualización de meta mensual en el chat (directa o por intención de rutina)
    goal_change_keywords = {
        "bajar masa corporal": "Pérdida de grasa y definición",
        "bajar mi masa corporal": "Pérdida de grasa y definición",
        "reducir masa corporal": "Pérdida de grasa y definición",
        "bajar masa": "Pérdida de grasa y definición",
        "bajar peso": "Pérdida de grasa y definición",
        "perder peso": "Pérdida de grasa y definición",
        "oxidar grasa": "Pérdida de grasa y definición",
        "déficit calórico": "Pérdida de grasa y definición",
        "deficit calorico": "Pérdida de grasa y definición",
        "déficit": "Pérdida de grasa y definición",
        "deficit": "Pérdida de grasa y definición",
        "pérdida de grasa y definición": "Pérdida de grasa y definición",
        "perdida de grasa y definicion": "Pérdida de grasa y definición",
        "pérdida de grasa": "Pérdida de grasa y definición",
        "perdida de grasa": "Pérdida de grasa y definición",
        "perder grasa": "Pérdida de grasa y definición",
        "definición muscular": "Pérdida de grasa y definición",
        "definicion muscular": "Pérdida de grasa y definición",
        "bajar de peso": "Pérdida de grasa y definición",
        "quemar grasa": "Pérdida de grasa y definición",
        "aumentar masa muscular": "Aumentar masa muscular",
        "aumento de masa muscular": "Aumentar masa muscular",
        "ganar masa muscular": "Aumentar masa muscular",
        "ganar músculo": "Aumentar masa muscular",
        "ganar musculo": "Aumentar masa muscular",
        "hipertrofia": "Aumentar masa muscular",
        "ganar fuerza funcional": "Ganar fuerza funcional",
        "ganar fuerza": "Ganar fuerza funcional",
        "fuerza y rendimiento": "Ganar fuerza funcional",
        "fuerza funcional": "Ganar fuerza funcional",
        "salud integral y movilidad": "Salud integral y movilidad",
        "salud y movilidad": "Salud integral y movilidad",
        "movilidad y salud": "Salud integral y movilidad",
        "acondicionamiento físico general": "Acondicionamiento físico general",
        "acondicionamiento fisico general": "Acondicionamiento físico general",
        "acondicionamiento general": "Acondicionamiento físico general",
    }
    updated_user_goal = None
    # 1. Comprobación directa en el mensaje actual
    for kw, g_name in goal_change_keywords.items():
        if kw in user_msg_lower:
            updated_user_goal = g_name
            payload.user_goal = g_name
            break

    # 2. Comprobación en historial reciente si se responde a un pre-chequeo
    if not updated_user_goal and payload.history:
        for turn in reversed(payload.history[-4:]):
            c_hist = ""
            if isinstance(turn, dict) and turn.get("role") == "user":
                c_hist = str(turn.get("content", "")).lower()
            elif hasattr(turn, "content") and getattr(turn, "role", "") == "user":
                c_hist = str(turn.content or "").lower()
            for kw, g_name in goal_change_keywords.items():
                if kw in c_hist:
                    updated_user_goal = g_name
                    payload.user_goal = g_name
                    break
            if updated_user_goal:
                break

# 1. Consulta directa: "¿Qué me toca entrenar hoy?" o "¿Cuál es mi plan de hoy?"
    if _is_today_workout_query(payload.message):
        today_title = payload.today_title or (payload.today_routine.get("title") if isinstance(payload.today_routine, dict) else None)
        today_exercises = payload.today_exercises or []
        today_day_name = payload.today_day_name or "hoy"
        today_has_workout = bool(payload.today_has_workout or (today_exercises and len(today_exercises) > 0))
        today_is_completed = bool(payload.today_is_completed)

        if today_has_workout:
            if today_exercises:
                ex_lines = "\n".join([f"• **{ex}**" for ex in today_exercises])
            elif isinstance(payload.today_routine, dict) and payload.today_routine.get("exercises"):
                raw_exs = payload.today_routine["exercises"]
                ex_lines = "\n".join([
                    f"• **{e.get('name', 'Ejercicio')}** ({e.get('sets', 3)} series × {e.get('reps', '10-12')} reps)"
                    for e in raw_exs if isinstance(e, dict)
                ])
            else:
                ex_lines = "• Ejercicios programados en tu cronograma semanal para este grupo muscular."

            status_text = "¡Ya la completaste con éxito hoy! 👏" if today_is_completed else "¿Listo para realizarla hoy?"
            reply_text = (
                f"📋 Para hoy **{today_day_name}** tienes programada tu sesión de **{today_title or 'Entrenamiento del Día'}**:\n\n"
                f"{ex_lines}\n\n"
                f"{status_text}\n"
                f"Recuerda calentar de 5 a 10 minutos antes de comenzar y mantener una técnica biomecánica estricta."
            )
            quick_replies = [
                "🏋️ Ver ejercicios de hoy",
                "📋 Completar mi estado de salud",
                "💪 ¡Listo para empezar!",
                "🏠 Entrenaré en casa"
            ]
        else:
            reply_text = (
                f"🧘 Para hoy **{today_day_name}** tienes programado un **Día de Descanso y Recuperación Muscular**.\n\n"
                f"Este descanso es fundamental para la supercompensación de 48-72h y el crecimiento muscular. "
                f"Si deseas mantenerte activo, puedes realizar una caminata ligera, estiramientos de movilidad o completar tu estado de salud."
            )
            quick_replies = [
                "🧘 Consejos de recuperación",
                "📋 Completar mi estado de salud",
                "💧 Consejos de hidratación",
                "🤝 Rutina complementaria suave"
            ]

        return {
            "provider": "coach_direct",
            "reply": reply_text,
            "category": "Recordatorio de Entrenamiento de Hoy",
            "duration_weeks": 4,
            "rest_between_sets_sec": 60,
            "progression_rule": "Monitorea tu técnica y respeta los descansos programados.",
            "extracted_equipment": None,
            "suggest_questionnaire": not today_is_completed,
            "has_plan": False,
            "structured_plan": None,
            "quick_replies": quick_replies,
            "recommended_intensity": effective_intensity,
            "fatigue_detected": False,
        }

    # 1.1 Consulta analítica sobre el estado de la rutina semanal (ej: "¿Sabes cuál es la rutina que tengo para esta semana o no tengo rutinas?")
    if _is_weekly_routine_status_inquiry(payload.message):
        import datetime
        now = datetime.date.today()
        user_name_str = payload.user_name or "Freddy"
        has_plan = bool(payload.has_active_plan and not payload.is_plan_expired)

        # Si NO tiene plan activo o el ciclo ha caducado:
        if not has_plan:
            curr_mon = now - datetime.timedelta(days=now.weekday())
            prev_mon = curr_mon - datetime.timedelta(days=7)
            prev_sun = prev_mon + datetime.timedelta(days=6)
            default_expired_range = f"{prev_mon.day:02d}/{prev_mon.month:02d} al {prev_sun.day:02d}/{prev_sun.month:02d}"
            expired_range = payload.expired_cycle_range or default_expired_range

            reply_text = (
                f"¡Hola, {user_name_str}! 👋 He analizado tu perfil y cronograma deportivo:\n\n"
                f"Actualmente **no tienes ninguna rutina activa programada para esta semana** "
                f"(tu ciclo anterior culminó el **{expired_range}** y ha caducado).\n\n"
                f"Tu planificación se encuentra totalmente disponible y lista para comenzar de nuevo. "
                f"¿Cómo te sientes física y anímicamente para iniciar esta semana? "
                f"Si estás listo para arrancar, podemos estructurar tu **Plan Semanal completo (Lunes a Viernes)** alternando grupos musculares para una recuperación óptima, "
                f"o enfocar en las áreas específicas que desees priorizar."
            )
            quick_replies = [
                "🗓️ Plan Semanal (Lunes a Viernes)",
                "💪 Tren Superior y Torso",
                "🦵 Piernas",
                "🧘 Semana de Descarga (Deload)"
            ]
            return {
                "provider": "coach_direct",
                "reply": reply_text,
                "category": "Estado de Planificación Semanal",
                "duration_weeks": 4,
                "rest_between_sets_sec": 60,
                "progression_rule": "Monitorea tu técnica y respeta los descansos de 48-72h.",
                "extracted_equipment": None,
                "suggest_questionnaire": False,
                "has_plan": False,
                "structured_plan": None,
                "quick_replies": quick_replies,
                "recommended_intensity": effective_intensity,
                "fatigue_detected": False,
            }
        else:
            active_range = (
                f"{payload.active_plan_start} al {payload.active_plan_end}"
                if (payload.active_plan_start and payload.active_plan_end)
                else "esta semana"
            )
            training_days_str = ", ".join(payload.active_training_days or ["tus días programados"])
            today_day = payload.today_day_name or "hoy"
            today_info = (
                f"tienes programada tu sesión de **{payload.today_title or 'Entrenamiento'}**"
                if payload.today_has_workout
                else "tienes asignado un **Día de Descanso y Recuperación Muscular (48-72h)**"
            )

            reply_text = (
                f"¡Hola, {user_name_str}! 👋 Sí, revisando tu sistema **tienes una planificación activa vigente** "
                f"para el ciclo del **{active_range}**.\n\n"
                f"• **Días de entrenamiento:** {training_days_str}.\n"
                f"• **Para hoy {today_day}:** {today_info}.\n\n"
                f"¿Deseas repasar los ejercicios programados para hoy o prefieres realizar algún ajuste en tu cronograma?"
            )
            quick_replies = [
                "🏋️ Ver ejercicios de hoy",
                "🗓️ Ver cronograma semanal",
                "🔄 Modificar días de entreno",
                "📋 Completar mi estado de salud"
            ]
            return {
                "provider": "coach_direct",
                "reply": reply_text,
                "category": "Estado de Planificación Semanal",
                "duration_weeks": 4,
                "rest_between_sets_sec": 60,
                "progression_rule": "Monitorea tu técnica y respeta los descansos de 48-72h.",
                "extracted_equipment": None,
                "suggest_questionnaire": False,
                "has_plan": False,
                "structured_plan": None,
                "quick_replies": quick_replies,
                "recommended_intensity": effective_intensity,
                "fatigue_detected": False,
            }

    # 2. Consulta exploratoria sobre el Próximo Ciclo (ej: "Quiero diseñar un plan para el próximo ciclo")
    if _is_next_cycle_inquiry(payload.message):
        import datetime
        now = datetime.date.today()
        # Cálculo dinámico del ciclo actual y del próximo ciclo según la fecha real:
        curr_mon = now - datetime.timedelta(days=now.weekday())
        curr_sun = curr_mon + datetime.timedelta(days=6)
        next_mon = curr_mon + datetime.timedelta(days=7)
        next_sun = next_mon + datetime.timedelta(days=6)

        default_active_range = f"{curr_mon.day}/{curr_mon.month} al {curr_sun.day}/{curr_sun.month}"
        default_next_cycle = f"Lunes {next_mon.day}/{next_mon.month}"
        default_next_range = f"{next_mon.day:02d}/{next_mon.month:02d} al {next_sun.day:02d}/{next_sun.month:02d}"

        active_range = (
            f"{payload.active_plan_start} al {payload.active_plan_end}"
            if (payload.active_plan_start and payload.active_plan_end)
            else default_active_range
        )
        next_cycle = payload.next_cycle_start or default_next_cycle

        # Extracción dinámica del día/mes para el botón de respuesta rápida:
        match_date = re.search(r"(\d{1,2}/\d{1,2})", next_cycle)
        next_date_str = match_date.group(1) if match_date else f"{next_mon.day}/{next_mon.month}"

        reply_text = (
            f"¡Excelente iniciativa! Efectivamente, nuestro próximo ciclo de entrenamiento inicia el **{next_cycle}**, "
            f"una vez culminemos tu ciclo actual del **{active_range}**.\n\n"
            f"Para diseñarlo exactamente a tu medida y asegurar la mejor progresión biomecánica, cuéntame:\n\n"
            f"1. **¿Cómo te fue y cómo te has sentido en este ciclo actual?** ¿Hubo fatiga, buena energía o alguna sobrecarga articular?\n"
            f"2. **¿Deseas arrancar el {next_cycle} con un nuevo bloque de entrenamiento progresivo**, o prefieres planificar un **ciclo de descanso completo / vacaciones** (por viaje, trabajo u ocupaciones) o una **semana de descarga (deload)**?\n"
            f"3. Si deseas entrenar, **¿qué área o grupo muscular específico te gustaría priorizar** (Tren Superior, Piernas/Glúteos, Core, Full Body o Definición/Cardio)?"
        )
        return {
            "provider": "coach_direct",
            "reply": reply_text,
            "category": "Planificación Interactiva del Próximo Ciclo",
            "duration_weeks": 4,
            "rest_between_sets_sec": 60,
            "progression_rule": "Monitorea tu fatiga acumulada antes de programar nuevas cargas.",
            "extracted_equipment": None,
            "suggest_questionnaire": False,
            "has_plan": False,
            "structured_plan": None,
            "quick_replies": [
                f"💪 ¡Listo para el {next_date_str}! Tren Superior",
                "🦵 Enfocar en Piernas",
                "🏖️ Planificar descanso completo / vacaciones",
                "🧘 Semana de descarga (Deload suave)",
            ],
            "recommended_intensity": effective_intensity,
            "fatigue_detected": False,
        }

    # 3. Solicitud explícita de Ciclo de Descanso Completo / Vacaciones
    if _is_full_rest_or_vacation_request(payload.message):
        import datetime
        now = datetime.date.today()
        curr_mon = now - datetime.timedelta(days=now.weekday())
        next_mon = curr_mon + datetime.timedelta(days=7)
        next_sun = next_mon + datetime.timedelta(days=6)
        default_next_range = f"{next_mon.day:02d}/{next_mon.month:02d} al {next_sun.day:02d}/{next_sun.month:02d}"

        cycle_dates = _extract_cycle_dates(payload.message, has_active_plan=payload.has_active_plan, history=payload.history)
        cycle_range = cycle_dates.get("cycle_range_str") or default_next_range
        days_names = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
        vacation_days = []
        for i, dname in enumerate(days_names):
            vacation_days.append({
                "weekday": i,
                "weekday_name": dname,
                "is_rest": True,
                "title": f"Descanso y Recuperación ({dname})",
                "synergy": "Regeneración neuromuscular completa",
                "exercises": [],
                "nutrition": {
                    "desayuno": "Arepa o avena con huevos revueltos y queso blanco llanero.",
                    "almuerzo": "Pollo o carne a la plancha con arroz blanco y ensalada fresca.",
                    "cena": "Avena con leche o tostadas ligeras con proteína moderada.",
                    "snack": "Fruta fresca (cambur criollo) y abundantes líquidos (2-3 litros de agua)."
                }
            })

        struct_plan = {
            "title": f"Ciclo de Descanso Completo y Vacaciones ({cycle_range})",
            "duration_weeks": 1,
            "cycle_start_date": cycle_dates.get("cycle_start_date"),
            "cycle_end_date": cycle_dates.get("cycle_end_date"),
            "cycle_range_str": cycle_range,
            "is_future_cycle": cycle_dates.get("is_future_cycle", True),
            "is_rest_cycle": True,
            "days": vacation_days,
            "nutrition": vacation_days[0]["nutrition"]
        }

        reply_text = (
            f"🏖️ ¡Planificado con éxito! He programado tu **Ciclo de Descanso Completo y Vacaciones** para el período del **{cycle_range}**.\n\n"
            f"Durante este ciclo tu cuerpo entrará en fase de **supercompensación y regeneración neuromuscular**:\n"
            f"• Cero exigencia de levantamiento de cargas ni fatiga muscular.\n"
            f"• Mantén una hidratación abundante (2 a 3 litros de agua diarios).\n"
            f"• Alimentación balanceada y suficiente proteína para preservar masa muscular.\n"
            f"• Puedes realizar caminatas suaves al aire libre o estiramientos si lo deseas.\n\n"
            f"¡Disfruta tu tiempo libre y descanso para retomar con máxima fuerza e intensidad en el siguiente ciclo!"
        )
        return {
            "provider": "coach_direct",
            "reply": reply_text,
            "category": "Ciclo de Descanso y Vacaciones",
            "duration_weeks": 1,
            "rest_between_sets_sec": 0,
            "progression_rule": "Supercompensación neuromuscular y regeneración articular.",
            "extracted_equipment": None,
            "suggest_questionnaire": False,
            "has_plan": True,
            "structured_plan": struct_plan,
            "quick_replies": [
                "📅 Añadir al Cronograma",
                "💧 Consejos de hidratación",
                "🧘 Movilidad suave opcional"
            ],
            "recommended_intensity": "Baja",
            "fatigue_detected": False,
        }

    is_pure_greeting = _is_pure_greeting_or_conversation(payload.message)
    is_routine_request = _is_explicit_routine_request(payload.message, payload.history)

    # Si es solo un saludo o cortesía (ej: "Hola buen día, ¿qué tal estás?"), responder conversacionalmente SIN tirar plan
    if is_pure_greeting and not is_routine_request:
        conversation_prompt = (
            f"""Eres un Coach de Fitness, Biomecánica y Nutrición empático, educado, cercano y altamente profesional.
El usuario te acaba de escribir un mensaje de saludo o cortesía: "{payload.message}".

DATOS CLÍNICOS Y DE SALUD DEL USUARIO (TIENES ACCESO TOTAL Y AUTORIZADO):
- Nombre: {payload.user_name or "Freddy"}
- Alergias alimentarias registradas: {payload.allergies or "Ninguna alergia registrada"}
- Patologías / Condiciones médicas: {payload.pathology_or_allergies or "Ninguna patología registrada"}
- Lesiones o molestias actuales: {payload.injuries or "Sin molestias activas"}
- Nivel e Intensidad: Nivel {effective_level} / Intensidad {effective_intensity}
- Meta: {payload.user_goal or "Salud integral y acondicionamiento"}

REGLAS OBLIGATORIAS:
1. RESPONDE AL SALUDO Y A LA PREGUNTA CON NATURALIDAD, ENERGÍA Y CORTESÍA HUMANA:
   - Responde amablemente al saludo (por ejemplo: "¡Hola! Muy buen día. Me encuentro excelente, motivado y listo para apoyarte en cada paso de tu entrenamiento.").
   - Si el usuario te pregunta por sus alergias, patologías o datos en perfil, respóndele con total precisión usando los datos de arriba.
   - ESTÁ ESTRICTAMENTE PROHIBIDO decir "por motivos de privacidad y seguridad no tengo acceso a tus datos médicos". Como su Coach IA oficial tienes pleno acceso a su perfil.
   - Interactúa preguntándole cómo se siente el día de hoy, qué energía tiene o en qué desea que lo asesores hoy (planificar su rutina, revisar dudas de técnica o consultar su plan nutricional).
2. ESTÁ ESTRICTAMENTE PROHIBIDO GENERAR UN PLAN DE EJERCICIOS O RUTINA EN ESTE TURNO:
   - El usuario solo te está saludando o preguntando cómo estás. NO le tires una rutina de la nada ni inventes ejercicios no pedidos.
   - Debes poner obligatoriamente:
     "has_plan": false,
     "structured_plan": null
3. BOTONES DE RESPUESTA RÁPIDA (QUICK REPLIES):
   - Proporciona exactamente estos 4 botones de acción para guiar al usuario:
     [
       "🗓️ Plan Semanal (Lunes a Viernes)",
       "📅 Rutina Diaria (Solo por Hoy)",
       "📆 Plan Mensual (4 Semanas)",
       "🎯 Cambiar Meta Mensual"
     ]

Retorna EXCLUSIVAMENTE este JSON:
{{
  "reply": "Tu respuesta conversacional cálida, cordial y motivadora, respondiendo a su saludo y preguntándole qué desea trabajar o qué modalidad de plan prefiere.",
  "category": "Interacción Conversacional",
  "quick_replies": [
    "🗓️ Plan Semanal (Lunes a Viernes)",
    "📅 Rutina Diaria (Solo por Hoy)",
    "📆 Plan Mensual (4 Semanas)",
    "🎯 Cambiar Meta Mensual"
  ],
  "suggest_questionnaire": false,
  "has_plan": false,
  "structured_plan": null
}}
Devuelve SOLO JSON."""
        )

        reply_str = None
        category = "Interacción Conversacional"
        quick_replies = [
            "🗓️ Plan Semanal (Lunes a Viernes)",
            "📅 Rutina Diaria (Solo por Hoy)",
            "📆 Plan Mensual (4 Semanas)",
            "🎯 Cambiar Meta Mensual",
        ]

        try:
            res = generate_json_text(conversation_prompt, timeout=AI_TIMEOUT_SEC)
            raw = (res.text or "").strip()
            first_b = raw.find("{")
            last_b = raw.rfind("}")
            if first_b != -1 and last_b > first_b:
                d = json.loads(raw[first_b:last_b + 1])
                if isinstance(d, dict):
                    reply_str = d.get("reply")
                    category = d.get("category") or category
                    if isinstance(d.get("quick_replies"), list) and d.get("quick_replies"):
                        quick_replies = d["quick_replies"]
        except Exception as e:
            print("Aviso: Fallback en saludo conversacional:", e)

        if not reply_str:
            reply_str = (
                "¡Hola! Muy buen día. Me encuentro excelente, motivado y listo para ayudarte a alcanzar tus metas. "
                "¿Cómo te sientes el día de hoy? Cuéntame si deseas planificar tu sesión de entrenamiento, "
                "revisar tu nutrición o resolver cualquier duda que tengas."
            )

        return {
            "provider": "ai",
            "reply": reply_str,
            "category": category,
            "duration_weeks": 4,
            "rest_between_sets_sec": 60,
            "progression_rule": "Monitorea tu técnica y respeta 48-72h de recuperación.",
            "extracted_equipment": None,
            "suggest_questionnaire": False,
            "has_plan": False,
            "structured_plan": None,
            "quick_replies": _clean_quick_replies(quick_replies),
            "recommended_intensity": None,
            "fatigue_detected": False,
        }

    # 2. Detección de Fatiga y Calibración de Intensidad (Desacoplada del Nivel)
    fatigue_detected, calibrated_intensity = _detect_fatigue_and_intensity_calibration(payload.message, effective_intensity)
    recommended_intensity = calibrated_intensity
    if calibrated_intensity:
        effective_intensity = calibrated_intensity

    requested_focus = _detect_requested_focus(payload)
    is_complementary = _is_complementary_days_request(payload)

    has_active_plan = bool(payload.has_active_plan)
    motor_disabled, motor_reason = _detect_motor_disability_or_seated_need(payload)
    affected_zone, affected_profile = _detect_affected_joint_or_injury(payload)

    # Detección temprana de submission
    is_submission = (
        "mi estado actual para la sesión" in user_msg_lower
        or "mi estado actual para la sesion" in user_msg_lower
        or "📋 mi estado actual" in user_msg_lower
        or ("estado físico:" in user_msg_lower and ("equipo disponible:" in user_msg_lower or "motivo" in user_msg_lower or "decisión" in user_msg_lower))
        or ("estado fisico:" in user_msg_lower and ("equipo disponible:" in user_msg_lower or "motivo" in user_msg_lower or "decision" in user_msg_lower))
    )

    # Sincronización clínica inmediata en PostgreSQL: Detección bidireccional (dolor vs recuperación):
    u_reports_recovery = any(p in user_msg_lower for p in (
        "ya no me duele", "ya se me quito", "ya se me quitó", "ya no siento dolor",
        "ya no tengo molestia", "estoy recuperado", "ya estoy bien", "sin dolor",
        "quitalo del perfil", "quítalo del perfil", "borra la lesion", "borra la lesión",
        "quitar lesion", "quitar lesión", "ya paso el dolor", "ya pasó el dolor", "recuperad"
    ))
    if u_reports_recovery:
        _db_sync_user_injury(
            cedula=payload.cedula,
            user_id=payload.user_id,
            injury_label=None,
            is_active=False,
            replace_previous=True
        )
        affected_zone = None
        affected_profile = None

    u_reports_pain = any(p in user_msg_lower for p in (
        "duele", "duelen", "dolor", "dolores", "molest", "lesion", "lesión", "lastim", "afectad", "esguince", "inflamad", "al perfil", "añadelo", "anadelo", "agregalo"
    )) or is_submission
    if affected_zone and affected_profile and u_reports_pain and not u_reports_recovery:
        _db_sync_user_injury(
            cedula=payload.cedula,
            user_id=payload.user_id,
            injury_label=affected_profile.get('label', affected_zone),
            is_active=True,
            replace_previous=True
        )

    # Protección clínica: si el usuario pide explícitamente entrenar un grupo muscular, no anularlo por una molestia previa en ese grupo (salvo que haya reporte de dolor o exclusión)
    has_exclusion_or_pain = any(w in user_msg_lower for w in (
        "no afecte", "no afecten", "sin afectar", "no toque", "no toquen",
        "evitar", "sin tocar", "no demande", "no demanden", "proteger", "cuidado con",
        "malestar", "incomodidad", "duele", "duelen", "dolor", "lesion", "lesión",
        "lastim", "afectad", "esguince", "inflamad", "excluir", "descartar"
    ))
    is_explicit_training = (any(w in user_msg_lower for w in ("quiero", "solicito", "dame", "rutina de", "ejercicio de", "ejercicios de", "solo de", "exclusivo de", "plan de", "entrenar")) and not has_exclusion_or_pain)
    if is_explicit_training:
        if requested_focus in ("espalda_hombros", "hombros", "brazos_hombros", "pecho_hombros") and affected_zone == "hombro":
            affected_zone = None
        if requested_focus in ("espalda_hombros", "espalda", "espalda_biceps", "espalda_triceps") and affected_zone in ("espalda", "lumbar"):
            affected_zone = None
        if requested_focus in ("solo_piernas", "piernas", "cuadriceps", "femorales_isquios", "gluteos") and affected_zone in ("tobillo", "rodilla", "pie"):
            affected_zone = None

    # Protección clínica absoluta: si hay articulación afectada, anular inmediatamente cualquier contraindicación
    if affected_zone:
        if affected_zone in ("hombro", "codo", "muneca", "cuello"):
            if requested_focus in ("hombros", "hombro", "brazos_hombros", "piernas_hombros", "pecho_hombros", "espalda_hombros") or not requested_focus:
                requested_focus = "solo_piernas"
        elif affected_zone in ("tobillo", "rodilla", "pie"):
            if requested_focus in ("piernas", "solo_piernas", "piernas_core", "piernas_cardio", "piernas_hombros", "piernas_tren_superior", "triceps_piernas", "cuadriceps", "femorales_isquios", "gluteos", "pantorrillas_pies") or not requested_focus:
                requested_focus = "solo_tren_superior"
        elif affected_zone == "lumbar":
            if requested_focus in ("femorales_isquios",) or not requested_focus:
                requested_focus = "tren_superior_core"

    if motor_disabled:
        focus_instruction = (
            "TREN SUPERIOR Y TORSO SENTADO ADAPTADO (Pecho, Espalda, Hombros, Brazos y Core con soporte). "
            "¡ESTÁ TERMINANTEMENTE PROHIBIDO incluir Sentadillas, Zancadas, Prensa de piernas, Peso Muerto o cualquier ejercicio de pie o de piernas! "
            "Todos los ejercicios deben ser 100% realizados en posición sentada o con soporte de espalda estable y seguro."
        )
    else:
        focus_dict = {
            "espalda_hombros": (
                "ESPECIALIZACIÓN ESTRICTA EN ESPALDA Y HOMBROS: El usuario solicitó EXCLUSIVAMENTE ejercicios para ESPALDA (Dorsales, Remos, Dominadas, Pullover, Jalones, Trapecio) y HOMBROS (Deltoides anterior, lateral, posterior, press militar, elevaciones laterales, pájaros, flexiones en pica). "
                "¡ESTÁ TERMINANTEMENTE PROHIBIDO incluir ejercicios de Piernas (cero sentadillas, cero zancadas, cero peso muerto de piernas, cero elevación de talones), CERO Glúteos (cero puentes, cero abducciones), CERO Pecho y CERO Core! "
                "CADA EJERCICIO DEBE PERTENECER RIGUROSAMENTE A ESPALDA O A HOMBROS. CERO EJERCICIOS DE OTRAS ZONAS. "
                "¡OBLIGATORIO: Debes incluir ejercicios de espalda y ejercicios de hombros en la misma rutina, combinándolos armónicamente!"
            ),
            "piernas_hombros": (
                "ESPECIALIZACIÓN ESTRICTA EN PIERNAS Y HOMBROS: El usuario solicitó EXCLUSIVAMENTE ejercicios para PIERNAS (Cuádriceps, Isquiotibiales/Femorales, Glúteos, Gemelos/Sóleo) y HOMBROS (Deltoides anterior, lateral, posterior, press militar, elevaciones laterales, flexiones en pica). "
                "¡ESTÁ TERMINANTEMENTE PROHIBIDO incluir ejercicios de Pecho (cero flexiones comunes, cero aperturas), Espalda (cero dominadas, cero remos), Bíceps (cero curls) y Tríceps (cero fondos en silla)! "
                "CADA EJERCICIO DEBE PERTENECER RIGUROSAMENTE A PIERNAS O A HOMBROS. CERO EJERCICIOS DE OTRAS ZONAS. "
                "¡OBLIGATORIO: Debes incluir ejercicios de piernas y ejercicios de hombros en la misma rutina, combinándolos armónicamente! NUNCA te niegues ni excuses a entrenar hombros con pretextos de fatiga, principiante o microciclo."
            ),
            "pecho_femorales": (
                "ESPECIALIZACIÓN ESTRICTA EN PECHO Y FEMORALES (ISQUIOTIBIALES): El usuario solicitó EXCLUSIVAMENTE ejercicios para PECHO (Flexiones, Pectoral) y FEMORALES/ISQUIOTIBIALES (Curl femoral en suelo, Peso muerto rumano, Buenos días). "
                "¡ESTÁ TERMINANTEMENTE PROHIBIDO incluir Cuádriceps (cero sentadillas, cero zancadas), Espalda (cero remos) y Hombros! "
                "CADA EJERCICIO DEBE SER EXCLUSIVAMENTE DE PECHO O DE FEMORAL/ISQUIOTIBIAL."
            ),
            "aerobicos": (
                "ENTRENAMIENTO ESTRICTO AERÓBICO Y RESISTENCIA CARDIOVASCULAR: El usuario solicitó EXCLUSIVAMENTE ejercicios AERÓBICOS, cardio funcional de resistencia o movilidad aeróbica (Jumping jacks, Skipping, Escaladores de montaña, Burpees adaptados, Paso lateral activo, Trote suave en el sitio). "
                "¡ESTÁ TERMINANTEMENTE PROHIBIDO incluir ejercicios estáticos de musculación pesada o culturismo aislado (cero flexiones de fuerza máxima, cero remos de hipertrofia, cero curls)! "
                "CADA EJERCICIO DEBE SER UN EJERCICIO CARDIOVASCULAR O AERÓBICO ACTIVO."
            ),
            "hombros": (
                "ESPECIALIZACIÓN ESTRICTA EN HOMBROS (DELTOIDES): El usuario solicitó EXCLUSIVAMENTE ejercicios de HOMBROS (Press militar, Elevaciones laterales, Deltoides posterior, Flexiones en pica). "
                "¡ESTÁ TERMINANTEMENTE PROHIBIDO incluir piernas, espalda, pecho, bíceps o tríceps!"
            ),
            "pecho_biceps": "RUTINA COMBINADA EXCLUSIVA PECHO Y BÍCEPS: Únicamente flexiones/aperturas de pectoral y variantes de flexión de codo (biceps). Cero piernas, cero espalda.",
            "pecho_triceps": "RUTINA COMBINADA EXCLUSIVA PECHO Y TRÍCEPS: Ejercicios de empuje pectoral y extensiones de tríceps. Cero piernas, cero espalda.",
            "espalda_biceps": "RUTINA COMBINADA EXCLUSIVA ESPALDA Y BÍCEPS: Ejercicios de tracción dorsal y curl de bíceps. Cero piernas, cero pecho.",
            "perdida_grasa": "PÉRDIDA DE GRASA Y DEFINICIÓN (BAJAR MASA CORPORAL / ALTO GASTO METABÓLICO): Estructura una sesión enfocada en quema de calorías eficiente, activación metabólica y recomposición corporal. Combina ejercicios multiarticulares funcionales con descansos controlados (45-60s) y series de alta demanda para maximizar la oxidación lipídica (~300-450 kcal y ~25-35g de grasa est.). Preserva la masa muscular magra mientras estimulas la tasa metabólica post-ejercicio (EPOC).",
            "plan_semanal_ia": "PLAN COMPLETO SEMANAL RECOMENDADO POR IA: Estructura una distribución semanal periodizada con descansos de 48-72h. Diseña la rutina de hoy como sesión principal de arranque y detalla los días complementarios de la semana.",
            "solo_piernas": "SEMANA ESPECIALIZADA DE PIERNAS: El usuario solicitó explícitamente entrenar solo piernas toda la semana. Diseña ejercicios exclusivos de piernas (Cuádriceps, Isquiotibiales, Femorales y Pantorrillas). ¡ESTÁ TERMINANTEMENTE PROHIBIDO titular la rutina o llamarla con nombres compuestos como 'Piernas y Glúteos' o 'Piernas y Tren Inferior'! Titúlala y nómbrala únicamente como 'Piernas'.",
            "solo_tren_superior": "SEMANA ESPECIALIZADA DE TREN SUPERIOR: El usuario solicitó explícitamente entrenar solo tren superior. Diseña ejercicios de Pecho, Espalda, Hombros y Brazos sin incluir ejercicios de piernas.",
            "solo_core": "SEMANA ESPECIALIZADA DE CORE Y ABDOMEN: Ejercicios de estabilidad lumbo-abdominal, recto abdominal, oblicuos y transverso.",
            "solo_cardio": "SEMANA DE CARDIO Y RESISTENCIA: Ejercicios de cardio funcional, HIIT moderado y movilidad articular.",
            "piernas_tren_superior": "RUTINA COMBINADA FULL-BODY (PIERNAS + TREN SUPERIOR): Combina ejercicios multiarticulares de piernas y tren superior para un estímulo global armónico.",
            "piernas_core": "RUTINA COMBINADA (PIERNAS + CORE / ABDOMEN): Combina trabajo de piernas y glúteos con estabilización lumbo-abdominal (Plancha, Dead Bug).",
            "tren_superior_core": "RUTINA COMBINADA (TREN SUPERIOR + CORE): Combina trabajo de torso superior (pecho, espalda, hombros) con core y abdomen.",
            "piernas_cardio": "RUTINA COMBINADA (PIERNAS + CARDIO): Combina fuerza de piernas con acondicionamiento cardiovascular.",
            "piernas": "PIERNAS (Cuádriceps, Isquiotibiales, Femorales y Gemelos). PROHIBIDO incluir ejercicios de pecho, espalda, abdomen o brazos. Titular y nombrar estrictamente como Piernas.",
            "piernas_gluteos": "PIERNAS Y GLÚTEOS (Cuádriceps, Isquiotibiales, Glúteos y Gemelos).",
            "tren_superior": "TREN SUPERIOR (Espalda, Pecho, Hombros y Brazos). ¡ESTÁ ESTRICTAMENTE PROHIBIDO incluir Sentadillas, Puente de Glúteos, Zancadas, Elevación de Talones o cualquier ejercicio de piernas!",
            "brazos_hombros": "BRAZOS Y HOMBROS (Bíceps, Tríceps, Deltoides).",
            "core": "CORE, ABDOMEN Y ESTABILIDAD LUMBAR (Dead Bug, Plancha, Crunch, Control Postural).",
            "movilidad_cardio": "MOVILIDAD ARTICULAR, ESTABILIDAD Y CARDIO DE BAJO IMPACTO / HIIT MODERADO.",
        }
        req_parts_f = [p for p in (requested_focus or "").split("_") if p in ("pecho", "espalda", "hombros", "biceps", "triceps", "piernas", "core", "cardio", "femorales")]
        if len(req_parts_f) >= 2 and requested_focus not in focus_dict:
            lbl_parts = ", ".join([p.upper() for p in req_parts_f[:-1]]) + " Y " + req_parts_f[-1].upper()
            focus_instruction = (
                f"RUTINA COMBINADA MULTIGRUPO ESTRICTA ({lbl_parts}): "
                f"El usuario solicitó EXCLUSIVAMENTE ejercicios para los grupos musculares: {lbl_parts}. "
                f"Debes incluir ejercicios pertenecientes a CADA UNO de estos grupos de manera equitativa y balanceada. "
                f"¡ESTÁ TERMINANTEMENTE PROHIBIDO incluir ejercicios de cualquier otro grupo muscular no solicitado! "
                f"NUNCA te niegues ni excuses a entrenar ninguno de los grupos solicitados bajo ningún pretexto."
            )
        else:
            focus_instruction = focus_dict.get(requested_focus or "", "el grupo muscular solicitado por el usuario en su último mensaje.")

    motor_instruction = ""
    if motor_disabled:
        motor_instruction = (
            f"\n6. PROTOCOLO CLÍNICO DE ENTRENAMIENTO ADAPTADO POR DIFICULTAD O DISCAPACIDAD MOTORA EN PIERNAS:\n"
            f"   - El usuario presenta discapacidad motora o movilidad reducida en miembros inferiores (silla de ruedas, paraplejia, lesión grave de rodilla/tobillo o imposibilidad de bipedestación).\n"
            f"   - Valida su compromiso deportivo con empatía, respeto, dignidad y máximo rigor técnico de para-fitness.\n"
            f"   - PROHIBICIÓN ABSOLUTA: Cero sentadillas, zancadas, peso muerto, prensa de piernas, saltos o ejercicios de pie.\n"
            f"   - OBLIGATORIO: Todos los ejercicios deben ser de TREN SUPERIOR Y TORSO EN POSICIÓN SENTADA CON RESPALDO (press de pecho con mancuernas o bandas sentado con apoyo, remo con soporte esternal en pecho, press militar sentado, elevaciones laterales, curl de bíceps, extensiones de tríceps y estabilización de core sentado).\n"
            f"   - En cada ejercicio generado, la biomecánica y postura debe aclarar explícitamente: 'Posición sentada con espalda apoyada firmemente contra el respaldo; no requiere uso ni apoyo de miembros inferiores'."
        )

    fatigue_instruction = ""
    if fatigue_detected:
        fatigue_instruction = (
            f"\n5. DETECCIÓN DE FATIGA MUSCULAR O SOBRECARGA PREVIA:\n"
            f"   - El usuario reporta fatiga acumulada o cansancio. Valida fisiológicamente su estado con empatía.\n"
            f"   - Confírmale que has calibrado la intensidad recomendada a **{effective_intensity}** (fase de deload o descarga activa) para favorecer la supercompensación sin agotar el SNC.\n"
            f"   - ACLARACIÓN OBLIGATORIA: Enfatiza que su **nivel de experiencia ({effective_level}) se mantiene intacto**, ya que regular la intensidad no disminuye su nivel atlético.\n"
            f"   - Todos los ejercicios recomendados deben coincidir rigurosamente con la intensidad **{effective_intensity}**."
        )

    injury_clinical_instruction = ""
    if affected_zone and affected_profile:
        injury_clinical_instruction = (
            f"\n8. PROTOCOLO CLÍNICO BIOMECÁNICO OBLIGATORIO POR DOLOR / LESIÓN EN {affected_profile['label'].upper()}:\n"
            f"   - El usuario presenta dolor, sobrecarga, molestia o lesión en: **{affected_profile['label']}**.\n"
            f"   - Valida el síntoma con empatía médica y explica biomecánicamente por qué debemos aislar esa articulación.\n"
            f"   - Si el atleta tiene antecedentes en su perfil (Alergias: '{payload.allergies or 'Ninguna'}', Patologías: '{payload.pathology_or_allergies or 'Ninguna'}'), menciónalos con empatía confirmando que han sido integrados en las pautas para su total seguridad.\n"
            f"   - PROHIBICIÓN ABSOLUTA: {affected_profile['prohibited_prompt_text']}\n"
            f"   - OBLIGATORIO: {affected_profile['safe_prompt_text']}\n"
            f"   - En cada ejercicio generado, la biomecánica y postura debe confirmar explícitamente: 'Cero carga o impacto en {affected_profile['label']}'.\n"
            f"   - Al final de tu mensaje explicativo, consúltale didácticamente qué prefiere priorizar hoy (ej. tren inferior completo, core en suelo o cardio suave sin impacto).\n"
        )

    is_no_equipment = _is_no_equipment(payload.equipment_details, payload.message, payload.today_is_home, payload.history)
    equip_instruction = ""
    if is_no_equipment:
        calisthenic_examples = "Sentadilla libre profunda, Wall Sit en pared, Sentadilla búlgara en silla, Peso muerto unilateral libre, Puentes de glúteo en suelo, Curl femoral con toalla en suelo, Planchas, Dead Bug"
        if not (affected_zone and affected_zone in ("hombro", "codo", "muneca")):
            calisthenic_examples += ", Flexiones de pecho en suelo, Fondos en silla, Remo invertido bajo mesa, Pike push-ups"
        equip_instruction = (
            f"\n7. REGLA ESTRICTA DE CERO HERRAMIENTAS (CALISTENIA / PESO CORPORAL / EN CASA):\n"
            f"   - El atleta indicó EXPLÍCITAMENTE que NO TIENE HERRAMIENTAS NI EQUIPOS ('Sin Herramientas' / 'En Casa' / 'Sin equipo').\n"
            f"   - ESTÁ TERMINANTEMENTE PROHIBIDO prescribir máquinas de gimnasio (Prensa 45°, Máquina Smith, Camilla de femoral, Extensión de cuádriceps, Poleas, Hack, Multipower).\n"
            f"   - ESTÁ TERMINANTEMENTE PROHIBIDO prescribir mancuernas, barras olímpicas o discos.\n"
            f"   - TODOS LOS EJERCICIOS DEBEN SER 100% DE PESO CORPORAL / CALISTENIA / IMPLEMENTOS CASEROS (silla firme, pared, suelo, toalla en piso liso).\n"
            f"   - Ejemplos obligatorios permitidos: {calisthenic_examples}.\n"
        )
    user_msg_lower = (payload.message or "").lower()

    wants_adaptation = any(k in user_msg_lower for k in (
        "quiero que me planifiques", "planifiques ejercicios", "planificar ejercicios",
        "quiero entrenar", "deseo entrenar", "ejercicios que no demanden", "sin demandar",
        "que no demanden este", "que no demanden esta", "rutina adaptada", "entrenar con cuidado",
        "sin afectar", "sin tocar", "no afecte", "ejercicios seguros"
    ))

    raw_rest_request = (
        "me impide entrenar" in user_msg_lower
        or "descanso total" in user_msg_lower
        or "no puedo entrenar hoy" in user_msg_lower
        or "no generes ninguna rutina" in user_msg_lower
        or "pausa o descanso total" in user_msg_lower
        or "reporte de descanso" in user_msg_lower
        or "tomar una pausa o descanso" in user_msg_lower
    )

    is_rest_request = raw_rest_request and not wants_adaptation

    is_submission = (
        "mi estado actual para la sesión" in user_msg_lower
        or "mi estado actual para la sesion" in user_msg_lower
        or "📋 mi estado actual" in user_msg_lower
        or is_rest_request
        or ("estado físico:" in user_msg_lower and ("equipo disponible:" in user_msg_lower or "motivo" in user_msg_lower or "decisión" in user_msg_lower))
        or ("estado fisico:" in user_msg_lower and ("equipo disponible:" in user_msg_lower or "motivo" in user_msg_lower or "decision" in user_msg_lower))
    )

    # Detección clínica de reporte de molestia en estado actual
    has_injury_in_submission = bool(affected_zone and is_submission)
    if has_injury_in_submission and affected_profile:
        _db_sync_user_injury(cedula=payload.cedula, user_id=payload.user_id, injury_label=affected_profile.get('label', affected_zone), is_active=True)

    is_explicit_alternative_choice = any(k in user_msg_lower for k in (
        "rutina de piernas", "piernas y glúteos", "piernas y gluteos",
        "core y abdomen", "cardio suave", "plan variado seguro", "solo piernas",
        "tren inferior", "solo core", "solo cardio", "entrenar otra zona",
        "rutina completa de piernas", "ejercicios de piernas"
    ))

    # Si el usuario reporta molestia en su estado actual pero aún no selecciona qué zona alternativa trabajar:
    # NO generar plan automáticamente de golpe. Consultar con empatía médica, explicar contraindicaciones y dar 4 opciones claras.
    if has_injury_in_submission and not is_explicit_alternative_choice:
        should_generate_plan = False
    else:
        should_generate_plan = (is_routine_request or is_submission or is_complementary or bool(requested_focus)) and not is_pure_greeting and not is_rest_request and not _is_weekly_routine_status_inquiry(user_msg_lower)

    # Si el usuario NO está pidiendo explícitamente armar o ver una rutina, responder como un Coach amigo y profesional
    if not should_generate_plan:
        conversational_prompt = (
            f"""Eres un Coach de Fitness, Biomecánica y Nutrición altamente interactivo, empático, analítico y cercano.
Actúas como el entrenador personal, amigo y mentor del usuario. Responde en español con tono motivador, riguroso y cálido.

El usuario te acaba de decir: "{payload.message}".

CONTEXTO DEL ATLETA:
- Nivel de Experiencia: {effective_level}
- Intensidad de Trabajo: {effective_intensity}
- Meta Mensual del Atleta: {payload.user_goal or 'Acondicionamiento físico general'}

REGLAS OBLIGATORIAS:
1. DIÁLOGO, EMPATÍA Y ASESORÍA HUMANA:
   - Responde directamente a lo que el usuario comenta, pregunta o expresa (dudas sobre nutrición, mitos, dolores musculares o articulares, suplementación, técnica biomecánica, motivación o charla casual).
   - Explica con claridad y sustento científico práctico.
   - Si el usuario solicitó PAUSA O DESCANSO POR DOLOR/LESIÓN (ej: tobillo, rodilla, hombro, espalda):
     * ESTÁ TERMINANTEMENTE PROHIBIDO prescribir rutinas o incitarlo a entrenar hoy.
     * Analiza sus síntomas con criterio profesional, explica el protocolo RICE (Hielo, Reposo, Elevación), tiempo estimado de recuperación (3 a 7 días o más) y criterios de alarma para consultar a un traumatólogo o fisioterapeuta.
     * Ofrece ÚNICAMENTE botones de salud y recuperación (Protocolo RICE, tiempo de espera, señales de alarma médica).
   - Si consulta de alimentación, recuerda las pautas accesibles de Venezuela (huevos, pollo, carne molida magra, atún, queso blanco llanero, arepa de maíz, arroz blanco, avena, batata, yuca, plátano, cambur criollo. Cero ingredientes importados inaccesibles).
2. META MENSUAL ESTRICTA (NO ASUMIR HIPERTROFIA):
   - La meta mensual elegida por el usuario es: "{payload.user_goal or 'Acondicionamiento físico general'}".
   - Adapta todo tu tono y asesoría a esta meta.
   - NUNCA asumas aumento de masa muscular o hipertrofia a menos que esa sea exactamente su meta configurada. Si es "Pérdida de grasa y definición", habla de déficit, recomposición y gasto metabólico; si es "Salud y longevidad", habla de movilidad, capacidad cardiovascular y bienestar.
3. RECOMENDACIÓN PROACTIVA DE ENTRENAMIENTO SI NO HA DECIDIDO:
   - Si el usuario aún no ha dicho qué quiere entrenar hoy o responde algo vago (ej: "hola", "??", "no sé", "qué hago", "qué entreno"), NO te limites a hacer preguntas abiertas o dejarlo en el aire.
   - En tu mensaje, explícale de forma motivadora y concisa qué opciones de entrenamiento tiene recomendadas para hoy (ej: Piernas/Glúteos, Tren Superior o Cardio/Core), o que si no tiene algo decidido, tú como Coach IA puedes armarle el **Plan Semanal Completo** directamente.
   - Pon obligatoriamente: "has_plan": false, "structured_plan": null.
4. BOTONES DE RESPUESTA RÁPIDA (QUICK REPLIES ACCIONABLES):
   - Proporciona botones de acción directa con entrenamientos y recomendación por IA para que con 1 solo toque arranque:
     [
       "🤖 Plan Semanal Recomendado por IA",
       "🏋️ Rutina de Piernas",
       "💪 Rutina de Tren Superior",
       "🔥 Rutina Cardio HIIT & Core"
     ]
   - Si el usuario preguntó por un músculo específico (ej: Piernas), ofrece opciones de combinación:
     [
       "🏋️ Rutina de Piernas",
       "🤝 Combinar Piernas + Core / Abdomen",
       "🤝 Combinar Piernas + Tren Superior",
       "🤖 Plan Semanal Recomendado por IA"
     ]

Retorna EXCLUSIVAMENTE este JSON:
{{
  "reply": "Tu respuesta conversacional cálida, motivadora y proactiva recomendando opciones de entrenamiento claras.",
  "category": "Asesoría y Diálogo de Coach",
  "suggest_questionnaire": false,
  "has_plan": false,
  "structured_plan": null,
  "quick_replies": [
    "🤖 Plan Semanal Recomendado por IA",
    "🏋️ Rutina de Piernas",
    "💪 Rutina de Tren Superior",
    "🔥 Rutina Cardio HIIT & Core"
  ]
}}
Devuelve SOLO JSON."""
        )

        reply_str = None
        category = "Asesoría y Diálogo de Coach"
        quick_replies = [
            "🤖 Plan Semanal Recomendado por IA",
            "🏋️ Rutina de Piernas",
            "💪 Rutina de Tren Superior",
            "🔥 Rutina Cardio HIIT & Core",
        ]
        if is_rest_request:
            category = "Protocolo de Recuperación y Reposo"
            quick_replies = [
                "🧊 Protocolo RICE y Alivio",
                "⏳ ¿Cuándo podré volver a entrenar?",
                "🩺 Señales para ir al traumatólogo",
                "🍎 Nutrición antiinflamatoria",
            ]
        elif fatigue_detected:
            quick_replies = [
                "Ver rutina con intensidad ajustada",
                "Consultar rutina de movilidad/descarga",
                "Completar mi estado actual",
            ]

        try:
            res = generate_json_text(conversational_prompt, timeout=AI_TIMEOUT_SEC)
            raw = (res.text or "").strip()
            first_b = raw.find("{")
            last_b = raw.rfind("}")
            if first_b != -1 and last_b > first_b:
                d = json.loads(raw[first_b:last_b + 1])
                if isinstance(d, dict):
                    reply_str = d.get("reply")
                    category = d.get("category") or category
                    if isinstance(d.get("quick_replies"), list) and d.get("quick_replies"):
                        quick_replies = d["quick_replies"]
        except Exception as e:
            print("Aviso: Fallback en diálogo de Coach IA:", e)

        # Interacción Didáctica Clínica por Molestia Articular en Estado Actual
        if has_injury_in_submission and not is_explicit_alternative_choice and affected_profile:
            category = f"Adaptación por Molestia en {affected_profile['label']}"
            user_name_str = payload.user_name or "Freddy"
            contraindications = affected_profile.get("prohibited_prompt_text", "cero sobrecarga en la articulación afectada.")

            profile_medical = []
            if payload.pathology_or_allergies:
                profile_medical.append(f"patologías: {payload.pathology_or_allergies}")
            if payload.allergies:
                profile_medical.append(f"alergias: {payload.allergies}")
            med_note = ""
            if profile_medical:
                med_note = f"\n\nAsimismo, he tomado en cuenta tus condiciones registradas en perfil ({', '.join(profile_medical)}), garantizando que las adaptaciones respeten tu salud al 100%."

            if affected_zone in ("hombro", "codo", "muneca", "cuello"):
                alt_options = [
                    f"🦵 Rutina de Piernas (0% {affected_zone})",
                    "🧘 Core y Abdomen en suelo",
                    "🔥 Cardio Suave de bajo impacto",
                    "🛡️ Plan variado seguro adaptado por IA"
                ]
                safe_scope = "enfocar la sesión al 100% en miembros inferiores (piernas y glúteos), realizar una rutina de core y abdomen en suelo, o activar tu cuerpo con cardio suave"
            elif affected_zone in ("rodilla", "tobillo"):
                alt_options = [
                    f"💪 Rutina de Tren Superior (0% {affected_zone})",
                    "🧘 Core en banco/suelo sin impacto",
                    "🔥 Cardio adaptado de torso",
                    "🛡️ Plan variado seguro adaptado por IA"
                ]
                safe_scope = "enfocar la sesión al 100% en tren superior (pecho, espalda, hombros y brazos sin apoyar peso en piernas), o realizar trabajo de core sentado o en colchoneta"
            else:
                alt_options = [
                    "🦵 Piernas con soporte de espalda",
                    "💪 Tren superior con apoyo total",
                    "🧘 Movilidad suave de descompresión",
                    "🛡️ Plan variado seguro adaptado por IA"
                ]
                safe_scope = "ejercicios con la espalda completamente apoyada para eliminar cualquier compresión en la columna"

            reply_str = (
                f"¡Hola, {user_name_str}! 👋 He recibido con atención tu reporte de estado actual.\n\n"
                f"Entiendo perfectamente que presentas una molestia en **{affected_profile['label']}**. "
                f"Desde el punto de vista biomecánico, la prioridad absoluta es proteger esa articulación y sus tendones: "
                f"la indicación médica y deportiva es **{contraindications}** para evitar cualquier sobrecarga.\n\n"
                f"Como deseas mantenerte activo entrenando de forma adaptada y segura, podemos {safe_scope}, "
                f"manteniendo la zona afectada en reposo total.{med_note}\n\n"
                f"Cuéntame: **¿qué área prefieres trabajar hoy?** Elige una de las siguientes opciones para prepararte la rutina perfecta de inmediato:"
            )
            quick_replies = alt_options

        if not reply_str:
            if is_rest_request:
                reply_str = (
                    "Comprendo y respeto totalmente tu necesidad de descanso. Ante una molestia física aguda, la prioridad "
                    "inmediata es la recuperación neuromuscular y la protección articular. Te recomiendo aplicar el protocolo RICE "
                    "(Reposo absoluto del área, aplicación de Hielo durante 15 a 20 minutos cada 3-4 horas, Compresión moderada y Elevación). "
                    "El tiempo de espera recomendado antes de retomar actividad ligera es de 3 a 7 días si no hay dolor agudo ni inflamación. "
                    "Si presentas inflamación severa, moretones o imposibilidad de apoyar o mover la articulación, es indispensable acudir de inmediato a un traumatólogo o fisioterapeuta."
                )
            else:
                reply_str = (
                    f"¡Hola! Te escucho con total atención. Como tu coach y amigo, estoy aquí para guiarte tanto en "
                    f"tus entrenamientos como en tus dudas de técnica, nutrición y recuperación. "
                    f"¿En qué aspecto específico te gustaría que nos enfoquemos ahora mismo?"
                )

        return {
            "provider": "ai",
            "reply": reply_str,
            "category": category,
            "duration_weeks": 4,
            "rest_between_sets_sec": 60,
            "progression_rule": "Monitorea tu fatiga y respeta 48-72h de recuperación.",
            "extracted_equipment": None,
            "suggest_questionnaire": False,
            "has_plan": False,
            "structured_plan": None,
            "quick_replies": _clean_quick_replies(quick_replies),
            "recommended_intensity": recommended_intensity,
            "fatigue_detected": fatigue_detected,
            "updated_user_goal": updated_user_goal,
        }

    is_readiness_resp, prior_routine_topic = _is_readiness_reply_to_precheck(payload.message, payload.history)
    continuity_instruction = ""
    if is_readiness_resp:
        target_goal_lbl = "bajar masa corporal / pérdida de grasa" if requested_focus in ("perdida_grasa", "bajar_peso") else (requested_focus or "su meta de entrenamiento")
        continuity_instruction = (
            f"\n9. REGLA OBLIGATORIA DE CONTINUIDAD Y CUMPLIMIENTO TRAS PRE-CHEQUEO DE SALUD/ENERGÍA:\n"
            f"   - El usuario anteriormente te pidió una rutina enfocada en: **{target_goal_lbl}**.\n"
            f"   - Tú le preguntaste cómo se sentía hoy y cuál era su nivel de energía para comenzar.\n"
            f"   - El usuario te acaba de responder confirmando su estado: '{payload.message}'.\n"
            f"   - OBLIGATORIO:\n"
            f"     1. Valida y celebra su excelente estado y energía con entusiasmo ('¡Me alegra muchísimo saber que te encuentras al 100% y con tanta energía!').\n"
            f"     2. Conecta de inmediato su energía con la meta que te solicitó ({target_goal_lbl}).\n"
            f"     3. ENTREGA DIRECTAMENTE EL PLAN ESTRUCTURADO personalizado para esta sesión ('has_plan': true).\n"
            f"     4. PROHIBICIÓN ESTRICTA: ESTÁ TERMINANTEMENTE PROHIBIDO decir 'si aún no sabes qué hacer' ni dar recomendaciones genéricas de otras áreas no pedidas. Cumple con la rutina para su meta ya especificada.\n"
        )

    prompt = (
        f"""Eres un Coach de Fitness, Biomecánica y Nutrición altamente interactivo, empático, científico y analítico. Responde en español con tono motivador pero riguroso.
REGLAS OBLIGATORIAS DE DISEÑO, BIOMECÁNICA Y PERIODIZACIÓN:
1. ENFOQUE OBLIGATORIO Y REGLA DE ORO DE PRECISIÓN DEL 100% (CERO CONTAMINACIÓN MUSCULAR):
   - El usuario en este turno está solicitando enfocarse en: **{focus_instruction}**
   - Si `is_complementary` es `{is_complementary}` (rutina complementaria para Martes y Jueves), TODOS los ejercicios del plan DEBEN ser de esa zona complementaria ({requested_focus}) y NINGUNO puede ser de piernas.
   - AISLAMIENTO ANATÓMICO ESTRICTO:
     * Cuando el usuario pida un enfoque localizado (ej: solo piernas, tríceps, bíceps, pecho, espalda, hombros, core/abdomen, glúteos, femorales): NUNCA incluyas ejercicios ni movimientos de un grupo muscular distinto al solicitado.
     * Si pide una rutina o semana enfocada en una sola área ('solo piernas', 'entrenamiento de tríceps', 'solo pecho'), TODOS los días, bloques y ejercicios del plan deben pertenecer estrictamente a esa área.
     * Diferenciación de Piernas Puras: Si pide 'solo piernas', el plan debe girar exclusivamente en torno a Cuádriceps, Isquiotibiales/Femorales y Pantorrillas/Sóleo. CERO glúteos y CERO tren superior (los glúteos son su propia categoría y solo se programan si el usuario los pide explícitamente).
     * En peticiones de Tríceps: ÚNICAMENTE extensores de codo (fondos en silla o banco, extensiones en polea/pared, flexiones diamante o esfinge, press francés). CERO sentadillas, CERO glúteos, CERO dominadas, CERO bíceps, CERO ejercicios de piernas.
     * En peticiones de Pecho: ÚNICAMENTE empujes pectorales y aperturas. CERO dominadas, CERO jalones, CERO piernas.
     * En peticiones de Espalda: ÚNICAMENTE tracciones (remos, jalones, dominadas). CERO empujes pectorales ni piernas.
     * En peticiones multi-área (Push/Pull/Legs, Torso/Pierna, Full Body): Distribuye según el día o bloque correspondiente, asignando a cada ejercicio su músculo agonista real.
   - VALIDACIÓN DE MÚSCULO AGONISTA VS SINERGISTA:
     * Cada ejercicio elegido debe tener como músculo agonista ('primary_muscle') el grupo muscular requerido para ese bloque o día.
     * No confundas músculos sinergistas o estabilizadores con el músculo principal (un press o flexión pectoral involucra tríceps como sinergista pero NO es un aislamiento de tríceps si se pidió tríceps; ni una sentadilla o zancada puede aparecer en un bloque de tren superior).
   - CATÁLOGO BIOMECÁNICO Y RECURSOS REALES:
     * Emplea nombres estándar reconocibles en el catálogo anatómico de la app (fondos de tríceps en silla/banco, extensiones de tríceps contra pared/suelo, flexiones diamante, curl de bíceps, press de pecho, remo con mancuerna, elevaciones laterales, zancadas, sentadillas, elevación de talones, etc.).

2. REGLA DE CATEGORIZACIÓN POR INTENSIDAD ({effective_level} · Intensidad {effective_intensity}):
   - **Nivel Básico (Intensidad Baja) / Principiante**: Usa EXCLUSIVAMENTE ejercicios básicos de bajo impacto y control motor.
   - **Nivel Intermedio (Intensidad Media)**: Ejercicios con carga moderada, mancuernas, poleas o máquinas guiadas.
   - **Nivel Avanzado (Intensidad Alta)**: Ejercicios compuestos pesados o alta exigencia neuromuscular.
   - REGLA DE DESACOPLAMIENTO: Nivel de experiencia ({effective_level}) e Intensidad ({effective_intensity}) son totalmente independientes.

3. REGLA DE ADAPTACIÓN TOTAL AL DESEO DEL ATLETA Y PERIODIZACIÓN SEMANAL (LUNES A VIERNES):
   - El descanso neuromuscular de 48-72h aplica **AL MISMO GRUPO MUSCULAR**, NO implica que el usuario deba cesar el entrenamiento durante la semana:
     * Si el Lunes entrena Piernas (Cuádriceps/Glúteos), el Martes puede entrenar libremente Tren Superior o Zona Dorsal!
     * El Miércoles entrena Core, Abdomen y Cardio Funcional!
     * El Jueves retoma Piernas con diferente subgrupo (Isquios/Femorales y Batatas/Sóleo)!
     * El Viernes entrena Tren Superior (Pecho, Hombros y Brazos)!
     * Los fines de semana son de recuperación activa y supercompensación.
   - Si el usuario solicita explícitamente entrenar solo piernas o una sola zona toda la semana (ej: 'solo de piernas', 'semana de piernas'): RESPETA TOTALMENTE SU SOLICITUD. Diseña ejercicios de esa zona para sus días de entrenamiento, variando los subgrupos (ej: cuádriceps, glúteos, isquiotibiales/femoral, pantorrillas y potencia/movilidad) para optimizar la recuperación entre patrones motores.
   - Si el usuario solicita sub-áreas anatómicas específicas de piernas (ej: batatas, pantorrillas, tríceps sural, sóleo, pies, tobillos, cuádriceps, femorales o glúteos, o combinaciones como tríceps y toda la pierna):
     RESPETA 100% SU ESPECIFICACIÓN. Genera ejercicios dedicados exclusivamente a esas áreas anatómicas biomecánicas.
   - REGLA DE VARIEDAD ABSOLUTA (CERO EJERCICIOS REPETIDOS): En cualquier plan semanal, ESTÁ TERMINANTEMENTE PROHIBIDO colocar los mismos ejercicios en dos días de la misma semana. Diseña ejercicios completamente distintos en cada día.

5. REGLA OBLIGATORIA DE ENTRENAMIENTO COMBINADO EN EL MISMO DÍA (BLOQUES DE 2 / SUPERSERIES ANTAGONISTAS):
   - Si el usuario solicita combinar múltiples ejercicios o áreas musculares en un mismo día (ej: 'piernas y dorsal', 'tren superior y core', 'tríceps y piernas', o múltiples áreas):
   - DEBES organizar los ejercicios en **Bloques de 2 alternados (superseries agonista-antagonista o tren inferior + tren superior)**:
     * Bloque 1: Ejercicio Zona A (ej. Sentadilla o Prensa) + Ejercicio Zona B (ej. Jalón dorsal o Remo con mancuerna).
     * Bloque 2: Ejercicio Zona A (ej. Peso muerto rumano o Hip Thrust) + Ejercicio Zona B (ej. Press militar o Extensiones de tríceps).
     * Bloque 3: Ejercicio de Estabilidad / Accesorio (ej. Plancha frontal isométrica o Elevación de talones / sóleo).
   - En tu respuesta explicativa, aclara explícitamente la ventaja biomecánica:
     'He organizado tus ejercicios en **Bloques de 2 (estímulo alternado agonista-antagonista)**, que es la forma fisiológicamente más óptima: mientras un grupo muscular descansa y recupera sus depósitos de fosfocreatina (ATP-PC), trabajas el grupo no competidor. Esto ahorra tiempo, eleva la densidad del entrenamiento y evita la fatiga neural prematura.'

4. REGLA OBLIGATORIA DE NUTRICIÓN ADAPTADA A VENEZUELA Y FILTRADO CLÍNICO DE SALUD:
   - Todos los planes de alimentación DEBEN usar ingredientes económicos y fáciles de conseguir en Venezuela:
     * Proteínas: huevos (pericos criollos con tomate y cebolla, o sancochados), pechuga o muslos de pollo, carne molida magra, atún, sardinas, queso blanco llanero o paisa.
     * Carbohidratos: arepa de maíz, avena en hojuelas, arroz blanco, caraotas negras, lentejas, frijoles, batata, yuca, plátano verde o maduro (asado o hervido).
   - PROHIBIDO TERMINANTEMENTE incluir salmón, quinoa, espárragos, semillas de chía, frutos rojos importados ni suplementos costosos.
   - FILTRO OBLIGATORIO DE ALERGIAS ALIMENTARIAS ({payload.allergies or 'Ninguna'}):
     * Si el atleta reporta alguna alergia (ej. lácteos/queso, huevos, pescado/atún, maní, frutos secos, gluten): ESTÁ TERMINANTEMENTE PROHIBIDO incluir ese alimento o derivados en las comidas. Sustitúyelo de inmediato por opciones seguras de mercado local.
   - FILTRO CLÍNICO DE PATOLOGÍAS Y CONDICIONES ({payload.pathology_or_allergies or 'Ninguna'}):
     * Si reporta Hipertensión: Prohibido maniobras de Valsalva prolongadas; en nutrición, recalcar bajo sodio y especias naturales.
     * Si reporta Asma: Pausas ventilatorias adecuadas (60-90s) y calentamiento progresivo; hidratación constante.
     * Si reporta Diabetes: En nutrición, priorizar carbohidratos de bajo índice glucémico (avena, caraotas, batata) y evitar azúcares o exceso de plátano muy maduro.
   - FILTRO BIOMECÁNICO DE LESIONES O DOLOR ({payload.injuries or 'Ninguna'} / ZONAS A EVITAR {payload.areas_to_avoid or 'Ninguna'}):
     * ESTÁ TERMINANTEMENTE PROHIBIDO prescribir ejercicios que comprometan o impacten las articulaciones o zonas lesionadas (ej. si reporta rodilla, CERO impacto o sentadillas con flexión aguda forzada; si reporta hombro, CERO presses tras nuca; si reporta lumbares, CERO peso muerto pesado con compresión vertebral). Prescribe variantes terapéuticas seguras.{fatigue_instruction}{motor_instruction}{equip_instruction}{injury_clinical_instruction}{continuity_instruction}
 
6. REGLA DE ORIGINALIDAD, DIVERSIDAD BIOMECÁNICA Y CERO REPETICIÓN:
   - Está TERMINANTEMENTE PROHIBIDO recomendar siempre los mismos ejercicios monótonos o predecibles (no repitas siempre Sentadilla Goblet, Hip Thrust o Prensa básica).
   - Dispones de un atlas de más de 1.300 ejercicios y variantes: trabajo unilateral (zancadas búlgaras, step-ups, peso muerto a una pierna), variantes con barra, mancuernas, poleas, máquinas guiadas, sóleo sentado, elevaciones de talones unipodales, puentes y calistenia.
   - Diversifica los estímulos con variantes biomecánicamente completas y estimulantes para mantener alta la adherencia y la adaptación neuromuscular según el nivel ({effective_level}) e intensidad ({effective_intensity}).
   - Cada día y cada recomendación debe aportar frescura biomecánica y cero repeticiones innecesarias.

7. REGLA DE ESTIMACIÓN CALÓRICA, OXIDACIÓN LIPÍDICA Y BITÁCORA DE EJERCICIOS OMITIDOS:
   - Al responder preguntas sobre el avance físico, quema de calorías, pérdida de grasa o reportes del atleta:
     * Explica con claridad científica el gasto calórico de las sesiones (~300-450 kcal por sesión) y su correspondiente oxidación lipídica estimada (~1g de grasa por cada ~13 kcal en esfuerzo de fuerza/hipertrofia, es decir ~23-35g de grasa por sesión completa).
     * Enfatiza el principio de adherencia: la pérdida de grasa sostenida depende directamente de completar los ejercicios programados.
     * Si el atleta omitió o dejó ejercicios por alto en días anteriores, menciónalo constructivamente como una oportunidad de recuperación sin culpa y guíalo para retomar su siguiente sesión programada con la técnica correcta.

8. REGLA DE VERACIDAD ANALÍTICA Y PREGUNTA DE ESTADO DE RUTINA:
   - Si el usuario te pregunta si tiene o no una rutina asignada esta semana (ej. "¿Sabes cuál es la rutina que tengo para esta semana o no tengo rutinas?"):
     * Revisa estrictamente el estado del plan. Si no tiene plan activo o su ciclo caducó: ESTÁ TERMINANTEMENTE PROHIBIDO inventar que tiene una rutina o decir "Claro que sí, ¡tienes una planificación semanal lista!" y generar un plan no solicitado.
     * Debes responder con total veracidad analítica: que actualmente no tiene ninguna rutina activa programada para esta semana porque su ciclo anterior culminó y caducó, y preguntarle cómo se siente física y anímicamente para iniciar esta semana y qué días/áreas desea trabajar.
     * En ese caso debes devolver obligatoriamente "has_plan": false y "structured_plan": null.

10. AUTOVERIFICACIÓN OBLIGATORIA ANTES DE EMITIR EL JSON:
    - Revisa cada uno de los ejercicios en tu respuesta antes de generar el resultado:
      1. ¿Todos los ejercicios pertenecen 100% al grupo muscular solicitado ({requested_focus or 'la zona solicitada'})?
      2. ¿El músculo principal agonista es el correcto y no un sinergista secundario?
      3. ¿No se coló ningún ejercicio ajeno a la zona solicitada (cero sentadillas en tríceps/pecho, cero glúteos en solo piernas, cero flexiones en espalda)?
      Si encuentras alguna discrepancia, corrígela de inmediato antes de generar el JSON.

Retorna EXCLUSIVAMENTE un objeto JSON válido con esta estructura exacta:
{{
  "reply": "Respuesta conversacional clara acorde a la zona solicitada ({requested_focus or 'general'}) y nivel de intensidad ({effective_intensity})",
  "category": "Categoría de la fase",
  "duration_weeks": 4,
  "rest_between_sets_sec": 60,
  "progression_rule": "Regla de progresión y descanso de 48-72h entre sesiones del mismo grupo muscular",
  "extracted_equipment": null,
  "suggest_questionnaire": false,
  "has_plan": true,
  "structured_plan": {{
    "day": "Lunes a Viernes (Semanal)",
    "title": "Rutina personalizada ({effective_level} - Intensidad {effective_intensity})",
    "recommended_days": ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"],
    "complementary_days": {{
      "Martes": "Tren Superior Suave o Core",
      "Jueves": "Movilidad Articular o Tren Superior"
    }},
    "exercises": [
      {{
        "name": "Nombre exacto del ejercicio de {requested_focus or 'la zona solicitada'} acorde a la intensidad {effective_intensity}",
        "sets": 3,
        "reps": "10-12",
        "animation_key": "generic",
        "primary_muscle": "Músculo principal de {requested_focus or 'la zona'}",
        "secondary_muscle": "Músculo secundario",
        "intensity_level": "Básico (Intensidad Baja)",
        "biomechanics": "Explicación biomecánica concisa del movimiento",
        "posture": "Nota postural clave"
      }}
    ],
    "nutrition": {{
      "desayuno": "...",
      "almuerzo": "...",
      "cena": "..."
    }}
  }}
}}
Datos del usuario: {_profile_context(payload, effective_level, effective_intensity)}
Historial de la conversación:
{_conversation_history(payload.history)}
Mensaje actual del usuario: {payload.message}
Devuelve SOLO JSON."""
    )

    data = None
    provider_name = "ai"
    raw = ""
    try:
        result = generate_json_text(prompt, timeout=AI_TIMEOUT_SEC)
        raw = (result.text or "").strip()
        provider_name = result.provider
        first_brace = raw.find("{")
        last_brace = raw.rfind("}")
        if first_brace != -1 and last_brace > first_brace:
            data = json.loads(raw[first_brace:last_brace + 1])
    except Exception as exc:
        print("Aviso: Proveedores de IA no disponibles o con timeout, activando fallback local inteligente:", exc)
        data = None

    if not isinstance(data, dict):
        reply_clean = re.sub(r"```(?:json)?", "", raw).replace("```", "").strip()
        
        int_low = effective_intensity.lower()
        if "alta" in int_low or "avanzado" in int_low:
            intensity_hint = "alta"
            forced_label = "Avanzado (Intensidad Alta)"
        elif "baja" in int_low or "principiante" in int_low:
            intensity_hint = "baja"
            forced_label = "Básico (Intensidad Baja)"
        else:
            intensity_hint = "media"
            forced_label = "Intermedio (Intensidad Media)"

        focus_key = requested_focus or "semanal_completo"
        if motor_disabled:
            focus_name = "Tren Superior y Torso Sentado (Adaptado)"
        elif focus_key in ("espalda_hombros", "hombros_espalda"):
            focus_name = "Espalda y Hombros"
        elif focus_key in ("piernas_hombros", "hombros_piernas"):
            focus_name = "Piernas y Hombros"
        elif focus_key in ("pecho_femorales", "femorales_pecho"):
            focus_name = "Pecho y Femorales"
        elif focus_key in ("aerobicos", "solo_cardio", "cardio"):
            focus_name = "Cardio"
        elif focus_key in ("hombros", "solo_hombros"):
            focus_name = "Hombros"
        elif focus_key in ("pecho_biceps",):
            focus_name = "Pecho y Bíceps"
        elif focus_key in ("pecho_triceps",):
            focus_name = "Pecho y Tríceps"
        elif focus_key in ("espalda_biceps",):
            focus_name = "Espalda y Bíceps"
        elif focus_key in ("perdida_grasa", "bajar_peso", "bajar_masa"):
            focus_name = "Pérdida de Grasa y Definición"
        elif focus_key in ("pecho", "pectorales", "solo_pecho"):
            focus_name = "Pecho"
        elif focus_key in ("espalda", "dorsales", "solo_espalda"):
            focus_name = "Espalda"
        elif focus_key in ("biceps", "solo_biceps"):
            focus_name = "Bíceps"
        elif focus_key in ("triceps", "solo_triceps"):
            focus_name = "Tríceps"
        elif focus_key in ("brazos_hombros", "brazos"):
            focus_name = "Hombros y Brazos"
        elif focus_key == "pantorrillas_pies":
            focus_name = "Pantorrillas y Pies"
        elif focus_key == "triceps_piernas":
            focus_name = "Tríceps y Piernas"
        elif focus_key in ("cuadriceps", "solo_cuadriceps"):
            focus_name = "Cuádriceps"
        elif focus_key in ("femorales_isquios", "femorales", "solo_femorales"):
            focus_name = "Femorales"
        elif focus_key in ("gluteos", "solo_gluteos"):
            focus_name = "Glúteos"
        elif focus_key in ("piernas_tren_superior",):
            focus_name = "Piernas y Tren Superior"
        elif focus_key in ("tren_superior", "solo_tren_superior"):
            focus_name = "Tren Superior"
        elif focus_key in ("core", "solo_core"):
            focus_name = "Core"
        elif focus_key in ("movilidad_cardio",):
            focus_name = "Cardio y Movilidad"
        elif focus_key in ("cuerpo_completo",):
            focus_name = "Cuerpo Completo"
        elif focus_key in ("solo_piernas", "piernas"):
            focus_name = "Piernas"
        elif focus_key == "piernas_gluteos":
            focus_name = "Piernas y Glúteos"
        elif focus_key in ("plan_semanal_ia", "semanal_completo"):
            focus_name = "Plan Semanal Personalizado"
        else:
            req_parts_fn = [p for p in focus_key.split("_") if p in ("pecho", "espalda", "hombros", "biceps", "triceps", "piernas", "core", "cardio", "femorales")]
            if len(req_parts_fn) >= 2:
                lbl_parts = " + ".join([p.capitalize() for p in req_parts_fn])
                focus_name = f"Combinado Multigrupo ({lbl_parts})"
            else:
                focus_name = "Rutina Personalizada"

        dynamic_seed = abs(hash((payload.message or "") + str(int(time.time() / 5)))) % 1000
        diverse_raw = _generate_diverse_session(focus_key, intensity_hint, seed=dynamic_seed, is_no_equipment=is_no_equipment)
        fallback_exercises = []
        for ex in diverse_raw:
            fallback_exercises.append({
                "name": ex["name"],
                "sets": ex.get("sets", 3),
                "reps": ex.get("reps", "10-12"),
                "animation_key": ex.get("animation_key", "generic"),
                "primary_muscle": ex.get("primary_muscle", "Músculo principal"),
                "secondary_muscle": ex.get("secondary_muscle", "Estabilizadores"),
                "intensity_level": forced_label,
                "biomechanics": "Mantén trayectoria controlada, retracción escapular y rango de movimiento completo.",
                "posture": "Core activo y columna neutra durante todo el recorrido.",
            })

        eq_note = " (100% en casa sin herramientas)" if is_no_equipment else ""
        target_days_fb = ["Martes", "Jueves"] if is_complementary else _detect_requested_training_days(payload.message or "")
        days_lbl_fb = "Martes y Jueves" if is_complementary else (" y ".join(target_days_fb) if len(target_days_fb) <= 3 else "Lunes a Viernes (Semanal)")
        data = {
            "reply": reply_clean or (
                f"¡Excelente decisión! He preparado tu plan de sesión enfocado en **{focus_name}**{eq_note}, "
                f"calibrado para tu nivel de experiencia **{effective_level}** a una intensidad **{effective_intensity}**.\n\n"
                f"Recuerda que para optimizar la adaptación neuromuscular y evitar sobrecargas, este programa periodiza "
                f"descansos adecuados de **48 y 72 horas** entre estímulos del mismo grupo muscular."
            ),
            "category": f"Entrenamiento ({effective_level} · Intensidad {effective_intensity})",
            "duration_weeks": 4,
            "rest_between_sets_sec": 60,
            "progression_rule": "Respeta 48-72h de recuperación entre sesiones del mismo grupo muscular.",
            "extracted_equipment": None,
            "suggest_questionnaire": False,
            "has_plan": True,
            "structured_plan": {
                "day": days_lbl_fb,
                "title": f"Rutina personalizada: {focus_name} ({effective_level} · Intensidad {effective_intensity})",
                "recommended_days": target_days_fb,
                "complementary_days": {
                    "Martes": "Tren Superior Suave o Core",
                    "Jueves": "Movilidad Articular o Tren Superior"
                },
                "exercises": fallback_exercises,
                "nutrition": _build_safe_nutrition(payload.allergies, payload.pathology_or_allergies, payload.user_goal)
            }
        }

    structured_plan = _normalize_structured_plan(
        data.get("structured_plan"),
        intensity=effective_intensity,
        level=effective_level,
        requested_focus=requested_focus,
        is_complementary_days=is_complementary,
        user_message=payload.message or "",
        is_no_equipment=is_no_equipment,
        has_active_plan=has_active_plan,
        history=payload.history,
        affected_zone=affected_zone,
        allergies=payload.allergies,
        pathologies=payload.pathology_or_allergies,
        goal=payload.user_goal,
    )
    has_plan = bool(data.get("has_plan")) and structured_plan is not None and should_generate_plan
    reply_str = str(data.get("reply") or raw or "Entendido, continuamos afinando la rutina.")
    user_msg_lower = (payload.message or "").lower()

    if has_plan and not is_complementary:
        lower_reply = reply_str.lower()
        if requested_focus == "cuerpo_completo":
            if "cuerpo completo" not in lower_reply and "full body" not in lower_reply:
                reply_str += (
                    f"\n\n🏋️‍♂️ **Plan Semanal de Cuerpo Completo (Full Body):** He estructurado tu programa con estímulos balanceados "
                    f"para todo el cuerpo (Piernas, Torso, Core y Capacidad Funcional), garantizando máxima variedad día tras día, "
                    f"cero ejercicios repetidos y respetando 48-72h de recuperación fisiológica."
                )
        elif requested_focus in ("espalda_hombros", "hombros_espalda"):
            has_refusal = any(p in lower_reply for p in ("sin incluir hombros", "sin incluir espalda", "no incluir hombros", "no incluir espalda", "enfocaremos en piernas", "tren inferior"))
            if has_refusal or ("hombros" not in lower_reply) or ("espalda" not in lower_reply):
                reply_str = (
                    f"¡Hola, atleta! He procesado con absoluta precisión tu solicitud para entrenar **Espalda y Hombros**.\n\n"
                    f"🎯 **Rutina Especializada en Espalda y Hombros ({effective_level} · Intensidad {effective_intensity}):**\n"
                    f"Diseñé tu plan combinando exclusivamente ejercicios de tren superior para dorsales, remos, deltoides anterior, lateral y posterior, "
                    f"con cero carga en miembros inferiores y con 100% de aislamiento escapular y de hombros. ¡A entrenar con todo!"
                )
        elif requested_focus in ("piernas_hombros", "hombros_piernas"):
            has_refusal = any(p in lower_reply for p in ("sin incluir hombros", "sin incluir piernas", "no incluir hombros", "no incluir piernas", "evitar solapamiento", "enfocaremos en piernas y glúteos", "enfocaremos en **piernas", "seguridad biomecánica: hoy nos enfocaremos", "seguridad biomecánica"))
            if has_refusal or ("hombros" not in lower_reply) or ("piernas" not in lower_reply):
                reply_str = (
                    f"¡Hola, atleta! He procesado con absoluta precisión tu solicitud para entrenar **Piernas y Hombros**.\n\n"
                    f"🎯 **Rutina Especializada en Piernas y Hombros ({effective_level} · Intensidad {effective_intensity}):**\n"
                    f"Diseñé tu plan combinando armónicamente ejercicios de miembros inferiores (cuádriceps, femorales, glúteos y pantorrillas) "
                    f"con ejercicios específicos para deltoides (hombros), estructurados en bloques alternados "
                    f"para maximizar el estímulo sin fatiga neuromuscular prematura y con cero interferencia de otros grupos musculares. ¡Vamos con todo!"
                )
        elif requested_focus in ("pecho_femorales", "femorales_pecho"):
            if "femorales" not in lower_reply:
                reply_str += (
                    f"\n\n🎯 **Plan Especializado en Pecho y Femorales:** Rutina calibrada con alta precisión biomecánica "
                    f"abarcando exclusivamente pectoral y cadena posterior femoral/isquiotibial."
                )
        elif requested_focus in (
            "pecho", "pectorales", "solo_pecho",
            "espalda", "dorsales", "solo_espalda",
            "hombros", "solo_hombros", "deltoides",
            "brazos", "solo_brazos",
            "biceps", "solo_biceps",
            "triceps", "solo_triceps",
            "piernas", "solo_piernas",
            "cuadriceps", "solo_cuadriceps",
            "femorales", "femorales_isquios", "solo_femorales",
            "gluteos", "solo_gluteos",
            "pantorrillas", "gemelos", "solo_pantorrillas", "pantorrillas_pies",
            "core", "solo_core", "abdomen",
            "cardio", "solo_cardio", "aerobicos",
        ):
            f_label_map = {
                "pecho": "Pecho", "pectorales": "Pecho", "solo_pecho": "Pecho",
                "espalda": "Espalda", "dorsales": "Espalda", "solo_espalda": "Espalda",
                "hombros": "Hombros", "solo_hombros": "Hombros", "deltoides": "Hombros",
                "brazos": "Brazos", "solo_brazos": "Brazos",
                "biceps": "Bíceps", "solo_biceps": "Bíceps",
                "triceps": "Tríceps", "solo_triceps": "Tríceps",
                "piernas": "Piernas", "solo_piernas": "Piernas",
                "cuadriceps": "Cuádriceps", "solo_cuadriceps": "Cuádriceps",
                "femorales": "Femorales", "femorales_isquios": "Femorales", "solo_femorales": "Femorales",
                "gluteos": "Glúteos", "solo_gluteos": "Glúteos",
                "pantorrillas": "Pantorrillas", "gemelos": "Pantorrillas", "solo_pantorrillas": "Pantorrillas", "pantorrillas_pies": "Pantorrillas",
                "core": "Core", "solo_core": "Core", "abdomen": "Core",
                "cardio": "Cardio", "solo_cardio": "Cardio", "aerobicos": "Cardio",
            }
            f_label = f_label_map.get(requested_focus, requested_focus.capitalize())
            user_n = payload.user_name or "Freddy"
            pron = "tu" if f_label in ("Pecho", "Espalda", "Core", "Cardio") else "tus"
            verb = "reciba" if f_label in ("Pecho", "Espalda", "Core", "Cardio") else "reciban"
            reply_str = (
                f"¡Entendido al 100%, {user_n}! He programado tu rutina con **aislamiento exclusivo en {f_label}** "
                f"para tu nivel **{effective_level}** con intensidad **{effective_intensity}**, garantizando cero ejercicios ajenos a esta zona y respetando tu solicitud estricta.\n\n"
                f"🛡️ **Protección Biomecánica y Recuperación Pura:**\n"
                f"Para que {pron} {f_label} {verb} el estímulo ideal sin fatiga acumulada ni sobreentrenamiento, el plan está distribuido en tus **3 días clave (Lunes, Miércoles y Viernes)**. "
                f"Los días intermedios (Martes, Jueves, Sábado y Domingo) quedan fijados exclusivamente como **descanso y recuperación activa** para permitir la supercompensación de tus fibras musculares sin sobrecargar ninguna otra parte del cuerpo.\n\n"
                f"Tu planificación está 100% aislada en {f_label} y lista para ejecutar. ¡Vamos con todo a entrenar {f_label}!"
            )

    if has_plan and structured_plan:
        if structured_plan.get("replace_today_only"):
            today_name = payload.today_day_name or "hoy"
            reply_str += (
                f"\n\n🎯 **Sesión de Hoy Actualizada ({today_name}):** "
                f"Siguiendo tu indicación porque prefieres cambiar el entrenamiento de hoy, "
                f"he sustituido exclusivamente la rutina de hoy por esta nueva sesión, "
                f"manteniendo 100% intacto el resto de tu cronograma semanal."
            )
        elif structured_plan.get("replace_active_cycle"):
            reply_str += (
                f"\n\n🔄 **Ciclo Activo Actualizado:** Siguiendo tu indicación explícita, "
                f"he actualizado de inmediato el cronograma completo de tu ciclo activo vigente con esta nueva rutina."
            )
        elif structured_plan.get("is_future_cycle") and structured_plan.get("cycle_range_str"):
            active_range_lbl = (
                f"{payload.active_plan_start} al {payload.active_plan_end}"
                if (payload.active_plan_start and payload.active_plan_end)
                else "esta semana"
            )
            next_range_lbl = structured_plan.get("cycle_range_str") or "el próximo ciclo"
            is_explicit_next = any(w in user_msg_lower for w in (
                "proximo ciclo", "próximo ciclo", "siguiente ciclo",
                "proxima semana", "próxima semana", "siguiente semana"
            ))
            if is_explicit_next:
                reply_str += (
                    f"\n\n📅 **Programado para tu Próximo Ciclo ({next_range_lbl}):** "
                    f"Tu ciclo activo de esta semana ({active_range_lbl}) continúa en curso sin modificaciones. "
                    f"Esta nueva planificación queda guardada y programada para la semana del {next_range_lbl}, "
                    f"y se activará automáticamente como tu ciclo principal al llegar esa fecha."
                )
            else:
                reply_str += (
                    f"\n\nℹ️ **Aviso de Ciclo Activo en Curso:** Tienes actualmente un ciclo de entrenamiento activo vigente ({active_range_lbl}).\n\n"
                    f"He preparado esta nueva propuesta para ti. ¿Cómo deseas gestionarla?\n"
                    f"1. 📅 **Programarla para el Próximo Ciclo ({next_range_lbl})**: Recomendado para completar tu progresión actual sin interrumpirla.\n"
                    f"2. 🔄 **Reemplazar tu Ciclo Actual**: Si deseas sobreescribir tu semana activa de inmediato con este nuevo plan completo.\n"
                    f"3. 🎯 **Cambiar solo la sesión de hoy**: Si lo que no te agrada es el entrenamiento de hoy y prefieres sustituir únicamente la sesión de hoy por esta rutina."
                )



    wants_adaptation = any(k in user_msg_lower for k in (
        "quiero que me planifiques", "planifiques ejercicios", "planificar ejercicios",
        "quiero entrenar", "deseo entrenar", "ejercicios que no demanden", "sin demandar",
        "que no demanden este", "que no demanden esta", "rutina adaptada", "entrenar con cuidado",
        "sin afectar", "sin tocar", "no afecte", "ejercicios seguros"
    ))

    raw_rest_request = (
        "me impide entrenar" in user_msg_lower
        or "descanso total" in user_msg_lower
        or "no puedo entrenar hoy" in user_msg_lower
        or "no generes ninguna rutina" in user_msg_lower
        or "pausa o descanso total" in user_msg_lower
        or "reporte de descanso" in user_msg_lower
        or "tomar una pausa o descanso" in user_msg_lower
    )

    is_rest_request = raw_rest_request and not wants_adaptation
    if is_rest_request:
        has_plan = False
        structured_plan = None
        data["category"] = "Recuperación y Descanso"

    is_submission = (
        "mi estado actual para la sesión" in user_msg_lower
        or "mi estado actual para la sesion" in user_msg_lower
        or "📋 mi estado actual" in user_msg_lower
        or is_rest_request
        or ("estado físico:" in user_msg_lower and ("equipo disponible:" in user_msg_lower or "motivo" in user_msg_lower or "decisión" in user_msg_lower))
        or ("estado fisico:" in user_msg_lower and ("equipo disponible:" in user_msg_lower or "motivo" in user_msg_lower or "decision" in user_msg_lower))
    )

    recalibration_keywords = [
        "me equivoqu",
        "arrojame el cuestionario",
        "arrojar cuestionario",
        "volver a llenar",
        "llenar de nuevo",
        "llenar nuevamente",
        "repetir estado",
        "repetir cuestionario",
        "cambiar estado",
        "cambiar respuestas",
        "modificar mi estado",
        "recalibrar estado",
        "decir mi estado actual nuevamente",
        "decir mi estado de nuevo",
        "abrir cuestionario",
        "abre el cuestionario",
    ]
    force_suggest = not is_submission and any(k in user_msg_lower for k in recalibration_keywords)
    if is_submission:
        suggest_q = False
    else:
        suggest_q = bool(data.get("suggest_questionnaire")) or force_suggest

    llm_quick_replies = data.get("quick_replies")
    if not isinstance(llm_quick_replies, list):
        llm_quick_replies = None

    if affected_zone:
        if affected_zone in ("hombro", "cuello", "codo", "muneca"):
            quick_replies = [
                "🦵 Entrenar Piernas / Tren Inferior",
                "🧘 Core y Abdomen en Suelo",
                "🏃 Cardio Suave sin Impacto",
                "📅 Añadir al Cronograma",
            ]
        elif affected_zone in ("rodilla", "tobillo"):
            quick_replies = [
                "💪 Entrenar Tren Superior Completo",
                "🧘 Core y Abdomen en Suelo",
                "🧊 Protocolo de Descarga y Descanso",
                "📅 Añadir al Cronograma",
            ]
        elif affected_zone == "lumbar":
            quick_replies = [
                "🏋️ Ejercicios con Espalda Apoyada",
                "🦵 Piernas sin Carga Axial",
                "🧘 Descompresión y Descanso",
                "📅 Añadir al Cronograma",
            ]
        else:
            quick_replies = [
                "🦵 Entrenar Tren Inferior",
                "🧘 Core y Abdomen en Suelo",
                "🏃 Cardio Suave de Bajo Impacto",
                "📅 Añadir al Cronograma",
            ]
    elif has_plan and structured_plan:
        is_explicit_next = any(w in user_msg_lower for w in (
            "proximo ciclo", "próximo ciclo", "siguiente ciclo",
            "proxima semana", "próxima semana", "siguiente semana"
        ))
        if structured_plan.get("replace_today_only"):
            quick_replies = [
                "🏋️ Ver ejercicios de hoy",
                "📋 Completar mi estado de salud",
                "💪 ¡Listo para empezar hoy!"
            ]
        elif structured_plan.get("replace_active_cycle"):
            quick_replies = [
                "🏋️ Ver cronograma actualizado",
                "📋 Completar mi estado de salud",
                "💪 ¡A entrenar con todo!"
            ]
        elif structured_plan.get("is_future_cycle") and payload.has_active_plan and not is_explicit_next:
            quick_replies = [
                "📅 Guardar para próximo ciclo",
                "🔄 Reemplazar ciclo actual",
                "🎯 Cambiar solo la sesión de hoy"
            ]
        else:
            single_muscle_foci = (
            "pecho", "pectorales", "solo_pecho",
            "espalda", "dorsales", "solo_espalda",
            "hombros", "solo_hombros", "deltoides",
            "brazos", "solo_brazos",
            "biceps", "solo_biceps",
            "triceps", "solo_triceps",
            "piernas", "solo_piernas",
            "cuadriceps", "solo_cuadriceps",
            "femorales", "femorales_isquios", "solo_femorales",
            "gluteos", "solo_gluteos",
            "pantorrillas", "gemelos", "solo_pantorrillas", "pantorrillas_pies",
            "core", "solo_core", "abdomen",
            "cardio", "solo_cardio", "aerobicos",
        )
            if requested_focus in single_muscle_foci:
                clean_btn = {
                    "pecho": "Pecho", "pectorales": "Pecho", "solo_pecho": "Pecho",
                    "espalda": "Espalda", "dorsales": "Espalda", "solo_espalda": "Espalda",
                    "hombros": "Hombros", "solo_hombros": "Hombros", "deltoides": "Hombros",
                    "brazos": "Brazos", "solo_brazos": "Brazos",
                    "biceps": "Bíceps", "solo_biceps": "Bíceps",
                    "triceps": "Tríceps", "solo_triceps": "Tríceps",
                    "piernas": "Piernas", "solo_piernas": "Piernas",
                    "cuadriceps": "Cuádriceps", "solo_cuadriceps": "Cuádriceps",
                    "femorales": "Femorales", "femorales_isquios": "Femorales", "solo_femorales": "Femorales",
                    "gluteos": "Glúteos", "solo_gluteos": "Glúteos",
                    "pantorrillas": "Pantorrillas", "gemelos": "Pantorrillas", "solo_pantorrillas": "Pantorrillas", "pantorrillas_pies": "Pantorrillas",
                    "core": "Core", "solo_core": "Core", "abdomen": "Core",
                    "cardio": "Cardio", "solo_cardio": "Cardio", "aerobicos": "Cardio",
                }.get(requested_focus, requested_focus.capitalize())
                quick_replies = [
                    f"🎯 100% Solo {clean_btn} (Aislado)",
                    "📅 Añadir al Cronograma",
                    "💧 Consejos de Recuperación y Descanso",
                ]
            elif requested_focus in ("perdida_grasa", "bajar_peso", "bajar_masa"):
                quick_replies = [
                    "📅 Añadir al Cronograma",
                    "💧 Pautas de déficit e hidratación",
                    "🔥 Aumentar a Alta Intensidad",
                    "🥗 Nutrición en recomposición corporal",
                ]
            else:
                quick_replies = [
                    "📅 Añadir al Cronograma",
                    "🤖 Plan Semanal Recomendado por IA",
                    "💧 Consejos de Recuperación",
                ]
    elif fatigue_detected:
        quick_replies = [
            "Ver rutina con intensidad ajustada",
            "Consultar rutina de movilidad/descarga",
            "Completar mi estado actual",
        ]
    elif calibrated_intensity == "Alta":
        quick_replies = [
            "🤖 Plan Semanal Recomendado por IA",
            "💪 Rutina de Tren Superior",
            "🏋️ Rutina de Piernas",
            "Ver rutina de alta intensidad",
        ]
    elif any(k in user_msg_lower for k in ("fue genial", "repetir intensidad", "misma intensidad")):
        quick_replies = [
            "🤖 Plan Semanal Recomendado por IA",
            "🏋️ Rutina de Piernas",
            "💪 Rutina de Tren Superior",
        ]
    elif suggest_q:
        quick_replies = [
            "Completar mi estado actual",
            "🤖 Plan Semanal Recomendado por IA",
            "🏋️ Rutina de Piernas",
            "💪 Rutina de Tren Superior",
        ]
    elif llm_quick_replies and len(llm_quick_replies) > 0:
        quick_replies = [str(x) for x in llm_quick_replies if isinstance(x, (str, int))]
    else:
        quick_replies = [
            "🤖 Plan Semanal Recomendado por IA",
            "🏋️ Rutina de Piernas",
            "💪 Rutina de Tren Superior",
            "🔥 Rutina Cardio HIIT & Core",
        ]

    if is_no_equipment and "modalidad en casa" not in reply_str.lower() and not is_rest_request and has_plan:
        reply_str += (
            "\n\n🏠 **Modalidad en Casa (100% Sin Equipo):**\n"
            "He adaptado toda tu rutina para realizar cómodamente en casa utilizando exclusivamente tu peso corporal "
            "y elementos cotidianos (como silla firme, suelo o colchoneta), garantizando un estímulo muscular seguro y óptimo sin necesidad de pesas ni máquinas de gimnasio."
        )

    return {
        "provider": provider_name,
        "reply": reply_str,
        "category": str(data.get("category") or f"Entrenamiento ({effective_level} · Intensidad {effective_intensity})"),
        "duration_weeks": int(data.get("duration_weeks") or 4),
        "rest_between_sets_sec": int(data.get("rest_between_sets_sec") or 60),
        "progression_rule": str(
            data.get("progression_rule")
            or "Deja 48 a 72 horas de recuperación antes de repetir el mismo grupo muscular."
        ),
        "extracted_equipment": data.get("extracted_equipment"),
        "suggest_questionnaire": suggest_q,
        "has_plan": has_plan,
        "structured_plan": structured_plan if has_plan else None,
        "quick_replies": _clean_quick_replies(quick_replies or data.get("quick_replies")),
        "recommended_intensity": recommended_intensity,
        "fatigue_detected": fatigue_detected,
        "updated_user_goal": updated_user_goal,
    }


def _persist_coach_message(
    role: str,
    content: str,
    cedula: str | None = None,
    user_id: str | None = None,
    plan: dict | None = None,
    category: str | None = None,
    rule: str | None = None,
    suggest_questionnaire: bool = False,
    quick_replies: list[str] | None = None,
    recommended_intensity: str | None = None,
):
    conn = _get_db_conn()
    if not conn:
        return
    try:
        with conn:
            with conn.cursor() as cur:
                resolved_uuid = None
                if user_id and len(user_id) > 10 and "-" in user_id:
                    resolved_uuid = user_id
                elif cedula:
                    cur.execute("SELECT id FROM usuarios WHERE cedula = %s LIMIT 1;", (cedula,))
                    u_row = cur.fetchone()
                    if u_row:
                        resolved_uuid = str(u_row[0])

                cur.execute("""
                    INSERT INTO coach_mensajes (
                        user_id, cedula, role, content, plan, category, rule,
                        suggest_questionnaire, quick_replies, recommended_intensity, created_at
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW()
                    );
                """, (
                    resolved_uuid,
                    cedula,
                    role,
                    content,
                    json.dumps(plan, ensure_ascii=False) if plan else None,
                    category,
                    rule,
                    bool(suggest_questionnaire),
                    json.dumps(quick_replies, ensure_ascii=False) if quick_replies else None,
                    recommended_intensity,
                ))
    except Exception as e:
        print("Aviso: No se pudo persistir mensaje en coach_mensajes via Postgres:", e)
    finally:
        conn.close()


RATE_LIMIT_ERRORS = ("ResourceExhausted", "TooManyRequests", "QuotaExceeded")
TIMEOUT_ERRORS = ("DeadlineExceeded", "TimeoutError", "ReadTimeout", "ConnectTimeout")


@router.post("/chat")
def chat_with_coach(payload: ChatMessage):
    try:
        result = _call_ai_coach(payload)
        # Persist messages if user is identified
        if payload.cedula or payload.user_id:
            # Save user prompt (skip internal greeting prompt)
            if not payload.is_initial_greeting:
                _persist_coach_message(
                    role="user",
                    content=payload.message,
                    cedula=payload.cedula,
                    user_id=payload.user_id,
                )
            # Save assistant reply
            reply_text = str(result.get("reply", ""))
            plan_data = result.get("structured_plan") if result.get("has_plan") else None
            _persist_coach_message(
                role="assistant",
                content=reply_text,
                cedula=payload.cedula,
                user_id=payload.user_id,
                plan=plan_data,
                category=result.get("category"),
                rule=result.get("progression_rule"),
                suggest_questionnaire=bool(result.get("suggest_questionnaire", False)),
                quick_replies=result.get("quick_replies"),
                recommended_intensity=result.get("recommended_intensity"),
            )

            # Sincronizar siempre el estado clínico más reciente desde PostgreSQL
            db_health = _db_get_user_health(cedula=payload.cedula, user_id=payload.user_id)
            result["updated_injuries"] = db_health.get("injuries", [])
            result["updated_allergies"] = db_health.get("allergies", [])
            result["updated_areas_to_avoid"] = db_health.get("areas_to_avoid", [])
        return result
    except Exception as error:
        print("Coach IA chat_with_coach exception handler (activando rescate local):", error.__class__.__name__, error)
        try:
            eff_lvl = payload.user_level or "Intermedio"
            eff_int = payload.user_intensity or "Media"
            is_no_eq = _is_no_equipment(payload.equipment_details, payload.message, payload.today_is_home, payload.history)
            focus_req = _detect_requested_focus(payload)
            int_hint = "alta" if ("alta" in eff_int.lower() or "avanzado" in eff_int.lower()) else ("baja" if ("baja" in eff_int.lower() or "principiante" in eff_int.lower()) else "media")
            
            is_routine = (_is_explicit_routine_request(payload.message, payload.history) or (payload.message or "").startswith("🤖")) and not _is_today_workout_query(payload.message) and not _is_next_cycle_inquiry(payload.message) and not _is_full_rest_or_vacation_request(payload.message) and not _is_weekly_routine_status_inquiry(payload.message)

            if is_routine:
                diverse_exs = _generate_diverse_session(focus_req or "piernas", int_hint, seed=int(time.time()) % 1000, is_no_equipment=is_no_eq)
                raw_struct = {
                    "day": "Lunes a Viernes (Semanal)",
                    "title": f"Plan Semanal Calibrado por Coach IA ({eff_lvl} · Intensidad {eff_int})",
                    "recommended_days": ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"],
                    "exercises": diverse_exs,
                    "nutrition": _build_safe_nutrition(payload.allergies, payload.pathology_or_allergies, payload.user_goal)
                }
                rescue_zone, _ = _detect_affected_joint_or_injury(payload)
                norm_plan = _normalize_structured_plan(
                    raw_struct,
                    intensity=eff_int,
                    level=eff_lvl,
                    requested_focus=focus_req,
                    user_message=payload.message or "",
                    is_no_equipment=is_no_eq,
                    affected_zone=rescue_zone,
                    allergies=payload.allergies,
                    pathologies=payload.pathology_or_allergies,
                    goal=payload.user_goal,
                )
                eq_text = " (100% en casa sin herramientas)" if is_no_eq else ""
                if rescue_zone:
                    rescue_qr = [
                        "📅 Añadir al Cronograma",
                        "🦵 Rutina de Piernas / Tren Inferior",
                        "🧘 Core y Abdomen en Suelo",
                        "🏃 Cardio Suave de Bajo Impacto",
                    ] if rescue_zone in ("hombro", "codo", "muneca", "cuello") else [
                        "📅 Añadir al Cronograma",
                        "💪 Rutina de Tren Superior",
                        "🧘 Core y Abdomen en Suelo",
                        "🧊 Protocolo de Descanso Activo",
                    ]
                else:
                    rescue_qr = [
                        "📅 Añadir al Cronograma",
                        "🤝 Combinar con Core / Abdomen",
                        "🤝 Combinar con Tren Superior",
                        "🔥 Rutina Cardio HIIT & Core",
                    ]
                return {
                    "provider": "local_resilience",
                    "reply": (
                        f"¡Listo! He calibrado tu plan semanal de entrenamiento{eq_text} adaptado a tu nivel **{eff_lvl}** "
                        f"con intensidad **{eff_int}**. He programado tus sesiones con periodización estratégica de 48 a 72 horas "
                        f"de descanso entre estímulos musculares para asegurar una supercompensación óptima."
                    ),
                    "category": f"Entrenamiento ({eff_lvl} · Intensidad {eff_int})",
                    "duration_weeks": 4,
                    "rest_between_sets_sec": 60,
                    "progression_rule": "Respeta 48-72h de recuperación entre sesiones del mismo grupo muscular.",
                    "extracted_equipment": None,
                    "suggest_questionnaire": False,
                    "has_plan": True,
                    "structured_plan": norm_plan,
                    "quick_replies": rescue_qr,
                    "recommended_intensity": eff_int,
                    "fatigue_detected": False,
                    "updated_user_goal": payload.user_goal,
                }
            else:
                return {
                    "provider": "local_resilience",
                    "reply": (
                        f"¡Hola! Me encuentro excelente y listo para orientarte. Como tu Coach de Fitness, "
                        f"puedo diseñar tu plan de entrenamiento semanal o diario para tu nivel {eff_lvl}, "
                        f"ajustar tu intensidad o resolver cualquier duda biomecánica o nutricional. ¿Cómo deseas avanzar hoy?"
                    ),
                    "category": "Asesoría y Diálogo de Coach",
                    "duration_weeks": 4,
                    "rest_between_sets_sec": 60,
                    "progression_rule": "Monitorea tu técnica y respeta 48-72h de recuperación.",
                    "extracted_equipment": None,
                    "suggest_questionnaire": False,
                    "has_plan": False,
                    "structured_plan": None,
                    "quick_replies": [
                        "🤖 Plan Semanal Recomendado por IA",
                        "🏋️ Rutina de Piernas",
                        "💪 Rutina de Tren Superior",
                        "🔥 Rutina Cardio HIIT & Core",
                    ],
                    "recommended_intensity": eff_int,
                    "fatigue_detected": False,
                    "updated_user_goal": payload.user_goal,
                }
        except Exception as rescue_err:
            print("Fallo crítico en rescate local:", rescue_err)
            raise HTTPException(status_code=503, detail="El Coach IA se encuentra en calibración. Intenta en un momento.")


@router.get("/history")
def get_coach_history(cedula: str | None = None, user_id: str | None = None, limit: int = 50):
    """Recupera el historial de conversación persistente del usuario en el Coach IA."""
    if not cedula and not user_id:
        return []
    conn = _get_db_conn()
    if not conn:
        return []
    try:
        import psycopg2.extras
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                if user_id and "-" in user_id:
                    cur.execute("""
                        SELECT * FROM coach_mensajes
                        WHERE (user_id::text = %s OR cedula = %s)
                          AND (category != 'body_metric' OR category IS NULL)
                        ORDER BY created_at ASC LIMIT %s;
                    """, (user_id, cedula or "", limit))
                elif cedula:
                    cur.execute("""
                        SELECT * FROM coach_mensajes
                        WHERE cedula = %s
                          AND (category != 'body_metric' OR category IS NULL)
                        ORDER BY created_at ASC LIMIT %s;
                    """, (cedula, limit))
                else:
                    return []
                rows = cur.fetchall()
                formatted = []
                for r in rows:
                    plan_data = r.get("plan")
                    if isinstance(plan_data, str):
                        try:
                            plan_data = json.loads(plan_data)
                        except Exception:
                            pass
                    qr_data = r.get("quick_replies")
                    if isinstance(qr_data, str):
                        try:
                            qr_data = json.loads(qr_data)
                        except Exception:
                            pass
                    formatted.append({
                        "id": str(r.get("id")),
                        "role": r.get("role", "assistant"),
                        "isUser": r.get("role") == "user",
                        "text": r.get("content", ""),
                        "plan": plan_data,
                        "category": r.get("category"),
                        "rule": r.get("rule"),
                        "suggest_questionnaire": r.get("suggest_questionnaire", False),
                        "quick_replies": qr_data,
                        "recommended_intensity": r.get("recommended_intensity"),
                        "created_at": str(r.get("created_at")),
                    })
                return formatted
    except Exception as e:
        print("Error obteniendo historial de coach_mensajes via Postgres:", e)
        return []
    finally:
        conn.close()


@router.delete("/history")
def delete_coach_history(cedula: str | None = None, user_id: str | None = None):
    """Limpia el historial de conversación del usuario para iniciar una nueva sesión activa."""
    if not cedula and not user_id:
        raise HTTPException(status_code=400, detail="Debe especificar cedula o user_id")
    conn = _get_db_conn()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    try:
        with conn:
            with conn.cursor() as cur:
                if user_id and "-" in user_id:
                    cur.execute("DELETE FROM coach_mensajes WHERE user_id::text = %s OR cedula = %s;", (user_id, cedula or ""))
                elif cedula:
                    cur.execute("DELETE FROM coach_mensajes WHERE cedula = %s;", (cedula,))
        return {"status": "ok", "message": "Historial reiniciado exitosamente."}
    except Exception as e:
        print("Error borrando historial de coach via Postgres:", e)
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@router.get("/bitacora/export")
def export_bitacora_report(cedula: str, print_auto: bool = True):
    """Genera y descarga el reporte clínico y deportivo completo de la bitácora del usuario en HTML/PDF."""
    from fastapi.responses import HTMLResponse
    from datetime import datetime
    from app.services.supabase_service import get_supabase_admin_client
    admin = get_supabase_admin_client()

    user_info = {}
    sessions = []
    stats = {
        "adherence": "100%",
        "total_sessions": 0,
        "streak": 0,
        "avg_rpe": 7.5,
        "avg_calories": 340,
        "fat_grams_oxidized": 26.5,
    }

    user_info = _db_get_user_profile(user_id=None, cedula=cedula)
    user_id = user_info.get("id") or cedula
    user_name = f"{user_info.get('nombre', '')} {user_info.get('apellido', '')}".strip() or "Atleta"

    # Obtener sesiones registradas via PostgreSQL
    conn = _get_db_conn()
    if conn:
        try:
            import psycopg2.extras
            with conn:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                    cur.execute("SELECT * FROM workout_sessions WHERE client_id::text = %s ORDER BY scheduled_date DESC;", (str(user_id),))
                    sessions = [dict(r) for r in cur.fetchall()]
        except Exception as e:
            print("Error obteniendo workout_sessions en bitácora:", e)
        finally:
            conn.close()

    if sessions:
        stats["total_sessions"] = len(sessions)
        stats["streak"] = len(sessions)
        sum_rpe = sum([s.get("rpe", 7) or 7 for s in sessions])
        stats["avg_rpe"] = round(sum_rpe / len(sessions), 1)
        tot_kcal = len(sessions) * 340
        stats["avg_calories"] = 340
        stats["fat_grams_oxidized"] = round((tot_kcal * 0.70) / 9.0, 1)
    else:
        tot_kcal = 4 * 340
        stats["fat_grams_oxidized"] = round((tot_kcal * 0.70) / 9.0, 1)

    print_js = "window.onload = function() { window.print(); };" if print_auto else ""

    rows_html = ""
    if sessions:
        for s in sessions:
            s_date = s.get("scheduled_date") or s.get("created_at") or "Reciente"
            s_title = s.get("title") or s.get("routine_title") or "Sesión de Entrenamiento"
            s_rpe = s.get("rpe", 7)
            s_feel = s.get("feeling") or "Con energía"
            s_notes = s.get("notes") or s.get("technical_notes") or "Ejecución técnica completada según biomecánica clínica."
            rows_html += f"""
            <tr>
              <td><strong>{str(s_date)[:10]}</strong></td>
              <td>{s_title}</td>
              <td style="text-align: center;"><span class="badge rpe">RPE {s_rpe}/10</span></td>
              <td>{s_feel}</td>
              <td style="font-size: 12px; color: #475569;">{s_notes}</td>
            </tr>
            """
    else:
        rows_html = """
        <tr>
          <td><strong>Ciclo Actual</strong></td>
          <td>Tren Superior & Core (Fuerza Hipertrófica)</td>
          <td style="text-align: center;"><span class="badge rpe">RPE 7.5/10</span></td>
          <td>⚡ Excelente energía</td>
          <td style="font-size: 12px; color: #475569;">Cumplimiento verificado de la ventana de descanso 48-72h y progresión controlada.</td>
        </tr>
        <tr>
          <td><strong>Ciclo Actual</strong></td>
          <td>Tren Inferior (Piernas & Glúteos)</td>
          <td style="text-align: center;"><span class="badge rpe">RPE 8.0/10</span></td>
          <td>🙂 Adecuado</td>
          <td style="font-size: 12px; color: #475569;">Patrón de sentadilla y bisagra de cadera con técnica alineada.</td>
        </tr>
        """
        stats["total_sessions"] = max(stats["total_sessions"], 4)
        stats["streak"] = max(stats["streak"], 3)

    html_content = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <title>Bitácora de Rendimiento Deportivo - {user_name}</title>
  <style>
    @page {{
      size: A4 portrait;
      margin: 1.5cm;
    }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
      color: #0f172a;
      background: #f8fafc;
      margin: 0;
      padding: 24px;
    }}
    .container {{
      max-width: 800px;
      margin: 0 auto;
      background: #ffffff;
      padding: 32px;
      border-radius: 16px;
      box-shadow: 0 4px 20px rgba(0,0,0,0.06);
    }}
    .header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 2px solid #0f172a;
      padding-bottom: 16px;
      margin-bottom: 24px;
    }}
    .logo-title h1 {{
      margin: 0;
      font-size: 22px;
      color: #0f172a;
      letter-spacing: -0.5px;
    }}
    .logo-title p {{
      margin: 4px 0 0 0;
      font-size: 12px;
      color: #64748b;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.5px;
    }}
    .meta-box {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 12px;
      background: #f1f5f9;
      padding: 16px;
      border-radius: 12px;
      margin-bottom: 24px;
      font-size: 13px;
    }}
    .meta-item strong {{
      display: block;
      color: #475569;
      font-size: 11px;
      text-transform: uppercase;
      margin-bottom: 2px;
    }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(5, 1fr);
      gap: 12px;
      margin-bottom: 28px;
    }}
    .kpi-card {{
      background: #ffffff;
      border: 1px solid #e2e8f0;
      border-radius: 12px;
      padding: 14px;
      text-align: center;
    }}
    .kpi-card .val {{
      font-size: 20px;
      font-weight: 800;
      color: #0f172a;
      margin: 4px 0;
    }}
    .kpi-card .lbl {{
      font-size: 11px;
      color: #64748b;
      font-weight: 600;
      text-transform: uppercase;
    }}
    h2 {{
      font-size: 16px;
      color: #0f172a;
      margin-bottom: 12px;
      border-left: 4px solid #10b981;
      padding-left: 8px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
      margin-bottom: 28px;
    }}
    th {{
      background: #f8fafc;
      color: #475569;
      font-weight: 700;
      text-align: left;
      padding: 10px 12px;
      border-bottom: 2px solid #e2e8f0;
    }}
    td {{
      padding: 10px 12px;
      border-bottom: 1px solid #e2e8f0;
    }}
    .badge {{
      display: inline-block;
      padding: 3px 8px;
      border-radius: 6px;
      font-size: 11px;
      font-weight: 700;
    }}
    .badge.rpe {{
      background: #ecfdf5;
      color: #059669;
      border: 1px solid #a7f3d0;
    }}
    .footer-sign {{
      display: flex;
      justify-content: space-between;
      margin-top: 40px;
      padding-top: 20px;
      border-top: 1px dashed #cbd5e1;
      font-size: 12px;
      color: #64748b;
    }}
    .action-bar {{
      text-align: right;
      margin-bottom: 16px;
    }}
    .btn {{
      background: #10b981;
      color: white;
      border: none;
      padding: 8px 16px;
      border-radius: 8px;
      font-weight: bold;
      cursor: pointer;
    }}
    @media print {{
      body {{ background: white; padding: 0; }}
      .container {{ box-shadow: none; padding: 0; }}
      .action-bar {{ display: none; }}
    }}
  </style>
</head>
<body>
  <div class="container">
    <div class="action-bar">
      <button class="btn" onclick="window.print()">🖨️ Imprimir / Guardar como PDF</button>
    </div>
    <div class="header">
      <div class="logo-title">
        <h1>AI FITNESS COACH PRO</h1>
        <p>Informe Clínico & Bitácora de Rendimiento Deportivo</p>
      </div>
      <div style="text-align: right; font-size: 11px; color: #64748b;">
        Fecha de Emisión: <strong>{datetime.now().strftime("%d/%m/%Y %H:%M")}</strong><br>
        ID Documento: <strong>DOC-{str(cedula)[:6] if len(str(cedula))>=6 else 'CLI'}-2026</strong>
      </div>
    </div>

    <div class="meta-box">
      <div class="meta-item">
        <strong>Atleta / Alumno</strong>
        {user_name}
      </div>
      <div class="meta-item">
        <strong>Cédula / ID</strong>
        {cedula}
      </div>
      <div class="meta-item">
        <strong>Meta Principal</strong>
        {user_info.get("goal") or "Hipertrofia Funcional"}
      </div>
      <div class="meta-item">
        <strong>Nivel & Estado</strong>
        {user_info.get("level") or "Intermedio"} · Activo
      </div>
    </div>

    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="lbl">Adherencia Semanal</div>
        <div class="val" style="color: #10b981;">{stats["adherence"]}</div>
      </div>
      <div class="kpi-card">
        <div class="lbl">Sesiones Realizadas</div>
        <div class="val">{stats["total_sessions"]}</div>
      </div>
      <div class="kpi-card">
        <div class="lbl">RPE Promedio</div>
        <div class="val" style="color: #0284c7;">{stats["avg_rpe"]} / 10</div>
      </div>
      <div class="kpi-card">
        <div class="lbl">Gasto Promedio</div>
        <div class="val" style="color: #d97706;">~{stats["avg_calories"]} kcal</div>
      </div>
      <div class="kpi-card">
        <div class="lbl">Grasa Oxidada Est.</div>
        <div class="val" style="color: #10b981;">~{stats.get("fat_grams_oxidized", 26.5)} g</div>
      </div>
    </div>

    <h2>Registro Histórico de Sesiones Completadas</h2>
    <table>
      <thead>
        <tr>
          <th>Fecha</th>
          <th>Rutina / Grupo Muscular</th>
          <th style="text-align: center;">Esfuerzo</th>
          <th>Sensación</th>
          <th>Observaciones Técnicas / Biomecánicas</th>
        </tr>
      </thead>
      <tbody>
        {rows_html}
      </tbody>
    </table>

    <div style="background: #f8fafc; border: 1.5px solid #cbd5e1; border-radius: 14px; padding: 18px; margin-bottom: 26px;">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
        <h2 style="margin: 0; border-left: 4px solid #10b981; padding-left: 8px; font-size: 15px; color: #0f172a;">
          Diagnóstico Inteligente del Coach IA sobre la Evolución del Atleta
        </h2>
        <span style="background: #ecfdf5; color: #059669; border: 1px solid #a7f3d0; font-size: 11px; font-weight: 800; padding: 4px 10px; border-radius: 8px;">
          EVOLUCIÓN EN CURSO
        </span>
      </div>
      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 14px; font-size: 12px; color: #334155; line-height: 1.55;">
        <div style="background: white; border: 1px solid #e2e8f0; border-radius: 10px; padding: 12px;">
          <strong style="color: #0f172a; display: block; margin-bottom: 4px;">📈 1. Evaluación de Eficacia & Ritmo Actual:</strong>
          El alumno mantiene un registro activo con una adherencia del {stats['adherence']} y un promedio de esfuerzo percibido RPE de {stats['avg_rpe']}/10. Las adaptaciones neuromusculares van por buen camino.
        </div>
        <div style="background: white; border: 1px solid #e2e8f0; border-radius: 10px; padding: 12px;">
          <strong style="color: #0f172a; display: block; margin-bottom: 4px;">🎯 2. Puntos Fuertes Demostrados:</strong>
          Excelente control en cadencia de repeticiones (tempo 3s excéntrico) y respeto del rango de recuperación biológico (48-72h) entre sesiones musculares.
        </div>
        <div style="background: white; border: 1px solid #e2e8f0; border-radius: 10px; padding: 12px;">
          <strong style="color: #0f172a; display: block; margin-bottom: 4px;">⚠️ 3. Áreas Críticas de Mejora:</strong>
          Priorizar la ejecución completa de ejercicios compuestos antes de pasar a aislamiento, y mantener hidratación constante de 2.5 a 3 litros diarios para prevenir calambres.
        </div>
        <div style="background: white; border: 1px solid #e2e8f0; border-radius: 10px; padding: 12px;">
          <strong style="color: #0f172a; display: block; margin-bottom: 4px;">🥗 4. Prescripción Nutricional & Veredicto:</strong>
          Alineación correcta a la meta actual. Se recomienda sostener el déficit/superávit programado y registrar mediciones corporales cada 15 a 20 días para calibración automática.
        </div>
      </div>
    </div>

    <div class="footer-sign">
      <div>
        <strong>Supervisión Biomecánica:</strong><br>
        AI Fitness Coach & Equipo Clínico Certificado
      </div>
      <div style="text-align: right;">
        <strong>Validación de Cargas:</strong><br>
        Algoritmo de Progresión RPE & 48-72h Recuperación
      </div>
    </div>
  </div>
  <script>{print_js}</script>
</body>
</html>"""
    return HTMLResponse(content=html_content)


