import sys, os
sys.path.insert(0, os.path.abspath("backend"))

from app.routers.coach import _normalize_structured_plan, _build_daily_variant_nutrition

# 1. Test Chest Plan with Ankle Injury
user_msg = "quiero establecer un ejercicio de pechos unicamente lunes miercoles y viernes"
raw_plan = {
    "title": "Especialización en Pecho",
    "exercises": [
        {"name": "Flexiones de pecho estándar en suelo (Push-ups)", "primary_muscle": "Pectoral Mayor", "secondary_muscle": "Tríceps", "sets": 4, "reps": "10-12", "animation_key": "pushup"}
    ]
}

plan = _normalize_structured_plan(
    raw_plan,
    intensity="Alta",
    level="Avanzado",
    requested_focus="pecho",
    user_message=user_msg,
    is_no_equipment=True,
    affected_zone="tobillo",
    allergies="camarones, avena",
    goal="Pérdida de grasa y definición"
)

print("Plan Title:", plan["title"])
print("Days:", list(plan["days_schedule"].keys()))

prohibited = ("tríceps", "triceps", "core", "plancha", "abdominal", "pierna", "espalda")
for day in ["Lunes", "Miércoles", "Viernes"]:
    d_info = plan["days_schedule"][day]
    print(f"\n--- {day} ({d_info['title']}) ---")
    exs = d_info["exercises"]
    assert len(exs) > 0, f"No exercises for {day}"
    for ex in exs:
        name = ex["name"]
        prim = ex.get("primary_muscle", "")
        gif = ex.get("gif_url", "")
        print(f"  * {name} | Primary: {prim} | GIF: {gif}")
        # Verify 100% pure chest
        comb = (name + " " + prim).lower()
        for p in prohibited:
            assert p not in comb, f"ERROR: prohibited term '{p}' in chest day exercise: {name} ({prim})"
        assert "pectoral" in comb or "pecho" in comb or "flexion" in comb or "pushup" in comb, f"Not chest: {name}"

# Verify Nutrition
print("\n--- NUTRITION TEST ---")
for day in ["Lunes", "Martes", "Miércoles"]:
    nut = plan["days_schedule"][day]["nutrition"]
    print(f"{day} Breakfast: {nut['desayuno']}")
    print(f"{day} Lunch: {nut['almuerzo']}")
    print(f"{day} Dinner: {nut['cena']}")
    nut_comb = (nut['desayuno'] + " " + nut['almuerzo'] + " " + nut['cena']).lower()
    assert "avena" not in nut_comb, "Error: avena found in nutrition!"
    assert "camaron" not in nut_comb and "marisco" not in nut_comb, "Error: seafood found in nutrition!"

print("\nALL BACKEND TESTS PASSED 100% PERFECTLY!")
