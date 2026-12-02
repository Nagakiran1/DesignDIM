"""The whole protocol in 12 lines of pyserial: read the position of servo ID 1, then move it. Edit the port name."""
import serial

def pkt(i, inst, p=b""):
    body = bytes([i, len(p) + 2, inst]) + p
    return b"\xff\xff" + body + bytes([~sum(body) & 0xFF])

s = serial.Serial("COM3", 117647, timeout=0.05)          # 8N1
s.write(pkt(1, 2, bytes([0x24, 2])))                      # READ 2 bytes at 0x24 = present position
r = s.read(8)                                             # FF FF 01 04 00 lo hi CHK
print("position", r[5] | r[6] << 8)
s.write(pkt(1, 3, bytes([0x1E, 0xB1, 0x02])))             # WRITE goal 689 (little-endian); torque switches on by itself
