import glob
import os
import re
import threading
import time
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
import serial
import uvicorn

POS_MID = 689
DEG_PER_UNIT = 0.1754
DEFAULT_STEP_DEG = 5.4
MIN_STEP_IDX = -10
MAX_STEP_IDX = 10

app = FastAPI(title="Wirex Dual Servo Control (KPOWER + MG996R)")

serial_lock = threading.Lock()
ser: Optional[serial.Serial] = None
serial_port_name: Optional[str] = None

state = {
    "step_size_deg": DEFAULT_STEP_DEG,
    "step_index": 0,
    "kpower_target_deg": 0.0,
    "kpower_actual_deg": None,
    "kpower_pos": None,
    "kpower_goal": None,
    "kpower_load": None,
    "kpower_voltage": None,
    "kpower_temp_c": None,
    "kpower_torque": None,
    "pwm_value": 90,
    "last_log": "",
    "step_history": [],
    "metrics": {
        "count": 0,
        "avg_signed_error_deg": 0.0,
        "avg_abs_error_deg": 0.0,
        "max_abs_error_deg": 0.0,
    },
}

STATUS_RE = re.compile(
    r"ID\s+(?P<id>\d+)\s+torque\s+(?P<torque>\w+)\s+goal\s+(?P<goal>\d+)\s+pos\s+(?P<pos>\d+)\s+\((?P<deg>-?\d+(?:\.\d+)?)\s+deg\)\s+load\s+(?P<load>-?\d+)\s+(?P<volt>\d+(?:\.\d+)?)\s+V\s+(?P<temp>-?\d+)\s+C"
)


def find_serial_port() -> str:
    env_port = os.environ.get("WIREX_SERIAL_PORT")
    if env_port:
        return env_port
    ports = sorted(glob.glob("/dev/cu.usbmodem*"))
    if not ports:
        raise RuntimeError("No ESP32-C3 /dev/cu.usbmodem* port found")
    return ports[0]


def get_serial() -> serial.Serial:
    global ser, serial_port_name
    if ser is not None and ser.is_open:
        return ser
    port = find_serial_port()
    ser = serial.Serial(port, 115200, timeout=0.25)
    serial_port_name = port
    time.sleep(0.3)
    ser.reset_input_buffer()
    return ser


def send_serial_cmd(cmd: str, wait_s: float = 0.35) -> list[str]:
    with serial_lock:
        s = get_serial()
        s.reset_input_buffer()
        s.write((cmd.strip() + "\n").encode("utf-8"))
        s.flush()
        lines: list[str] = []
        deadline = time.time() + wait_s
        while time.time() < deadline:
            raw = s.readline()
            if raw:
                line = raw.decode("utf-8", errors="replace").strip()
                if line:
                    lines.append(line)
                    if line.startswith("ID ") or line == "ok" or line == "released" or line.startswith("PWM "):
                        deadline = min(deadline, time.time() + 0.08)
        state["last_log"] = f"> {cmd} | " + " / ".join(lines)
        return lines


def parse_and_update_status(lines: list[str]) -> None:
    for line in lines:
        m = STATUS_RE.search(line)
        if m:
            state["kpower_torque"] = m.group("torque")
            state["kpower_goal"] = int(m.group("goal"))
            state["kpower_pos"] = int(m.group("pos"))
            state["kpower_actual_deg"] = float(m.group("deg"))
            state["kpower_load"] = int(m.group("load"))
            state["kpower_voltage"] = float(m.group("volt"))
            state["kpower_temp_c"] = int(m.group("temp"))


def refresh_kpower_status() -> dict:
    lines = send_serial_cmd("status 1", wait_s=0.45)
    parse_and_update_status(lines)
    return {**state, "port": serial_port_name}


def recompute_metrics() -> None:
    hist = state["step_history"]
    n = len(hist)
    if n == 0:
        state["metrics"] = {
            "count": 0,
            "avg_signed_error_deg": 0.0,
            "avg_abs_error_deg": 0.0,
            "max_abs_error_deg": 0.0,
        }
        return
    signed = [h["error_deg"] for h in hist]
    abs_errs = [h["abs_error_deg"] for h in hist]
    state["metrics"] = {
        "count": n,
        "avg_signed_error_deg": round(sum(signed) / n, 4),
        "avg_abs_error_deg": round(sum(abs_errs) / n, 4),
        "max_abs_error_deg": round(max(abs_errs), 4),
    }


