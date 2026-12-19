# Weeks 10–12 lab report — the camera network

- Last 4 digits of your student ID:
- Your cameras VLAN (100 + NN):
- Repository link:

Put command output in `evidence/` as the steps ask, and refer to it here. Keep each answer short:
a few sentences, and the evidence that backs it.

## Part A · Build (Week 10)

Evidence: `evidence/A-bad-intents.txt`, `evidence/A-deploy-1.txt`, `evidence/A-deploy-2.txt`,
`evidence/A-rollback.txt`, `evidence/A-drift.txt`, and a link to a green CI run and to a red one.

**A1.** Your second deploy changed nothing. What in the playbook makes that true, and why does a
pipeline that runs on every push depend on it?

**A2.** The playbook changes sw2 before sw1, one at a time, and stops at the first failure. What does
that protect you from, and what does it cost?

**A3.** When you skipped the confirm, both switches put themselves back. Which failure does that
guard against that the verify task can't?

**A4.** The drift you found: did you enforce the intent, or update it? Why — and when would the other
choice have been right?

**A5.** Your CI starts its own switches. Why test against those, and not the real ones?

## Part B · Watch and react (Week 11)

Evidence: `evidence/B-series.txt`, `telemetry/grafana/dashboards/camera-network.json` (your
dashboard), a screenshot `evidence/B-dashboard.png`, `evidence/B-loop-first.txt`, `evidence/B-loop.txt`,
and `git log` showing the loop's commits.

**B1.** How many series does each metric have in your lab, and which labels make them? Estimate the
total for a site of 200 switches with 48 ports each, and say what would happen to that number if
gnmic added a label whose value changes every sample.

**B2.** In Step 3, after you'd moved the cameras back, the first loop (in dry run) wanted to move them
off uplink1 again, though the link was repaired. Why? What does `rate()` tell you that the counter
itself doesn't?

**B3.** Your loop changes the intent and runs the pipeline; it never writes to a switch. Name two
things that buys you.

**B4.** What may your loop change, and what must it never be allowed to do? Point to the lines of
code that enforce it.

**B5.** Your threshold and your cooldown: how did you choose each value? What goes wrong if each is
too small, and if it's too large?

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

Which tools you used, and what they did. (Level 3: allowed, if declared.)
