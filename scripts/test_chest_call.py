import sys
sys.path.insert(0, 'backend')
from app.routers.coach import _call_ai_coach, ChatMessage

payload = ChatMessage(
    message="quiero establecer un ejercicio de pechos unicamente lunes miercoles y viernes",
    cedula="29977661",
    user_name="Freddy",
    allergies="Camarones y Mariscos",
    pathology_or_allergies="",
    injuries="",
    areas_to_avoid="",
    user_level="Avanzado",
    user_intensity="Alta",
    user_goal="Pérdida de grasa y definición"
)

res = _call_ai_coach(payload)
print("PROVIDER:", res.get("provider"))
print("REPLY:\n", res.get("reply")[:300] + "...")
plan = res.get("structured_plan") or {}
days_sched = plan.get("days_schedule") or {}
for d_name in ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]:
    d_data = days_sched.get(d_name, {})
    is_rest = d_data.get("is_rest")
    title = d_data.get("title")
    exs = d_data.get("exercises", [])
    print(f"\n=== {d_name} (Rest: {is_rest}) | {title} ===")
    for ex in exs:
        print(" -", ex.get("name"), "| Primary:", ex.get("primary_muscle"))
