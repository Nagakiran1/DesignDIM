// ESP32 Serial Relay Controller
// Receives commands over Serial (115200 baud):
//   ON <gpio>
//   OFF <gpio>
//   ALL_OFF

const int SAFE_GPIOS[] = {
  2, 4, 5, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 25, 26, 27, 32, 33
};
const int NUM_GPIOS = sizeof(SAFE_GPIOS) / sizeof(SAFE_GPIOS[0]);

void setup() {
  Serial.begin(115200);
  for (int i = 0; i < NUM_GPIOS; i++) {
    pinMode(SAFE_GPIOS[i], OUTPUT);
    digitalWrite(SAFE_GPIOS[i], LOW);
  }
  Serial.println("READY");
}

void loop() {
  if (!Serial.available()) return;
  String cmd = Serial.readStringUntil('\n');
  cmd.trim();

  if (cmd == "ALL_OFF") {
    for (int i = 0; i < NUM_GPIOS; i++) {
      digitalWrite(SAFE_GPIOS[i], LOW);
    }
    Serial.println("OK ALL_OFF");
  } else if (cmd.startsWith("ON ")) {
    int pin = cmd.substring(3).toInt();
    pinMode(pin, OUTPUT);
    digitalWrite(pin, HIGH);
    Serial.printf("OK ON %d\n", pin);
  } else if (cmd.startsWith("OFF ")) {
    int pin = cmd.substring(4).toInt();
    pinMode(pin, OUTPUT);
    digitalWrite(pin, LOW);
    Serial.printf("OK OFF %d\n", pin);
  }
}

