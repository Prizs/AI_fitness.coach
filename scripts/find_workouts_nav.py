import sys
with open('mobile_app/lib/screens/workouts_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = [m.start() for m in re.finditer('AnatomyWorkoutScreen', text)]
for m in matches:
    print(text[m-50:m+250])
    print('='*40)
