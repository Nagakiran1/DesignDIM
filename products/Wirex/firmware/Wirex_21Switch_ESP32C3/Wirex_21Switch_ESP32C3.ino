/*
  Wirex_21Switch_ESP32C3 - Preliminary Taskmatrol-ready 21-Switch Controller
  Frozen Calibration:
    - Base (Groove 11): 1.0 deg
    - Alpha (step size): 6.0 deg
    - 21 Switches: Groove #1 (-59.0 deg) .. Groove #11 (+1.0 deg) .. Groove #21 (+61.0 deg)

  Hardware:
    - Servo 1 (Groove Selector, KPOWER ID 1): GPIO 4 (RX <- White), GPIO 5 (TX -> Yellow), 115200 baud
    - Servo 2 (Push Rack, MG996R 180 deg):    GPIO 6 (50 Hz, 14-bit LEDC PWM)
    - External 5.0-5.5 V PSU (>= 3 A) + Common GND

  Interfaces:
    - MQTT: subscribes to "wirex/switches/set" (JSON: {"switch_id": 1..21, "auto_push": true})
            publishes to "wirex/switches/status"
    - HTTP: GET /switches, GET /status, POST /switch?id=1..21
*/

#include <Arduino.h>
#include <ArduinoJson.h>
#include <PubSubClient.h>
#include <WebServer.h>
#include <WiFi.h>
#include "KServoProto.h"

// --- Wi-Fi & MQTT Settings ---
const char *ssid = "FrequencyFiesta_2G";
const char *password = "admin123";
const char *mqtt_server = "192.168.0.111";
const int mqtt_port = 1883;
const char *device_id = "wirex_21switch";
const char *mqtt_topic_set = "wirex/switches/set";
const char *mqtt_topic_status = "wirex/switches/status";

// --- Frozen Wirex Calibration ---
const float BASE_DEG = 1.0f;
const float ALPHA_DEG = 6.0f;
const int NUM_SWITCHES = 21;
const int PUSH_HOLD_MS = 2000;

// --- Hardware Pins (ESP32-C3) ---
#define KSERVO_RX_PIN 4
#define KSERVO_TX_PIN 5
#define PUSH_PWM_PIN  6

const uint8_t KSERVO_ID = 1;
const uint8_t STEP_UNITS = 12;
const uint8_t STEP_MS = 40;
const uint16_t HOLD_EVERY_MS = 3000;

WiFiClient espClient;
PubSubClient mqtt(espClient);
WebServer server(80);

kservo::Parser parser;
kservo::Reply reply;

int activeSwitch = 11;
uint16_t heldGoal = 0;
bool holding = false;
uint32_t lastHoldMs = 0;

uint16_t degToRaw(float deg) {
  long raw = lroundf((float)kservo::POS_MID + deg / 0.1754f);
  return kservo::clampPos(raw);
}

void writePushServo(int deg) {
  int clamped = constrain(deg, 0, 180);
  uint32_t pulse_us = 500UL + ((uint32_t)clamped * 2000UL) / 180UL;
  uint32_t duty = (pulse_us * 16383UL) / 20000UL;
  ledcWrite(PUSH_PWM_PIN, duty);
}

bool xfer(uint8_t id, uint8_t inst, const uint8_t *p, uint8_t n, uint8_t tries = 2) {
  uint8_t frame[40];
  uint8_t len = kservo::build(frame, id, inst, p, n);
  while (tries--) {
    while (Serial1.available()) Serial1.read();
    parser.reset();
    Serial1.write(frame, len);
    Serial1.flush();
    uint32_t t0 = millis();
    while (millis() - t0 < 12) {
      while (Serial1.available()) {
        if (parser.feed((uint8_t)Serial1.read(), reply)) {
          if (reply.id == id) return true;
        }
      }
    }
  }
  return false;
}

bool readPos(uint8_t id, uint16_t &pos) {
  uint8_t p[2] = {kservo::R_POS, 2};
  if (!xfer(id, kservo::INST_READ, p, 2) || reply.n < 2) return false;
  pos = (uint16_t)reply.data[0] | ((uint16_t)reply.data[1] << 8);
  return true;
}

bool setGoal(uint8_t id, uint16_t pos) {
  uint8_t p[3] = {kservo::R_GOAL, (uint8_t)(pos & 0xFF), (uint8_t)(pos >> 8)};
  return xfer(id, kservo::INST_WRITE, p, 3);
}

bool smoothMoveKServo(uint16_t target) {
  target = kservo::clampPos(target);
  uint16_t pos = target;
  if (!readPos(KSERVO_ID, pos)) return false;
  while (pos != target) {
    int32_t d = (int32_t)target - (int32_t)pos;
    if (abs(d) > STEP_UNITS) pos += (d > 0 ? STEP_UNITS : -STEP_UNITS);
    else pos = target;
    if (!setGoal(KSERVO_ID, pos)) return false;
    delay(STEP_MS);
  }
  heldGoal = target;
  holding = true;
  lastHoldMs = millis();
  return true;
}

void publishStatus() {
  uint16_t pos = 0;
  bool ok = readPos(KSERVO_ID, pos);
  float actualDeg = ok ? ((int32_t)pos - (int32_t)kservo::POS_MID) * 0.1754f : 0.0f;

  StaticJsonDocument<256> doc;
  doc["device_id"] = device_id;
  doc["active_switch"] = activeSwitch;
  doc["base_deg"] = BASE_DEG;
  doc["alpha_deg"] = ALPHA_DEG;
  doc["target_deg"] = BASE_DEG + (activeSwitch - 11) * ALPHA_DEG;
  doc["kservo_ok"] = ok;
  if (ok) doc["actual_deg"] = actualDeg;

  String out;
  serializeJson(doc, out);
  if (mqtt.connected()) mqtt.publish(mqtt_topic_status, out.c_str(), true);
}

