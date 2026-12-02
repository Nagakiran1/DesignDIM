"""Give a BRAND-NEW servo its own ID. Connect exactly ONE servo (all new servos have ID 1).
    python python/examples/03_assign_id.py 5        # -> the connected servo becomes ID 5"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kservo import Bus, ServoError

new = int(sys.argv[1]) if len(sys.argv) > 1 else sys.exit(__doc__)
with Bus() as bus:
    found = bus.scan()
    if found != [1]:
        sys.exit("expected exactly one servo at ID 1 on the bus, found %s - connect only the new servo" % found)
    try:
        bus.set_id(1, new)               # unlock -> write -> ping the new ID -> relock
    except ServoError as e:
        sys.exit("failed: %s" % e)
    print("done - the servo now answers at ID", new, "(label it!)")
    print("scan:", bus.scan())
