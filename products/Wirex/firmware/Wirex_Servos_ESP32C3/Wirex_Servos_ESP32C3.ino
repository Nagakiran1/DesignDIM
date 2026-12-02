#include <Arduino.h>
#include <ArduinoJson.h>
#include <PubSubClient.h>
#include <WiFi.h>

// --- Wi-Fi & MQTT Settings (same local routing pattern as Collagen) ---
const char *ssid = "FrequencyFiesta_2G";
const char *password = "admin123";

// Point to your laptop/host running Mosquitto broker (update if your IP
// changes)
const char *mqtt_server = "192.168.0.111";
const int mqtt_port = 1883;

// Unique Device ID for Wirex
const char *device_id = "wirex_servos";
const char *mqtt_topic_command = "wirex/servos/commands";
const char *mqtt_topic_status = "wirex/servos/status";

WiFiClient espClient;
PubSubClient client(espClient);

// --- ESP32-C3 Direct PWM Servo Pins (no external servo driver needed) ---
// GPIO 4 & GPIO 5 are safe hardware LEDC PWM pins (not strapping/USB/flash
// pins)
const int SERVO_1_PIN = 4; // MG996R Linear Pusher (0 - 180 deg)
const int SERVO_2_PIN = 5; // SG90 / MG90S Turret Selector (0 - 180 deg)

const int MIN_ANGLE = 0;
const int MAX_ANGLE = 180;
const int PWM_FREQ = 50;     // 50 Hz standard servo PWM (20,000 us period)
const int PWM_RES_BITS = 14; // 14-bit resolution (0..16383)

// Track current target angles internally
int angle_s1 = 90;
int angle_s2 = 90;

int clampAngle(int angle) {
  if (angle < MIN_ANGLE)
    return MIN_ANGLE;
  if (angle > MAX_ANGLE)
    return MAX_ANGLE;
  return angle;
}

uint32_t angleToDuty(int angle) {
  int clamped = clampAngle(angle);
  // Map 0-180 deg -> 500-2500 us pulse width
  uint32_t pulse_us = 500 + ((uint32_t)clamped * 2000) / 180;
  return (pulse_us * 16383) / 20000;
}

void writeServo(int pin, int angle) {
  uint32_t duty = angleToDuty(angle);
  ledcWrite(pin, duty);
}

void setup_wifi() {
  delay(10);
  Serial.println();
  WiFi.mode(WIFI_STA);
  WiFi.setTxPower(WIFI_POWER_8_5dBm);
  Serial.print("Connecting to ");
  Serial.println(ssid);

  WiFi.begin(ssid, password);

  int tries = 0;
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
    tries++;
    if (tries % 20 == 0) {
      Serial.printf("\nWiFi status=%d, scanning...\n", WiFi.status());
      int n = WiFi.scanNetworks();
      for (int i = 0; i < n && i < 8; i++) {
        Serial.printf("  %s (RSSI %d, ch %d)\n", WiFi.SSID(i).c_str(),
                      WiFi.RSSI(i), WiFi.channel(i));
      }
      WiFi.begin(ssid, password);
    }
  }

  Serial.println("");
  Serial.println("WiFi connected");
  Serial.print("IP address: ");
  Serial.println(WiFi.localIP());
}

void publish_status() {
  StaticJsonDocument<200> doc;
  doc["device_id"] = device_id;
  doc["servo_1"] = angle_s1;
  doc["servo_2"] = angle_s2;

  String output;
  serializeJson(doc, output);

  // Retain last known servo angles on the broker
  client.publish(mqtt_topic_status, output.c_str(), true);
}

void callback(char *topic, byte *payload, unsigned int length) {
  StaticJsonDocument<512> doc;
  DeserializationError error = deserializeJson(doc, payload, length);

  if (error) {
    Serial.print(F("deserializeJson() failed: "));
    Serial.println(error.f_str());
    return;
  }

  const char *target_device = doc["device_id"];
  if (!target_device || String(target_device) != String(device_id)) {
    return;
  }

  bool changed = false;

  // Relative degree adjustment (+ / - degrees)
  if (doc.containsKey("servo_1_delta")) {
    int delta1 = doc["servo_1_delta"];
    angle_s1 = clampAngle(angle_s1 + delta1);
    writeServo(SERVO_1_PIN, angle_s1);
    changed = true;
  }
  if (doc.containsKey("servo_2_delta")) {
    int delta2 = doc["servo_2_delta"];
    angle_s2 = clampAngle(angle_s2 + delta2);
    writeServo(SERVO_2_PIN, angle_s2);
    changed = true;
  }

  // Absolute degree assignment (0 - 180)
  if (doc.containsKey("servo_1")) {
    int target1 = doc["servo_1"];
    angle_s1 = clampAngle(target1);
    writeServo(SERVO_1_PIN, angle_s1);
    changed = true;
  }
  if (doc.containsKey("servo_2")) {
    int target2 = doc["servo_2"];
    angle_s2 = clampAngle(target2);
    writeServo(SERVO_2_PIN, angle_s2);
    changed = true;
  }

  if (changed) {
    Serial.printf("Updated -> Servo 1: %d deg | Servo 2: %d deg\n", angle_s1,
                  angle_s2);
    publish_status();
  }
}

void reconnect() {
  while (!client.connected()) {
    Serial.print("Attempting MQTT connection...");
    if (client.connect(device_id)) {
      Serial.println("connected");
      client.subscribe(mqtt_topic_command);
      publish_status();
    } else {
      Serial.print("failed, rc=");
      Serial.print(client.state());
      Serial.println(" try again in 5 seconds");
      delay(5000);
    }
  }
}

void setup() {
  Serial.begin(115200);

  // Native ESP32-C3 hardware LEDC PWM (50 Hz, 14-bit)
  bool ok1 = ledcAttach(SERVO_1_PIN, PWM_FREQ, PWM_RES_BITS);
  bool ok2 = ledcAttach(SERVO_2_PIN, PWM_FREQ, PWM_RES_BITS);
  Serial.printf("LEDC attach GPIO%d=%s, GPIO%d=%s\n", SERVO_1_PIN,
                ok1 ? "OK" : "FAIL", SERVO_2_PIN, ok2 ? "OK" : "FAIL");

  // Move to initial neutral position
  writeServo(SERVO_1_PIN, angle_s1);
  writeServo(SERVO_2_PIN, angle_s2);

  setup_wifi();
  client.setServer(mqtt_server, mqtt_port);
  client.setCallback(callback);
}

void loop() {
  if (!client.connected()) {
    reconnect();
  }
  client.loop();

  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();
    if (cmd.startsWith("s1=")) {
      angle_s1 = clampAngle(cmd.substring(3).toInt());
      writeServo(SERVO_1_PIN, angle_s1);
      Serial.printf("Serial -> Servo 1: %d deg\n", angle_s1);
      publish_status();
    } else if (cmd.startsWith("s2=")) {
      angle_s2 = clampAngle(cmd.substring(3).toInt());
      writeServo(SERVO_2_PIN, angle_s2);
      Serial.printf("Serial -> Servo 2: %d deg\n", angle_s2);
      publish_status();
    }
  }
}
