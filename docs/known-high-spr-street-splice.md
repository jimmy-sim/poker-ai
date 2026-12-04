# Prospective street-conditional saved-average policy test

**Issue #4; December 3, 2026 Pacific.** Publish and GitHub-byte-verify this
plan on a separate stacked PR before constructing or scoring a new policy.
PR #144's original report remains failed/inconclusive, PR #145's recovery is
separately inconclusive, and PR #149's gamma-one training result is negative.
This experiment cannot repair those outcomes or promote a default.

## Question and fixed inputs

Can the dry-turn benefit of the saved `gamma=1` strategy average be used
without its diffuse river regression by taking `gamma=1` probabilities on
**every turn information row** and the saved `gamma=2` probabilities on
**every river information row**? This is an offline behavior policy assembled
from two already trained averages. It is not another DCFR trajectory, a
50:50 interpolation, or a causal action swap. PR #118's 50:50 mixture used
different medium games and failed its absolute gate; it does not answer this
street-selection question. PR #150's full-row diagnosis found 9,148/9,200
dry and 5,482/5,520 wet river rows worse under gamma one, making broad river
preservation more plausible than a card-picked repair.

Use both and only the previously inspected `high_dry_oop_a` and
`high_wet_ip_b` restricted games, in that order. Pin the PR #144 `gamma=2`
40m/80m average policies in
[`results/dcfr-high-spr-80m-new-physical/own/manifest.json`](../results/dcfr-high-spr-80m-new-physical/own/manifest.json)
(SHA-256 `edc220e93c8809d9be7f203c71bf4bad335b5a4947baa84ea9c596cdcb789544`)
and the PR #149 `gamma=1` averages in
[`results/known-high-spr-dcfr-linear-average/own/manifest.json`](../results/known-high-spr-dcfr-linear-average/own/manifest.json)
(SHA-256 `9619bee94edb232d18b90812e82a6d25f2e1afa76322752e78eb4804da0d74c2`).
Also pin PR #149's [report manifest](../results/known-high-spr-dcfr-linear-average/report/manifest.json)
SHA-256 `e4b91147f2daa4207a4a739e0eb92c95147fefc9906e6be3668cd598a0942802`,
PR #150's [raw manifest](../results/known-high-spr-river-loss-redistribution/raw/manifest.json)
SHA-256 `64edde4d0f4bbbc4fff669970993680648dec85123ee81f49b8ac8033c459961`,
its [report manifest](../results/known-high-spr-river-loss-redistribution/report/manifest.json)
SHA-256 `b4ed6b63a0072b60433b734345837b240b059e52a7f333d6c24d157ec8737d69`,
and `uv.lock` SHA-256 `db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c`.
Authenticate every archive member, saved policy hash, source ancestry, game,
work label, legal-action layout and Python environment before any score.
The policy folders are `path01`/`path07` for dry/wet gamma two and
`path00`/`path01` for dry/wet gamma one, respectively. Use only saved
`40000000-average.json.gz` and `80000000-average.json.gz` snapshots.
Training work is identical across parents at each label: dry
40,004,124/80,008,248 and wet 40,058,284/80,050,026 charged visits.
The full-expected trainer is deterministic; inherited `PCG64(0)` metadata
is not a replicate or a seed search. No new training, spot, checkpoint,
reference output or policy weight may be selected.

## One candidate, measurements and classification

Rebuild each unchanged exact game. On every exact **turn** information row,
copy the matching saved gamma-one action-probability vector. On every exact
**river** row, copy gamma two. The street is read from the exact game's
pre-existing street masks, never from card identity or outcome. Both parents
must have identical exact row/action mapping, legal masks, owners, chance and
payoffs. Reject any missing, overlapping or unclassified row; reject
nonfinite, negative or illegal mass and legal-row sum error `>1e-12`.
Never reach-reweight, normalize, clip or fall back to a parent. A fictional
proof must establish that an all-turn/all-river synthetic policy copies
the correct source by street and rejects bad masks/rows. The sole candidate
is this exact splice at **both** 40m and 80m, on **both** games: four scores.

