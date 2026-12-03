/*
  KServoBus - talk to one or many KPOWER-style 4-wire serial bus servos from any Arduino-compatible board.
  Type commands in the Serial Monitor (115200 baud, "Newline"). Full guide: docs/07-arduino.md

  WIRING (3.3 V UART, crossed over)       servo black  -> GND  (shared with the Arduino)
                                          servo red    -> +5 V (own supply, >= 2 A, NOT the Arduino pin)
                                          servo white  (servo TX) -> Arduino RX of the servo port
                                          servo yellow (servo RX) <- Arduino TX of the servo port
  5 V boards (UNO, Nano, Mega): Arduino TX -> 1 kOhm -> servo yellow wire, with 2 kOhm from that wire to GND (docs/02).
  Several servos on one RX/TX pair: give each a unique ID first (setid), then wire them as in docs/05.

  SERVO PORT (picked automatically):
    boards with a spare hardware UART (Mega, Leonardo/Micro, Due, Zero/SAMD, RP2040, STM32, Teensy) -> Serial1
    ESP32 -> Serial1 on pins ESP32_RX_PIN / ESP32_TX_PIN below
    UNO / Nano / Pro Mini / ESP8266 (one UART, used by USB) -> SoftwareSerial on SERVO_RX_PIN / SERVO_TX_PIN
*/
#include <Arduino.h>
#include "KServoProto.h"

#define SERVO_BAUD    115200UL   // the servo runs 117647; 115200 is inside its +-3 % tolerance (a 16 MHz AVR makes exactly 117647)
#define SERVO_RX_PIN  10         // SoftwareSerial boards: Arduino RX  <- servo white wire
#define SERVO_TX_PIN  11         // SoftwareSerial boards: Arduino TX  -> servo yellow wire
#define ESP32_RX_PIN  4
#define ESP32_TX_PIN  5
#define PWM_SERVO_PIN 6          // 3-wire MG996R PWM pin (50 Hz, 14-bit LEDC)

#if defined(ARDUINO_ARCH_ESP32)
  #define BUS Serial1
  #define BUS_BEGIN() Serial1.begin(SERVO_BAUD, SERIAL_8N1, ESP32_RX_PIN, ESP32_TX_PIN)
#elif defined(HAVE_HWSERIAL1) || defined(ARDUINO_ARCH_SAMD) || defined(ARDUINO_ARCH_SAM) || defined(ARDUINO_ARCH_RP2040) || \
      defined(ARDUINO_ARCH_STM32) || defined(TEENSYDUINO)
  #define BUS Serial1
  #define BUS_BEGIN() Serial1.begin(SERVO_BAUD)
#else
  #include <SoftwareSerial.h>
  SoftwareSerial BUS(SERVO_RX_PIN, SERVO_TX_PIN);
  #define BUS_BEGIN() BUS.begin(SERVO_BAUD)
#endif

using namespace kservo;

const uint8_t  REPLY_TIMEOUT_MS = 12;    // a reply takes ~1.5 ms; absent IDs cost one timeout each (scan 1..250 ~ 3 s)
const uint8_t  STEP = 12;                // smooth moves: 12 units per STEP_MS (~47 deg/s). The servo has no speed setting and
const uint8_t  STEP_MS = 40;             // big jumps collapse a weak 5 V supply, so never jump more than ~40 units at once
const uint16_t HOLD_EVERY_MS = 3000;     // the servo drops torque ~10 s after the last WRITE: re-send held goals every 3 s

static Parser parser;
static Reply reply;

// ---- bus ---------------------------------------------------------------------------------------------------------
static bool xfer(uint8_t id, uint8_t inst, const uint8_t *p, uint8_t n, uint8_t tries = 2) {
  uint8_t frame[40];
  uint8_t len = build(frame, id, inst, p, n);
  while (tries--) {
    while (BUS.available()) BUS.read();                   // drop stale bytes
    parser.reset();
    BUS.write(frame, len);
    BUS.flush();
    uint32_t t0 = millis();
    while (millis() - t0 < REPLY_TIMEOUT_MS)
      while (BUS.available())
        if (parser.feed(BUS.read(), reply) && reply.id == id) return true;
  }
  return false;
}

static bool ping(uint8_t id, uint8_t tries = 2) { return xfer(id, INST_PING, 0, 0, tries); }

static bool readReg(uint8_t id, uint8_t addr, uint8_t n, uint8_t *out) {
  uint8_t p[2] = {addr, n};
  if (!xfer(id, INST_READ, p, 2) || reply.n != n) return false;   // rejected requests are answered with an empty 'OK'
  for (uint8_t i = 0; i < n; i++) out[i] = reply.data[i];
  return true;
}

static bool writeReg(uint8_t id, uint8_t addr, const uint8_t *d, uint8_t n) {
  uint8_t p[8] = {addr};
  for (uint8_t i = 0; i < n && i < 7; i++) p[1 + i] = d[i];
  return xfer(id, INST_WRITE, p, 1 + n);                           // a reply does not prove the write was accepted
}

