import { useState, useEffect, useRef } from 'react';
import './App.css';

const DEVICE_ID = 'wirex_servos';
const STEP_DELTAS = [-15, -5, -1, 1, 5, 15];

function ServoCard({ id, title, subtitle, pinLabel, angle, pending, failed, connected, onStep, onSetAngle }) {
  return (
    <div className="card">
      <div className="card-header">
        <div>
          <h2>{title}</h2>
          <small style={{ color: '#9aa5b1' }}>{subtitle}</small>
        </div>
        <span className="pin-badge">{pinLabel}</span>
      </div>

      <div className="angle-readout">{angle}°</div>

      <div className="step-row">
        {STEP_DELTAS.map((delta) => (
          <button
            key={delta}
            className={`btn ${delta < 0 ? 'btn-neg' : 'btn-pos'}`}
            disabled={!connected || pending}
            onClick={() => onStep(id, delta)}
          >
            {delta > 0 ? `+${delta}°` : `${delta}°`}
          </button>
        ))}
      </div>

      <div className="slider-row">
        <span>0°</span>
        <input
          type="range"
          min={0}
          max={180}
          value={angle}
          disabled={!connected || pending}
          onChange={(e) => onSetAngle(id, Number(e.target.value))}
        />
        <span>180°</span>
      </div>

      <div className="preset-row">
        <button className="btn" disabled={!connected || pending} onClick={() => onSetAngle(id, 0)}>
          0° (Min)
        </button>
        <button className="btn" disabled={!connected || pending} onClick={() => onSetAngle(id, 90)}>
          90° (Center)
        </button>
        <button className="btn" disabled={!connected || pending} onClick={() => onSetAngle(id, 180)}>
          180° (Max)
        </button>
      </div>

      {failed && (
        <div className="error-text">
          No confirmation from ESP32-C3 (check Wi-Fi / Mosquitto / FastAPI).
        </div>
      )}
    </div>
  );
}

function ContinuousServoCard({ id, title, subtitle, pinLabel, angle, pending, failed, connected, onSetAngle, onJog }) {
  const speedPct = angle === 90 ? 0 : Math.round((Math.abs(angle - 90) / 90) * 100);
  const directionLabel =
    angle === 90 ? 'STOP (90°)' : angle < 90 ? `REV ${speedPct}% (${angle}°)` : `FWD ${speedPct}% (${angle}°)`;

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <h2>{title}</h2>
          <small style={{ color: '#9aa5b1' }}>{subtitle}</small>
        </div>
        <span className="pin-badge">{pinLabel}</span>
      </div>

      <div className="angle-readout" style={{ fontSize: '2.1rem' }}>
        {directionLabel}
      </div>

      <div className="step-row">
        <button className="btn btn-neg" disabled={!connected || pending} onClick={() => onJog(id, 0, 800)}>
          ◀ Rev 0.8s
        </button>
        <button className="btn btn-neg" disabled={!connected || pending} onClick={() => onJog(id, 0, 300)}>
          ◀ Rev 0.3s
        </button>
        <button className="btn" disabled={!connected} onClick={() => onSetAngle(id, 90, true)}>
          ■ STOP
        </button>
        <button className="btn btn-pos" disabled={!connected || pending} onClick={() => onJog(id, 180, 300)}>
          Fwd 0.3s ▶
        </button>
        <button className="btn btn-pos" disabled={!connected || pending} onClick={() => onJog(id, 180, 800)}>
          Fwd 0.8s ▶
        </button>
      </div>

      <div className="slider-row">
        <span>Rev</span>
        <input
          type="range"
          min={0}
          max={180}
          value={angle}
          disabled={!connected || pending}
          onChange={(e) => onSetAngle(id, Number(e.target.value))}
        />
        <span>Fwd</span>
      </div>

      <div className="preset-row">
        <button className="btn btn-neg" disabled={!connected || pending} onClick={() => onSetAngle(id, 0)}>
          Full Rev
        </button>
        <button className="btn btn-neg" disabled={!connected || pending} onClick={() => onSetAngle(id, 70)}>
          Slow Rev
        </button>
        <button className="btn" disabled={!connected} onClick={() => onSetAngle(id, 90, true)}>
          STOP (90°)
        </button>
        <button className="btn btn-pos" disabled={!connected || pending} onClick={() => onSetAngle(id, 110)}>
          Slow Fwd
        </button>
        <button className="btn btn-pos" disabled={!connected || pending} onClick={() => onSetAngle(id, 180)}>
          Full Fwd
        </button>
      </div>

      {failed && (
        <div className="error-text">
          No confirmation from ESP32-C3 (check Wi-Fi / Mosquitto / FastAPI).
        </div>
      )}
    </div>
  );
}

