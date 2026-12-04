import urllib.request
import json

payload = {
    "message": "hola que tal estas? Posrias decirme que patologias y alergais presento en mi perfil registrado",
    "user_name": "Freddy Rincon",
    "allergies": "Camarones y Mariscos"
}

req = urllib.request.Request(
    "https://ai-fitness-coach-wlg3.onrender.com/api/coach/chat",
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)

try:
    with urllib.request.urlopen(req, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))
        print("PROVIDER:", data.get("provider"))
        print("CATEGORY:", data.get("category"))
        print("REPLY:")
        print(data.get("reply"))
except Exception as e:
    print("Error:", e)
