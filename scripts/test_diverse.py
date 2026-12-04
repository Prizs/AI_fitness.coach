import sys
sys.path.insert(0, 'backend')
from app.routers.coach import _generate_diverse_session

exs_chest = _generate_diverse_session("pecho", "alta", is_no_equipment=True)
print("=== DIVERSE SESSION FOR PECHO (ALTA, NO EQUIP) ===")
for e in exs_chest:
    print(e.get("name"), "|", e.get("primary_muscle"), "|", e.get("secondary_muscle"))

exs_legs = _generate_diverse_session("piernas", "alta", is_no_equipment=True)
print("\n=== DIVERSE SESSION FOR PIERNAS (ALTA, NO EQUIP) ===")
for e in exs_legs:
    print(e.get("name"), "|", e.get("primary_muscle"), "|", e.get("secondary_muscle"))
