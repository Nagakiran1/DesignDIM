"""Lightweight FastAPI proxy/uplift service for CamEsp (stdlib-only HTTP client)."""

import json
import os
import urllib.request
from fastapi import FastAPI, Response
from fastapi.responses import HTMLResponse, StreamingResponse

CAM_ESP_URL = os.getenv("CAM_ESP_URL", "http://192.168.1.100").rstrip("/")

app = FastAPI(title="CamEsp FastAPI Uplift")


@app.get("/", response_class=HTMLResponse)
def index():
    return f"""
    <html>
      <head><title>CamEsp Live</title></head>
      <body style="margin:0;background:#111;color:#eee;font-family:sans-serif;text-align:center;">
        <h3>CamEsp Live Stream ({CAM_ESP_URL})</h3>
        <img src="/stream" style="max-width:100%;border:1px solid #333;" />
      </body>
    </html>
    """


@app.get("/health")
def health():
    with urllib.request.urlopen(f"{CAM_ESP_URL}/status", timeout=5) as resp:
        return json.loads(resp.read().decode("utf-8"))


@app.get("/snapshot")
def snapshot(hd: bool = False):
    url = f"{CAM_ESP_URL}/capture?hd=1" if hd else f"{CAM_ESP_URL}/capture"
    with urllib.request.urlopen(url, timeout=15) as resp:
        return Response(content=resp.read(), media_type="image/jpeg")


@app.get("/stream")
def stream():
    def frame_generator():
        with urllib.request.urlopen(f"{CAM_ESP_URL}/stream", timeout=15) as resp:
            while True:
                chunk = resp.read(1024)
                if not chunk:
                    break
                yield chunk

    return StreamingResponse(
        frame_generator(),
        media_type="multipart/x-mixed-replace; boundary=123456789000000000000987654321",
    )
