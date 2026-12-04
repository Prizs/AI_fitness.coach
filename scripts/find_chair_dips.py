import sys
sys.path.insert(0, 'backend')
with open('backend/app/routers/coach.py', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = [m.start() for m in re.finditer('Fondos de tríceps en silla o banco \(Chair Dips\)', text)]
print("Chair dips occurrences:", len(matches))
for m in matches:
    print(text[m-80:m+160])
    print('='*40)
