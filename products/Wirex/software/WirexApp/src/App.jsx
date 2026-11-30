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

  const sendCommand = (servoKey, payload) => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN || pending[servoKey]) {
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

  const handleSetAngle = (servoKey, targetAngle) => {
    const clamped = Math.max(0, Math.min(180, targetAngle));
    sendCommand(servoKey, { [servoKey]: clamped });
  };

  return (
    <div className="container">
      <h1>Wirex Servo Control</h1>
      <div className={`status ${connected ? 'connected' : 'disconnected'}`}>
        {connected ? 'Connected to FastAPI Gateway (ws://localhost:8000/ws)' : 'Disconnected - Reconnecting...'}
      </div>

      <div className="grid">
        <ServoCard
          id="servo_1"
          title="Servo 1 — Linear Pusher"
          subtitle="MG996R Pinion Drive (0°–180°)"
          pinLabel="ESP32-C3 GPIO 4"
          angle={angles.servo_1}
          pending={pending.servo_1}
          failed={failed.servo_1}
          connected={connected}
          onStep={handleStep}
          onSetAngle={handleSetAngle}
        />

        <ServoCard
          id="servo_2"
          title="Servo 2 — Turret Selector"
          subtitle="SG90 / MG90S Rotation (0°–180°)"
          pinLabel="ESP32-C3 GPIO 5"
          angle={angles.servo_2}
          pending={pending.servo_2}
          failed={failed.servo_2}
          connected={connected}
          onStep={handleStep}
          onSetAngle={handleSetAngle}
        />
      </div>
    </div>
  );
}

