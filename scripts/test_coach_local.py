import sys
sys.path.insert(0, 'backend')
from app.routers.coach import _call_ai_coach, ChatMessage

payload = ChatMessage(
    message="hola que tal estas? Posrias decirme que patologias y alergais presento en mi perfil registrado",
    cedula="29977661",
    user_name="Freddy",
    allergies="Camarones y Mariscos",
    pathology_or_allergies="",
    injuries="",
    areas_to_avoid="",
    user_level="Avanzado",
    user_intensity="Media",
    user_goal="Pérdida de grasa y definición"
)

res = _call_ai_coach(payload)
print("PROVIDER:", res.get("provider"))
print("REPLY:\n", res.get("reply"))
