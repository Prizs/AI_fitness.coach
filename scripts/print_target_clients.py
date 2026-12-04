import sys
sys.path.insert(0, 'backend')
with open('backend/app/routers/trainer.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i in range(1504, 1530):
    print(f"{i+1}: {lines[i]}", end="")
