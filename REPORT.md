# Weeks 10–12 lab report — the camera network

- Last 4 digits of your student ID: 4965
- Your cameras VLAN (100 + NN): 165
- Repository link: https://github.com/ChristineLeow04/netops-lab

Put command output in `evidence/` as the steps ask, and refer to it here. Keep each answer short:
a few sentences, and the evidence that backs it.

## Part A · Build (Week 10)

Evidence: `evidence/A-bad-intents.txt`, `evidence/A-deploy-1.txt`, `evidence/A-deploy-2.txt`,
`evidence/A-rollback.txt`, `evidence/A-drift.txt`.

Green CI: https://github.com/ChristineLeow04/netops-lab/actions/runs/50450096755

Red CI: https://github.com/ChristineLeow04/netops-lab/actions/runs/50450600721

**A1. Your second deploy changed nothing. What in the playbook makes that true, and why does a pipeline that runs on every push depend on it?**

The playbook compares each switch with the intent using `netconf_config` in check mode. Its apply block runs only when `plan.changed` is true, and the permanent confirmation uses the same condition. On the second deploy, both switches reported `changed=0`, demonstrating idempotency. A pipeline triggered by every push needs this behaviour to avoid repeatedly changing a network that already matches its intent. Evidence: `evidence/A-deploy-1.txt` and `evidence/A-deploy-2.txt`.

**A2. The playbook changes sw2 before sw1, one at a time, and stops at the first failure. What does that protect you from, and what does it cost?**

The inventory order deploys sw2 before sw1, while `serial: 1` and `max_fail_percentage: 0` stop the rollout after a failure instead of changing all switches. This limits the blast radius of a faulty change. The trade-off is a slower sequential rollout; if one device fails after an earlier device has been updated, the network can also remain temporarily inconsistent. Evidence: `playbooks/deploy.yaml` and `evidence/A-deploy-1.txt`.

**A3. When you skipped the confirm, both switches put themselves back. Which failure does that guard against that the verify task can't?**

A confirmed commit automatically reverses an unconfirmed change if the automation client crashes, loses access, or cannot reach the final confirmation step. The verify task checks the intended state only while the playbook can continue running; it cannot protect the switch if the client disappears after applying the change. In our 30-second experiment, both switches rolled back automatically when confirmation was skipped. Evidence: `evidence/A-rollback.txt`.

**A4. The drift you found: did you enforce the intent, or update it? Why — and when would the other choice have been right?**

I enforced the original intent because VLAN 99 and the change of sw2 eth2 to VLAN 99 were temporary, unapproved manual edits. The drift playbook detected them, and deployment removed VLAN 99 and returned eth2 to VLAN 10 while leaving sw1 unchanged. Updating the intent would be appropriate if the manual change had been approved as a permanent requirement. Evidence: `evidence/A-drift.txt`.

**A5. Your CI starts its own switches. Why test against those, and not the real ones?**

The CI workflow uses temporary Docker switches so it can exercise the full configuration pipeline reproducibly without disrupting an operational network. The green run verified deployment and idempotency; the red run rejected the invalid name `Users` during YANG validation, before any deployment step. These tests reduce deployment risk, although real hardware still requires separate validation.

## Part B · Watch and react (Week 11)

Evidence: `evidence/B-series.txt`, `telemetry/grafana/dashboards/camera-network.json` (your
dashboard), a screenshot `evidence/B-dashboard.png`, `evidence/B-loop-first.txt`, `evidence/B-loop.txt`,
and `git log` showing the loop's commits.

**B1.** How many series does each metric have in your lab, and which labels make them? Estimate the
total for a site of 200 switches with 48 ports each, and say what would happen to that number if
gnmic added a label whose value changes every sample.

Each of the four port metrics (in-errors, in-octets, out-octets and oper-status) has 10 series: six ports on sw1 and four on sw2. The source and port_name labels distinguish the switches and ports, while __name__ identifies the metric. Other labels include job, instance and subscription_name.

For 200 switches with 48 ports each, there would be 9,600 series per metric, or 38,400 series across the four metrics, excluding collector and scrape metrics. A label that changes every sample would continuously create new time series, increasing cardinality, memory consumption and storage requirements.

Evidence: evidence/B-series.txt.



**B2.** In Step 3, after you'd moved the cameras back, the first loop (in dry run) wanted to move them
off uplink1 again, though the link was repaired. Why? What does `rate()` tell you that the counter
itself doesn't?

The original loop used the accumulated error counter. After the fault was cleared, uplink1 still had 5,715 historical errors, exceeding the threshold of 100. The dry-run loop therefore continued recommending an unnecessary failover.

The rate() function calculates the average increase per second over a time window, rather than the accumulated total. After the repaired link stopped producing errors, the improved loop reported 0.00 errors/s and correctly stayed on uplink1.

Evidence: evidence/B-loop-first.txt and evidence/B-loop.txt.



**B3.** Your loop changes the intent and runs the pipeline; it never writes to a switch. Name two
things that buys you.

First, using the existing pipeline allows automated changes to benefit from the same validation, confirmed commits, verification and idempotency controls as manual changes.

Second, keeping the intent in Git provides a consistent source of truth and an auditable history of automated decisions. Changes can be reviewed and reverted instead of creating undocumented configuration drift.

Evidence: playbooks/deploy.yaml, loop/remediate.py and automated commits e77d573 and 05b176c.



**B4.** What may your loop change, and what must it never be allowed to do? Point to the lines of
code that enforce it.

The loop may only change cameras_uplink in intent/network.yaml between uplink1 and uplink2. It must never directly modify switch configurations, VLAN definitions, credentials, other intent fields or unrelated repository files.

