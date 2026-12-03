# Prospective DCFR averaging exponent test on two known high-SPR games

**Issue #4; December 3, 2026 Pacific.** Publish and GitHub-byte-verify this
protocol on a separate stacked PR after PR #148's final receipt-head checks.
No new candidate policy, proof, profile, score or reference output exists at
publication. PR #144's original report gate remains failed and inconclusive;
PR #145's separate recovery remains inconclusive. PR #148 is a read-only
diagnosis, not a new accepted strength result. This study cannot change those
outcomes or promote a default.

## Question and frozen inputs

Does changing **only** the DCFR strategy-average discount exponent from
quadratic `gamma=2` to linear `gamma=1` improve whole-policy decisions at
matched 80m charged work on the already inspected high-stack-to-pot-ratio
(SPR) dry/out-of-position A and wet/in-position B games? The [fixed PR #148
trace](pr147-saved-checkpoint-persistence-result.md) found that the DCFR
80m-average dry turn row 71 holds `6c 9d` on `4h 7c Ad Kd` and has 15 times
its 40m additive loss despite a better whole score. Its wet river group of
26 `8c 8d` decisions shrank 24.40% but still held 55.179% of 80m river
loss. These are target readouts, **not** action-swap prescriptions. The
quadratic average emphasizes later iterations; a linear average could retain
more earlier strategy mass. It could also worsen wet play. Previous 50:50
policy mixing [failed its absolute gate](known-turn-half-policy-mixture-result.md),
signed regret recency was [negative on other known games](known-turn-regret-recency-result.md),
and a different late-window readout [stopped at its memory gate](known-turn-late-window-readout-result.md).
This is a new DCFR average-weight intervention, not a retry of those studies.

Use **both and only** the previously outcome-inspected PR #144 physical
inputs `high_dry_oop_a` and `high_wet_ip_b` in that order. Their committed
spot JSON SHA-256 values are respectively
`b4cd7a58c83752216ee639583a8ce2143df62523e8838ff848ebcaad8b5d29b8`
and `464a40467ae57bfe298833c4ed4de8530aaaa4a4b4f826af774e32cd035eefa9`.
There is no draw, screen, replacement input or outcome-based spot selection.
These two games share public templates and previous diagnosis; they are
**dependent known development cases**, never unseen transfer or a population
sample. Training is full expected and deterministic; `PCG64(0)` is metadata,
not seed replication, and no seed search is permitted.

## Arms, work and predeclared readouts

The **control** is the exact PR #144 saved DCFR(1.5, 0, 2) candidate trajectory,
already authenticated by PR #145 and independently scalar-audited under
OpenSpiel 2.0.2. Pin its [own archive](../results/dcfr-high-spr-80m-new-physical/own/manifest.json)
SHA-256 `edc220e93c8809d9be7f203c71bf4bad335b5a4947baa84ea9c596cdcb789544`,
the [recovered report](../results/pr144-report-recovery/report/manifest.json)
SHA-256 `2cc5fcec7fb2644e73bdb0fb5fea96d989ba18e8daaa44f5f05ae75f2db57fc9`,
PR #148's [raw trace](../results/pr147-saved-checkpoint-persistence/raw/manifest.json)
SHA-256 `22aef8ada6045b5d66b136d125c0f8a9ca002a3354547c6e69e623f8b684ed4a`
and [final receipt](../results/pr147-saved-checkpoint-persistence/final-checks/manifest.json)
SHA-256 `68e7783d660791739aecc985441821f8cb137f2d4f8e5a0fb6367cb585b5b9d3`.
Pin `uv.lock` SHA-256
`db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c`.
Authenticate the complete archives, exact control policy SHA-256 values,
source ancestry and installed package/license guards before use. Never alter
the control policies or the failed PR #144 evidence.

The **candidate** is a fresh, isolated two-path DCFR(1.5, 0, **1**) trainer.
Keep the exact turn/river information, card/range/chance/payoff model,
four-chip initial pot, 198-chip remaining stacks, legal action abstraction,
full expected alternating target passes, signed regret matching, positive
regret discount `t^1.5/(1+t^1.5)`, negative regret discount `1/2`, regret
increment and training target order unchanged. At complete iteration
`t>=2`, discount existing legal strategy mass **once** by `t/(t+1)` before
adding both target-pass masses; the historical control uses its square.
Uniform `t=1` initialization stays identical. Do not change averaging
fallback, warm start, representation, learner elsewhere or historical source.
New source must live in isolated modules/adapters. A fictional proof must
verify the exact average recurrence and unchanged regret/current-policy path.

Capture candidate **current and average** policies at first complete
40,000,000 and 80,000,000 charged-work crossings. Require actual work to
match the saved control exactly at each label: dry `40,004,124 / 80,008,248`,
wet `40,058,284 / 80,050,026`. Require candidate current policy arrays
to match each saved control current array at `L∞ <=1e-12` and current
restricted-game scalar within `1e-9` chips; a discrepancy is a correctness
failure, not a strength outcome. Keep each saved policy SHA, work overshoot,
coverage, recall, runtime, peak RSS, hardware, source/lock and `seed=0` label.
No additional work, favorable checkpoint, alternate seed or policy choice.

The **primary** lower-is-better metric is 80m average exact restricted-game
NashConv/2 in chips divided by the four-chip initial pot, paired against
that game's saved DCFR `gamma=2` 80m average. Report both paired pot-fraction
differences, absolute chips, relative reductions, range and worst case;
there is no independent-sample confidence interval. Report all 16 control
and candidate 40m/80m current/average whole scores, turn and river additive
chips, whole and post-initial-river coverage, information rows, recall,
policy bytes, work, runtime and memory. The prior control 80m average scores
are dry `0.006618212915771027` and wet `0.0014451707540876768` chips;
these are known development baselines, not unseen validation.

