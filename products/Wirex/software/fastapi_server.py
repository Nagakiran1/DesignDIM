import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import paho.mqtt.client as mqtt
import uvicorn

app = FastAPI(title="Wirex Servo Control Gateway")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

latest_servos = "{}"

MQTT_BROKER = "127.0.0.1"
MQTT_PORT = 1883
MQTT_TOPIC_STATUS = "wirex/servos/status"
MQTT_TOPIC_COMMANDS = "wirex/servos/commands"


def on_connect(client, userdata, flags, rc):
    print(f"Connected to local MQTT broker with result code {rc}")
    client.subscribe(MQTT_TOPIC_STATUS)


def on_message(client, userdata, msg):
    global latest_servos
    if msg.topic == MQTT_TOPIC_STATUS:
        latest_servos = msg.payload.decode("utf-8")


mqtt_client = mqtt.Client()
mqtt_client.on_connect = on_connect
mqtt_client.on_message = on_message
mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
mqtt_client.loop_start()


@app.get("/health")
async def health():
    return {"status": "ok", "latest_servos": latest_servos}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()

    if latest_servos != "{}":
        await websocket.send_text(latest_servos)

    async def send_data():
        last_sent = ""
        try:
            while True:
                if latest_servos != last_sent:
                    await websocket.send_text(latest_servos)
                    last_sent = latest_servos
                await asyncio.sleep(0.05)
        except asyncio.CancelledError:
            pass

    async def receive_data():
        try:
            while True:
                data = await websocket.receive_text()
                print(f"Received WS command: {data}")
                mqtt_client.publish(MQTT_TOPIC_COMMANDS, data)
        except (asyncio.CancelledError, WebSocketDisconnect):
            pass

    sender = asyncio.create_task(send_data())
    receiver = asyncio.create_task(receive_data())

    try:
        await asyncio.gather(sender, receiver)
    except WebSocketDisconnect:
        sender.cancel()
        receiver.cancel()


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)

