with open('backend/app/routers/coach.py', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('chest_dict = {')
pos_end = text.find('back_dict = {', pos)
print(text[pos:pos_end])
