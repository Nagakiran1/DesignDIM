/*
 * BoreRelay — 4-Channel Relay Controller (ESP32-C3)
 *
 * Confirmed Hardware Pinout (Active-HIGH):
 *   Relay 1 -> GPIO 4  (actuates immediately on power-up)
 *   Relay 2 -> GPIO 5  (actuates 3 seconds after power-up)
 *   Relay 3 -> GPIO 6  (unused, kept OFF)
 *   Relay 4 -> GPIO 7  (unused, kept OFF)
 *
 * Also connects to Wi-Fi and exposes an HTTP API (http://borerelay.local):
 *   GET /status
 *   GET /relay?ch=1&state=on|off|toggle
 *   GET /all?state=on|off
 */

#include <WiFi.h>
#include <WebServer.h>
#include <ESPmDNS.h>

// ---------------------------------------------------------------------------
// Wi-Fi Configuration
// ---------------------------------------------------------------------------
const char* WIFI_SSID = "FrequencyFiesta_2G";
const char* WIFI_PASS = "admin123";

// ---------------------------------------------------------------------------
// Relay Pin Mapping (ESP32-C3, Active-HIGH)
// ---------------------------------------------------------------------------
constexpr bool RELAY_ACTIVE_LOW = false;
constexpr uint8_t RELAY_PINS[4] = {4, 5, 6, 7};
bool relayState[4] = {false, false, false, false};

WebServer server(80);

void applyRelay(uint8_t idx, bool on) {
  if (idx >= 4) return;
  relayState[idx] = on;
  uint8_t level = RELAY_ACTIVE_LOW ? (on ? LOW : HIGH) : (on ? HIGH : LOW);
  digitalWrite(RELAY_PINS[idx], level);
}

String statusJson() {
  String json = "{";
  json += "\"ip\":\"" + WiFi.localIP().toString() + "\",";
  json += "\"relays\":[";
  for (int i = 0; i < 4; i++) {
    json += relayState[i] ? "true" : "false";
    if (i < 3) json += ",";
  }
  json += "]}";
  return json;
}

void handleStatus() {
  server.send(200, "application/json", statusJson());
}

void handleRelay() {
  if (!server.hasArg("ch") || !server.hasArg("state")) {
    server.send(400, "application/json", "{\"error\":\"Missing ch (1-4) or state (on|off|toggle)\"}");
    return;
  }
  int ch = server.arg("ch").toInt();
  if (ch < 1 || ch > 4) {
    server.send(400, "application/json", "{\"error\":\"ch must be 1..4\"}");
    return;
  }
  String st = server.arg("state");
  st.toLowerCase();

  uint8_t idx = static_cast<uint8_t>(ch - 1);
  if (st == "on") {
    applyRelay(idx, true);
  } else if (st == "off") {
    applyRelay(idx, false);
  } else if (st == "toggle") {
    applyRelay(idx, !relayState[idx]);
  } else {
    server.send(400, "application/json", "{\"error\":\"state must be on, off, or toggle\"}");
    return;
  }

  Serial.printf("[Relay %d / GPIO %d] -> %s\n", ch, RELAY_PINS[idx], relayState[idx] ? "ON" : "OFF");
  server.send(200, "application/json", statusJson());
}

void handleAll() {
  if (!server.hasArg("state")) {
    server.send(400, "application/json", "{\"error\":\"Missing state (on|off)\"}");
    return;
  }
  String st = server.arg("state");
  st.toLowerCase();
  if (st != "on" && st != "off") {
    server.send(400, "application/json", "{\"error\":\"state must be on or off\"}");
    return;
  }
  bool on = (st == "on");
  for (uint8_t i = 0; i < 4; i++) {
    applyRelay(i, on);
  }
  Serial.printf("[All Relays] -> %s\n", on ? "ON" : "OFF");
  server.send(200, "application/json", statusJson());
}

void setup() {
  Serial.begin(115200);

  // 1. Initialize all 4 relay pins to OFF
  for (uint8_t i = 0; i < 4; i++) {
    pinMode(RELAY_PINS[i], OUTPUT);
    applyRelay(i, false);
  }

  // 2. Power-up sequence (runs immediately before Wi-Fi):
  //    - Relay 1 (GPIO 4) ON immediately
  //    - Wait 3 seconds
  //    - Relay 2 (GPIO 5) ON
  applyRelay(0, true);
  Serial.println("[Boot] Relay 1 (GPIO 4) -> ON");

  delay(3000);

  applyRelay(1, true);
  Serial.println("[Boot +3s] Relay 2 (GPIO 5) -> ON");

  // 3. Connect to Wi-Fi & start HTTP API (optional monitoring/control)
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("Connecting to Wi-Fi");
  unsigned long startMs = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - startMs < 15000) {
    delay(400);
    Serial.print(".");
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.printf("\nConnected! IP: %s\n", WiFi.localIP().toString().c_str());
    MDNS.begin("borerelay");
  } else {
    Serial.println("\nWi-Fi connection timed out (relays remain active).");
  }

  server.on("/status", HTTP_GET, handleStatus);
  server.on("/relay", HTTP_GET, handleRelay);
  server.on("/all", HTTP_GET, handleAll);
  server.begin();
}

void loop() {
  server.handleClient();
}
