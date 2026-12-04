import sys
sys.path.insert(0, 'backend')
with open('backend/app/routers/exercises.py', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = [m.start() for m in re.finditer('pectorals/', text)]
print("pectorals/ matches:", len(matches))
for m in matches[:10]:
    print(text[m-20:m+80])
    print('---')
