import sys
sys.path.insert(0, 'backend')
with open('backend/app/routers/coach.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'is_profile_inquiry = any(k in u_msg_check' in l:
        for j in range(i, i+25):
            print(f"{j+1}: {lines[j]}", end="")
        break
