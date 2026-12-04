import sys
sys.path.insert(0, r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\backend")
from app.routers.coach import _call_ai_coach, ChatMessage

msg = "a ver una prueba ejercicios que no afecten el area del tobillo"
p = ChatMessage(message=msg, user_name="Freddy", user_level="Intermedio", user_intensity="Media")
res = _call_ai_coach(p)
print("provider:", res.get("provider"))
print("reply:", res.get("reply")[:200] if res.get("reply") else None)
print("category:", res.get("category"))
plan = res.get("structured_plan") or {}
print("plan title:", plan.get("title"))
days = plan.get("days") or {}
for d, info in days.items():
    if not info.get("is_rest"):
        print(f"--- {d}: {info.get('title')}")
        for ex in info.get("exercises", []):
            print(f"   * {ex.get('name')} | gif: {ex.get('gif_url')}")
