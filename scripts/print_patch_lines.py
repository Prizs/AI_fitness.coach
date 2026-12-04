import sys
with open('scripts/patch_and_sign_apk.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()
for i, l in enumerate(lines[30:80], start=31):
    print(f"{i}: {l}", end="")
