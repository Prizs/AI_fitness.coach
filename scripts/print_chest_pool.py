import sys
sys.path.insert(0, 'backend')
from app.routers.coach import CALISTHENIC_CHEST_POOL, GYM_CHEST_POOL
print("CALISTHENIC_CHEST_POOL count:", len(CALISTHENIC_CHEST_POOL))
for ex in CALISTHENIC_CHEST_POOL[:10]:
    print(ex)