static bool readPos(uint8_t id, uint16_t &pos) {
  uint8_t d[2];
  if (!readReg(id, R_POS, 2, d)) return false;
  pos = d[0] | (d[1] << 8);
  return true;
}

static bool setGoal(uint8_t id, long pos) {                        // raw jump at full power; also switches torque on
  uint16_t g = clampPos(pos);
  uint8_t d[2] = {(uint8_t)(g & 0xFF), (uint8_t)(g >> 8)};
  return writeReg(id, R_GOAL, d, 2);
}

static bool setTorque(uint8_t id, bool on) { uint8_t v = on; return writeReg(id, R_TORQUE, &v, 1); }

static bool setId(uint8_t oldId, uint8_t newId) {
  if (newId < 1 || newId > 250) return false;
  if (newId != oldId && ping(newId)) { Serial.println(F("ID already in use")); return false; }
  uint8_t lock, zero = 0;
  if (!readReg(oldId, R_LOCK, 1, &lock)) return false;
  writeReg(oldId, R_LOCK, &zero, 1);                               // ID writes are ignored while lock = 1 (factory state)
  writeReg(oldId, R_ID, &newId, 1);
  if (!ping(newId)) return false;
  writeReg(newId, R_LOCK, &lock, 1);
  return true;
}

// ---- holding (keeps torque on) ----------------------------------------------------------------------------------
struct Hold { uint8_t id; uint16_t pos; };
static Hold holds[8];
static uint8_t nHolds = 0;
static uint32_t lastHold = 0;

static void holdSet(uint8_t id, uint16_t pos) {
  for (uint8_t i = 0; i < nHolds; i++) if (holds[i].id == id) { holds[i].pos = pos; return; }
  if (nHolds < 8) holds[nHolds++] = {id, pos};
}
static void holdClear(uint8_t id) {
  for (uint8_t i = 0; i < nHolds; i++) if (holds[i].id == id) { holds[i] = holds[--nHolds]; return; }
}
static void holdTick() {
  if (millis() - lastHold < HOLD_EVERY_MS) return;
  lastHold = millis();
  for (uint8_t i = 0; i < nHolds; i++) setGoal(holds[i].id, holds[i].pos);
}

// ---- motion ------------------------------------------------------------------------------------------------------
static bool smoothMove(uint8_t id, uint16_t target) {
  uint16_t cur;
  if (!readPos(id, cur)) return false;
  setGoal(id, cur);                                                // hold where it is (re-enables torque without a jump)
  long d = (long)target - cur;
  int n = (abs((int)d) + STEP - 1) / STEP;
  if (n < 1) n = 1;
  for (int k = 1; k <= n; k++) { setGoal(id, cur + d * k / n); delay(STEP_MS); }
  holdSet(id, target);
  return true;
}

static void sweep(uint8_t id, int spanDeg) {
  long half = (long)(spanDeg / 0.1754 / 2);
  uint16_t lo = clampPos(POS_MID - half), hi = clampPos(POS_MID + half);
  Serial.println(F("sweeping - send any character to stop"));
  if (!smoothMove(id, lo)) { Serial.println(F("no reply")); return; }
  holdClear(id);
  for (uint16_t cycles = 0; !Serial.available(); cycles++) {
    for (uint8_t leg = 0; leg < 2 && !Serial.available(); leg++) {
      uint16_t cur, tgt = leg ? lo : hi;
      if (!readPos(id, cur)) { Serial.println(F("lost the servo")); return; }
      long d = (long)tgt - cur;
      int n = (abs((int)d) + STEP - 1) / STEP;
      for (int k = 1; k <= n; k++) { setGoal(id, cur + d * k / n); delay(STEP_MS); }
    }
    if (cycles % 5 == 4) { Serial.print(F("cycle ")); Serial.println(cycles + 1); }
  }
  while (Serial.available()) Serial.read();
  uint16_t pos;
  if (readPos(id, pos)) { setGoal(id, pos); setTorque(id, false); }
  Serial.println(F("stopped, torque off"));
}

// ---- console -----------------------------------------------------------------------------------------------------
static void printStatus(uint8_t id) {
  uint8_t d[20];
  if (!readReg(id, R_TORQUE, 20, d)) { Serial.println(F("no reply")); return; }
  uint16_t pos = d[12] | (d[13] << 8);
  Serial.print(F("ID ")); Serial.print(id);
  Serial.print(F("  torque ")); Serial.print(d[0] ? F("on") : F("off"));
  Serial.print(F("  goal ")); Serial.print(d[6] | (d[7] << 8));
  Serial.print(F("  pos ")); Serial.print(pos);
  Serial.print(F(" (")); Serial.print((pos - (int)POS_MID) * 0.1754, 1); Serial.print(F(" deg)"));
  Serial.print(F("  load ")); Serial.print(d[16] | (d[17] << 8));
  Serial.print(F("  ")); Serial.print(d[18] / 10.0, 1); Serial.print(F(" V  ")); Serial.print(d[19]); Serial.println(F(" C"));
}