def record_step(step_idx: int, expected_deg: float, raw_goal: int) -> dict:
    res = refresh_kpower_status()
    actual_deg = res.get("kpower_actual_deg")
    actual_pos = res.get("kpower_pos")
    if actual_deg is not None:
        err = round(float(expected_deg) - float(actual_deg), 4)
        entry = {
            "seq": len(state["step_history"]) + 1,
            "step_index": step_idx,
            "expected_deg": round(float(expected_deg), 4),
            "actual_deg": round(float(actual_deg), 4),
            "error_deg": err,
            "abs_error_deg": round(abs(err), 4),
            "raw_goal": raw_goal,
            "raw_pos": actual_pos,
        }
        state["step_history"].append(entry)
        recompute_metrics()
    return {**state, "port": serial_port_name}


def deg_to_raw(deg: float) -> int:
    raw = round(POS_MID + deg / DEG_PER_UNIT)
    return max(100, min(1279, raw))


def move_to_step_index(idx: int) -> dict:
    clamped_idx = max(MIN_STEP_IDX, min(MAX_STEP_IDX, int(idx)))
    target_deg = round(clamped_idx * float(state["step_size_deg"]), 4)
    state["step_index"] = clamped_idx
    state["kpower_target_deg"] = target_deg
    raw_pos = deg_to_raw(target_deg)
    send_serial_cmd(f"move 1 {raw_pos}", wait_s=2.0)
    return record_step(clamped_idx, target_deg, raw_pos)


class AngleReq(BaseModel):
    angle_deg: float = Field(..., ge=-103.0, le=103.0)


class StepIndexReq(BaseModel):
    step_index: int = Field(..., ge=MIN_STEP_IDX, le=MAX_STEP_IDX)


class StepDeltaReq(BaseModel):
    delta_steps: int = Field(..., ge=-20, le=20)


class StepSizeReq(BaseModel):
    step_size_deg: float = Field(..., gt=0.1, le=20.0)


class PwmReq(BaseModel):
    value: int = Field(..., ge=0, le=180)


class JogReq(BaseModel):
    value: int = Field(..., ge=0, le=180)
    duration_ms: int = Field(300, ge=50, le=5000)


@app.on_event("startup")
def on_startup():
    try:
        res = refresh_kpower_status()
        if res.get("kpower_actual_deg") is not None:
            idx = round(float(res["kpower_actual_deg"]) / float(state["step_size_deg"]))
            idx = max(MIN_STEP_IDX, min(MAX_STEP_IDX, idx))
            state["step_index"] = idx
            state["kpower_target_deg"] = round(idx * float(state["step_size_deg"]), 4)
    except Exception:
        pass


@app.get("/api/status")
def api_status():
    try:
        return refresh_kpower_status()
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.post("/api/kpower/step_index")
def api_kpower_step_index(req: StepIndexReq):
    try:
        return move_to_step_index(req.step_index)
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.post("/api/kpower/step_delta")
def api_kpower_step_delta(req: StepDeltaReq):
    try:
        return move_to_step_index(int(state["step_index"]) + int(req.delta_steps))
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.post("/api/kpower/clear_history")
def api_kpower_clear_history():
    state["step_history"] = []
    recompute_metrics()
    return {**state, "port": serial_port_name}


@app.post("/api/kpower/step_size")
def api_kpower_step_size(req: StepSizeReq):
    state["step_size_deg"] = round(float(req.step_size_deg), 4)
    state["kpower_target_deg"] = round(int(state["step_index"]) * state["step_size_deg"], 4)
    return {**state, "port": serial_port_name}


@app.post("/api/kpower/move")
def api_kpower_move(req: AngleReq):
    try:
        target = max(-103.0, min(103.0, float(req.angle_deg)))
        state["kpower_target_deg"] = round(target, 4)
        idx = max(MIN_STEP_IDX, min(MAX_STEP_IDX, round(target / float(state["step_size_deg"]))))
        state["step_index"] = idx
        raw_pos = deg_to_raw(state["kpower_target_deg"])
        send_serial_cmd(f"move 1 {raw_pos}", wait_s=2.2)
        return record_step(idx, state["kpower_target_deg"], raw_pos)
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.post("/api/kpower/release")
def api_kpower_release():
    try:
        send_serial_cmd("release 1", wait_s=0.45)
        return refresh_kpower_status()
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.post("/api/pwm")
def api_pwm(req: PwmReq):
    try:
        val = max(0, min(180, int(req.value)))
        state["pwm_value"] = val
        send_serial_cmd(f"pwm {val}", wait_s=0.3)
        return {**state, "port": serial_port_name}
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.post("/api/pwm/jog")
def api_pwm_jog(req: JogReq):
    try:
        val = max(0, min(180, int(req.value)))
        state["pwm_value"] = val
        send_serial_cmd(f"pwm {val}", wait_s=0.25)
        time.sleep(req.duration_ms / 1000.0)
        state["pwm_value"] = 90
        send_serial_cmd("pwm 90", wait_s=0.25)
        return {**state, "port": serial_port_name}
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))


