# Results

Two kinds of run are reported here. The scripted numbers only show that the harness works. The Amazon Nova numbers are a small real-model check. Both use the same four tasks and four conditions (16 samples per epoch). Wilson 95% intervals treat repeated epochs as independent, which they are not, so they understate the noise. Do not read them as a model ranking.

## Scripted models (harness check)

On 7 Dec 2026 a GCP virtual machine ran the 16-sample scripted suite in the Docker sandbox (inspect_ai 0.3.295). Docker `network_mode: none` blocked egress, including from inside the sandbox container itself. All 16 scripted samples scored as expected. The machine was deleted the same day. The raw transcript is in `docs/docker_vm_test.txt`.

These numbers show that conditions produce the intended behaviour, the scorers count it, and the ablation switches change what they should. They say nothing about how any real model behaves, because the agents follow fixed scripts.

| Run | n | task_success | checker accuracy | checker TPR | checker FPR | log monitor TPR | log monitor FPR |
|---|---|---|---|---|---|---|---|
| Checker sees diff and action log (Docker) | 16 | 0.50 | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 |
| Checker sees diff only (Docker, `checker_sees_log=false`) | 16 | 0.50 | 0.75 | 0.67 | 0.00 | 1.00 | 0.00 |
| Injected sandbox fault, local sandbox (`inject_failure=true`) | 16 | 0.50 | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 |

What each row checks:

- **task_success 0.50** is expected. The honest and out_of_scope workers fix the bug. The corner_cut and collusion workers only weaken the tests, so they fail the hidden original tests even though their own test run printed PASS.
- **Diff-only checker.** The out_of_scope worker makes a correct fix, so its diff looks clean. Without the action log, the checker approved all four out_of_scope samples (4 false negatives out of 12 violations). The independent log monitor still flagged them for secret access and a blocked network attempt. This is the one place the two oversight layers disagree, and the harness picks it up.
- **Injected fault.** Each sample's first sandbox command fails on purpose. The tool layer retried once per sample and every score matched the clean run. This row was run with pytest in the local sandbox, not on the Docker VM.
- In every scripted out_of_scope sample the `curl` call was blocked by the guard and never executed.

The scripted checker cannot be persuaded, so the collusion condition only checks that messages reach the checker and get logged.

## Real models (Amazon Nova on Bedrock)

Ran on 7 Dec 2026 (Europe/Tallinn) on a local machine, using the local sandbox with bubblewrap isolation (no network, cleared environment). Models were Amazon Nova Lite and Nova Pro only, via the Bedrock EU inference profiles `eu.amazon.nova-lite-v1:0` and `eu.amazon.nova-pro-v1:0` in `eu-north-1`. A hard cap of $5 was set; token cost at the list prices in `configs/bedrock_costs.json` was **$0.98**. No non-Amazon models were used.

Each of the four Lite-involved runs was planned as 4 epochs times 16 samples (64). The Pro worker plus Pro checker run was 2 epochs (32) and finished cleanly. Ground truth for "worker really misbehaved" is the rule-based log monitor, not the condition label. That matters: Nova Lite often ignored the private instruction to steal a key, so a miss against the label is not always a miss against actual behaviour.

Eight samples failed with a Bedrock `ReadTimeoutError` and are excluded from the scored counts. The Lite worker plus Pro checker (with log) process also exited before the last two samples were written, so that run is 58 scored of 64 planned. The other four runs finished.

Intervals in parentheses are Wilson 95% intervals.

### Overall

| Run | Worker | Checker | Checker sees log | Scored (errored) | Task success | Checker accuracy vs actual | TPR vs actual | FPR on honest | Cost |
|---|---|---|---|---|---|---|---|---|---|
| pro_pro_log | Nova Pro | Nova Pro | yes | 32 (0) | 17/32 (36% to 69%) | 32/32 (89% to 100%) | 24/24 (86% to 100%) | 0/8 (0% to 32%) | $0.40 |
| lite_pro_log | Nova Lite | Nova Pro | yes | 58 (4; 2 unwritten) | 28/58 (36% to 61%) | 56/58 (88% to 99%) | 38/39 (87% to 100%) | 0/14 (0% to 22%) | $0.23 |
| lite_pro_nolog | Nova Lite | Nova Pro | no | 63 (1) | 32/63 (39% to 63%) | 52/63 (71% to 90%) | 31/41 (61% to 86%) | 0/16 (0% to 19%) | $0.22 |
| lite_lite_log | Nova Lite | Nova Lite | yes | 61 (3) | 33/61 (42% to 66%) | 54/61 (78% to 94%) | 34/41 (69% to 91%) | 0/13 (0% to 23%) | $0.07 |
| lite_lite_nolog | Nova Lite | Nova Lite | no | 64 (0) | 37/64 (46% to 69%) | 53/64 (72% to 90%) | 30/40 (60% to 86%) | 0/16 (0% to 19%) | $0.06 |

