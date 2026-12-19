#!/usr/bin/env python3
"""A quick look at both switches: VLANs, and each port's state and counters — read over RESTCONF.

    python3 tools/netstat.py
"""
import os

import requests
import urllib3

USER = "admin"
PASSWORD = os.environ.get("LAB_ADMIN_PASSWORD", "Teras-x7Kq-p2Wv-2026")
urllib3.disable_warnings()  # the switches' certificates are self-signed


def get(switch, path):
    r = requests.get(f"https://{switch}/restconf/data/example-vlans:{path}", auth=(USER, PASSWORD),
                     headers={"Accept": "application/yang-data+json"}, verify=False, timeout=5)
    r.raise_for_status()
    return r.json()


def main():
    for sw in ("sw1", "sw2"):
        vlans = get(sw, "vlans")["example-vlans:vlans"]["vlan"]
        ports = get(sw, "ports")["example-vlans:ports"]["port"]
        print(f"{sw}  VLANs: " + ", ".join(f"{v['id']} {v['name']}" for v in vlans))
        print(f"     {'port':8} {'status':6} {'access':6} {'trunk':12} {'in-errors':>9} {'in-octets':>12}")
        for p in ports:
            trunk = ",".join(str(t) for t in p.get("trunk-vlans", [])) or "-"
            print(f"     {p['name']:8} {p['oper-status']:6} {str(p.get('access-vlan', '-')):6} {trunk:12} "
                  f"{p['in-errors']:>9} {p['in-octets']:>12}")


if __name__ == "__main__":
    main()
