
# transfer-sim

Repositorio listo para desplegar en Render (Python + FastAPI).

**Qué hace**:
- Recibe un POST desde SendPulse con la plantilla y los campos del comprobante simulado.
- Rellena la plantilla (imagen base) con los datos del usuario.
- Envía la imagen al usuario usando el bot de Telegram (sendPhoto).

**Archivos clave**:
- `app/main.py` - servidor FastAPI que procesa el webhook.
- `app/templates_config.json` - coordenadas de texto para cada plantilla.
- `app/templates/` - aquí debes subir tus 8 plantillas (.png/.jpg).
- `app/fonts/` - sube una fuente .ttf (por ejemplo Inter-Regular.ttf).
- `requirements.txt` - dependencias.
- `start.sh` - comando de inicio para Render.

**Despliegue en Render**:
1. Subir repo a GitHub.
2. Crear nuevo servicio Web en Render -> conectar repo.
3. En "Environment" añadir variable: TELEGRAM_BOT_TOKEN = <tu token>
4. Start Command: `./start.sh`

**Prueba local**:
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Payload esperado (SendPulse POST)**:
```json
{
  "template": "nequi",
  "chat_id": "12345678",
  "fields": {
    "para":"Juan Pérez",
    "cuanto":"$34.000",
    "fecha":"2025-10-07",
    "numero":"3001234567",
    "referencia":"REF12345"
  },
  "caption": "Comprobante simulado"
}
```

**Seguridad**:
- No compartas tu TELEGRAM_BOT_TOKEN en público.
- No subas documentos reales como plantillas.


## Auto-generación de referencia y fecha
Si el JSON enviado desde SendPulse **no** contiene los campos `referencia` o `fecha`/`fecha_hora`, el servidor:
- Generará automáticamente una referencia numérica aleatoria de 7 dígitos.
- Insertará la fecha y hora actual (`YYYY-MM-DD HH:MM:SS`) en los campos `fecha` y `fecha_hora`.

Esto permite que SendPulse envíe únicamente los campos que el usuario ingresó y el servidor complete el resto.
