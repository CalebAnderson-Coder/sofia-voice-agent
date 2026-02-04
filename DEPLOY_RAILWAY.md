# Deploy Sofia Voice Agent to Railway

## Archivos listos para deploy

La carpeta `execution/` contiene todo lo necesario:

- `voice_proxy.py` - El servidor WebSocket
- `requirements.txt` - Dependencias Python
- `Procfile` - Instrucciones de ejecución
- `railway.json` - Configuración de Railway

## Pasos para desplegar

### 1. Crear cuenta en Railway (gratis)
Ve a [railway.app](https://railway.app) y crea una cuenta con GitHub.

### 2. Crear nuevo proyecto
1. Click en "New Project"
2. Selecciona "Deploy from GitHub repo" o "Empty Project"

### 3. Subir archivos (si usas Empty Project)
Railway detectará automáticamente que es un proyecto Python.

### 4. Configurar variable de entorno
En el panel de Railway:
1. Click en tu servicio
2. Variables → Add Variable
3. Nombre: `GEMINI_API_KEY`
4. Valor: `AIzaSyCUp-oJeV_YoselOE3xk2Kj2p01Pe0cRc4`

### 5. Obtener URL pública
Una vez desplegado, Railway te dará una URL como:
`sofia-voice.up.railway.app`

Esta URL se usará en el frontend como:
`wss://sofia-voice.up.railway.app`

## Después del deploy

Actualiza `voice-client.js` línea 34:

```javascript
// Antes:
socket = new WebSocket('ws://127.0.0.1:9005');

// Después:
socket = new WebSocket('wss://TU-URL-DE-RAILWAY.up.railway.app');
```

Luego redespliega en Netlify.
