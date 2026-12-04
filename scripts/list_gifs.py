import re

with open('backend/app/routers/exercises.py', 'r', encoding='utf-8') as f:
    text = f.read()

gifs = re.findall(r'"([a-z0-9_-]+/[^"]+\.gif)"', text)
by_folder = {}
for g in sorted(set(gifs)):
    folder = g.split('/')[0]
    by_folder.setdefault(folder, []).append(g)

for folder, items in by_folder.items():
    print(f"=== {folder} ({len(items)}) ===")
    for item in items:
        print(f"  {item}")
