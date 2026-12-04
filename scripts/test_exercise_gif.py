import sys
sys.path.insert(0, 'backend')
from app.routers.exercises import get_exercise_gif

res = get_exercise_gif('Flexiones inclinadas con manos en pared o mesa alta (Básico)', muscle='Pectorales', intensity='alta', is_no_equipment=True)
print("ALTA, NO EQUIP:", res)

res2 = get_exercise_gif('Flexiones inclinadas con manos en pared o mesa alta (Básico)', muscle='Pectorales', intensity='alta', is_no_equipment=False)
print("ALTA, EQUIP:", res2)
