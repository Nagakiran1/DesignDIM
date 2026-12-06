// EasyElectronics ESP32 8-Channel Relay Test Sketch
// Cycles through all 8 relays one by one, 3 seconds apart.
//
// Silkscreen GPIO mapping (from PCB):
//   Left  (top -> bottom): 32, 26, 14, 13
//   Right (top -> bottom): 23, 19,  4, 15

const int RELAY_PINS[8] = {32, 26, 14, 13, 23, 19, 4, 15};
const int NUM_RELAYS = 8;

void setup() {
  Serial.begin(115200);
  for (int i = 0; i < NUM_RELAYS; i++) {
    pinMode(RELAY_PINS[i], OUTPUT);
    digitalWrite(RELAY_PINS[i], LOW);
  }
  Serial.println("ESP32 8-Channel Relay Test Started - waiting 5s...");
  delay(5000);
}

void loop() {
  Serial.println("ALL RELAYS ON");
  for (int i = 0; i < NUM_RELAYS; i++) {
    digitalWrite(RELAY_PINS[i], HIGH);
  }
  delay(5000);

  Serial.println("ALL RELAYS OFF");
  for (int i = 0; i < NUM_RELAYS; i++) {
    digitalWrite(RELAY_PINS[i], LOW);
  }
  delay(5000);
}

