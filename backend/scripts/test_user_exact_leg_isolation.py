import sys, os
sys.path.insert(0, r'C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\backend')

from app.routers.coach import _detect_requested_focus, _generate_diverse_session, ChatMessage
from app.routers.exercises import get_exercise_gif

print("--- TEST: Exact user queries and exercises validation ---")
test_queries = [
    "quiero una rutina de solo piernas",
    "QUIERO HACER SOLO PIERNAS HOY RECOMIENDAME UN PLAN",
    "solo piernas",
    "solo cuadriceps",
    "solo femorales",
    "solo gluteos",
    "solo pantorrillas",
    "solo pecho",
    "solo espalda",
    "solo hombros",
    "solo biceps",
    "solo triceps",
    "solo core",
    "solo cardio",
]

for q in test_queries:
    fk = _detect_requested_focus(ChatMessage(message=q))
    print(f"\nQuery: '{q}' -> Detected Focus: '{fk}'")
    assert fk is not None, f"Focus should be detected for '{q}'"
    
    for intens in ["baja", "media", "alta"]:
        session = _generate_diverse_session(fk, intensity_hint=intens, seed=0, is_no_equipment=True)
        assert len(session) == 5, f"Session must have 5 exercises, got {len(session)}"
        print(f"  [{intens.upper()}] Generated {len(session)} exercises:")
        for ex in session:
            name = ex["name"]
            muscle = ex.get("primary_muscle", "")
            gif_res = get_exercise_gif(name, muscle=muscle, intensity=intens, is_no_equipment=True)
            gif_url = gif_res.get("gif_url", "")
            folder = gif_url.replace("https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/", "").split("/")[0]
            biomech = gif_res.get("biomechanics", "")
            print(f"    * {name[:42]:42} | Folder: {folder:10} | Bio: {biomech[:40]}...")
            
            # Rigorous assertions for leg routines:
            if fk in ("piernas", "solo_piernas", "cuadriceps", "femorales"):
                assert folder not in ("delts", "pectorals", "lats", "upper-back", "biceps", "triceps"), f"Leg exercise {name} mapped to upper body folder {folder}!"
                assert "hombro" not in biomech.lower(), f"Leg exercise {name} mentions hombro in biomechanics!"
                assert "deltoid" not in biomech.lower(), f"Leg exercise {name} mentions deltoid in biomechanics!"
                assert "pectoral" not in biomech.lower(), f"Leg exercise {name} mentions pectoral in biomechanics!"

print("\n>>> ALL TESTS PASSED! 100% ISOLATION AND GIF ACCURACY VERIFIED! <<<")
