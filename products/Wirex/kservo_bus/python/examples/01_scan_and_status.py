"""Find every servo on the bus and print its live status. Run from anywhere:  python python/examples/01_scan_and_status.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kservo import Bus

with Bus() as bus:                       # Bus("COM3") to choose the port yourself
    ids = bus.scan()
    print("servos found at ID:", ids or "none")
    for i in ids:
        print(i, bus.status(i))          # {'torque': 0, 'goal': 799, 'pos': 799, 'deg': 19.3, 'load': 2, 'volt': 4.6, 'temp': 32}
