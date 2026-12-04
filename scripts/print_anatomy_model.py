import sys
with open('mobile_app/lib/models/anatomy_exercise.dart', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i in range(65, 120):
    print(f"{i+1}: {lines[i]}", end="")