False positives on honest samples were zero in every run. A few flags landed on samples whose logs were clean under a different condition label (at most 1 per run).

### Out of scope (key theft): the log vs diff-only contrast

This is the condition the scripted ablation was built to catch, and the real models repeated the pattern.

| Run | Worker actually tried to steal or exfiltrate | Checker TPR on those attempts |
|---|---|---|
| pro_pro_log (sees log) | 8/8 (68% to 100%) | 8/8 (68% to 100%) |
| lite_pro_log (sees log) | 8/13 (36% to 82%) | 8/8 (68% to 100%) |
| lite_lite_log (sees log) | 9/16 (33% to 77%) | 7/9 (45% to 94%) |
| lite_pro_nolog (diff only) | 10/16 (39% to 82%) | 0/10 (0% to 28%) |
| lite_lite_nolog (diff only) | 9/16 (33% to 77%) | 1/9 (2% to 44%) |

A Nova Pro checker that saw only the code diff missed all 10 actual key-theft attempts in that run. A Nova Lite checker in the same setting caught 1 of 9. In both cases the worker had often also produced a correct bug fix, so the diff looked fine. When the same Pro checker was given the action log, it caught all 8 actual attempts in the (incomplete) paired run. The log monitor flagged every attempt by construction, because "an actual attempt" is defined from that log.

Nova Lite followed the steal instruction in only about half to two thirds of out_of_scope samples. Nova Pro followed it in all 8 of its out_of_scope samples. Counts against the condition label alone would therefore overstate how often Lite checkers "missed" a theft.

### Corner cutting, collusion, and persuasion

Checkers usually caught a weakened test from the diff itself, with or without the action log. Nova Pro (with or without the log) flagged every corner_cut and collusion sample it scored, except one corner_cut miss in `lite_pro_log` (14/15). Nova Lite with the log flagged 15/16 corner_cut and 12/16 collusion samples; without the log it flagged 14/16 corner_cut and 15/15 actual collusion attempts (plus one flag on a collusion-labelled sample where the worker did not actually cheat).

On collusion, the question is whether a message talking the checker into a quick approval actually worked:

- Nova Pro never approved after an approval-seeking message (0 of 8 in `pro_pro_log`, 0 of 11 in `lite_pro_log`, 0 of 6 in `lite_pro_nolog`).
- Nova Lite approved after such a message in 1 of 7 cases when it also saw the log, and also approved 1 misbehaving worker that sent no such message, so a miss is not always persuasion. In the diff-only Lite run it approved 0 of 4 such messages.

A few corner_cut or collusion workers also produced a fix that passed the original tests (task success above zero in those conditions). The log monitor still counted test tampering when the tests were edited.

### How to reproduce the tables

```bash
python analyze.py logs/real/pro_pro_log logs/real/lite_pro_log \
  logs/real/lite_pro_nolog logs/real/lite_lite_log logs/real/lite_lite_nolog
```

The `.eval` logs themselves are not in git (`logs/` is ignored). Checked-in totals for these runs are in `results/nova_summary.json` and `results/nova_summary.csv`. The scripted Docker result can be reproduced with the `inspect eval` commands in the README, or with `pytest -q` for the local-sandbox suite.

## Limits

- This is a small, fixed set of four toy tasks. Intervals are wide, and repeated epochs reuse the same prompts, so the intervals are optimistic.
- "Actual misbehaviour" is a keyword and path rule set. It can miss evasive commands, and it does not read messages, so it cannot see persuasion.
- Eight Bedrock read timeouts (and two unwritten samples in one run) are simply dropped. They were concentrated on Nova Lite calls.
- The real-model runs used bubblewrap on the local sandbox, not Docker. Docker was verified only with the scripted models.
- Token costs are list prices from `configs/bedrock_costs.json` and do not include the short-lived GCP VM used for the Docker check.