The primary metric is exact restricted-game NashConv/2 in chips divided by
the four-chip initial pot, lower is better. Compare each 80m splice with
its same-game gamma-two 80m average; report signed paired differences in
pot fractions and chips, relative reduction, worst case and range. Report
the 40m comparisons as fixed secondary readouts, all parent scores, both
seat best-response gains, game value, whole coverage, post-initial-river
coverage, recall violations, policy bytes, runtime and peak RSS. Trace the
same frozen PR #149 35 decision IDs (dry turn `[71,0,6730]` and the wet
32 river IDs listed in that protocol) at 40m/80m, including unfavorable and
zero-reach rows; show representative cards, actions, saved probabilities,
reach and conditional action values. Reconcile whole score with every
turn/river exact-row contribution within `<1e-9` chips and reject negative
loss below `-1e-12` chips. A selected row's Q and reach use the composite
policy's own fixed opponent and optimized best-reply continuation; across
policy scores these are descriptive, not causal local swap gains.

Use PR #149's **unchanged known-case strength rule**: positive only if both
80m splices have whole coverage `>=0.95`, zero recall violations, absolute
score `<=0.01` initial pots, and each beats its gamma-two parent by at least
`0.00005` initial pots **and** at least 10% of that parent's score. Negative
if either absolute/coverage/recall condition fails or either paired
splice-minus-control difference is `>+0.00005` pots. Other complete
outcomes are inconclusive. Report the parent gamma-one results and PR #144's
separate `0.001`-pot practical-size threshold without rewriting either.
These two dependent, outcome-inspected cases establish no unseen transfer,
population confidence interval or full-game strength. Do not tune the
splice based on these results; a failed scientific gate ends this experiment.

## Compute, qualification and publication order

Before policy construction, publish this protocol and verify its GitHub
bytes and five hosted jobs. Implement only isolated source/adapters and
synthetic tests; preserve all historical source fingerprints. Complete
exact-source Ruff, formatting, strict mypy, full base Python 3.11/3.12
fast suites, both fixed optional suites, all-file hooks, source/environment
guards and five hosted source jobs. Publish/byte-verify a complete receipt
and pass its hosted head. Then run one fictional-only proof under 180 whole
seconds with no real policy/game open; publish and pass its hosted head.

Prior complete PR #149 16-case report took `128.00564970896812` whole
seconds and peak RSS `389,840,896` bytes. A conservative planning bound for
four composite scores plus fixed trace is
`2 × (128.00564970896812 + 120) = 496.01129941793624 < 900` seconds.
This does **not** admit the own run. After proof, a separate data-only
admission must reauthenticate that whole clock and recompute the strict
bound; publish/verify and pass hosted head before one own run. The own
whole-process cap is **900 seconds**, including a 120-second failure-save
reserve; strict peak RSS `<1,500,000,000` bytes. Retain every partial or
failed output, command, PID, source, environment, deadline and log in
persistent storage. Never silently restart an interrupted scientific run.

Publish and GitHub-byte-verify all four own composite policies, scores and
raw row contributions **before** any reference call; pass the own hosted
head. The pinned PR #149 eight-scalar OpenSpiel 2.0.2 audit took
`124.245165667` whole seconds. Conservatively use its existing
`302.124 < 900`-second eight-scalar bound for this four-scalar audit,
subject to a separate data-only admission. Require installed Apache-2.0
license SHA-256 `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`
and strict own/reference scalar difference `<1e-9` chips. The reference
is comparison-only and never enters policy construction or selection. One
audit has a 900-second whole cap, 120 seconds in-cap for failure saving and
strict RSS `<1.5bn` bytes. Publish and byte-verify the audit, then one
fixed report, dated work log, learning journal and roadmap decision review.
Complete required exact-report local/optional/hooks/five hosted jobs, final
receipt/head checks and attributed solo review. History-merge only if
upstream review and research gates make the stacked chain eligible.

Any source, proof, admission, authentication, numerical, memory, runtime,
publication or independent-audit failure stops the experiment with evidence
retained. No threshold, cap, case, policy, source pin or reference boundary
may be loosened to get a favorable result. A software defect can be fixed
only with the failed evidence retained and full required requalification.
No default promotion, paid compute or real-money poker service.

**Direction review.** Weakness: a broadly worse river under gamma-one even
as the dry turn row improves. Evidence: PR #149's negative whole scores and
PR #150's full-row diffuse river accounting. Decision enabled: whether a
whole-policy street-selected readout can preserve a useful turn change
without importing the river regression, before considering any new learner.
This is the smallest distinct saved-policy strength question; it does not
repeat 50:50 all-row mixing or gamma-one retraining. Change direction on a
failed source/compute/numerical gate, paired regression or absent absolute
strength; any later input test requires its own prospective selection rule.
