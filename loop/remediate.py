#!/usr/bin/env python3
"""Keep cameras off a failing uplink through the intent pipeline."""

import argparse
import math
import pathlib
import re
import subprocess
import time

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
INTENT = ROOT / "intent/network.yaml"
INTENT_PATH = "intent/network.yaml"
PROMETHEUS = "http://prometheus:9090"

SWITCHES = ("sw1", "sw2")
OTHER = {"uplink1": "uplink2", "uplink2": "uplink1"}

EVERY = 15
THRESHOLD = 10.0
COOLDOWN = 60

RATE_QUERY = (
    'rate(ports_port_in_errors{port_name=~"uplink.*"}[1m])'
)
STATUS_QUERY = "ports_port_oper_status"

UPLINK_LINE = re.compile(
    rb"^cameras_uplink:[ \t]*(uplink1|uplink2)[ \t]*(?=\r?$)",
    re.M,
)


def log(msg):
    print(f"{time.strftime('%H:%M:%S')} loop: {msg}", flush=True)


def query(expr):
    """Return {(switch, port): value} from Prometheus."""
    r = requests.get(
        f"{PROMETHEUS}/api/v1/query",
        params={"query": expr},
        timeout=5,
    )
    r.raise_for_status()
    data = r.json()

    if data.get("status") != "success":
        raise ValueError("Prometheus query failed")

    values = {}
    for m in data["data"]["result"]:
        key = (m["metric"]["source"], m["metric"]["port_name"])
        value = float(m["value"][1])
        if key in values or not math.isfinite(value):
            raise ValueError("Invalid or duplicate telemetry")
        values[key] = value

    return values


def cameras_uplink():
    text = INTENT.read_bytes()
    matches = list(UPLINK_LINE.finditer(text))

    if len(matches) != 1:
        raise ValueError("Invalid cameras_uplink intent")

    return matches[0].group(1).decode()


def set_cameras_uplink(new):
    """Allow only one approved uplink value to change."""
    if new not in OTHER:
        raise ValueError("Forbidden uplink value")

    text = INTENT.read_bytes()
    matches = list(UPLINK_LINE.finditer(text))

    if len(matches) != 1:
        raise ValueError("Invalid cameras_uplink intent")

    match = matches[0]
    old = match.group(1).decode()

    if new != OTHER[old]:
        raise ValueError("Forbidden uplink change")

    updated = (
        text[:match.start(1)]
        + new.encode()
        + text[match.end(1):]
    )

    INTENT.write_bytes(updated)


def git(*args):
    return subprocess.run(
        [
            "git",
            "-c", "user.name=remediation loop",
            "-c", "user.email=loop@lab.invalid",
            *args,
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def run_pipeline():
    r = subprocess.run(
        ["ansible-playbook", "playbooks/deploy.yaml"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    recap = [
        line.strip()
        for line in r.stdout.splitlines()
        if "changed=" in line
    ]

    result = "succeeded" if r.returncode == 0 else "FAILED"
    log(f"pipeline {result}: " + " | ".join(recap))

    if r.returncode != 0:
        log(r.stdout[-2000:])
        log(r.stderr[-1000:])

    return r.returncode == 0


def complete_telemetry(rates, statuses):
    """Missing or invalid telemetry must not be treated as healthy."""
    for sw in SWITCHES:
        for port in OTHER:
            key = (sw, port)

            if key not in rates or key not in statuses:
                return False

            if rates[key] < 0 or statuses[key] not in (0, 1):
                return False

    return True


def healthy(port, rates, statuses):
    return all(
        statuses[(sw, port)] == 1
        and rates[(sw, port)] < THRESHOLD
        for sw in SWITCHES
    )


def apply_change(old, new, worst):
    """Commit intent, deploy it, and revert if deployment fails."""

    if git("status", "--porcelain", "--", INTENT_PATH):
        log("intent has uncommitted changes: refusing to act")
        return False

    if git("diff", "--cached", "--name-only"):
        log("staged changes exist: refusing to act")
        return False

    if cameras_uplink() != old:
        log("intent changed during decision: refusing to act")
        return False

    original = INTENT.read_bytes()
    set_cameras_uplink(new)

    try:
        git(
            "commit",
            "-m",
            f"loop: move cameras {old} to {new} "
            f"({worst:.2f} errors/s)",
            "--", INTENT_PATH,
        )
    except subprocess.CalledProcessError:
        INTENT.write_bytes(original)
        raise

    commit = git("rev-parse", "HEAD")
    log(f"intent committed: {commit[:7]}")

    if run_pipeline():
        return True

    log("deployment failed: reverting intent")
    git("revert", "--no-edit", commit)
    log("intent reverted in Git")

    if run_pipeline():
        log("previous network configuration restored")
    else:
        log("recovery pipeline FAILED: manual intervention required")

    raise RuntimeError("deployment failed; loop stopped for safety")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="decide, but change nothing",
    )
    args = ap.parse_args()

    last_action = None

    log(
        f"watching every {EVERY}s; "
        f"threshold={THRESHOLD} errors/s; "
        f"cooldown={COOLDOWN}s; "
        f"dry-run={args.dry_run}"
    )

    while True:
        try:
            up = cameras_uplink()
            new = OTHER[up]

            rates = query(RATE_QUERY)
            statuses = query(STATUS_QUERY)

        except (
            requests.RequestException,
            ValueError,
            KeyError,
            TypeError,
        ) as e:
            log(f"invalid or unavailable data ({e}): doing nothing")
            time.sleep(EVERY)
            continue

        if not complete_telemetry(rates, statuses):
            log("missing or invalid telemetry: doing nothing")
            time.sleep(EVERY)
            continue

        worst = max(rates[(sw, up)] for sw in SWITCHES)

        if worst <= THRESHOLD:
            log(f"{up} looks fine ({worst:.2f} errors/s)")

        elif not healthy(new, rates, statuses):
            log(
                f"{up} failing ({worst:.2f} errors/s), "
                f"but {new} is unhealthy: NOT moving"
            )

        elif (
            last_action is not None
            and time.monotonic() - last_action < COOLDOWN
        ):
            remaining = COOLDOWN - (
                time.monotonic() - last_action
            )
            log(f"cooldown active ({remaining:.0f}s): NOT moving")

        elif args.dry_run:
            log(
                f"DRY-RUN: would move cameras from {up} to {new} "
                f"({worst:.2f} errors/s)"
            )

        else:
            log(
                f"{up} failing ({worst:.2f} errors/s): "
                f"moving cameras to healthy {new}"
            )

            if apply_change(up, new, worst):
                last_action = time.monotonic()
                log(f"cooldown started ({COOLDOWN}s)")

        time.sleep(EVERY)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("stopped")
    except (RuntimeError, subprocess.CalledProcessError) as e:
        log(f"STOPPED: {e}")
        raise SystemExit(1)
