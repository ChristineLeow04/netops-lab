# Part C - Security Audit Findings

## Baseline scan

Tool: Gitleaks v8.28.0
Commits scanned: 9
Leaks detected: 5
Rule: generic-api-key
Original commit: b2cd026

Evidence: evidence/C-gitleaks-before.txt

## F1 - Hardcoded credentials

Location:
- compose.yaml: lines 14-15 and 25-26
- inventory.yaml: line 12
- telemetry/gnmic.yaml: line 3
- tools/netstat.py: line 12

Risk:
Anyone with access to the repository or its Git
history could obtain the shared administrator
password and modify both switches.

Fix:
Rotate the passwords, store them in an ignored
.env file, use environment variables and provide
an empty .env.example.

## F2 - Excessive telemetry privileges

Location:
- telemetry/gnmic.yaml: lines 2-3

Risk:
A compromised telemetry collector could modify
switch configurations instead of only reading
operational data.

Fix:
Use the read-only monitor account and prove that
write operations are refused over NETCONF,
RESTCONF and gNMI.

## F3 - Disabled certificate verification

Location:
- tools/netstat.py: lines 13 and 18

Risk:
An attacker impersonating a RESTCONF endpoint
could intercept credentials or provide false
network information.

Fix:
Enable HTTPS certificate verification using
the corresponding switch certificate in /certs.

## F4 - Unpinned dependencies

Location:
- compose.yaml: Prometheus and Grafana image tags
- lab/Dockerfile: line 2
- ws/Dockerfile: line 2
- ws/requirements.txt: lines 3-7
- .github/workflows/ci.yaml: line 10

Risk:
Mutable image tags, package versions and action
references could introduce unexpected or malicious
code without a repository change.

Fix:
Pin images and Python packages to exact versions,
and GitHub Actions to full commit SHAs.

## F5 - Excessive CI token permissions

Location:
- .github/workflows/ci.yaml: line 4

Risk:
A compromised workflow or dependency could abuse
the broadly privileged GitHub token to modify
repository resources.

Fix:
Restrict permissions to contents: read.
Generate temporary passwords inside the CI job
because its switches are disposable and isolated.
This avoids sharing the local lab credentials.

## F6 - Anonymous Grafana administrator access

Location:
- compose.yaml: grafana.environment

Risk:
Anyone who can reach Grafana could modify
dashboards, data sources and monitoring settings
without authentication.

Fix:
Disable anonymous access, restore the login form
and obtain the administrator password from .env.

## Scanner limitations

Gitleaks detected five occurrences of the shared
administrator password but did not identify the
other security weaknesses or the weak monitor
password.

Manual inspection is therefore necessary alongside
automated secret scanning.

## Residual risks

The lab's gNMI transport does not support TLS.
NETCONF host-key verification also requires
further attention. Dependency version tags
improve reproducibility but are not equivalent
to immutable image digests.

Historical credentials remain in the starter
commit, so password rotation is essential.
