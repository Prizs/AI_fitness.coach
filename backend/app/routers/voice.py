import base64
import os
import httpx
from pathlib import Path
from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

load_dotenv(Path(__file__).resolve().parents[3] / ".env")

router = APIRouter()

class TranscribeRequest(BaseModel):
    audio_base64: str
    mime_type: str = "audio/webm"

SYSTEM_INSTRUCTION = (
    "Eres un transcriptor de voz profesional y estricto para una aplicación de fitness y salud deportiva. "
    "Tu ÚNICA tarea es escribir literalmente y con exactitud lo que el usuario habla en el audio en español. "
    "REGLAS INQUEBRANTABLES:\n"
    "1. Devuelve SOLAMENTE el texto exacto que dijo el usuario.\n"
    "2. NO agregues notas, comentarios, puntuación innecesaria ni prefijos como 'Transcripción:'.\n"
    "3. Si en el audio NO hay voz clara, o hay silencio, estática, o solo sonido de fondo, debes responder ÚNICAMENTE: SILENCIO.\n"
    "4. JAMÁS inventes frases sobre inversiones, propiedades inmobiliarias, alquileres o temas ajenos al audio."
)

@router.post("/transcribe")
async def transcribe_audio(payload: TranscribeRequest):
    api_key = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()
    if not api_key:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY no configurado")

    clean_b64 = (payload.audio_base64 or "").strip()
    if "," in clean_b64:
        clean_b64 = clean_b64.split(",", 1)[1].strip()

    if len(clean_b64) < 50:
        return {"text": "", "warning": "Audio vacío", "success": True}

    try:
        audio_bytes = base64.b64decode(clean_b64)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error decodificando audio base64: {e}")

    # Si el archivo tiene menos de 1000 bytes (~0.1 segundos), se considera silencio
    if len(audio_bytes) < 1000:
        return {"text": "", "warning": "Audio demasiado corto", "success": True}

    mime = payload.mime_type.split(";")[0].strip() or "audio/webm"

    configured_model = (os.environ.get("GEMINI_MODEL") or "").strip()
    candidates = []
    if configured_model and "2.5-flash" not in configured_model:
        candidates.append(configured_model)
    candidates.extend([
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-flash-latest",
        "gemini-flash-lite-latest",
    ])
    candidates = list(dict.fromkeys(candidates))

    prompt = (
        "Transcribe el audio del usuario con máxima exactitud en español. "
        "Si no hay voz comprensible o es solo silencio o ruido, responde únicamente: SILENCIO."
    )

    request_payload = {
        "contents": [
            {
                "parts": [
                    {
                        "inline_data": {
                            "mime_type": mime,
                            "data": clean_b64,
                        }
                    },
                    {
                        "text": prompt,
                    }
                ]
            }
        ],
        "systemInstruction": {
            "parts": [
                {
                    "text": SYSTEM_INSTRUCTION
                }
            ]
        },
        "generationConfig": {
            "temperature": 0.0,
        }
    }

    raw_text = ""
    last_err = None

    for model_name in candidates:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(url, json=request_payload)
                if resp.status_code == 200:
                    data = resp.json()
                    candidates_res = data.get("candidates") or []
                    if candidates_res:
                        parts = candidates_res[0].get("content", {}).get("parts", [])
                        if parts and "text" in parts[0]:
                            raw_text = parts[0]["text"].strip()
                            break
                else:
                    print(f"[VOICE] Modelo {model_name} HTTP {resp.status_code}: {resp.text[:120]}")
        except Exception as ex:
            last_err = ex
            print(f"[VOICE] Error intentando {model_name}: {ex}")
            continue

    if not raw_text and last_err:
        print(f"[VOICE] Fallaron todos los modelos candidatos: {last_err}")
        return {"text": "", "error": str(last_err), "success": False}

    # Filtrar respuestas vacías o indicadoras de silencio
    upper_text = raw_text.upper().strip(" .;,")
    if not raw_text or upper_text in ("SILENCIO", "[VACIO]", "VACIO", "SIN AUDIO", "NO AUDIO"):
        return {"text": "", "success": True}

    # Limpiar comillas envolventes
    if raw_text.startswith('"') and raw_text.endswith('"') and len(raw_text) > 1:
        raw_text = raw_text[1:-1].strip()

    # Protección contra alucinaciones conocidas
    lower = raw_text.lower()
    if "propiedades inmobiliarias" in lower or "bienes raíces" in lower or "subtítulos por" in lower:
        return {"text": "", "warning": "Alucinación filtrada", "success": True}

    return {"text": raw_text, "success": True}