In loop/remediate.py, OTHER defines the permitted uplinks, UPLINK_LINE restricts the accepted intent line, and set_cameras_uplink() validates the new value and replaces only the matched uplink value. apply_change() checks for uncommitted intent changes and commits only intent/network.yaml. The healthy() and complete_telemetry() functions prevent failover to an unhealthy alternative or decisions based on missing telemetry.

Evidence: loop/remediate.py and evidence/B-loop.txt.



**B5.** Your threshold and your cooldown: how did you choose each value? What goes wrong if each is
too small, and if it's too large?

I used a threshold of 10 errors/s because the healthy links reported approximately 0 errors/s, while the injected faults produced rates approaching 50 errors/s. The first automatic failover occurred at 11.14 errors/s. A threshold that is too low could trigger unnecessary failovers during minor error bursts, while one that is too high could leave cameras on a failing link.

I selected a 60-second cooldown to allow the network and the one-minute telemetry window to settle after deployment. A cooldown that is too short could cause repeated switching or oscillation, while one that is too long could delay recovery when another link fails.

The loop successfully moved the cameras to uplink2, refused to move while uplink1 was unhealthy, and returned to uplink1 at 48.40 errors/s after the alternative became healthy and the cooldown had elapsed.

Evidence: evidence/B-loop.txt. The cooldown was initiated during testing, but its independent blocking behaviour and the deployment-failure Git revert mechanism were not separately exercised.

## Part C · Secure (Week 12)

Evidence: `evidence/C-threat-model.md`, `evidence/C-gitleaks-before.txt`,
`evidence/C-findings.md`, `evidence/C-proof.txt`, and
`evidence/C-grafana-login.png`.

Green security CI: https://github.com/ChristineLeow04/netops-lab/actions/runs/50459814575

**C1. Your top threat, and the fix that answers it.**

My highest-ranked threat was exposure of the shared switch administrator
password through the repository and its Git history. Anyone obtaining
that credential could modify both switches over the management APIs.
I rotated the credentials, moved them into a Git-ignored `.env` file,
removed hardcoded passwords, and used environment variables for the
workstation and telemetry collector. The original credential must no
longer authenticate. Evidence: `evidence/C-threat-model.md`,
`evidence/C-findings.md` and commit `fc8dc1a`.

**C2. Would Gitleaks have found Teras-Lab-2026?**

No. The scratch-directory experiment scanned 26 bytes and reported
"no leaks found" for `Teras-Lab-2026`. By contrast, the baseline Git
history scan found five occurrences of the original administrator
credential. This demonstrates that a scanner's detection rules do not
identify every weak or human-chosen password. Secret scanning must
be combined with manual review, strong password generation and
credential rotation. Evidence: `evidence/C-gitleaks-before.txt` and
`evidence/C-proof.txt`.

**C3. After the fixes, which credential has the largest blast radius?**

The switch administrator password still has the largest blast radius
among the lab service credentials. The same administrator account can
modify configuration on both switches, which is necessary for the
existing two-switch Ansible deployment and confirmed-commit workflow.
The monitor account has been restricted to read-only telemetry, and
CI creates separate disposable credentials. In a production system,
per-device credentials and narrower role-based permissions would
further reduce the administrator credential's scope.

**C4. What is the risk of gNMI without TLS, and what is needed?**

An attacker on the network path between gnmic and a switch could
observe telemetry and authentication traffic, intercept or modify
messages, or impersonate a device. Switching gnmic to the read-only
monitor account reduces the effect of credential compromise but does
not provide transport confidentiality or integrity. Enabling TLS
would require TLS support on the switch's gNMI server, appropriate
server certificates and trusted CA material, and gnmic configured
to verify the server certificate instead of using insecure transport.
Mutual TLS could additionally authenticate the client.

**C5. Trace an error burst through the remediation loop.**

A fault on uplink1 increases the switch's in-errors counter. The
switch sends the data to gnmic over gNMI using the read-only monitor
account; Prometheus scrapes gnmic, and the remediation loop queries
Prometheus. The loop checks the error rate rather than the accumulated
counter, verifies that telemetry is complete, checks the alternative
uplink's health and respects the cooldown. It then changes only
`cameras_uplink` in the Git-tracked intent and invokes the Ansible
pipeline.

The pipeline renders the intended configuration, validates it
against the YANG model, deploys sequentially through NETCONF, uses
confirmed commits, verifies the result and confirms successful
changes. Git records the automated decision, while CI provides
repeatable validation with restricted repository permissions and
temporary lab credentials. Without the rate and health checks,
the loop could fail over unnecessarily or choose an unhealthy link;
without the intent and pipeline controls, it could introduce
unvalidated or unaudited device changes. Evidence:
`evidence/B-loop.txt`, `loop/remediate.py`,
`playbooks/deploy.yaml` and the green security CI run.

## AI use

ChatGPT (OpenAI) was used to explain lab concepts, guide configuration and Ansible/CI implementation, troubleshoot terminal output, and help draft and review Part A report answers. I ran and checked the experiments and GitHub workflows, verified the results, and retained responsibility for the submitted work. (Level 3: AI use declared.)

For Part B, I used ChatGPT to assist with Grafana configuration,
Python remediation loop implementation, troubleshooting, interpretation
of telemetry, and drafting the report answers. I executed the lab
commands, performed the fault experiments, collected the evidence,
and verified the resulting network configurations and Git commits.

For Part C, I used ChatGPT to assist with threat modelling,
identifying security weaknesses, implementing and troubleshooting
credential management, least privilege, certificate verification,
dependency pinning, CI permissions and Grafana authentication,
and drafting the security analysis. I executed the tests, inspected
the logs and evidence, and verified the GitHub CI result. I retain
responsibility for explaining and defending the work.
