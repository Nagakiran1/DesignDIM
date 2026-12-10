// ESP32-C3 Relay Control (GPIO 5 & GPIO 6)
// - Relay 2 (GPIO 6): turns ON immediately and stays ON.
// - Relay 1 (GPIO 5): turns ON after 3 seconds, then OFF after 2 seconds.

const int RELAY_1_PIN = 5;
const int RELAY_2_PIN = 6;

void setup() {
  Serial.begin(115200);
pinMode(RELAY_1_PIN, OUTPUT);
pinMode(RELAY_2_PIN, OUTPUT);

  digitalWrite(RELAY_1_PIN, LOW);

  // 1. Relay 2 ON immediately and stays ON
  digitalWrite(RELAY_2_PIN, HIGH);
  Serial.println("Relay 2 (GPIO 6) ON - retained");

  // 2. Wait 3 seconds
  delay(3000);

  // 3. Relay 1 ON for 2 seconds, then OFF
  digitalWrite(RELAY_1_PIN, HIGH);
  Serial.println("Relay 1 (GPIO 5) ON (2s)");
  delay(2000);
  digitalWrite(RELAY_1_PIN, LOW);
  Serial.println("Relay 1 (GPIO 5) OFF");
}

void loop() {
  // Relay 2 remains ON
}
