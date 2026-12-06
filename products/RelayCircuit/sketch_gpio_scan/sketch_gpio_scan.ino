// ESP32 Relay GPIO Scanner
// Tests every safe output GPIO one by one (2 seconds ON each)
// and prints the active GPIO number to Serial (115200 baud).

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
  Serial.println("ESP32 GPIO Scanner Started");
  delay(2000);
}

void loop() {
  for (int i = 0; i < NUM_GPIOS; i++) {
    int pin = SAFE_GPIOS[i];
    Serial.printf(">>> Testing GPIO %d HIGH\n", pin);
    digitalWrite(pin, HIGH);
    delay(2000);
    digitalWrite(pin, LOW);
    delay(300);
  }
}

