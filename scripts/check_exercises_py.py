import sys
sys.path.insert(0, 'backend')
with open('backend/app/routers/exercises.py', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = [m.start() for m in re.finditer('incline-push-up', text)]
print("incline-push-up count:", len(matches))
for m in matches:
    print(text[m-20:m+50])

matches2 = [m.start() for m in re.finditer('inverted-row', text)]
print("inverted-row count:", len(matches2))
for m in matches2:
    print(text[m-20:m+50])
