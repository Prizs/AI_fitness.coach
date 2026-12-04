import sys
import os
sys.path.insert(0, os.path.abspath("."))
sys.path.insert(0, os.path.abspath("backend"))

from backend.app.routers.coach import _build_enhanced_weekly_plan

plan = _build_enhanced_weekly_plan(
    requested_focus='pecho',
    level='Avanzado',
    intensity='alta',
    equipment_details='sin equipo, calistenia en casa',
    user_message='quiero establecer un ejercicio de pechos unicamente lunes miercoles y viernes',
    allergies='camarones, mariscos, avena'
)

print('=== PLAN TITLE ===')
print(plan['title'])

for day in ['Lunes', 'Miércoles', 'Viernes']:
    day_data = plan['days_schedule'][day]
    print(f"\n--- {day}: {day_data['focus']} ---")
    for ex in day_data['exercises']:
        gif_file = ex.get('gif_url', '').split('/')[-1]
        print(f"  * {ex['name']} | Primary: {ex['primary_muscle']} | GIF: {gif_file}")

print('\n=== NUTRITION LUNES ===')
print(plan['days_schedule']['Lunes']['nutrition'])
print('\n=== NUTRITION MIERCOLES ===')
print(plan['days_schedule']['Miércoles']['nutrition'])
