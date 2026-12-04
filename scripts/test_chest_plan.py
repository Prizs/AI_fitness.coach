import sys
sys.path.insert(0, 'backend')
from app.routers.coach import _normalize_structured_plan

plan = _normalize_structured_plan(
    raw_plan={"exercises": [{"name": "Flexiones de pecho estándar en suelo (Push-ups)"}]},
    intensity="Alta",
    level="Avanzado",
    user_message="quiero establecer un ejercicio de pechos unicamente lunes miercoles y viernes",
    is_no_equipment=True,
    allergies="Camarones y Mariscos",
    pathologies="",
    goal="Pérdida de grasa y definición"
)

days_sched = plan.get("days_schedule", {})
print("Days in schedule:", list(days_sched.keys()))
for d_name in ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]:
    d_data = days_sched.get(d_name, {})
    is_rest = d_data.get("is_rest")
    title = d_data.get("title")
    exs = d_data.get("exercises", [])
    print(f"\n=== {d_name} (Rest: {is_rest}) | {title} ===")
    for ex in exs:
        print(" -", ex.get("name"), "| Primary:", ex.get("primary_muscle"), "| Secondary:", ex.get("secondary_muscle"))
