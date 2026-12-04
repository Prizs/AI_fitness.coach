import sys
sys.path.insert(0, 'backend')
with open('backend/app/routers/coach.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if '_get_day_content' in l and i > 5200:
        for j in range(max(0, i-20), min(len(lines), i+30)):
            print(f"{j+1}: {lines[j]}", end="")
        break
