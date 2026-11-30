# Exact-turn DCFR on four new physical inputs

**Issue #4; November 29, 2026 (Pacific).** This is the fixed result of
[PR #130](https://github.com/jimmy-sim/poker-ai/pull/130) under the
[prospective protocol](turn-dcfr-physical-transfer.md) and its
[machine contract](../configs/turn-dcfr-physical-transfer.json).
The [raw report](../results/turn-dcfr-physical-transfer/report/report.json)
contains all 48 current/average scores, 24 matched-work contrasts and
24 control-ranked turn/river rows with 12 observations each.

## Scope and decision

**Metric-positive on this four-input cohort; formal protocol conclusion
inconclusive.** The frozen raw report classifies the strength numbers as
positive, but the required pre-measurement local Python 3.12 base source
qualification cannot be substantiated: its reused pytest/mypy launchers
were later found pointing to the optional 3.12 interpreter. The original
wrappers and interrupted diagnosis are [preserved](../results/turn-dcfr-physical-transfer/interrupted-final-report-recheck/manifest.json).
Corrected base 3.12 checks passed on the unchanged source after outcomes;
that later pass verifies code but does not satisfy the protocol's required
order. The experiment is therefore **inconclusive for prospective
acceptance**, and no scientific stage is rerun or relabeled. The following
paired values remain valid descriptive evidence under this limitation.

The unchanged exact-turn
DCFR(1.5, 0, 2) average is less exploitable than the unchanged exact-turn
signed-linear/linear-average control at the same charged work on all
four dry/wet A/B physical board/range inputs. NashConv/2 is half the sum
of the two unilateral best-response gains in the exact restricted game;
lower is better. The primary fractions divide chips by the loaded
36-chip initial pot. Each candidate final average is below 0.01 pots,
the worst is below 0.025, all paired differences are at most -0.001 pots
and include both textures, whole-game average uniform-reach coverage is
1.0, and all recall-violation counts are zero.

| Frozen input | Control 40m (pots; chips) | DCFR 40m (pots; chips) | DCFR − control (pots) | DCFR turn / river gain (chips) |
| --- | ---: | ---: | ---: | ---: |
| Medium dry OOP A | 0.020898848; 0.752359 | 0.003333882; 0.120020 | -0.017564966 | 0.069479 / 0.050541 |
| Medium wet OOP A | 0.006962322; 0.250644 | 0.001512027; 0.054433 | -0.005450295 | 0.046649 / 0.007784 |
| Medium dry OOP B | 0.010220510; 0.367938 | 0.001080631; 0.038903 | -0.009139880 | 0.007830 / 0.031072 |
| Medium wet OOP B | 0.008204337; 0.295356 | 0.001241254; 0.044685 | -0.006963082 | 0.018020 / 0.026665 |

All pairs reached **10,117,956 / 20,235,912 / 40,205,562** actual
charged visits at the 10m/20m/40m crossings. Candidate-minus-control
average-policy differences were negative at every checkpoint for all
four inputs; the 24 exact paired values and all current-policy scores
are in the raw report. The dry/wet final paired medians are
-0.013352423 / -0.006206689 pots, descriptive only. The four cases
share one known medium out-of-position public betting template and
deterministic training; they are dependent observations with no
independent seed confidence interval.

The one-time score-free PCG64(20261630) selection excluded all 83
previously inspected inputs and took the first eligible draw in each
stratum. All four selected games had **zero turn and river collisions**;
no collision count or strength score was used to pick a favorable case.
The result therefore tests learner transfer across new physical cards
and private ranges on a **known public template**. It does not establish
unseen-template transfer, population win rate, full-game strength or
default-promotion eligibility. In particular, positive results on these
four games do not erase PR #125's negative result or other retained
research failures.

## Coverage, resources and independent audit

Each final average has 8,340 information rows and a 5,871,360-byte
strategy table. Whole-game average uniform-reach coverage is 1.0 for
all eight final policies, with zero recall violations. The candidate's
post-initial-river coverage on wet A is **0.924631**, below 0.95; that
is a descriptive remaining weakness and was not the preregistered
whole-game acceptance metric. Per-path whole times are 66.731–68.786
seconds; the single two-worker own study took **274.898 seconds** and
peak worker RSS was **970,244,096 bytes**, below the 1.5-billion-byte
limit. The fixed 24-path profile took 298.364 seconds under 900, and
the separate conservative bound was `2*(2*788.2798301005581+600)
=4353.119320402233<7200` seconds before the own run.

Only after all [own policies and scores](../results/turn-dcfr-physical-transfer/own/manifest.json)
were published and GitHub-byte-verified did the independent audit open
OpenSpiel. The pinned OpenSpiel 2.0.2 Apache-2.0 license has installed
SHA-256 `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`.
The [48-case comparison-only audit](../results/turn-dcfr-physical-transfer/native/manifest.json)
finished in 347.301 seconds under 900, with maximum own/reference
scalar difference **2.1316282072803006e-14 chips** versus the fixed
`1e-9`-chip tolerance. Reference outputs never entered training or
selection. All case turn and river additive contributions reconcile to
their scalar within `1e-9` chips, with at most `1e-12` negative roundoff
slack as required.

## Representative saved decisions

The report selected the top three turn and top three river additive
best-response-gain rows on each **control final average**, with fixed
row-index ties, then showed those same rows for both arms and all
checkpoints. For dry A's top turn row, board `4s 9d Qc Jd`, private
cards `2c Ts`, player 0 faces a 36-chip pot and can check, raise to 36,
or raise to 182. At 40m the control probabilities are
`[0.129413, 0.870399, 0.000188]`; DCFR's are
`[0.241011, 0.758393, 0.000596]`. Counterfactual reach is 0.2 in
both. Their additive gains are 0.060851 and 0.004257 chips.

For dry A's top river row, board `4s 9d Qc Jd Tc`, private cards
`8h 9h`, player 0 faces a 108-chip pot and can check, raise to 108,
or raise to 146. At 40m the control probabilities are
`[0.515548, 0.385151, 0.099301]`; DCFR's are
`[0.848421, 0.141354, 0.010225]`. Counterfactual reach is
0.002957 / 0.003042; saved-prefix reach is 0.002443 / 0.002744;
additive gains are 0.003219 / 0.000209 chips. The raw report also
gives each action's alternative value and all 10m/20m/current readouts.
These values assume each arm's saved opponent and optimized best-reply
continuation. They are exploitability accounting, not causal one-action
swaps or universal poker advice.

Inspect the same selected river row across both arms and checkpoints:

```sh
jq '.diagnostics[] | select(.game == "medium_dry_oop_a" and .street == "RIVER" and .control_final_rank_within_street == 1) | {board,hole,seat,pot_chips,legal_actions,observations}' results/turn-dcfr-physical-transfer/report/report.json
```

Inspect the primary gate and every paired checkpoint:

```sh
jq '{primary,checkpoint_contrasts}' results/turn-dcfr-physical-transfer/report/report.json
```

## Publication and limitations

The protocol `f9d42e51` preceded the one-time cohort; the first
qualified source, screen and freeze were published before proof. The
first fictional proof failed with a duplicate `status` argument, and
the initial repaired-source local qualification was interrupted after
finding a wrong receipt path. A later full optional Python 3.12 check
timed out in an unrelated historical saved-report test; its failure
remains published. The same test later passed alone and in a complete
four-role recheck under the unchanged watchdog. A first own-archive
packager expected coverage on current-policy readouts and failed before
copying evidence; its script and error are retained in the own archive.
None of these software failures is a poker-strength outcome, and no
scientific run, case, seed, cap or threshold was replaced to improve the
result. All first attempts and partials remain available.

At this report checkpoint, [report-head hosted CI](https://github.com/jimmy-sim/poker-ai/actions/runs/46328098662)
passed, while the first exact-report local base 3.11 run failed at one
historical software-proof fixture with 35 dependent setup errors. Its
[full failure archive](../results/turn-dcfr-physical-transfer/failed-final-report-checks/manifest.json)
is retained. A subsequent serial recheck passed base 3.11 and exposed
the base 3.12 launcher defect during collection; the
[interrupted archive](../results/turn-dcfr-physical-transfer/interrupted-final-report-recheck/manifest.json)
retains the original wrappers and partial logs. After an ignored local
environment repair, all four exact-source local roles and all-file hooks
passed on unchanged source `58e57e8f…`; the earlier source receipt is
unaltered. The [final software receipt](../results/turn-dcfr-physical-transfer/final-checks/manifest.json)
binds the corrected local lanes, all-file hooks and both passed four-job
hosted runs; receipt-head CI, solo review and merge remain pending. No
default was changed.

### Three checks for understanding

1. **What improved descriptively?** DCFR's final average was less exploitable
   than the matched-work linear control on all four selected physical games.
2. **What is still unknown?** Transfer to a new public betting template,
   broader ranges, stochastic training seeds and full-game play.
3. **Why is the formal conclusion inconclusive?** The required base 3.12
   source qualification before measurement cannot be verified from its
   wrong-interpreter launcher, even though later corrected checks passed.
   The raw decisions remain inspectable under that limitation.
