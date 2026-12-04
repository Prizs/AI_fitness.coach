import sys
sys.path.insert(0, 'backend')
with open('backend/app/routers/coach.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'elif affected_zone in ("tobillo", "rodilla", "pie"):' in l:
        for j in range(max(0, i-10), min(len(lines), i+25)):
            print(f"{j+1}: {lines[j]}", end="")
        break
