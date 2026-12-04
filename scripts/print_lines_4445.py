import sys
sys.path.insert(0, 'backend')
with open('backend/app/routers/coach.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines[4445:4525], start=4446):
    print(f"{i}: {l}", end="")
