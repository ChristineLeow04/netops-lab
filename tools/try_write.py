#!/usr/bin/env python3
"""Can this account change a switch? Tries one harmless change over NETCONF, RESTCONF and gNMI.

It adds VLAN 4094 ("probe") and, if that worked, removes it again at once.

    python3 tools/try_write.py monitor        # asks for the password
    python3 tools/try_write.py admin --switch sw2
"""
import argparse
import getpass
import logging
import sys

import requests
from ncclient import manager
from ncclient.operations import RPCError
from pygnmi.client import gNMIclient

logging.disable(logging.CRITICAL)
VLAN = '<vlans xmlns="urn:example:vlans"><vlan{op}><id>4094</id>{name}</vlan></vlans>'
CONFIG = '<config xmlns="urn:ietf:params:xml:ns:netconf:base:1.0" xmlns:nc="urn:ietf:params:xml:ns:netconf:base:1.0">{}</config>'


def netconf(sw, user, pw):
    with manager.connect(host=sw, port=830, username=user, password=pw, hostkey_verify=False,
                         look_for_keys=False, allow_agent=False, timeout=10) as m:
        try:
            m.edit_config(target="candidate", config=CONFIG.format(VLAN.format(op="", name="<name>probe</name>")))
        except RPCError as e:
            return f"refused ({e.tag}: {e.message})"
        m.discard_changes()
        return "ACCEPTED (and discarded: the candidate was never committed)"


def restconf(sw, user, pw):
    url = f"https://{sw}/restconf/data/example-vlans:vlans"
    r = requests.post(url, auth=(user, pw), json={"example-vlans:vlan": [{"id": 4094, "name": "probe"}]},
                      headers={"Content-Type": "application/yang-data+json"}, verify=f"/certs/{sw}.crt", timeout=10)
    if r.status_code >= 300:
        return f"refused (HTTP {r.status_code})"
    requests.delete(f"{url}/vlan=4094", auth=(user, pw), verify=f"/certs/{sw}.crt", timeout=10)
    return f"ACCEPTED (HTTP {r.status_code}; removed again)"


def gnmi(sw, user, pw):
    with gNMIclient(target=(sw, 9339), username=user, password=pw, insecure=True) as gc:
        try:
            gc.set(update=[("/vlans/vlan[id=4094]", {"name": "probe"})], encoding="json_ietf")
        except Exception as e:  # pygnmi wraps the gRPC error
            return f"refused ({str(e).split('Error: ')[-1]})"
        gc.set(delete=["/vlans/vlan[id=4094]"], encoding="json_ietf")
        return "ACCEPTED (removed again)"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("user")
    ap.add_argument("--switch", default="sw1", choices=("sw1", "sw2"))
    a = ap.parse_args()
    pw = getpass.getpass(f"{a.user}'s password: ") if sys.stdin.isatty() else sys.stdin.readline().strip()
    for name, fn in (("NETCONF ", netconf), ("RESTCONF", restconf), ("gNMI    ", gnmi)):
        try:
            print(f"{a.switch} {name} as {a.user}: {fn(a.switch, a.user, pw)}")
        except Exception as e:
            print(f"{a.switch} {name} as {a.user}: couldn't try ({str(e).splitlines()[0][:100]})")


if __name__ == "__main__":
    main()
