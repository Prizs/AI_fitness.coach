import sys
sys.path.insert(0, 'backend')
with open('backend/app/routers/coach.py', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = [m.start() for m in re.finditer('def _build_structured_plan', text)]
if not matches:
    matches = [m.start() for m in re.finditer('def _.*plan', text)]
for m in matches:
    print(text[m:m+50])
