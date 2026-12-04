import sys
sys.path.insert(0, 'backend')
with open('backend/app/routers/coach.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'conversation_prompt' in l and i > 6400:
        for j in range(i, i+60):
            print(f"{j+1}: {lines[j]}", end="")
        break