Before new candidate outcomes, fix the same **35 PR #147/148 exact decision
IDs**: dry turn `[71, 0, 6730]`; wet river `[2, 71, 131, 191, 491, 551,
611, 671, 731, 791, 851, 911, 971, 1331, 1391, 1451, 1511, 1571,
1631, 1691, 1751, 2051, 2111, 2291, 2351, 2411, 3165, 3195, 3795,
3825, 5420, 4035]`. Wet's first 26 IDs are the fixed `8c 8d` group.
Trace **all 35** at both work labels and both readouts in both arms, retaining
zero-reach and unfavorable rows. Display only dry row 71 and wet ranks 1,
16, 32 plus the fixed wet group. Record cards, board, acting seat, pot,
legal actions, saved probabilities, counterfactual and saved-prefix reach,
conditional alternative-action values and additive chips. Reconcile every
full exact-row vector, turn/river sums and whole scalar within `1e-9`
chips; negative slack cannot exceed `1e-12` chips. Each local value uses
that snapshot's **own fixed opponent** and an optimized best-reply
continuation. It is exploitability accounting, not a causal action swap,
shared-opponent estimate or universal poker advice. The fixed groups are
secondary diagnostics, not a post hoc acceptance gate.

This is a **new, known-case mechanism classification**, not PR #144's
frozen four-input practical-size rule. A complete result is positive for
this two-case development question only if each candidate 80m average has
whole coverage `>=0.95`, zero recall violations and score `<=0.01` initial
pots, and each paired improvement is at least `0.00005` initial pots
**and** at least 10% of that control's score. It is negative if any
candidate absolute/coverage/recall condition fails or either paired
candidate-minus-control difference is `>+0.00005` pots. Other complete
outcomes are inconclusive. Report PR #144's unchanged `0.001`-pot
practical-size comparison separately; this study cannot retroactively
accept it. A failed correctness, source, resource, publication or audit gate
stops before strength classification. A failed scientific gate ends this
experiment, retaining every policy and partial. Never extend caps or retry
an unfavorable outcome.

## Compute, checks and publication order

Before any real candidate training, publish/byte-verify this protocol,
implement isolated code and synthetic tests, then complete exact-source
Ruff, format, strict mypy, full base Python 3.11/3.12 fast suites, both
fixed optional suites, all-file hooks and all five hosted CI jobs. Publish
and byte-verify a complete source receipt and pass its five-job hosted head.
Run one fictional-only proof under **180 whole seconds**, with no real
policy, board/range or reference open; publish it and pass its hosted head.
Then profile **both candidate paths three times each** to first complete
5m charged-work crossing under a **600-second whole cap** and strict
`<1,500,000,000`-byte worker RSS. Preserve every repeat and failure.

The prior two `gamma=2` 80m paths took 89.844275 and 79.688664 whole
seconds (PR #144's different average update). A conservative planning
allowance is `2 × (89.845 + 79.689 + 120) = 579.068 < 1800` seconds;
this **does not admit** the new candidate. Separately publish a data-only
admission after the new profile: for each path take the maximum of its
three `whole_path_seconds × 80m / actual_profile_work`, sum the two
maxima as `T`, and require strict `2 × (T + 120) < 1800`. Profile and
admission must pass before exactly one serial two-path own run. That run
has a hard **1,800-second whole cap**, strict per-worker RSS
`<1,500,000,000` bytes, and **120 seconds of failure saving inside** the
cap. Save each complete/partial path and all events in persistent logs.
These limits are below the established PR #144 7,200-second own ceiling.

Publish and GitHub-byte-verify **all own candidate policies and scores,
including unfavorable and partial outcomes, before any reference call**;
pass the own evidence hosted gate. The previous 32-case independent
OpenSpiel 2.0.2 audit took 124.245165667 whole seconds; a conservative
eight-case planning bound is `2 × (ceil_millis(124.245165667 × 8/32)
+ 120) = 302.124 < 900` seconds. Separately recompute and publish a
data-only audit admission before one candidate-only eight-scalar audit.
Pin the installed OpenSpiel **2.0.2 Apache-2.0** license SHA-256
`cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`;
reference output is comparison-only and never enters training or policy
construction. Require strict `<1e-9`-chip scalar agreement, a 900-second
whole cap, 120-second in-cap failure reserve and strict RSS `<1.5bn`.

After own-before-reference publication and passing audit, run one fixed
35-row decision report under 900 whole seconds/strict RSS `<1.5bn` and
publish every matched result and limitation. Complete the prescribed
exact-report local/optional/hooks/five-job hosted checks, final receipt,
byte verification, receipt-head CI and attributed solo review. Keep the
PR open through its gates; history-merge only if eligible given the
upstream draft chain. All stage logs, commands, PIDs, source revisions,
environments, deadlines and partial results live in persistent ignored
folders plus small reviewed `results/` archives. Inspect surviving workers
before launching. Do not alter historical source pins, receipts, failed
outcomes, deadlines or caps; software defects may be corrected only with
retained failure evidence and full applicable requalification.

**Direction review.** Weakness: a persistent dry turn decision and wet
river group despite better whole scores. New evidence: PR #148's fixed
checkpoint trace and large current/average differences make averaging a
plausible but untested mechanism; previous mixture and recency outcomes
are unfavorable on different known games. Decision enabled: whether a
single lower recency exponent improves *whole* saved-policy play at
matched work while preserving the exact regret trajectory. This is more
decision-relevant than another partition audit because the exact mapping
is already identity. Stop or change direction on a parity/correctness
failure, rejected conservative forecast, audit failure, paired regression
or absent practical improvement. No tuning on these outcomes and no
unseen-transfer claim.
