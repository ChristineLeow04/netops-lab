#!/usr/bin/env python3
"""Turn the intent into each switch's configuration, and check it against the YANG model.

    python3 tools/render.py sw1        # print sw1's configuration
    python3 tools/render.py --check    # render both switches, and check each with yanglint
"""
import argparse
import pathlib
import subprocess
import sys
import tempfile

import jinja2
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent


def render(switch):
    intent = yaml.safe_load((ROOT / "intent/network.yaml").read_text())
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(ROOT / "templates"), trim_blocks=True,
                             undefined=jinja2.StrictUndefined)
    return env.get_template("vlans.xml.j2").render(**intent, switch=switch)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("switch", nargs="?", choices=("sw1", "sw2"))
    ap.add_argument("--check", action="store_true", help="check both switches' configuration with yanglint")
    a = ap.parse_args()
    if not a.check:
        print(render(a.switch or "sw1"))
        return
    ok = True
    for sw in ("sw1", "sw2"):
        with tempfile.NamedTemporaryFile("w", suffix=".xml") as f:
            f.write(render(sw))
            f.flush()
            r = subprocess.run(["yanglint", "-t", "config", str(ROOT / "schema/example-vlans.yang"), f.name],
                               capture_output=True, text=True)
        print(f"{sw}: {'valid' if r.returncode == 0 else 'INVALID'}")
        if r.returncode:
            print(r.stderr.replace(f.name, f"{sw}'s configuration"), end="")
            ok = False
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
