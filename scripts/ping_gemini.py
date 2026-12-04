import sys, os
sys.path.insert(0, os.path.abspath('backend'))
from app.services.ai_providers import generate_json_text, configured_providers

print("Configured providers:", configured_providers())
try:
    res = generate_json_text('Responde estrictamente en JSON un objeto con la clave "status" y valor "ok": {"status": "ok"}')
    print('AI response:', res)
except Exception as e:
    print('AI error:', type(e), e)
