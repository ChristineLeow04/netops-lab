#!/usr/bin/env python3
"""The closed loop: keep the cameras off a failing uplink.

Every 15 seconds it asks Prometheus how the uplink carrying the cameras is doing. If that uplink is
taking errors, it changes the intent so the cameras use the other uplink, and runs the pipeline.
It never touches a switch itself: the pipeline does that, the same way as for a person's change.

    python3 loop/remediate.py              # run it; Ctrl-C to stop
    python3 loop/remediate.py --dry-run    # decide, and say so, but change nothing

This first version works — and has problems you'll find, and fix, in Part B.
"""
import argparse
import pathlib
import re
import subprocess
import time

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
INTENT = ROOT / "intent/network.yaml"
PROMETHEUS = "http://prometheus:9090"
SWITCHES = ("sw1", "sw2")
OTHER = {"uplink1": "uplink2", "uplink2": "uplink1"}
EVERY = 15        # seconds between checks
THRESHOLD = 100   # errors


def log(msg):
    print(f"{time.strftime('%H:%M:%S')} loop: {msg}", flush=True)


def query(expr):
    """Run a PromQL query. Returns {(switch, port): value}."""
    r = requests.get(f"{PROMETHEUS}/api/v1/query", params={"query": expr}, timeout=5)
    r.raise_for_status()
    return {(m["metric"]["source"], m["metric"]["port_name"]): float(m["value"][1]) for m in r.json()["data"]["result"]}


def cameras_uplink():
    return re.search(r"^cameras_uplink:\s*(\S+)", INTENT.read_text(), re.M).group(1)


def set_cameras_uplink(new):
    """Change one line of the intent — the only thing this loop may change."""
    text = INTENT.read_text()
    INTENT.write_text(re.sub(r"^cameras_uplink:\s*\S+", f"cameras_uplink: {new}", text, count=1, flags=re.M))


def run_pipeline():
    r = subprocess.run(["ansible-playbook", "playbooks/deploy.yaml"], cwd=ROOT, capture_output=True, text=True)
    recap = [line for line in r.stdout.splitlines() if "changed=" in line]
    log("pipeline " + ("succeeded" if r.returncode == 0 else "FAILED") + ": " + " | ".join(x.split(":")[0].strip() + " " + x.split(":")[1].strip() for x in recap))
    return r.returncode == 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="decide, but change nothing")
    a = ap.parse_args()
    log(f"watching the cameras uplink every {EVERY} s (threshold: {THRESHOLD} errors)")
    while True:
        up = cameras_uplink()
        try:
            errors = query("ports_port_in_errors")
        except requests.RequestException as e:
            log(f"can't ask Prometheus ({e.__class__.__name__}): doing nothing")
            time.sleep(EVERY)
            continue
        worst = max(errors.get((sw, up), 0) for sw in SWITCHES)
        if worst > THRESHOLD:
            new = OTHER[up]
            log(f"{up} has {worst:.0f} errors: moving the cameras to {new}")
            if not a.dry_run:
                set_cameras_uplink(new)
                run_pipeline()
        else:
            log(f"{up} looks fine ({worst:.0f} errors)")
        time.sleep(EVERY)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("stopped")