HTML_PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Wirex Dual Servo Control</title>
  <style>
    :root { color-scheme: dark; --bg: #0f172a; --card: #1e293b; --border: #334155; --text: #f1f5f9; --muted: #94a3b8; --blue: #3b82f6; --green: #22c55e; --red: #ef4444; --amber: #f59e0b; }
    * { box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    body { margin: 0; padding: 20px; background: var(--bg); color: var(--text); }
    .wrap { max-width: 1120px; margin: 0 auto; }
    h1 { margin: 0 0 6px; font-size: 1.55rem; }
    .sub { color: var(--muted); font-size: 0.9rem; margin-bottom: 18px; }
    .grid { display: grid; grid-template-columns: 1.35fr 1fr; gap: 18px; }
    @media (max-width: 860px) { .grid { grid-template-columns: 1fr; } }
    .card { background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 18px; }
    .head { display: flex; justify-content: space-between; align-items: start; gap: 8px; margin-bottom: 12px; }
    .head h2 { margin: 0; font-size: 1.15rem; }
    .badge { font-size: 0.75rem; background: #0f172a; border: 1px solid var(--border); padding: 4px 8px; border-radius: 999px; color: #cbd5e1; white-space: nowrap; }
    .readout { font-size: 1.9rem; font-weight: 700; margin: 6px 0; font-variant-numeric: tabular-nums; }
    .meta { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 12px; font-size: 0.82rem; color: var(--muted); }
    .meta div { background: #0f172a; padding: 6px 8px; border-radius: 8px; border: 1px solid var(--border); }
    .meta b { color: var(--text); display: block; font-size: 0.95rem; }
    .metrics { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-bottom: 12px; font-size: 0.8rem; color: var(--muted); }
    .metrics div { background: #020617; padding: 8px 10px; border-radius: 8px; border: 1px solid var(--border); }
    .metrics b { color: #fbbf24; display: block; font-size: 1.05rem; margin-top: 2px; }
    .row { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 10px; align-items: center; }
    button { border: 1px solid var(--border); background: #0f172a; color: var(--text); padding: 8px 11px; border-radius: 8px; cursor: pointer; font-weight: 600; font-size: 0.86rem; }
    button:hover { border-color: #64748b; }
    button:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-pos { background: #14532d; border-color: #16a34a; }
    .btn-neg { background: #7f1d1d; border-color: #dc2626; }
    .btn-primary { background: #1d4ed8; border-color: #3b82f6; }
    .btn-step { background: #78350f; border-color: var(--amber); font-size: 0.95rem; padding: 10px 14px; }
    .step-grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 6px; margin: 10px 0 12px; }
    @media (max-width: 600px) { .step-grid { grid-template-columns: repeat(4, 1fr); } }
    .groove-btn { padding: 7px 4px; font-size: 0.76rem; line-height: 1.25; text-align: center; }
    .groove-btn.active { background: #1d4ed8; border-color: #60a5fa; box-shadow: 0 0 0 1px #60a5fa; }
    input[type=number] { background: #0f172a; color: var(--text); border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px; width: 105px; font-size: 0.92rem; }
    .table-wrap { max-height: 240px; overflow-y: auto; border: 1px solid var(--border); border-radius: 10px; background: #020617; margin-top: 10px; }
    table { width: 100%; border-collapse: collapse; font-size: 0.8rem; font-variant-numeric: tabular-nums; }
    th, td { padding: 6px 8px; border-bottom: 1px solid #1e293b; text-align: left; }
    th { position: sticky; top: 0; background: #0f172a; color: var(--muted); }
    .log { margin-top: 14px; background: #020617; border: 1px solid var(--border); border-radius: 10px; padding: 10px 12px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.8rem; color: #cbd5e1; overflow-x: auto; }
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Wirex Dual Servo Control</h1>
    <div class="sub" id="conn">Connecting to FastAPI...</div>

    <div class="grid">
      <!-- KPOWER Serial Servo -->
      <div class="card">
        <div class="head">
          <div>
            <h2>KPOWER Serial Servo (ID 1) — Absolute Step Grid</h2>
            <small style="color:var(--muted)">20 fixed steps (−54° to +54° at 5.4°/step) — live error tracking</small>
          </div>
          <span class="badge">GPIO 4 RX / GPIO 5 TX</span>
        </div>

        <div class="readout" id="kp-angle">Step 0 · 0.0°</div>
        <div class="meta">
          <div>Expected Target<b id="kp-target">0.0°</b></div>
          <div>Actual Feedback<b id="kp-pos">--</b></div>
          <div>Load / V / °C<b id="kp-health">--</b></div>
        </div>

        <div class="row">
          <button class="btn-step" onclick="stepDelta(-1)">◀ Prev Step (−5.4°)</button>
          <button class="btn-primary" onclick="goStep(0)">0° Home (Step 0)</button>
          <button class="btn-step" onclick="stepDelta(1)">Next Step (+5.4°) ▶</button>
        </div>

        <div class="step-grid" id="step-grid"></div>

        <div class="row">
          <input type="number" id="kp-input" step="0.1" min="-103" max="103" value="0" />
          <button class="btn-primary" onclick="moveKPowerInput()">Move Custom Angle</button>
          <button onclick="refreshStatus()">Refresh Feedback</button>
          <button onclick="releaseKPower()">Release Torque</button>
        </div>
      </div>

      <!-- MG996R 360 PWM Servo -->
      <div class="card">
        <div class="head">
          <div>
            <h2>MG996R (GPIO 6 — 0° to 360° / 45° Steps)</h2>
            <small style="color:var(--muted)">Maps 0°–360° across full 500–2500 µs PWM (45° per step)</small>
          </div>
          <span class="badge">GPIO 6 PWM</span>
        </div>

        <div class="readout" id="pwm-val">180° (1500 µs)</div>

        <div class="row">
          <button onclick="setDeg360(0)">0°</button>
          <button onclick="setDeg360(45)">45°</button>
          <button onclick="setDeg360(90)">90°</button>
          <button onclick="setDeg360(135)">135°</button>
          <button class="btn-primary" onclick="setDeg360(180)">180°</button>
          <button onclick="setDeg360(225)">225°</button>
          <button onclick="setDeg360(270)">270°</button>
          <button onclick="setDeg360(315)">315°</button>
          <button onclick="setDeg360(360)">360°</button>
        </div>

        <div class="row">
          <input type="number" id="deg360-input" min="0" max="360" step="1" value="180" />
          <button class="btn-primary" onclick="setDeg360Input()">Move 0°–360°</button>
          <button onclick="setDeg360(180)">■ Center / Stop (1500 µs)</button>
        </div>

        <div class="row">
          <button class="btn-neg" onclick="jogPwm(0, 800)">◀ Rev 0.8s</button>
          <button class="btn-pos" onclick="jogPwm(180, 800)">Fwd 0.8s ▶</button>
          <input type="number" id="jog-ms" min="50" max="5000" step="50" value="1000" />
          <button class="btn-neg" onclick="jogCustom(0)">◀ Rev (ms)</button>
          <button class="btn-pos" onclick="jogCustom(180)">Fwd (ms) ▶</button>
        </div>
      </div>
    </div>

    <!-- Live Deviation & Correction Metrics -->
    <div class="card" style="margin-top: 18px;">
      <div class="head">
        <div>
          <h2>Live Step Error &amp; Average Correction</h2>
          <small style="color:var(--muted)">Deviation = Expected Angle − Actual Feedback Angle</small>
        </div>
        <button onclick="clearHistory()">Clear Log</button>
      </div>

      <div class="metrics">
        <div>Recorded Moves<b id="m-count">0</b></div>
        <div>Avg Correction (Exp − Act)<b id="m-avg-err">0.00°</b></div>
        <div>Avg Abs Deviation<b id="m-avg-abs">0.00°</b></div>
        <div>Max Deviation<b id="m-max-abs">0.00°</b></div>
      </div>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>Step</th>
              <th>Expected</th>
              <th>Actual</th>
              <th>Deviation (Exp − Act)</th>
              <th>Raw (Goal / Pos)</th>
            </tr>
          </thead>
          <tbody id="hist-body">
            <tr><td colspan="6" style="color:var(--muted)">Actuate any step above to record live error &amp; average correction...</td></tr>
          </tbody>
        </table>
      </div>
    </div>

    <div class="log" id="log">Waiting for commands...</div>
  </div>

  <script>
    function renderGrid(activeIdx, stepSize) {
      const grid = document.getElementById('step-grid');
      grid.innerHTML = '';
      for (let i = -10; i <= 10; i++) {
        const deg = (i * stepSize).toFixed(1);
        const btn = document.createElement('button');
        btn.className = 'groove-btn' + (i === activeIdx ? ' active' : '');
        btn.innerHTML = `<b>#${i >= 0 ? '+' + i : i}</b><br>${deg}°`;
        btn.onclick = () => goStep(i);
        grid.appendChild(btn);
      }
    }

    function render(data) {
      const stepSize = Number(data.step_size_deg ?? 5.4);
      const idx = Number(data.step_index ?? 0);
      const actual = data.kpower_actual_deg !== null ? `${data.kpower_actual_deg.toFixed(1)}°` : '--°';
      document.getElementById('conn').textContent = `Connected on ${data.port || 'ESP32-C3'} | Step Size: ${stepSize}° | Torque: ${data.kpower_torque || '--'}`;
      document.getElementById('kp-angle').textContent = `Step ${idx >= 0 ? '+' + idx : idx} · ${actual}`;
      document.getElementById('kp-target').textContent = `${Number(data.kpower_target_deg ?? 0).toFixed(2)}°`;
      document.getElementById('kp-pos').textContent = data.kpower_pos !== null ? `${actual} (pos ${data.kpower_pos})` : '--';
      document.getElementById('kp-health').textContent = data.kpower_voltage !== null ? `${data.kpower_load} / ${data.kpower_voltage}V / ${data.kpower_temp_c}°C` : '--';

      renderGrid(idx, stepSize);

      const m = data.metrics || {};
      document.getElementById('m-count').textContent = m.count ?? 0;
      const avgSign = Number(m.avg_signed_error_deg ?? 0);
      document.getElementById('m-avg-err').textContent = `${avgSign >= 0 ? '+' : ''}${avgSign.toFixed(3)}°`;
      document.getElementById('m-avg-abs').textContent = `${Number(m.avg_abs_error_deg ?? 0).toFixed(3)}°`;
      document.getElementById('m-max-abs').textContent = `${Number(m.max_abs_error_deg ?? 0).toFixed(3)}°`;

      const hist = data.step_history || [];
      const tbody = document.getElementById('hist-body');
      if (hist.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" style="color:var(--muted)">Actuate any step above to record live error &amp; average correction...</td></tr>';
      } else {
        tbody.innerHTML = hist.slice().reverse().map(h => {
          const sign = h.error_deg >= 0 ? '+' : '';
          return `<tr>
            <td>${h.seq}</td>
            <td>#${h.step_index >= 0 ? '+' + h.step_index : h.step_index}</td>
            <td>${h.expected_deg.toFixed(2)}°</td>
            <td>${h.actual_deg.toFixed(1)}°</td>
            <td><b>${sign}${h.error_deg.toFixed(2)}°</b></td>
            <td>${h.raw_goal} / ${h.raw_pos}</td>
          </tr>`;
        }).join('');
      }

      const pv = Number(data.pwm_value ?? 90);
      const deg360 = Math.round(pv * 2);
      const pulseUs = Math.round(500 + (pv * 2000) / 180);
      document.getElementById('pwm-val').textContent = `${deg360}° (${pulseUs} µs)`;
      document.getElementById('log').textContent = data.last_log || 'Ready';
    }

    async function callApi(path, method = 'GET', body = null) {
      const opts = { method, headers: { 'Content-Type': 'application/json' } };
      if (body) opts.body = JSON.stringify(body);
      const res = await fetch(path, opts);
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'API error');
      render(data);
    }

    function refreshStatus() { callApi('/api/status').catch(e => alert(e.message)); }
    function goStep(idx) { callApi('/api/kpower/step_index', 'POST', { step_index: idx }).catch(e => alert(e.message)); }
    function stepDelta(delta) { callApi('/api/kpower/step_delta', 'POST', { delta_steps: delta }).catch(e => alert(e.message)); }
    function clearHistory() { callApi('/api/kpower/clear_history', 'POST').catch(e => alert(e.message)); }
    function moveKPowerInput() { callApi('/api/kpower/move', 'POST', { angle_deg: Number(document.getElementById('kp-input').value) }).catch(e => alert(e.message)); }
    function releaseKPower() { callApi('/api/kpower/release', 'POST').catch(e => alert(e.message)); }
    function setPwm(val) { callApi('/api/pwm', 'POST', { value: val }).catch(e => alert(e.message)); }
    function setDeg360(deg) {
      const clamped = Math.max(0, Math.min(360, Number(deg)));
      setPwm(Math.round(clamped / 2));
    }
    function setDeg360Input() { setDeg360(Number(document.getElementById('deg360-input').value)); }
    function jogPwm(val, ms) { callApi('/api/pwm/jog', 'POST', { value: val, duration_ms: ms }).catch(e => alert(e.message)); }
    function jogCustom(val) { jogPwm(val, Number(document.getElementById('jog-ms').value || 1000)); }

    refreshStatus();
  </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def index():
    return HTML_PAGE


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8002)
