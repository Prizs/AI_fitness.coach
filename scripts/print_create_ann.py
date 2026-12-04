import sys
sys.path.insert(0, 'backend')
with open('backend/app/routers/trainer.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'def create_announcement(' in l:
        for j in range(i, i+35):
            print(f"{j+1}: {lines[j]}", end="")
        break
