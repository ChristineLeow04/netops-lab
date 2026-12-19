#!/usr/bin/env python3
"""Break the lab network on purpose — and mend it. (No real switch has this: it's the lab's fault port.)

    python3 lab/labctl.py fault sw2 uplink1 errors   # in-errors start climbing on sw2's uplink1
    python3 lab/labctl.py fault sw2 uplink2 down     # the link goes down: oper-status down
    python3 lab/labctl.py clear sw2 uplink1          # back to normal (the counters keep their value)
    python3 lab/labctl.py status                     # every fault, on both switches
"""
import argparse
import json
import sys
import urllib.request

SWITCHES = ("sw1", "sw2")


def call(switch, body=None):
    req = urllib.request.Request(f"http://{switch}:8080/faults", method="POST" if body else "GET",
                                 data=json.dumps(body).encode() if body else None)
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"{switch}: {json.load(e).get('error')}")
    except OSError as e:
        sys.exit(f"{switch}: can't reach the fault port ({e}). Run this inside the ws container.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fault", help="start a fault on a port")
    f.add_argument("switch", choices=SWITCHES)
    f.add_argument("port")
    f.add_argument("kind", choices=("errors", "down"))
    c = sub.add_parser("clear", help="end a port's fault")
    c.add_argument("switch", choices=SWITCHES)
    c.add_argument("port")
    sub.add_parser("status", help="show every fault")
    a = ap.parse_args()
    if a.cmd == "status":
        for s in SWITCHES:
            print(f"{s}: {call(s) or 'no faults'}")
    else:
        print(f"{a.switch}: {call(a.switch, {'port': a.port, 'kind': a.kind if a.cmd == 'fault' else 'clear'}) or 'no faults'}")


if __name__ == "__main__":
    main()
