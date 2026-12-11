#!/usr/bin/env python3
"""Ultra-lightweight FarmServer web dashboard (pure Python stdlib, ~12 MB RAM)."""

import json
import os
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DEVICES_FILE = os.path.join(APP_DIR, "devices.json")
PORT = int(os.environ.get("FARMSERVER_PORT", "8080"))


def load_devices():
    with open(DEVICES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def tasmota_cmd(ip, cmnd, timeout=1.2):
    url = f"http://{ip}/cm?cmnd={urllib.parse.quote(cmnd)}"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return {"ok": True, "data": json.loads(resp.read().decode("utf-8"))}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>RAS Crab Farm — Control Panel</title>
  <style>
    :root { --bg:#0b1120; --card:#162032; --tile:#1e293b; --text:#f8fafc; --muted:#94a3b8; --on:#22c55e; --off:#334155; --err:#ef4444; }
    * { box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
    body { margin: 0; padding: 16px; background: var(--bg); color: var(--text); }
    header { display: flex; justify-content: space-between; align-items: center; max-width: 1100px; margin: 0 auto 18px; }
    h1 { font-size: 1.35rem; margin: 0; }
    .sub { font-size: 0.8rem; color: var(--muted); }
    button.refresh { background: #3b82f6; color: #fff; border: 0; padding: 8px 16px; border-radius: 8px; cursor: pointer; font-weight: 600; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 16px; max-width: 1100px; margin: 0 auto; }
    .card { background: var(--card); border-radius: 14px; padding: 16px; border: 1px solid #263449; }
    .card-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; }
    .badge { font-size: 0.72rem; padding: 4px 9px; border-radius: 999px; background: var(--off); color: var(--muted); font-weight: 600; }
    .badge.online { background: rgba(34,197,94,0.18); color: var(--on); }
    .badge.offline { background: rgba(239,68,68,0.18); color: var(--err); }
    .tiles { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }
    .tile { background: var(--tile); border: 1px solid #334155; border-radius: 10px; padding: 12px; cursor: pointer; text-align: left; color: var(--text); transition: 0.15s; display: flex; flex-direction: column; gap: 6px; }
    .tile:hover { border-color: #64748b; }
    .tile.on { background: rgba(34,197,94,0.15); border-color: var(--on); }
    .tile-top { display: flex; justify-content: space-between; align-items: center; font-size: 1.1rem; }
    .pill { font-size: 0.7rem; padding: 2px 8px; border-radius: 999px; background: var(--off); color: var(--muted); font-weight: 700; }
    .tile.on .pill { background: var(--on); color: #052e16; }
    .tile-name { font-size: 0.85rem; font-weight: 600; }
    .tile-ch { font-size: 0.7rem; color: var(--muted); }
    .sensors { font-size: 0.82rem; color: #cbd5e1; margin-top: 12px; white-space: pre-wrap; background: #0b1120; padding: 10px; border-radius: 8px; border: 1px solid #263449; }
    .cam-wrap { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 14px; max-width: 1100px; margin: 0 auto 16px; }
    .cam-img { width: 100%; min-height: 180px; max-height: 240px; object-fit: contain; background: #0b1120; border-radius: 10px; border: 1px solid #263449; display: block; }
    .flush-grid { display: grid; grid-template-columns: 1fr; gap: 12px; }
    .flush-row { display: flex; flex-direction: column; gap: 10px; background: var(--tile); border: 1px solid #334155; border-radius: 12px; padding: 14px; min-width: 0; }
    .flush-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
    .flush-controls { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    select.box-sel { flex: 1; min-width: 120px; background: #0b1120; color: var(--text); border: 1px solid #334155; border-radius: 8px; padding: 10px; font-size: 0.9rem; min-height: 44px; }
    .flush-btn { background: #3b82f6; color: #fff; border: 0; border-radius: 8px; padding: 10px 14px; font-weight: 600; cursor: pointer; min-height: 44px; white-space: nowrap; }
    .flush-all-btn { background: #0ea5e9; color: #fff; border: 0; border-radius: 8px; padding: 10px 14px; font-weight: 600; cursor: pointer; min-height: 44px; white-space: nowrap; }
    @media (max-width: 600px) {
      body { padding: 10px; }
      .grid, .cam-wrap { grid-template-columns: 1fr; }
      .tiles { grid-template-columns: repeat(2, 1fr); gap: 8px; }
      .tile { padding: 10px; min-height: 72px; }
    }
  </style>
</head>
<body>
  <header>
    <div>
      <h1>🦀 RAS Crab Farm — Control Panel</h1>
      <div class="sub">FarmServer • Live Relay &amp; Sensor Dashboard</div>
    </div>
    <button class="refresh" onclick="loadStatus()">↻ Refresh</button>
  </header>
  <div id="cam-box" class="cam-wrap"></div>
  <div id="grid" class="grid">Loading...</div>
  <script>
    let camLoaded = false;
    async function loadStatus() {
      const res = await fetch('/api/status');
      const data = await res.json();
      if (data.cameras && !camLoaded) {
        camLoaded = true;
        const camBox = document.getElementById('cam-box');
        camBox.innerHTML = data.cameras.map(c => {
          const stClass = c.online ? 'online' : 'offline';
          const stText = c.online ? '● Online' : '○ Offline';
          return `<div class="card">
            <div class="card-head"><strong>📷 ${c.name}</strong><span class="badge ${stClass}">${stText}</span></div>
            <div class="tile-ch" style="margin-bottom:8px;">ID: <code>${c.id}</code></div>
            <div id="cam-slot-${c.id}" class="sensors">Stream paused (click Load to view)</div>
            <div style="display:flex;gap:6px;margin-top:8px;flex-wrap:wrap;">
              <button class="refresh" style="padding:6px 10px;font-size:0.8rem;" onclick="startCam('${c.id}', '${c.stream_url}')">▶ Load</button>
              <button class="btn" style="padding:6px 10px;font-size:0.8rem;min-width:auto;" onclick="stopCam('${c.id}')">⏹ Stop</button>
              <button class="refresh" style="background:#0ea5e9;padding:6px 10px;font-size:0.8rem;" onclick="takePhoto('${c.id}', '${c.stream_url.replace('/stream', '/capture')}')">📸 Photo</button>
            </div>
          </div>`;
        }).join('');
      }
      const grid = document.getElementById('grid');
      grid.innerHTML = '';
      for (const node of data.nodes) {
        const card = document.createElement('div');
        card.className = 'card';
        const statusClass = node.online ? 'online' : 'offline';
        const statusText = node.online ? `● Online (${node.id})` : `○ Offline (${node.id})`;
        let html = `<div class="card-head"><strong>${node.name}</strong><span class="badge ${statusClass}">${statusText}</span></div>`;
        html += `<div class="tiles">`;
        for (const ch of node.channels) {
          const isOn = ch.state === 'ON';
          const stateLabel = ch.state || 'OFF';
          html += `<button class="tile ${isOn ? 'on' : ''}" onclick="toggle('${node.ip}', ${ch.ch})">
            <div class="tile-top"><span>${ch.icon || '🔌'}</span><span class="pill">${stateLabel}</span></div>
            <div class="tile-name">${ch.name}</div>
            <div class="tile-ch">Channel ${ch.ch}</div>
          </button>`;
        }
        html += `</div>`;
        if (node.sensors) {
          html += `<div class="sensors">${JSON.stringify(node.sensors, null, 2)}</div>`;
        }
        card.innerHTML = html;
        grid.appendChild(card);
      }
      if (data.flush_valves && data.flush_valves.length) {
        const fCard = document.createElement('div');
        fCard.className = 'card';
        let fHtml = `<div class="card-head"><strong>🚿 Flush Valves (4 × 21 Boxes)</strong><span class="badge">${data.flush_valves.length} Valves</span></div><div class="flush-grid">`;
        for (const v of data.flush_valves) {
          let opts = '';
          for (let i = 1; i <= (v.boxes || 21); i++) opts += `<option value="${i}">Box ${i}</option>`;
          const vClass = v.online ? 'online' : 'offline';
          const vText = v.online ? '● Online' : '○ Offline';
          fHtml += `<div class="flush-row">
            <div class="flush-head"><span class="tile-name">${v.name}</span><span class="badge ${vClass}">${vText}</span></div>
            <div class="tile-ch">ID: <code>${v.id}</code> • ${v.ip}</div>
            <div class="flush-controls">
              <select id="box-${v.id}" class="box-sel">${opts}</select>
              <button class="flush-btn" onclick="triggerFlush('${v.ip}', ${v.ch}, '${v.id}')">Flush</button>
              <button class="flush-all-btn" onclick="triggerFlushAll('${v.ip}', ${v.ch})">Flush All</button>
            </div>
          </div>`;
        }
        fHtml += `</div>`;
        fCard.innerHTML = fHtml;
        grid.appendChild(fCard);
      }
    }
    async function triggerFlush(ip, ch, id) {
      const box = document.getElementById('box-' + id)?.value || 1;
      await fetch('/api/relay', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ip, ch, box, action: 'TOGGLE'})
      });
      setTimeout(loadStatus, 250);
    }
    async function triggerFlushAll(ip, ch) {
      await fetch('/api/relay', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ip, ch, box: 'ALL', action: 'ON'})
      });
      setTimeout(loadStatus, 250);
    }
    async function toggle(ip, ch) {
      await fetch('/api/relay', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ip, ch, action: 'TOGGLE'})
      });
      setTimeout(loadStatus, 250);
    }
    function startCam(id, url) {
      const slot = document.getElementById('cam-slot-' + id);
      if (slot) slot.innerHTML = `<img class="cam-img" src="${url}" alt="${id}" />`;
    }
    function stopCam(id) {
      const slot = document.getElementById('cam-slot-' + id);
      if (slot) slot.innerHTML = 'Stream stopped';
    }
    function takePhoto(id, url) {
      stopCam(id);
      setTimeout(() => window.open(url + '?t=' + Date.now(), '_blank'), 300);
    }
    loadStatus();
    setInterval(loadStatus, 10000);
  </script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == "/api/status":
            cfg = load_devices()
            cams = []
            for c in cfg.get("cameras", []):
                parsed = urllib.parse.urlparse(c["stream_url"])
                host = parsed.hostname
                port = parsed.port or 80
                cam_online = False
                try:
                    import socket
                    with socket.create_connection((host, port), timeout=0.6):
                        cam_online = True
                except Exception:
                    cam_online = False
                cams.append({**c, "online": cam_online})
            result = []
            for node in cfg.get("nodes", []):
                ip = node["ip"]
                st = tasmota_cmd(ip, "Status 0")
                online = st["ok"]
                sts = st.get("data", {}).get("StatusSTS", {}) if online else {}
                sns = st.get("data", {}).get("StatusSNS", None) if online else None
                channels = []
                for ch in node.get("channels", []):
                    key = f"POWER{ch['ch']}" if len(node.get("channels", [])) > 1 else "POWER"
                    state = sts.get(key) or sts.get(f"POWER{ch['ch']}")
                    channels.append({
                        "ch": ch["ch"],
                        "name": ch["name"],
                        "icon": ch.get("icon", "🔌"),
                        "state": state,
                    })
                result.append({
                    "id": node["id"],
                    "name": node["name"],
                    "ip": ip,
                    "online": online,
                    "channels": channels,
                    "sensors": sns,
                })
            flushes = []
            for v in cfg.get("flush_valves", []):
                v_online = False
                try:
                    import socket
                    with socket.create_connection((v["ip"], 80), timeout=0.5):
                        v_online = True
                except Exception:
                    v_online = False
                flushes.append({**v, "online": v_online})
            self._send_json(200, {"cameras": cams, "flush_valves": flushes, "nodes": result})
            return

        self._send_json(404, {"error": "Not found"})

    def do_POST(self):
        if self.path == "/api/relay":
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            ip = body["ip"]
            ch = int(body.get("ch", 1))
            action = body.get("action", "TOGGLE")
            res = tasmota_cmd(ip, f"Power{ch} {action}")
            self._send_json(200 if res["ok"] else 502, res)
            return
        self._send_json(404, {"error": "Not found"})

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    print(f"FarmServer running on http://0.0.0.0:{PORT}")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
