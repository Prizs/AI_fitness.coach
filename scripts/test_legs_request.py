import sys, os
sys.path.insert(0, os.path.abspath('backend'))
from app.routers.coach import _normalize_structured_plan
from app.routers.coach import _detect_requested_focus
from app.routers.coach import ChatMessage

msg = 'Quiero unicamente ejercicios de piernas NO QUIERO NADDA DE OTROS'
payload = ChatMessage(message=msg)
f = _detect_requested_focus(payload)
print('Matched focus:', f)

plan = _normalize_structured_plan(
    {'title': 'Piernas', 'exercises': [{'name': 'Sentadilla profunda', 'primary_muscle': 'Cuádriceps', 'sets': 4, 'reps': '10'}]},
    requested_focus=f,
    user_message=msg,
    intensity='alta',
    level='Avanzado',
    is_no_equipment=True,
)

print('Recommended days:', plan.get('recommended_days'))
for d in ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']:
    d_info = plan['days_schedule'][d]
    is_rest = d_info.get('is_rest', False)
    exs = d_info.get('exercises', [])
    print(f"\n{d} (is_rest={is_rest}, title={d_info.get('title')}): {len(exs)} exercises")
    for e in exs:
        print(f"   * {e['name']} | Primary: {e['primary_muscle']} | GIF: {e.get('gif_url', '').split('/')[-1]}")
    print("   Nutricion desayuno:", d_info.get('nutrition', {}).get('desayuno'))
