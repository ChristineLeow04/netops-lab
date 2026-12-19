# netops-lab — the camera network

WIC2005 Weeks 10–12 lab. The instructions are on the course website, on the Lab tabs of
Weeks 10 (Part A), 11 (Part B) and 12 (Part C).

Two lab switches carry a cameras VLAN between them. Everything about them lives in this repository:

| Path | What it is |
|---|---|
| `intent/network.yaml` | The intent: the source of truth. Change the network by changing this file |
| `schema/example-vlans.yang` | The YANG model the intent must fit (Week 8's, plus counters) |
| `templates/vlans.xml.j2` | Turns the intent into each switch's configuration |
| `tools/render.py` | Renders the template, and checks the result with yanglint |
| `inventory.yaml`, `ansible.cfg` | The switches Ansible manages, and how it logs in |
| `playbooks/deploy.yaml` | The pipeline: plan, apply, verify, confirm — one switch at a time |
| `playbooks/drift.yaml` | Has anyone changed a switch by hand? |
| `telemetry/` | gnmic, Prometheus and Grafana: streaming telemetry and dashboards |
| `loop/remediate.py` | The closed loop: keeps the cameras off a failing uplink |
| `.github/workflows/ci.yaml` | The checks that run on every push |
| `tools/netstat.py` | A quick look at both switches |
| `tools/try_write.py` | Can this account change a switch? |
| `lab/` | The lab switches, and `labctl.py`, which breaks them on purpose |
| `compose.yaml` | Starts it all |
| `REPORT.md` | Your answers and evidence |

```bash
docker compose up -d --build     # start everything (the first time takes a few minutes)
docker compose exec ws bash      # a shell in the workstation: work in here
docker compose down              # stop everything (the switches forget their configuration)
```

Grafana: http://localhost:3001 · Prometheus: http://localhost:9090
