// KServoProto.h - packet building / parsing for the KPOWER-style 4-wire serial bus servo.
// Dynamixel-1.0-style frames:  request  FF FF ID LEN INST PARAM...  CHK
//                              reply    FF FF ID LEN ERR  PARAM...  CHK      LEN = nParams + 2, CHK = ~(ID+LEN+INST+PARAMS)
// No Arduino dependencies on purpose: tests/host_test.cpp compiles this file on a PC and checks it against bytes
// captured from a real servo. 16-bit values are little-endian.
#pragma once
#include <stdint.h>

namespace kservo {

const uint8_t BROADCAST = 0xFE;
const uint8_t INST_PING = 0x01, INST_READ = 0x02, INST_WRITE = 0x03, INST_REG_WRITE = 0x04, INST_ACTION = 0x05,
              INST_SYNC_WRITE = 0x83;
const uint8_t R_ID = 0x03, R_TORQUE = 0x18, R_GOAL = 0x1E, R_POS = 0x24, R_VOLT = 0x2A, R_TEMP = 0x2B, R_LOCK = 0x2F;
const uint16_t POS_MIN = 100, POS_MAX = 1279, POS_MID = 689;   // range the tested horn reaches; 1 unit = 0.1754 deg
const uint8_t MAX_PARAMS = 34;                                  // longest reply payload we accept
const uint8_t MAX_SYNC = 10;                                    // servos per SYNC_WRITE frame we build

inline uint8_t checksum(const uint8_t *p, uint8_t n) {          // p points at ID, n = bytes from ID to the last param
  uint8_t s = 0;
  while (n--) s += *p++;
  return (uint8_t)~s;
}

inline uint16_t clampPos(long pos) { return pos < POS_MIN ? POS_MIN : (pos > POS_MAX ? POS_MAX : (uint16_t)pos); }

// out must hold n + 6 bytes; returns the frame length
inline uint8_t build(uint8_t *out, uint8_t id, uint8_t inst, const uint8_t *params, uint8_t n) {
  out[0] = out[1] = 0xFF;
  out[2] = id;
  out[3] = n + 2;
  out[4] = inst;
  for (uint8_t i = 0; i < n; i++) out[5 + i] = params[i];
  out[5 + n] = checksum(out + 2, n + 3);
  return n + 6;
}

// SYNC_WRITE of the goal register for `count` servos (<= MAX_SYNC); out must hold 3 * count + 8 bytes
inline uint8_t buildSyncGoals(uint8_t *out, const uint8_t *ids, const uint16_t *goals, uint8_t count) {
  uint8_t p[2 + 3 * MAX_SYNC], n = 0;
  p[n++] = R_GOAL;
  p[n++] = 2;
  for (uint8_t i = 0; i < count; i++) {
    uint16_t g = clampPos(goals[i]);
    p[n++] = ids[i];
    p[n++] = g & 0xFF;
    p[n++] = g >> 8;
  }
  return build(out, BROADCAST, INST_SYNC_WRITE, p, n);
}

struct Reply {
  uint8_t id, err, n;                 // n = number of parameter bytes in data[]
  uint8_t data[MAX_PARAMS];
};

// Feed received bytes one by one; true = a complete, checksum-valid status packet is in `r`.
class Parser {
 public:
  void reset() { n_ = 0; }
  bool feed(uint8_t b, Reply &r) {
    if (n_ < 2) {                                        // hunting for FF FF
      n_ = (b == 0xFF) ? n_ + 1 : 0;
      return false;
    }
    if (n_ == 2 && b == 0xFF) return false;              // extra FF in front of the header: stay in sync
    buf_[n_++] = b;
    if (n_ == 4 && (buf_[3] < 2 || buf_[3] > MAX_PARAMS + 2)) { reset(); return false; }   // implausible LEN
    if (n_ < 4 || n_ < (uint8_t)(4 + buf_[3])) return false;
    uint8_t total = n_, len = buf_[3];
    reset();
    if (checksum(buf_ + 2, total - 3) != buf_[total - 1]) return false;
    r.id = buf_[2];
    r.err = buf_[4];
    r.n = len - 2;
    for (uint8_t i = 0; i < r.n; i++) r.data[i] = buf_[5 + i];
    return true;
  }
 private:
  uint8_t buf_[4 + MAX_PARAMS + 2];
  uint8_t n_ = 0;
};

}  // namespace kservo
