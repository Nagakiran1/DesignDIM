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
DEFAULT_BASE_DEG = 1.0
DEFAULT_STEP_DEG = 6.0
MIN_STEP_IDX = -10
MAX_STEP_IDX = 10

app = FastAPI(title="Wirex Dual Servo Control (KPOWER + MG996R)")

serial_lock = threading.Lock()
ser: Optional[serial.Serial] = None
serial_port_name: Optional[str] = None

state = {
    "base_deg": DEFAULT_BASE_DEG,
    "step_size_deg": DEFAULT_STEP_DEG,
    "step_index": 0,
    "groove_number": 11,
    "kpower_target_deg": DEFAULT_BASE_DEG,
    "kpower_actual_deg": None,
    "kpower_pos": None,
    "kpower_goal": None,
    "kpower_load": None,
    "kpower_voltage": None,
    "kpower_temp_c": None,
    "kpower_torque": None,
    "pwm_value": 0,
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


def record_step(step_idx: int, expected_deg: float, raw_goal: int, pushed: bool = False) -> dict:
    res = refresh_kpower_status()
    actual_deg = res.get("kpower_actual_deg")
    actual_pos = res.get("kpower_pos")
    if actual_deg is not None:
        err = round(float(expected_deg) - float(actual_deg), 4)
        entry = {
            "seq": len(state["step_history"]) + 1,
            "groove": step_idx + 11,
            "step_index": step_idx,
            "expected_deg": round(float(expected_deg), 4),
            "actual_deg": round(float(actual_deg), 4),
            "error_deg": err,
            "abs_error_deg": round(abs(err), 4),
            "raw_goal": raw_goal,
            "raw_pos": actual_pos,
            "pushed": pushed,
        }
        state["step_history"].append(entry)
        recompute_metrics()
    return {**state, "port": serial_port_name}


def deg_to_raw(deg: float) -> int:
    raw = round(POS_MID + deg / DEG_PER_UNIT)
    return max(100, min(1279, raw))


def run_push_rack_cycle(hold_sec: float = 2.0) -> None:
    # Push Servo 2 (MG996R on GPIO 6) to max 180 deg, wait hold_sec, pull back to 0 deg
    state["pwm_value"] = 180
    send_serial_cmd("pwm 180", wait_s=0.25)
    time.sleep(hold_sec)
    state["pwm_value"] = 0
    send_serial_cmd("pwm 0", wait_s=0.25)


def move_to_step_index(idx: int, auto_push: bool = False, hold_sec: float = 2.0) -> dict:
    clamped_idx = max(MIN_STEP_IDX, min(MAX_STEP_IDX, int(idx)))
    target_deg = round(float(state["base_deg"]) + clamped_idx * float(state["step_size_deg"]), 4)
    state["step_index"] = clamped_idx
    state["groove_number"] = clamped_idx + 11
    state["kpower_target_deg"] = target_deg
    raw_pos = deg_to_raw(target_deg)
    send_serial_cmd(f"move 1 {raw_pos}", wait_s=2.0)
    if auto_push:
        run_push_rack_cycle(hold_sec=hold_sec)
    return record_step(clamped_idx, target_deg, raw_pos, pushed=auto_push)


class AngleReq(BaseModel):
    angle_deg: float = Field(..., ge=-103.0, le=103.0)


class StepIndexReq(BaseModel):
    step_index: int = Field(..., ge=MIN_STEP_IDX, le=MAX_STEP_IDX)
    auto_push: bool = False
    hold_sec: float = Field(2.0, ge=0.2, le=10.0)


class GrooveCycleReq(BaseModel):
    groove_number: int = Field(..., ge=1, le=21)
    auto_push: bool = True
    hold_sec: float = Field(2.0, ge=0.2, le=10.0)


class StepDeltaReq(BaseModel):
    delta_steps: int = Field(..., ge=-20, le=20)
    auto_push: bool = False
    hold_sec: float = Field(2.0, ge=0.2, le=10.0)


class StepConfigReq(BaseModel):
    base_deg: float = Field(..., ge=-50.0, le=50.0)
    step_size_deg: float = Field(..., gt=0.1, le=20.0)


class StepSizeReq(BaseModel):
    step_size_deg: float = Field(..., gt=0.1, le=20.0)


class PwmReq(BaseModel):
    value: int = Field(..., ge=0, le=180)


class PushCycleReq(BaseModel):
    hold_sec: float = Field(2.0, ge=0.2, le=10.0)


@app.on_event("startup")
def on_startup():
    try:
        res = refresh_kpower_status()
        if res.get("kpower_actual_deg") is not None:
            idx = round((float(res["kpower_actual_deg"]) - float(state["base_deg"])) / float(state["step_size_deg"]))
            idx = max(MIN_STEP_IDX, min(MAX_STEP_IDX, idx))
            state["step_index"] = idx
            state["groove_number"] = idx + 11
            state["kpower_target_deg"] = round(float(state["base_deg"]) + idx * float(state["step_size_deg"]), 4)
    except Exception:
        pass


@app.get("/api/status")
def api_status():
    try:
        return refresh_kpower_status()
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.get("/api/switches")
def api_switches():
    switches = []
    for g in range(1, 22):
        idx = g - 11
        deg = round(float(state["base_deg"]) + idx * float(state["step_size_deg"]), 4)
        switches.append({
            "switch_id": g,
            "name": f"Groove {g}",
            "angle_deg": deg,
            "raw_pos": deg_to_raw(deg),
            "active": state["groove_number"] == g,
        })
    return {"base_deg": state["base_deg"], "alpha_deg": state["step_size_deg"], "switches": switches}


@app.post("/api/switch/{switch_id}")
def api_trigger_switch(switch_id: int, auto_push: bool = True, hold_sec: float = 2.0):
    if switch_id < 1 or switch_id > 21:
        raise HTTPException(status_code=400, detail="switch_id must be between 1 and 21")
    try:
        return move_to_step_index(switch_id - 11, auto_push=auto_push, hold_sec=hold_sec)
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.post("/api/kpower/groove_cycle")
def api_kpower_groove_cycle(req: GrooveCycleReq):
    try:
        idx = int(req.groove_number) - 11
        return move_to_step_index(idx, auto_push=req.auto_push, hold_sec=req.hold_sec)
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.post("/api/kpower/step_index")
def api_kpower_step_index(req: StepIndexReq):
    try:
        return move_to_step_index(req.step_index, auto_push=req.auto_push, hold_sec=req.hold_sec)
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.post("/api/kpower/step_delta")
def api_kpower_step_delta(req: StepDeltaReq):
    try:
        return move_to_step_index(
            int(state["step_index"]) + int(req.delta_steps),
            auto_push=req.auto_push,
            hold_sec=req.hold_sec,
        )
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.post("/api/kpower/clear_history")
def api_kpower_clear_history():
    state["step_history"] = []
    recompute_metrics()
    return {**state, "port": serial_port_name}


@app.post("/api/kpower/step_config")
def api_kpower_step_config(req: StepConfigReq):
    state["base_deg"] = round(float(req.base_deg), 4)
    state["step_size_deg"] = round(float(req.step_size_deg), 4)
    state["kpower_target_deg"] = round(state["base_deg"] + int(state["step_index"]) * state["step_size_deg"], 4)
    return {**state, "port": serial_port_name}


@app.post("/api/kpower/step_size")
def api_kpower_step_size(req: StepSizeReq):
    state["step_size_deg"] = round(float(req.step_size_deg), 4)
    state["kpower_target_deg"] = round(float(state["base_deg"]) + int(state["step_index"]) * state["step_size_deg"], 4)
    return {**state, "port": serial_port_name}


@app.post("/api/kpower/move")
def api_kpower_move(req: AngleReq):
    try:
        target = max(-103.0, min(103.0, float(req.angle_deg)))
        state["kpower_target_deg"] = round(target, 4)
        idx = max(MIN_STEP_IDX, min(MAX_STEP_IDX, round((target - float(state["base_deg"])) / float(state["step_size_deg"]))))
        state["step_index"] = idx
        state["groove_number"] = idx + 11
        raw_pos = deg_to_raw(state["kpower_target_deg"])
        send_serial_cmd(f"move 1 {raw_pos}", wait_s=2.2)
        return record_step(idx, state["kpower_target_deg"], raw_pos, pushed=False)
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


@app.post("/api/pwm/push_cycle")
def api_pwm_push_cycle(req: PushCycleReq):
    try:
        run_push_rack_cycle(hold_sec=req.hold_sec)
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
    .wrap { max-width: 1140px; margin: 0 auto; }
    h1 { margin: 0 0 6px; font-size: 1.55rem; }
    .sub { color: var(--muted); font-size: 0.9rem; margin-bottom: 18px; }
    .grid { display: grid; grid-template-columns: 1.4fr 1fr; gap: 18px; }
    @media (max-width: 900px) { .grid { grid-template-columns: 1fr; } }
    .card { background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 18px; }
    .head { display: flex; justify-content: space-between; align-items: start; gap: 8px; margin-bottom: 12px; }
    .head h2 { margin: 0; font-size: 1.12rem; }
    .badge { font-size: 0.75rem; background: #0f172a; border: 1px solid var(--border); padding: 4px 8px; border-radius: 999px; color: #cbd5e1; white-space: nowrap; }
    .readout { font-size: 1.85rem; font-weight: 700; margin: 6px 0; font-variant-numeric: tabular-nums; }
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
    .btn-step { background: #78350f; border-color: var(--amber); font-size: 0.92rem; padding: 10px 13px; }
    .step-grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 6px; margin: 10px 0 12px; }
    @media (max-width: 600px) { .step-grid { grid-template-columns: repeat(4, 1fr); } }
    .groove-btn { padding: 8px 4px; font-size: 0.78rem; line-height: 1.25; text-align: center; }
    .groove-btn.active { background: #1d4ed8; border-color: #60a5fa; box-shadow: 0 0 0 1px #60a5fa; }
    input[type=number] { background: #0f172a; color: var(--text); border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px; width: 96px; font-size: 0.92rem; }
    .banner { background: #0f172a; border: 1px solid #334155; border-radius: 8px; padding: 8px 10px; font-size: 0.83rem; color: #93c5fd; margin-bottom: 10px; }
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
      <!-- Servo 1: KPOWER Serial Servo -->
      <div class="card">
        <div class="head">
          <div>
            <h2>Servo 1 — Rotating Groove Selector (KPOWER ID 1)</h2>
            <small id="kp-formula" style="color:var(--muted)">Formula: 1° + (Groove − 11) × 6° (21 Grooves)</small>
          </div>
          <span class="badge">GPIO 4 RX / GPIO 5 TX</span>
        </div>

        <div class="readout" id="kp-angle">Groove 11 · 1.0°</div>
        <div class="meta">
          <div>Expected Target<b id="kp-target">1.000°</b></div>
          <div>Actual Feedback<b id="kp-pos">--</b></div>
          <div>Load / V / °C<b id="kp-health">--</b></div>
        </div>

        <div class="row" style="background:#0f172a;padding:8px 10px;border-radius:10px;border:1px solid var(--border);">
          <label style="font-size:0.82rem;color:var(--muted)">Base (°):</label>
          <input type="number" id="base-input" step="0.1" min="-50" max="50" value="1" oninput="previewStepConfig()" onchange="applyStepConfig()" style="width:76px" />
          <label style="font-size:0.82rem;color:var(--muted)">Alpha (α °):</label>
          <input type="number" id="alpha-input" step="0.001" min="0.1" max="20" value="6" oninput="previewStepConfig()" onchange="applyStepConfig()" style="width:82px" />
          <button onclick="setAlphaPreset(5.4)">5.4°</button>
          <button onclick="setAlphaPreset(5.6)">5.6°</button>
          <button onclick="setAlphaPreset(5.9)">5.9°</button>
          <button onclick="setAlphaPreset(6)">6° (Frozen)</button>
          <button class="btn-primary" onclick="applyStepConfig()">Apply</button>
        </div>

        <div class="row" style="background:#0f172a;padding:8px 10px;border-radius:10px;border:1px solid var(--border);">
          <label style="display:flex;align-items:center;gap:6px;font-size:0.85rem;cursor:pointer;">
            <input type="checkbox" id="auto-push" checked />
            Auto-actuate Servo 2 Push Rack (0° → 180° → wait 2s → 0°) on groove click
          </label>
        </div>

        <div class="banner" id="cycle-status" style="display:none;"></div>

        <div class="row">
          <button class="btn-step" id="btn-prev" onclick="stepDelta(-1)">◀ Prev Groove (−6°)</button>
          <button class="btn-primary" id="btn-home" onclick="goGroove(11)">Groove 11 · Base 1°</button>
          <button class="btn-step" id="btn-next" onclick="stepDelta(1)">Next Groove (+6°) ▶</button>
        </div>

        <div class="step-grid" id="step-grid"></div>

        <div class="row">
          <input type="number" id="kp-input" step="0.1" min="-103" max="103" value="1" />
          <button class="btn-primary" onclick="moveKPowerInput()">Move Custom Angle</button>
          <button onclick="refreshStatus()">Refresh Feedback</button>
          <button onclick="releaseKPower()">Release Torque</button>
        </div>
      </div>

      <!-- Servo 2: MG996R Push Rack -->
      <div class="card">
        <div class="head">
          <div>
            <h2>Servo 2 — Push Rack Actuator (MG996R 180°)</h2>
            <small style="color:var(--muted)">0° = Retracted Home · 180° = Max Push (50 Hz PWM)</small>
          </div>
          <span class="badge">GPIO 6 PWM</span>
        </div>

        <div class="readout" id="pwm-val">0° (Retracted)</div>

        <div class="row">
          <button class="btn-pos" onclick="runPushCycle()" style="width:100%;padding:12px;font-size:0.95rem;">
            ▶ Run Push Rack Cycle (0° → 180° → Wait 2s → 0°)
          </button>
        </div>

        <div class="row">
          <button class="btn-neg" onclick="setPwm(0)">0° (Pull Back / Home)</button>
          <button onclick="setPwm(90)">90° (Mid)</button>
          <button class="btn-pos" onclick="setPwm(180)">180° (Max Push)</button>
        </div>

        <div class="row">
          <input type="number" id="pwm-input" min="0" max="180" value="0" />
          <button class="btn-primary" onclick="setPwmInput()">Set Servo 2 Angle (0°–180°)</button>
        </div>

        <div style="margin-top:14px;padding:10px;border-radius:10px;background:#0f172a;border:1px solid var(--border);font-size:0.82rem;color:var(--muted);line-height:1.45;">
          <b style="color:var(--text);display:block;margin-bottom:4px;">2-Servo Sequence Info:</b>
          • <b>Servo 1 (KPOWER ID 1, GPIO 4/5):</b> Closed-loop UART bus servo with live encoder feedback (`0x24`). Positions Groove <b>1–21</b>.<br>
          • <b>Servo 2 (MG996R, GPIO 6):</b> 180° PWM push-rack actuator. Pushes to <b>180°</b>, holds <b>2.0 s</b>, and retracts to <b>0°</b>.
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
              <th>Groove</th>
              <th>Expected</th>
              <th>Actual</th>
              <th>Deviation (Exp − Act)</th>
              <th>Raw (Goal / Pos)</th>
              <th>Push Rack</th>
            </tr>
          </thead>
          <tbody id="hist-body">
            <tr><td colspan="7" style="color:var(--muted)">Click any Groove (1–21) above to rotate and actuate the push rack...</td></tr>
          </tbody>
        </table>
      </div>
    </div>

    <div class="log" id="log">Waiting for commands...</div>
  </div>

  <script>
    let currentGroove = 11;
    let busy = false;

    function updateDirectionLabels(baseDeg, stepSize) {
      document.getElementById('kp-formula').textContent = `Formula: ${baseDeg}° + (Groove − 11) × ${stepSize}° (21 Grooves: 1 to 21)`;
      document.getElementById('btn-prev').textContent = `◀ Prev Groove (−${stepSize}°)`;
      document.getElementById('btn-home').textContent = `Groove 11 · Base ${baseDeg}°`;
      document.getElementById('btn-next').textContent = `Next Groove (+${stepSize}°) ▶`;
    }

    function renderGrid(activeGroove, baseDeg, stepSize) {
      const grid = document.getElementById('step-grid');
      grid.innerHTML = '';
      for (let g = 1; g <= 21; g++) {
        const idx = g - 11;
        const deg = (baseDeg + idx * stepSize).toFixed(2);
        const btn = document.createElement('button');
        btn.className = 'groove-btn' + (g === activeGroove ? ' active' : '');
        btn.disabled = busy;
        btn.innerHTML = `<b>#${g}</b><br>${deg}°`;
        btn.onclick = () => goGroove(g);
        grid.appendChild(btn);
      }
    }

    function setBusy(isBusy, msg = '') {
      busy = isBusy;
      const banner = document.getElementById('cycle-status');
      if (isBusy && msg) {
        banner.style.display = 'block';
        banner.textContent = msg;
      } else {
        banner.style.display = 'none';
      }
      document.querySelectorAll('button').forEach(b => { b.disabled = isBusy; });
    }

    function previewStepConfig() {
      const b = Number(document.getElementById('base-input').value);
      const a = Number(document.getElementById('alpha-input').value);
      if (!isNaN(b) && !isNaN(a) && a > 0) {
        updateDirectionLabels(b, a);
        renderGrid(currentGroove, b, a);
      }
    }

    function applyStepConfig() {
      const b = Number(document.getElementById('base-input').value);
      const a = Number(document.getElementById('alpha-input').value);
      if (!isNaN(b) && !isNaN(a) && a > 0) {
        callApi('/api/kpower/step_config', 'POST', { base_deg: b, step_size_deg: a }).catch(e => alert(e.message));
      }
    }

    function setAlphaPreset(val) {
      document.getElementById('alpha-input').value = val;
      previewStepConfig();
      applyStepConfig();
    }

    function render(data) {
      const baseDeg = Number(data.base_deg ?? 1.0);
      const stepSize = Number(data.step_size_deg ?? 6.0);
      const idx = Number(data.step_index ?? 0);
      const groove = Number(data.groove_number ?? (idx + 11));
      currentGroove = groove;

      const baseEl = document.getElementById('base-input');
      const alphaEl = document.getElementById('alpha-input');
      if (document.activeElement !== baseEl) baseEl.value = baseDeg;
      if (document.activeElement !== alphaEl) alphaEl.value = stepSize;

      const actual = data.kpower_actual_deg !== null ? `${data.kpower_actual_deg.toFixed(1)}°` : '--°';
      document.getElementById('conn').textContent = `Connected on ${data.port || 'ESP32-C3'} | Base: ${baseDeg}° | α = ${stepSize}° | Torque: ${data.kpower_torque || '--'}`;
      document.getElementById('kp-angle').textContent = `Groove ${groove} · ${actual}`;
      document.getElementById('kp-target').textContent = `${Number(data.kpower_target_deg ?? baseDeg).toFixed(3)}°`;
      document.getElementById('kp-pos').textContent = data.kpower_pos !== null ? `${actual} (pos ${data.kpower_pos})` : '--';
      document.getElementById('kp-health').textContent = data.kpower_voltage !== null ? `${data.kpower_load} / ${data.kpower_voltage}V / ${data.kpower_temp_c}°C` : '--';

      updateDirectionLabels(baseDeg, stepSize);
      renderGrid(groove, baseDeg, stepSize);

      const m = data.metrics || {};
      document.getElementById('m-count').textContent = m.count ?? 0;
      const avgSign = Number(m.avg_signed_error_deg ?? 0);
      document.getElementById('m-avg-err').textContent = `${avgSign >= 0 ? '+' : ''}${avgSign.toFixed(3)}°`;
      document.getElementById('m-avg-abs').textContent = `${Number(m.avg_abs_error_deg ?? 0).toFixed(3)}°`;
      document.getElementById('m-max-abs').textContent = `${Number(m.max_abs_error_deg ?? 0).toFixed(3)}°`;

      const hist = data.step_history || [];
      const tbody = document.getElementById('hist-body');
      if (hist.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" style="color:var(--muted)">Click any Groove (1–21) above to rotate and actuate the push rack...</td></tr>';
      } else {
        tbody.innerHTML = hist.slice().reverse().map(h => {
          const sign = h.error_deg >= 0 ? '+' : '';
          return `<tr>
            <td>${h.seq}</td>
            <td><b>#${h.groove ?? (h.step_index + 11)}</b></td>
            <td>${h.expected_deg.toFixed(2)}°</td>
            <td>${h.actual_deg.toFixed(1)}°</td>
            <td><b>${sign}${h.error_deg.toFixed(2)}°</b></td>
            <td>${h.raw_goal} / ${h.raw_pos}</td>
            <td>${h.pushed ? '0°→180° (2s)→0°' : 'Rotate only'}</td>
          </tr>`;
        }).join('');
      }

      const pv = Number(data.pwm_value ?? 0);
      document.getElementById('pwm-val').textContent = pv === 0 ? '0° (Retracted)' : (pv === 180 ? '180° (Max Push)' : `${pv}°`);
      document.getElementById('log').textContent = data.last_log || 'Ready';
    }

    async function callApi(path, method = 'GET', body = null, busyMsg = '') {
      if (busyMsg) setBusy(true, busyMsg);
      try {
        const opts = { method, headers: { 'Content-Type': 'application/json' } };
        if (body) opts.body = JSON.stringify(body);
        const res = await fetch(path, opts);
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || 'API error');
        render(data);
      } finally {
        if (busyMsg) setBusy(false);
      }
    }

    function refreshStatus() { callApi('/api/status').catch(e => alert(e.message)); }
    function goGroove(grooveNum) {
      const autoPush = document.getElementById('auto-push').checked;
      const msg = autoPush
        ? `Rotating Servo 1 to Groove #${grooveNum} → Pushing Servo 2 to 180° (2s) → Pulling back to 0°...`
        : `Rotating Servo 1 to Groove #${grooveNum}...`;
      callApi('/api/kpower/groove_cycle', 'POST', { groove_number: grooveNum, auto_push: autoPush, hold_sec: 2.0 }, msg).catch(e => alert(e.message));
    }
    function stepDelta(delta) {
      const nextG = Math.max(1, Math.min(21, currentGroove + delta));
      goGroove(nextG);
    }
    function clearHistory() { callApi('/api/kpower/clear_history', 'POST').catch(e => alert(e.message)); }
    function moveKPowerInput() { callApi('/api/kpower/move', 'POST', { angle_deg: Number(document.getElementById('kp-input').value) }).catch(e => alert(e.message)); }
    function releaseKPower() { callApi('/api/kpower/release', 'POST').catch(e => alert(e.message)); }
    function setPwm(val) { callApi('/api/pwm', 'POST', { value: val }).catch(e => alert(e.message)); }
    function setPwmInput() { setPwm(Number(document.getElementById('pwm-input').value)); }
    function runPushCycle() {
      callApi('/api/pwm/push_cycle', 'POST', { hold_sec: 2.0 }, 'Pushing Servo 2 to 180° → Waiting 2s → Pulling back to 0°...').catch(e => alert(e.message));
    }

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