export default function App() {
  const [angles, setAngles] = useState({ servo_1: 90, servo_2: 90 });
  const [pending, setPending] = useState({ servo_1: false, servo_2: false });
  const [failed, setFailed] = useState({ servo_1: false, servo_2: false });
  const [connected, setConnected] = useState(false);
  const wsRef = useRef(null);

  useEffect(() => {
    let isConnecting = false;

    const connect = () => {
      if (isConnecting) return;
      isConnecting = true;
      const ws = new WebSocket('ws://localhost:8001/ws');

      ws.onopen = () => {
        setConnected(true);
        isConnecting = false;
        wsRef.current = ws;
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.device_id === DEVICE_ID) {
            setAngles({
              servo_1: Number(data.servo_1 ?? 90),
              servo_2: Number(data.servo_2 ?? 90),
            });
            setPending({ servo_1: false, servo_2: false });
            setFailed({ servo_1: false, servo_2: false });
          }
        } catch (err) {
          console.error('Error parsing WS message', err);
        }
      };

      ws.onclose = () => {
        setConnected(false);
        isConnecting = false;
        wsRef.current = null;
        setTimeout(connect, 2000);
      };
    };

    connect();

    return () => {
      if (wsRef.current) {
        wsRef.current.onclose = null;
        wsRef.current.close();
      }
    };
  }, []);

  const sendCommand = (servoKey, payload, force = false) => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN || (!force && pending[servoKey])) {
      return;
    }

    setPending((prev) => ({ ...prev, [servoKey]: true }));
    setFailed((prev) => ({ ...prev, [servoKey]: false }));

    wsRef.current.send(JSON.stringify({ device_id: DEVICE_ID, ...payload }));

    setTimeout(() => {
      setPending((curr) => {
        if (curr[servoKey]) {
          setFailed((f) => ({ ...f, [servoKey]: true }));
          return { ...curr, [servoKey]: false };
        }
        return curr;
      });
    }, 3000);
  };

  const handleStep = (servoKey, delta) => {
    sendCommand(servoKey, { [`${servoKey}_delta`]: delta });
  };

  const handleSetAngle = (servoKey, targetAngle, force = false) => {
    const clamped = Math.max(0, Math.min(180, targetAngle));
    sendCommand(servoKey, { [servoKey]: clamped }, force);
  };

  const handleJog = (servoKey, targetAngle, durationMs) => {
    const clamped = Math.max(0, Math.min(180, targetAngle));
    sendCommand(servoKey, { [servoKey]: clamped }, true);
    setTimeout(() => {
      sendCommand(servoKey, { [servoKey]: 90 }, true);
    }, durationMs);
  };

  return (
    <div className="container">
      <h1>Wirex Servo Control</h1>
      <div className={`status ${connected ? 'connected' : 'disconnected'}`}>
        {connected ? 'Connected to FastAPI Gateway (ws://localhost:8001/ws)' : 'Disconnected - Reconnecting...'}
      </div>

      <div className="grid">
        <ServoCard
          id="servo_1"
          title="Servo 1 — Carriage Rotation"
          subtitle="MG996R 180° Positional (0°–180°)"
          pinLabel="ESP32-C3 GPIO 4"
          angle={angles.servo_1}
          pending={pending.servo_1}
          failed={failed.servo_1}
          connected={connected}
          onStep={handleStep}
          onSetAngle={handleSetAngle}
        />

        <ContinuousServoCard
          id="servo_2"
          title="Servo 2 — Push Rack (360°)"
          subtitle="MG996R 360° Continuous (90° = STOP)"
          pinLabel="ESP32-C3 GPIO 5"
          angle={angles.servo_2}
          pending={pending.servo_2}
          failed={failed.servo_2}
          connected={connected}
          onSetAngle={handleSetAngle}
          onJog={handleJog}
        />
      </div>
    </div>
  );
}

