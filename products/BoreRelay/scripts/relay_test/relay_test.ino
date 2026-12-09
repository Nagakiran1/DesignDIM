/*
 * BoreRelay — ESP32-C3 Web GPIO Finder
 *
 * Connects to Wi-Fi and serves a web UI at http://borerelay.local (and IP)
 * with buttons for each safe ESP32-C3 GPIO so you can click and see which
 * 4 GPIOs actuate your 4 relays.
 */

#include <WiFi.h>
#include <WebServer.h>
#include <ESPmDNS.h>

const char* WIFI_SSID = "FrequencyFiesta_2G";
const char* WIFI_PASS = "admin123";

const int SAFE_GPIOS[] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 20, 21};
const int NUM_GPIOS = sizeof(SAFE_GPIOS) / sizeof(SAFE_GPIOS[0]);
bool pinState[22] = {false};
bool activeLow = false;

WebServer server(80);

void applyPin(int pin, bool on) {
  pinState[pin] = on;
  pinMode(pin, OUTPUT);
  digitalWrite(pin, activeLow ? (on ? LOW : HIGH) : (on ? HIGH : LOW));
}

void allOff() {
  for (int i = 0; i < NUM_GPIOS; i++) {
    applyPin(SAFE_GPIOS[i], false);
  }
}

void handleRoot() {
  String html = "<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>";
  html += "<title>BoreRelay GPIO Finder</title>";
  html += "<style>body{font-family:system-ui;background:#111;color:#eee;padding:20px;max-width:600px;margin:auto}";
  html += "button{padding:12px 16px;margin:6px;font-size:16px;border:none;border-radius:8px;cursor:pointer;background:#2b2b2b;color:#fff}";
  html += "button.on{background:#22c55e;color:#000;font-weight:bold}button.mode{background:#2563eb}</style></head><body>";
  html += "<h2>BoreRelay ESP32-C3 GPIO Finder</h2>";
  html += "<p>IP: <b>" + WiFi.localIP().toString() + "</b> | Mode: <b>" + String(activeLow ? "Active-LOW" : "Active-HIGH") + "</b></p>";
  html += "<p><a href='/mode'><button class='mode'>Flip Active-HIGH / Active-LOW</button></a> ";
  html += "<a href='/off'><button>All OFF</button></a></p><div>";
  for (int i = 0; i < NUM_GPIOS; i++) {
    int p = SAFE_GPIOS[i];
    String cls = pinState[p] ? "on" : "";
    html += "<a href='/toggle?pin=" + String(p) + "'><button class='" + cls + "'>GPIO " + String(p) + (pinState[p] ? " (ON)" : "") + "</button></a>";
  }
  html += "</div></body></html>";
  server.send(200, "text/html", html);
}

void handleToggle() {
  if (server.hasArg("pin")) {
    int p = server.arg("pin").toInt();
    if (p >= 0 && p < 22) {
      applyPin(p, !pinState[p]);
    }
  }
  server.sendHeader("Location", "/");
  server.send(302, "text/plain", "");
}

void handleMode() {
  activeLow = !activeLow;
  allOff();
  server.sendHeader("Location", "/");
  server.send(302, "text/plain", "");
}

void handleOff() {
  allOff();
  server.sendHeader("Location", "/");
  server.send(302, "text/plain", "");
}

void setup() {
  Serial.begin(115200);
  allOff();

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("Connecting to Wi-Fi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(400);
    Serial.print(".");
  }
  Serial.printf("\nConnected! IP: %s\n", WiFi.localIP().toString().c_str());

  if (MDNS.begin("borerelay")) {
    Serial.println("mDNS started: http://borerelay.local");
  }

  server.on("/", HTTP_GET, handleRoot);
  server.on("/toggle", HTTP_GET, handleToggle);
  server.on("/mode", HTTP_GET, handleMode);
  server.on("/off", HTTP_GET, handleOff);
  server.begin();
}

void loop() {
  server.handleClient();
}
