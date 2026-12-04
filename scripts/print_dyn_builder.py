import sys
with open('mobile_app/lib/screens/workouts_screen.dart', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'dynamicExercises: dyn' in l:
        for j in range(max(0, i-50), min(len(lines), i+10)):
            print(f"{j+1}: {lines[j]}", end="")
        break
