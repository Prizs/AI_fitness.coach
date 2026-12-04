import sys
with open('mobile_app/lib/screens/trainer/trainer_clients_tab.dart', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines[:35]):
    print(f"{i+1}: {l}", end="")
