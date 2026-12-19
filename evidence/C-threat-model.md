# Part C - Threat Model

## Scope

The system operates camera VLAN 165 on sw1 and sw2.
It includes GitHub, GitHub Actions, the workstation,
NETCONF, RESTCONF, gNMI, Prometheus, Grafana and
the automated remediation loop.

This threat model describes the system before hardening.

## Communication paths and trust boundaries

| Communication path | Credential | Permissions | Blast radius if compromised |
|---|---|---|---|
| User -> GitHub | Authenticated GitHub account | Read and push repository changes | Malicious code, intent or workflow changes affecting the entire lab |
| GitHub -> CI runner | GITHUB_TOKEN with write-all permissions | Broad repository write access | Repository resources and automation may be modified |
| Workstation -> switches (NETCONF) | Shared admin password | Read and modify configuration | Both switches, VLANs, ports and camera connectivity |
| Workstation -> switches (RESTCONF) | Shared admin password | Read and modify configuration | Both switches and their configuration |
| gnmic -> switches (gNMI) | Shared admin password | Read telemetry and modify configuration | Both switches, although telemetry only needs read access |
| Prometheus -> gnmic | None | Scrape telemetry metrics | Telemetry exposure or misleading metrics if the endpoint is compromised |
| Remediation loop -> Prometheus | None | Query telemetry | False measurements may trigger incorrect remediation decisions |
| Remediation loop -> Git | Local filesystem and Git repository access | Edit intent and create local commits | Unauthorized intent or repository changes if the process is compromised |
| Remediation loop -> pipeline | Local process access and pipeline admin credentials | Execute the deployment playbook | Configuration changes on both switches |
| Browser -> Grafana | None; anonymous Admin | View and administer Grafana | Dashboards, data sources and monitoring integrity |
| Browser -> Prometheus | None | Query collected metrics | Exposure of network telemetry |
| Grafana -> Prometheus | None | Query metrics for dashboards | Misleading monitoring or exposure of telemetry |

The Prometheus and Grafana browser ports are bound
to localhost, which limits direct external exposure.
Internal Docker network access remains a trust boundary.

The loop's intended authority is restricted to changing
cameras_uplink between uplink1 and uplink2. However,
the process itself has access to the mounted repository
and the deployment pipeline.

## Top five threats

| Rank | Threat | Communication path | Blast radius |
|---|---|---|---|
| 1 | Exposure of the shared administrator password | Workstation and gnmic -> switches | Full configuration access to both switches |
| 2 | Compromised CI workflow or mutable dependency | GitHub -> CI runner | Malicious code execution and possible repository modification |
| 3 | Excessive telemetry account privileges | gnmic -> switches | A compromised collector could modify both switches |
| 4 | Interception or impersonation of network endpoints | Workstation -> RESTCONF; gnmic -> switches | Credential exposure, misleading telemetry and unauthorized changes |
| 5 | Unauthenticated Grafana administrator access | Browser -> Grafana | Unauthorized dashboard and data-source modifications |

## Existing safeguards

- YANG validation rejects invalid intent.
- NETCONF confirmed commits provide automatic rollback.
- Serial deployment limits the spread of failures.
- Idempotency and drift checks verify configuration.
- The remediation loop uses error rates, alternative
  uplink health checks, cooldown and an allow-list.
- Automated intent changes are recorded in Git.

These safeguards improve operational reliability but
do not replace authentication, least privilege,
credential protection or transport security.
