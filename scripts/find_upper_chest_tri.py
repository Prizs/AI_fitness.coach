import sys
sys.path.insert(0, 'backend')
with open('backend/app/routers/coach.py', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = [m.start() for m in re.finditer('upper_chest_tri', text)]
for m in matches:
    print(text[m-50:m+150])
    print('---')
