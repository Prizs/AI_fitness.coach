import sys
sys.path.insert(0, 'backend')
with open('backend/app/routers/exercises.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if '"alta": "upper-back/inverted-row.gif"' in l:
        for j in range(max(0, i-5), min(len(lines), i+15)):
            print(f"{j+1}: {lines[j]}", end="")
        break
