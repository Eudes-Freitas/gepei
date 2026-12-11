filepath = "/home/gepei/templates/core/activity_follow_up.html"
with open(filepath, 'r', encoding='utf-8-sig') as f:
    content = f.read()
try:
    fixed = content.encode('cp1252').decode('utf-8')
    print("Fix cp1252->utf8 aplicado")
except Exception as e:
    print(f"Falhou: {e}")
    fixed = content
with open(filepath, 'w', encoding='utf-8', newline='\n') as f:
    f.write(fixed)
print("Salvo")