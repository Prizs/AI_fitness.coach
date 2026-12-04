import sys
sys.path.insert(0, r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\backend")
from app.routers.coach import _call_ai_coach, ChatMessage

msg = "hola que tal estas? Posrias decirme que patologias y alergais presento en mi perfil registrado"
p = ChatMessage(
    message=msg,
    user_name="Freddy Rincon",
    allergies="Camarones y Mariscos",
    pathology_or_allergies=None,
    user_level="Avanzado",
    user_intensity="Media",
)

res = _call_ai_coach(p)
print("PROVIDER:", res.get("provider"))
print("CATEGORY:", res.get("category"))
print("REPLY:")
print(res.get("reply"))
print("QUICK REPLIES:", res.get("quick_replies"))