bool triggerSwitch(int switchId, bool autoPush = true) {
  if (switchId < 1 || switchId > NUM_SWITCHES) return false;
  activeSwitch = switchId;
  float targetDeg = BASE_DEG + (switchId - 11) * ALPHA_DEG;
  uint16_t rawGoal = degToRaw(targetDeg);

  bool moved = smoothMoveKServo(rawGoal);
  if (autoPush) {
    writePushServo(180);
    delay(PUSH_HOLD_MS);
    writePushServo(0);
  }
  publishStatus();
  return moved;
}

void mqttCallback(char *topic, byte *payload, unsigned int length) {
  StaticJsonDocument<256> doc;
  if (deserializeJson(doc, payload, length)) return;
  int sw = doc["switch_id"] | 0;
  bool autoPush = doc["auto_push"] | true;
  if (sw >= 1 && sw <= NUM_SWITCHES) {
    triggerSwitch(sw, autoPush);
  }
}

void setup() {
  Serial.begin(115200);
  Serial1.begin(115200, SERIAL_8N1, KSERVO_RX_PIN, KSERVO_TX_PIN);
  ledcAttach(PUSH_PWM_PIN, 50, 14);
  writePushServo(0);

  WiFi.mode(WIFI_STA);
  WiFi.setTxPower(WIFI_POWER_8_5dBm);
  WiFi.begin(ssid, password);
  uint32_t t0 = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t0 < 10000) delay(250);

  mqtt.setServer(mqtt_server, mqtt_port);
  mqtt.setCallback(mqttCallback);

  server.on("/status", HTTP_GET, []() {
    uint16_t pos = 0;
    bool ok = readPos(KSERVO_ID, pos);
    StaticJsonDocument<256> doc;
    doc["device_id"] = device_id;
    doc["active_switch"] = activeSwitch;
    doc["base_deg"] = BASE_DEG;
    doc["alpha_deg"] = ALPHA_DEG;
    doc["kservo_ok"] = ok;
    if (ok) doc["actual_deg"] = ((int32_t)pos - (int32_t)kservo::POS_MID) * 0.1754f;
    String out;
    serializeJson(doc, out);
    server.send(200, "application/json", out);
  });

  server.on("/switch", HTTP_ANY, []() {
    int sw = server.arg("id").toInt();
    bool autoPush = server.hasArg("push") ? (server.arg("push") != "0") : true;
    if (sw < 1 || sw > NUM_SWITCHES) {
      server.send(400, "application/json", "{\"error\":\"id must be 1..21\"}");
      return;
    }
    bool ok = triggerSwitch(sw, autoPush);
    server.send(ok ? 200 : 503, "application/json", ok ? "{\"status\":\"ok\"}" : "{\"status\":\"kservo_no_reply\"}");
  });

  // Tasmota-compatible HTTP API for Tasmotrol (21 momentary switches: Box 1..Box 21)
  server.on("/cm", HTTP_ANY, []() {
    String cmnd = server.arg("cmnd");
    cmnd.trim();
    String upper = cmnd;
    upper.toUpperCase();

    if (upper.startsWith("STATUS")) {
      DynamicJsonDocument doc(2048);
      JsonObject st = doc.createNestedObject("Status");
      st["Module"] = 1;
      st["DeviceName"] = "Wirex21Box";
      JsonArray fn = st.createNestedArray("FriendlyName");
      for (int i = 1; i <= NUM_SWITCHES; i++) fn.add("Box " + String(i));
      st["Topic"] = "wirex_21switch";
      st["Power"] = "0";
      st["PowerOnState"] = 0;

      JsonObject net = doc.createNestedObject("StatusNET");
      net["Hostname"] = "wirex-21switch";
      net["IPAddress"] = WiFi.localIP().toString();
      net["Mac"] = WiFi.macAddress();

      JsonObject sts = doc.createNestedObject("StatusSTS");
      for (int i = 1; i <= NUM_SWITCHES; i++) sts["POWER" + String(i)] = "OFF";

      String out;
      serializeJson(doc, out);
      server.send(200, "application/json", out);
      return;
    }

    if (upper == "POWER0") {
      StaticJsonDocument<1024> doc;
      for (int i = 1; i <= NUM_SWITCHES; i++) doc["POWER" + String(i)] = "OFF";
      String out;
      serializeJson(doc, out);
      server.send(200, "application/json", out);
      return;
    }

    if (upper.startsWith("POWER")) {
      int spaceIdx = upper.indexOf(' ');
      String pPart = (spaceIdx > 0) ? upper.substring(5, spaceIdx) : upper.substring(5);
      int sw = pPart.toInt();
      if (sw < 1 || sw > NUM_SWITCHES) sw = 1;
      if (spaceIdx > 0) {
        String action = upper.substring(spaceIdx + 1);
        action.trim();
        if (action == "ON" || action == "1" || action == "TOGGLE") {
          triggerSwitch(sw, true);
        }
      }
      String out = "{\"POWER" + String(sw) + "\":\"OFF\"}";
      server.send(200, "application/json", out);
      return;
    }

    server.send(200, "application/json", "{\"Command\":\"Done\"}");
  });

  server.begin();
}

void loop() {
  if (WiFi.status() == WL_CONNECTED) {
    if (!mqtt.connected()) {
      if (mqtt.connect(device_id)) {
        mqtt.subscribe(mqtt_topic_set);
        publishStatus();
      }
    } else {
      mqtt.loop();
    }
  }
  server.handleClient();

  if (holding && millis() - lastHoldMs >= HOLD_EVERY_MS) {
    lastHoldMs = millis();
    setGoal(KSERVO_ID, heldGoal);
  }
}
