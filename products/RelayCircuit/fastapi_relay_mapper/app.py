from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import serial
import threading
import time

PORT = "/dev/cu.usbserial-0001"
BAUD = 115200

RELAY_MAP = {
    1: 19,
    2: 18,
    3: 5,
    4: 17,
    5: 32,
    6: 33,
    7: 25,
    8: 14,
}

app = FastAPI(title="ESP32 8-Relay Controller")
ser_lock = threading.Lock()
ser = None
relay_states = {r: False for r in RELAY_MAP}


def get_serial():
    global ser
    if ser is None or not ser.is_open:
        ser = serial.Serial(PORT, BAUD, timeout=1)
        time.sleep(0.2)
    return ser


@app.get("/", response_class=HTMLResponse)
def index():
    buttons = "\n".join(
        f'<button id="btn-{r}" class="btn off" onclick="toggleRelay({r})">'
        f'Relay {r}<small>GPIO {gpio}</small><span>OFF</span></button>'
        for r, gpio in RELAY_MAP.items()
    )
    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>ESP32 8-Relay Controller</title>
  <style>
    body {{ font-family: system-ui, sans-serif; background: #111827; color: #f9fafb; padding: 24px; max-width: 720px; margin: auto; }}
    h1 {{ margin-bottom: 6px; }}
    p {{ color: #9ca3af; margin-top: 0; }}
    .controls {{ display: flex; gap: 10px; margin-bottom: 16px; }}
    .grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 20px 0; }}
    .btn {{ display: flex; flex-direction: column; align-items: center; gap: 4px; padding: 18px 10px; border: none; border-radius: 10px; font-size: 16px; font-weight: 600; cursor: pointer; transition: 0.15s; }}
    .btn small {{ font-size: 12px; opacity: 0.75; font-weight: 400; }}
    .btn.off {{ background: #1f2937; color: #e5e7eb; border: 1px solid #374151; }}
    .btn.on {{ background: #10b981; color: #06281e; }}
    .all-off {{ background: #ef4444; color: white; padding: 10px 18px; border: none; border-radius: 8px; font-size: 14px; font-weight: 600; cursor: pointer; }}
    .all-on {{ background: #3b82f6; color: white; padding: 10px 18px; border: none; border-radius: 8px; font-size: 14px; font-weight: 600; cursor: pointer; }}
  </style>
</head>
<body>
  <h1>ESP32 8-Relay Controller</h1>
  <p>Click any relay button (1–8) to toggle it ON/OFF.</p>
  <div class="controls">
    <button class="all-on" onclick="setAll(true)">Turn ALL ON</button>
    <button class="all-off" onclick="setAll(false)">Turn ALL OFF</button>
  </div>
  <div class="grid">{buttons}</div>
  <script>
    function renderBtn(r, gpio, state) {{
      const btn = document.getElementById('btn-' + r);
      btn.className = 'btn ' + (state ? 'on' : 'off');
      btn.innerHTML = 'Relay ' + r + '<small>GPIO ' + gpio + '</small><span>' + (state ? 'ON' : 'OFF') + '</span>';
    }}
    async function toggleRelay(r) {{
      const res = await fetch('/relay/' + r + '/toggle', {{ method: 'POST' }});
      const data = await res.json();
      renderBtn(r, data.gpio, data.state);
    }}
    async function setAll(on) {{
      const res = await fetch(on ? '/all_on' : '/all_off', {{ method: 'POST' }});
      const data = await res.json();
      for (const [r, info] of Object.entries(data.relays)) {{
        renderBtn(r, info.gpio, info.state);
      }}
    }}
  </script>
</body>
</html>"""


@app.post("/relay/{relay_id}/toggle")
def toggle_relay(relay_id: int):
    gpio = RELAY_MAP[relay_id]
    new_state = not relay_states[relay_id]
    relay_states[relay_id] = new_state
    cmd = f"{'ON' if new_state else 'OFF'} {gpio}\n".encode()
    with ser_lock:
        s = get_serial()
        s.write(cmd)
        s.flush()
    return {"relay": relay_id, "gpio": gpio, "state": new_state}


@app.post("/all_on")
def all_on():
    with ser_lock:
        s = get_serial()
        for r, gpio in RELAY_MAP.items():
            relay_states[r] = True
            s.write(f"ON {gpio}\n".encode())
        s.flush()
    return {"relays": {r: {"gpio": gpio, "state": True} for r, gpio in RELAY_MAP.items()}}


@app.post("/all_off")
def all_off():
    for r in relay_states:
        relay_states[r] = False
    with ser_lock:
        s = get_serial()
        s.write(b"ALL_OFF\n")
        s.flush()
    return {"relays": {r: {"gpio": gpio, "state": False} for r, gpio in RELAY_MAP.items()}}
