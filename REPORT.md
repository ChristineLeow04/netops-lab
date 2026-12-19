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

Evidence: `evidence/C-threat-model.md`, `evidence/C-gitleaks-before.txt`, `evidence/C-findings.md`,
`evidence/C-proof.txt`, and a link to a green CI run after your fixes.

**C1.** Your top threat, and the fix that answers it.

**C2.** gitleaks found the starter's password. Would it have found `Teras-Lab-2026`? Try it, and say
what that tells you about relying on a scanner.

**C3.** After your fixes, which credential has the largest blast radius? Why can't you make it
smaller?

**C4.** gNMI in this lab still runs without TLS. What could someone on the path between gnmic and a
switch do, and what would you need to turn TLS on?

**C5.** Follow one error burst on uplink1 all the way round the loop: each arrow it crosses, the
check on that arrow (from Parts A, B or C), and what would happen without that check.

## AI use

ChatGPT (OpenAI) was used to explain lab concepts, guide configuration and Ansible/CI implementation, troubleshoot terminal output, and help draft and review Part A report answers. I ran and checked the experiments and GitHub workflows, verified the results, and retained responsibility for the submitted work. (Level 3: AI use declared.)

For Part B, I used ChatGPT to assist with Grafana configuration,
Python remediation loop implementation, troubleshooting, interpretation
of telemetry, and drafting the report answers. I executed the lab
commands, performed the fault experiments, collected the evidence,
and verified the resulting network configurations and Git commits.
