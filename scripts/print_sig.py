import sys
sys.path.insert(0, 'backend')
with open('backend/app/routers/coach.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'def _normalize_structured_plan(' in l:
        for j in range(i, i+25):
            print(lines[j], end="")
        break
