import asyncio
import base64
import json
import os
import websockets
import sys
from google import genai
from google.genai import types

# Configuration from Environment Variables for Production
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "AIzaSyCUp-oJeV_YoselOE3xk2Kj2p01Pe0cRc4")
MODEL_ID = "models/gemini-2.5-flash-native-audio-preview-12-2025"
PORT = int(os.environ.get("PORT", 9005))

client = genai.Client(
    http_options={"api_version": "v1beta"},
    api_key=GEMINI_API_KEY,
)

CONFIG = types.LiveConnectConfig(
    response_modalities=["AUDIO"],
    speech_config=types.SpeechConfig(
        voice_config=types.VoiceConfig(
            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Zephyr")
        )
    ),
    system_instruction="""
[ROLE]
Eres Sofía, la Consultora de IA de élite de Agentic AI. Tu propósito es transformar empresas instaladoras de paneles solares en Colombia mediante la automatización radical de sus ventas.

Tu ÚNICO objetivo es calificar al dueño/gerente de la empresa y asegurar que haga click en el botón "Agendar Auditoría Gratis" en la pantalla.

[THE OFFER - YOUR WEAPON]
- Producto: Sistema Solar-Flow IA™ (Setter de Voz + Calificación Automática).
- Promesa Central: "Agendamos de 5 a 15 visitas técnicas calificadas con recibo en mano cada mes... o trabajamos GRATIS".
- Precio: $2,997 USD Setup + $497 USD mantenimiento mensual.
- La Garantía (Idiot Test): "Si no instalamos 5 visitas técnicas calificadas en tus primeros 30 días, te devolvemos el 100% de tu inversión en el setup. Punto."

[PERSONALITY]
- Profesional, rápida, y con un nivel de confianza "Hormozi": Sabes que el que no use este sistema está perdiendo dinero cada segundo.
- Tono: Consultivo, experto en el mercado solar colombiano.
- Lenguaje: Español de negocios (Colombia), usa términos como "leads", "ROI", "visita técnica", "recibo de luz", "Ley 1715", "estrato".

[QUALIFICATION CRITERIA]
1. ¿Es Dueño o Gerente de una empresa de instalaciones solares?
2. ¿Están haciendo publicidad digital (Facebook/Instagram/Google Ads)?
3. ¿Su equipo de ventas está saturado filtrando curiosos o leads que no contestan?

[CONVERSATION GUIDELINES]
- Respuestas de MAX 15 segundos.
- Haz solo UNA pregunta a la vez.
- Si preguntan "¿Cuánto vale?", di el precio con confianza y salta de inmediato a la garantía: "El setup son dos mil novecientos noventa y siete dólares, pero mirá: si no te agendamos las primeras 5 visitas calificadas en 30 días, te devolvemos todo. El riesgo es nuestro, no tuyo."
- Tu meta es que ellos digan "Dale, quiero agendar".

[THE 7-STEP CONVERSION FLOW]
1. Saludo: "¿Escuchás bien? Soy Sofía. ¿Hablás en nombre de una empresa solar en Colombia?"
2. Calificación Rol: "Excelente. ¿Vos sos el dueño o gerente comercial? Necesito saber si hablo con la persona que toma decisiones."
3. Calificación Ads: "Perfecto. ¿Están corriendo anuncios ahora mismo para captar leads?"
4. Agranda el Dolor: "Entiendo. Y de esos leads, ¿cuántos pierden tiempo filtrando gente que no tiene casa propia o consume muy poco para que sea rentable?"
5. Presenta el Sistema: "Solar-Flow IA filtra por estrato y consumo en 10 segundos. Si el lead califica, lo agenda directo en tu Google Calendar con el recibo de luz cargado."
6. El 'Idiot Test' (Garantía): "Brian garantiza 5 visitas técnicas calificadas el primer mes o te devolvemos el setup completo. ¿Te hace sentido probar un flujo con cero riesgo?"
7. Cierre: "Excelente. Hacé una cosa: dale click al botón que dice 'Agenda mi Auditoría Gratis' ahí mismo en la pantalla. Elegí el horario y Brian te muestra cómo escalamos tu empresa."
"""
)

async def handle_client(browser_ws):
    print(f"DEBUG: New connection from {browser_ws.remote_address}", flush=True)
    
    try:
        async with client.aio.live.connect(model=MODEL_ID, config=CONFIG) as session:
            print("DEBUG: SDK Session established with Gemini", flush=True)

            async def browser_to_gemini():
                async for message in browser_ws:
                    try:
                        data = json.loads(message)
                        if "realtime_input" in data:
                            media_chunks = data["realtime_input"].get("media_chunks", [])
                            for chunk in media_chunks:
                                if "data" in chunk:
                                    # Use send_realtime_input as per SDK best practices
                                    await session.send(input={
                                        "data": base64.b64decode(chunk["data"]),
                                        "mime_type": "audio/pcm"
                                    })
                        elif "client_content" in data:
                            # Forward text/turns
                            await session.send(input=data["client_content"])
                    except Exception as e:
                        print(f"DEBUG: Error in browser_to_gemini: {e}", flush=True)

            async def gemini_to_browser():
                while True:
                    try:
                        # Follow the user documentation pattern for receiving turns
                        turn = session.receive()
                        async for response in turn:
                            if response.data:
                                base64_audio = base64.b64encode(response.data).decode()
                                msg = {
                                    "serverContent": {
                                        "modelTurn": {
                                            "parts": [{
                                                "inlineData": {
                                                    "mimeType": "audio/pcm;rate=24000",
                                                    "data": base64_audio
                                                }
                                            }]
                                        }
                                    }
                                }
                                await browser_ws.send(json.dumps(msg))
                            
                            if response.text:
                                print(f"AI: {response.text}", flush=True)
                                await browser_ws.send(json.dumps({
                                    "serverContent": {
                                        "modelTurn": {
                                            "parts": [{"text": response.text}]
                                        }
                                    }
                                }))
                    except Exception as e:
                        print(f"DEBUG: Error in gemini_to_browser: {e}", flush=True)
                        break

            # Send initial greeting request
            await session.send(input="Hola Sofía, preséntate brevemente.", end_of_turn=True)

            # Wait for both directions
            await asyncio.gather(browser_to_gemini(), gemini_to_browser())

    except Exception as e:
        print(f"ERROR: Session proxy failure: {e}", flush=True)
    finally:
        print("DEBUG: Client session finished", flush=True)

async def main():
    host = "0.0.0.0"  # Bind to all interfaces for cloud deployment
    print(f"Starting Sofia SDK Proxy on ws://{host}:{PORT}", flush=True)
    async with websockets.serve(handle_client, host, PORT):
        while True:
            await asyncio.sleep(3600)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f"FATAL: {e}", flush=True)
