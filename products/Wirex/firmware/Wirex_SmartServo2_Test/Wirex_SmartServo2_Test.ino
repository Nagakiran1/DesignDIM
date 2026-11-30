#include <Arduino.h>

// Smart Servo 2 (4-wire PWM + Analog Position Feedback) Diagnostic Sketch
// Wiring:
//   Servo VCC      -> External Regulated 5V-6V PSU (+)
//   Servo GND      -> External PSU (-) tied to ESP32-C3 GND
//   Servo PWM      -> ESP32-C3 GPIO 5
//   Servo Feedback -> ESP32-C3 GPIO 0 (ADC1_CH0)

#define SERVO_PIN 5
#define FEEDBACK_PIN 0

const int PWM_FREQ = 50;      // 50 Hz standard servo PWM (20,000 us period)
const int PWM_RES_BITS = 14;  // 14-bit resolution (max supported by ESP32-C3 LEDC: 0..16383)

const int TEST_ANGLES[] = {30, 90, 150, 90};
const int NUM_TESTS = sizeof(TEST_ANGLES) / sizeof(TEST_ANGLES[0]);

// Calibration anchors measured during the initial sweep (30 deg and 150 deg)
int adcAt30 = -1;
int adcAt150 = -1;

uint32_t angleToDuty(int angle) {
  int clamped = constrain(angle, 0, 180);
  uint32_t pulse_us = 500 + ((uint32_t)clamped * 2000) / 180;
  return (pulse_us * 16383UL) / 20000UL;
}

int readFeedbackADC(int samples = 16) {
  long sum = 0;
  for (int i = 0; i < samples; i++) {
    sum += analogRead(FEEDBACK_PIN);
    delay(5);
  }
  return (int)(sum / samples);
}

int readFeedbackMilliVolts(int samples = 16) {
  long sum = 0;
  for (int i = 0; i < samples; i++) {
    sum += analogReadMilliVolts(FEEDBACK_PIN);
    delay(5);
  }
  return (int)(sum / samples);
}

float estimateAngle(int adc) {
  if (adcAt30 < 0 || adcAt150 < 0 || abs(adcAt150 - adcAt30) < 30) {
    return -1.0f;
  }
  return 30.0f + ((float)(adc - adcAt30) * 120.0f) / (float)(adcAt150 - adcAt30);
}

void moveAndMeasure(int angle) {
  int clamped = constrain(angle, 0, 180);
  ledcWrite(SERVO_PIN, angleToDuty(clamped));
  delay(1200);  // Allow servo to settle

  int adc = readFeedbackADC();
  int mv = readFeedbackMilliVolts();

  if (clamped == 30) adcAt30 = adc;
  if (clamped == 150) adcAt150 = adc;

  float est = estimateAngle(adc);

  Serial.print("Commanded: ");
  Serial.print(clamped);
  Serial.print(" deg | Feedback ADC: ");
  Serial.print(adc);
  Serial.print(" (");
  Serial.print(mv);
  Serial.print(" mV)");
  if (est >= 0.0f) {
    float err = fabs((float)clamped - est);
    Serial.print(" | Est. Actual: ");
    Serial.print(est, 1);
    Serial.print(" deg | Error: ");
    Serial.print(err, 1);
    Serial.print(" deg");
  }
  Serial.println();
}

void runDiagnosticSweep() {
  Serial.println("\n=== Smart Servo 2 Diagnostic Sweep ===");
  for (int i = 0; i < NUM_TESTS; i++) {
    moveAndMeasure(TEST_ANGLES[i]);
  }
  if (adcAt30 >= 0 && adcAt150 >= 0) {
    int span = abs(adcAt150 - adcAt30);
    Serial.printf("Feedback span (30->150 deg): %d ADC counts\n", span);
    if (span >= 30) {
      Serial.println("Communication/Feedback: ACTIVE (analog feedback tracks rotation)");
    } else {
      Serial.println("Communication/Feedback: FLAT (check Feedback wire on GPIO 0 or servo type)");
    }
  }
  Serial.println("Send an angle (0-180) or 't' to re-run sweep via Serial.\n");
}

void setup() {
  Serial.begin(115200);
  delay(1500);

  analogReadResolution(12);
  analogSetPinAttenuation(FEEDBACK_PIN, ADC_11db);

  bool ok = ledcAttach(SERVO_PIN, PWM_FREQ, PWM_RES_BITS);
  Serial.printf("\nSmart Servo 2 Test Boot | LEDC GPIO%d=%s | Feedback=GPIO%d\n",
                SERVO_PIN, ok ? "OK" : "FAIL", FEEDBACK_PIN);

  runDiagnosticSweep();
}

void loop() {
  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();
    if (cmd.equalsIgnoreCase("t") || cmd.equalsIgnoreCase("test")) {
      runDiagnosticSweep();
    } else if (cmd.length() > 0) {
      int angle = cmd.toInt();
      moveAndMeasure(angle);
    }
  }
  delay(20);
}