static void help() {
  Serial.println(F("scan [first last]      find servos (default 1..250, ~3 s)"));
  Serial.println(F("ping ID | status ID | pos ID"));
  Serial.println(F("move ID POS            smooth move, POS 100..1279, then keeps holding"));
  Serial.println(F("deg ID DEG             smooth move, degrees from the middle (about -100..+100)"));
  Serial.println(F("torque ID 0|1 | release ID (hold + torque off)"));
  Serial.println(F("setid OLD NEW          change an ID (connect ONE servo when OLD = 1)"));
  Serial.println(F("sync ID POS [ID POS..] move several servos at once (max 10)"));
  Serial.println(F("sweep ID [span_deg]    swing back and forth (default 50 deg), any key stops"));
}

static void runCommand(char *s) {
  char *tok[24];
  uint8_t n = 0;
  for (char *t = strtok(s, " \t"); t && n < 24; t = strtok(NULL, " \t")) tok[n++] = t;
  if (!n) return;
  long a = n > 1 ? strtol(tok[1], 0, 0) : 0, b = n > 2 ? strtol(tok[2], 0, 0) : 0;
  uint8_t id = (uint8_t)a;
  const char *c = tok[0];
  if (!strcmp(c, "scan")) {
    long first = n > 1 ? a : 1, last = n > 2 ? b : 250;
    uint8_t found = 0;
    for (long i = first; i <= last && i < 254; i++)
      if (ping(i, 1)) { printStatus(i); found++; }
    Serial.print(found); Serial.println(F(" servo(s) found"));
  } else if (!strcmp(c, "ping")) {
    Serial.println(ping(id) ? F("pong") : F("no reply"));
  } else if (!strcmp(c, "status") || !strcmp(c, "pos")) {
    printStatus(id);
  } else if (!strcmp(c, "move") || !strcmp(c, "deg")) {
    long target = !strcmp(c, "deg") ? (long)(POS_MID + b / 0.1754) : b;
    Serial.println(smoothMove(id, clampPos(target)) ? F("ok") : F("no reply"));
  } else if (!strcmp(c, "torque")) {
    if (!b) holdClear(id);
    Serial.println(setTorque(id, b != 0) ? F("ok") : F("no reply"));
  } else if (!strcmp(c, "release")) {
    uint16_t pos;
    holdClear(id);
    Serial.println(readPos(id, pos) && setGoal(id, pos) && setTorque(id, false) ? F("released") : F("no reply"));
  } else if (!strcmp(c, "setid")) {
    Serial.println(setId(id, (uint8_t)b) ? F("ID changed (power-cycle persistence: see docs/05)") : F("failed"));
  } else if (!strcmp(c, "sync")) {
    uint8_t ids[MAX_SYNC], count = 0;
    uint16_t goals[MAX_SYNC];
    for (uint8_t i = 1; i + 1 < n && count < MAX_SYNC; i += 2, count++) {
      ids[count] = (uint8_t)strtol(tok[i], 0, 0);
      goals[count] = clampPos(strtol(tok[i + 1], 0, 0));
      holdSet(ids[count], goals[count]);
    }
    uint8_t frame[3 * MAX_SYNC + 8];
    BUS.write(frame, buildSyncGoals(frame, ids, goals, count));    // broadcast: nobody answers
    Serial.println(F("sent"));
  } else if (!strcmp(c, "sweep")) {
    sweep(id, n > 2 ? (int)b : 50);
  } else if (!strcmp(c, "pwm")) {
    long deg = constrain(a, 0L, 180L);
    uint32_t pulse_us = 500 + ((uint32_t)deg * 2000UL) / 180UL;
    uint32_t duty = (pulse_us * 16383UL) / 20000UL;
    ledcWrite(PWM_SERVO_PIN, duty);
    Serial.print(F("PWM GPIO6 -> ")); Serial.print(deg); Serial.println(F(" deg"));
  } else {
    help();
  }
}

static char line[96];
static uint8_t lineLen = 0;

void setup() {
  Serial.begin(115200);
  while (!Serial && millis() < 3000) {}                            // native-USB boards (Leonardo, RP2040 ...)
  BUS_BEGIN();
  bool pwmOk = ledcAttach(PWM_SERVO_PIN, 50, 14);
  ledcWrite(PWM_SERVO_PIN, (1500UL * 16383UL) / 20000UL);          // center GPIO 6 MG996R at 90 deg
  Serial.print(F("KServoBus ready | PWM GPIO6="));
  Serial.println(pwmOk ? F("OK") : F("FAIL"));
}

void loop() {
  holdTick();
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\r' || ch == '\n') {
      if (lineLen) { line[lineLen] = 0; lineLen = 0; runCommand(line); }
    } else if (lineLen < sizeof(line) - 1) {
      line[lineLen++] = ch;
    }
  }
}
