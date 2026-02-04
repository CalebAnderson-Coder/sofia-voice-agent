import asyncio
import os
from google import genai
from google.genai import types

GEMINI_API_KEY = "AIzaSyCUp-oJeV_YoselOE3xk2Kj2p01Pe0cRc4"
MODEL_ID = "models/gemini-2.5-flash-native-audio-preview-12-2025"

async def test_conn():
    client = genai.Client(
        http_options={"api_version": "v1beta"},
        api_key=GEMINI_API_KEY,
    )
    
    print(f"Testing connection to {MODEL_ID}...")
    try:
        async with client.aio.live.connect(model=MODEL_ID, config={"response_modalities": ["AUDIO"]}) as session:
            print("Successfully connected!")
            await session.send(input="Hola", end_of_turn=True)
            async for response in session.receive():
                if response.text:
                    print(f"Response: {response.text}")
                if response.data:
                    print(f"Received {len(response.data)} bytes of audio data")
                break # Just test one response
    except Exception as e:
        print(f"Connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_conn())
