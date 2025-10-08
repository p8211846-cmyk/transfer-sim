import os
import io
import json
from typing import Dict, Any
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from PIL import Image, ImageDraw, ImageFont
import requests

app = FastAPI()

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
BASE_DIR = os.path.dirname(__file__)
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
CONFIG_PATH = os.path.join(BASE_DIR, "templates_config.json")
FONTS_DIR = os.path.join(BASE_DIR, "fonts")
DEFAULT_FONT_PATH = os.path.join(FONTS_DIR, "Inter-Regular.ttf")

if not TELEGRAM_BOT_TOKEN:
    print("WARNING: TELEGRAM_BOT_TOKEN no establecido. Setea TELEGRAM_BOT_TOKEN en las env vars.")

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    TEMPLATES_CONFIG = json.load(f)


import time
from datetime import datetime

def generate_reference():
    """Genera una referencia numérica aleatoria de 7 dígitos."""
    return str(random.randint(10**6, 10**7 - 1))

def get_now_formatted():
    """Retorna fecha y hora actuales en formato 'YYYY-MM-DD HH:MM:SS'."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def load_font(size: int):
    try:
        return ImageFont.truetype(DEFAULT_FONT_PATH, size)
    except Exception:
        return ImageFont.load_default()

def wrap_text(draw, text, font, max_width):
    words = text.split()
    lines = []
    current = ""
    for w in words:
        test = current + (" " if current else "") + w
        if draw.textsize(test, font=font)[0] <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = w
    if current:
        lines.append(current)
    return "\\n".join(lines)

def render_template(template_key: str, fields: Dict[str, str]):
    if template_key not in TEMPLATES_CONFIG:
        raise ValueError("Plantilla no encontrada")

    cfg = TEMPLATES_CONFIG[template_key]
    filename = cfg["filename"]
    path = os.path.join(TEMPLATES_DIR, filename)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Plantilla no encontrada: {path}")

    img = Image.open(path).convert("RGBA")
    draw = ImageDraw.Draw(img)
    font_size = cfg.get("font_size", 28)
    font = load_font(font_size)
    color = tuple(cfg.get("font_color", [0,0,0]))

    max_width = img.width - 40

    for field_name, coord in cfg.get("fields", {}).items():
        text_value = fields.get(field_name, "")
        if text_value is None:
            text_value = ""
        # Wrap text to avoid overflow
        wrapped = wrap_text(draw, str(text_value), font, max_width)
        draw.multiline_text((coord[0], coord[1]), wrapped, font=font, fill=color, spacing=4)

    buffer = io.BytesIO()
    img = img.convert("RGB")
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer

def send_photo_to_telegram(chat_id: str, image_buffer: io.BytesIO, caption: str = ""):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendPhoto"
    files = {"photo": ("comprobante.png", image_buffer, "image/png")}
    data = {"chat_id": chat_id, "caption": caption}
    resp = requests.post(url, files=files, data=data, timeout=15)
    resp.raise_for_status()
    return resp.json()

@app.post("/webhook/sendpulse")
async def webhook_sendpulse(request: Request):
    payload = await request.json()
    template = payload.get("template")
    chat_id = payload.get("chat_id")
    fields = payload.get("fields", {})

    if not template or not chat_id:
        raise HTTPException(status_code=400, detail="Faltan campos 'template' o 'chat_id' en el payload")

    # Auto-generar referencia y fecha/hora si no vienen en el payload
    if not fields.get("referencia"):
        fields["referencia"] = generate_reference()
    if not fields.get("fecha") and not fields.get("fecha_hora"):
        # algunos templates usan 'fecha' y otros 'fecha_hora'
        fields["fecha"] = get_now_formatted()
        fields["fecha_hora"] = fields["fecha"]

    try:
        image_buffer = render_template(template, fields)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    caption = payload.get("caption", "Comprobante simulado")
    try:
        result = send_photo_to_telegram(chat_id, image_buffer, caption)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error enviando a Telegram: {str(e)}")

    return JSONResponse({"status": "ok", "telegram_result": result})
