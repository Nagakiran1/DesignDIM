"""Swing EVERY servo on the bus +-25 degrees around the middle, together, until Ctrl-C.
One SYNC_WRITE per 40 ms moves all of them in small steps (the servo has no speed setting, so steps must be small)."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kservo import Bus, deg_to_pos, ramp, STEP, STEP_DT

SPAN_DEG = 25
IDS = None                               # e.g. [1, 2, 3]; None = scan IDs 1..250 first (about 1 s)

with Bus() as bus:
    ids = IDS or bus.scan()
    if not ids:
        sys.exit("no servo found")
    print("moving", ids, "- Ctrl-C to stop")
    try:
        bus.sync_goto({i: bus.position(i) for i in ids})        # hold where they are: torque on, no jump
        while True:
            for target in (deg_to_pos(-SPAN_DEG), deg_to_pos(SPAN_DEG)):
                start = {i: bus.position(i) for i in ids}
                steps = max(len(ramp(start[i], target, STEP)) for i in ids)
                for k in range(1, steps + 1):
                    bus.sync_goto({i: start[i] + (target - start[i]) * k // steps for i in ids})
                    time.sleep(STEP_DT)
    except KeyboardInterrupt:
        pass
    finally:
        for i in ids:
            bus.release(i)               # hold, then torque off
        print("released")
