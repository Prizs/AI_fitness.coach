import sys
sys.path.insert(0, r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\backend")
from app.routers.exercises import get_exercise_gif

tests = [
    ("Remo invertido bajo mesa firme con talones en suelo", "Dorsal Ancho, Espalda Media"),
    ("Flexiones inclinadas con manos en pared o mesa alta (Básico)", "Pectorales"),
    ("Buenos días con manos tras nuca y control motor", "Isquiotibiales"),
    ("Fondos de tríceps en silla o banco (Chair Dips)", "Tríceps"),
    ("Plancha frontal isométrica en antebrazos", "Core"),
]

for name, muscle in tests:
    res = get_exercise_gif(name, muscle=muscle)
    print("NAME:", name)
    print(" -> URL:", res.get("url"))
    print(" -> Matched:", res.get("name") or res.get("title"))
    print("---")
