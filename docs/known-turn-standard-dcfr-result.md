# Standard DCFR on four known exact-turn games

**November 29, 2026 (Pacific); issue #4, [PR #129](https://github.com/jimmy-sim/poker-ai/pull/129). Result: positive on this frozen known-game cohort.** The [prospective protocol](known-turn-standard-dcfr.md) and [machine contract](../configs/known-turn-standard-dcfr.json) were published and GitHub byte verified before candidate implementation or outcomes. This is a comparison of the complete fixed DCFR(1.5, 0, 2) update against immutable PR #116 signed-regret/linear-average exact-turn controls. The representation, finite games, action abstraction, target order and charged work did not change. All four medium out-of-position inputs were previously trained and inspected; they are dependent development games, not unseen transfer.

The final repaired source fingerprint is `65e92eb5ee697e9391952b5b34a7fd4d612d2dc88000bde06f0b598ece732feb` at `ccf4cb2b`. A first fixed profile on the earlier source failed after 20.392 seconds because subtracting a decayed warm mass produced tiny negative diagnostic entries; its [partial archive](../results/known-turn-standard-dcfr/failed-profile-initial/manifest.json) retains zero complete paths and two partial paths. The isolated repair accumulates nonnegative post-warm mass directly. It did not alter the frozen policy update, controls, thresholds or caps. The original source and proof archives remain immutable; the repaired source and fictional proof received separate [qualification](../results/known-turn-standard-dcfr/repaired-source-checks/manifest.json) and [proof](../results/known-turn-standard-dcfr/repaired-proof/manifest.json) receipts before a new profile.

## Matched 40m result

Exploitability is exact restricted-game NashConv/2: half the sum of both seats' best-response gains against the fixed saved policy, in chips. Lower is better. Each game uses a 36-chip initial pot. All four arms reached the same actual `40,205,562` charged tree-node visits at the 40m label. The primary comparison is each candidate DCFR **average** against that game's pinned control **linear average**; neither current policy was selected as the winner after inspection.

| Known game | Control chips | Candidate chips | Control / pot | Candidate / pot | Candidate − control / pot |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dry A | 0.488717348 | 0.105389236 | 0.013575482 | 0.002927479 | −0.010648003 |
| Wet A | 0.636385711 | 0.163257118 | 0.017677381 | 0.004534920 | −0.013142461 |
| Dry B | 0.743645204 | 0.123110472 | 0.020656811 | 0.003419735 | −0.017237076 |
| Wet B | 0.603067944 | 0.139637445 | 0.016751887 | 0.003878818 | −0.012873069 |

All four candidates pass the frozen `≤0.01`-pot absolute gate, the worst is `0.004534920<0.025`, whole uniform-reach coverage is `1.000≥0.95`, and perfect-recall violations are zero. All four paired deltas are `≤−0.001`, including both dry and both wet games; the remaining-pair `≤+0.001` condition is also satisfied. Thus the [fixed report](../results/known-turn-standard-dcfr/report/report.json) classifies this one cohort **positive**. Candidate final pot-fraction medians are `0.003173607` dry and `0.004206869` wet; all four values are reported above rather than treated as independent samples. The 10m/20m/40m current and average values for both arms and all 24 paired contrasts are in the raw report.

The final best-response accounting still shows weaknesses. Control → candidate additive turn/river gains, in chips, are dry A `0.263292/0.225425 → 0.047292/0.058097`, wet A `0.356273/0.280113 → 0.082666/0.080591`, dry B `0.594281/0.149364 → 0.091527/0.031584`, and wet B `0.329937/0.273131 → 0.065521/0.074116`. These street totals add to each arm's scalar within `1e-9` chips. Every final candidate whole-average policy has coverage 1.000; the **diagnostic post-warm river** coverage is `0.972162/0.960442/0.942578/0.943829` in game order. The last two post-warm values are below 0.95, but the frozen acceptance gate is for the complete average's whole coverage; no threshold was changed.

## Fixed decisions and assumptions

The report retains the same 42 previously ranked PR #119 decision rows at every control/candidate work and readout: board, private cards, acting seat, pot, concrete legal actions, saved probabilities, counterfactual and saved-prefix reach, optimized-continuation alternative-action values, and additive best-response gain. **Example from the fixed wet B row `exact_info=3228`:** on turn `Ad Kc Jd 9s`, seat 1 holds `9d Qs`, pot 36, with `check / raise_to 36 / raise_to 182`. At 40m average, the control probabilities are `0.335777 / 0.660295 / 0.003928`, while DCFR's are `0.412351 / 0.587369 / 0.000280`. Candidate counterfactual and saved-prefix reaches are both `0.249976`; its alternative values are `5.198065 / 4.795333 / −0.749692` chips and its additive gain is `0.029774` chips, compared with control gain `0.120128`. This is the largest **candidate** contribution among the ten already selected wet B rows; it does not claim to be the largest node in the entire game.

Each row is evaluated against its arm's **own saved opponent** with an optimized best-reply continuation. The alternative values and gains are exploitability accounting, not a causal swap of one action, a common-opponent comparison or universal poker advice. The two arms' row reaches and continuations can differ. The candidate's remaining wet B contribution motivates a separate future question; it was not used to change this candidate.

To inspect the same decision across all work labels and readouts from Terminal:

```sh
jq '.diagnostics[] | select(.game == "collision_medium_wet_oop_b" and .exact_info == 3228) | {board,hole,seat,street,pot_chips,legal_actions,observations}' results/known-turn-standard-dcfr/report/report.json
```

To inspect all four final matched scalars and their paired deltas:

```sh
jq '.primary' results/known-turn-standard-dcfr/report/report.json
```

## Checks, cost and limits

- Exact repaired-source local base Python 3.11: 5,950 passed, 73 skipped, 150 slow deselected; base 3.12: 6,031 passed, 4 skipped, 150 slow deselected. Optional 3.11: 2,601 passed; optional 3.12: 2,599 passed, 2 skipped. Ruff lint/format, strict mypy, all-file hooks, historical source/archive/lock/runtime/license guards, and all four [hosted source CI jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/46286317202) passed. These qualify software, not poker strength.
- Repaired fictional proof: 0.953 whole seconds under 180; zero regret, average and post-warm arithmetic error; six toy captures; no real policy. The repaired [12-path profile](../results/known-turn-standard-dcfr/profile/manifest.json) completed in 151.095 seconds under 900, peak worker RSS 983,138,304 bytes. Its frozen conservative own bound was `2,786.642386<7,200` seconds. The separate [own admission](../results/known-turn-standard-dcfr/admission/manifest.json) accepted it before training.
- One own study: 137.680 whole seconds under 7,200, maximum worker RSS 978,862,080 bytes under the strict 1,500,000,000-byte cap. Each candidate table uses 5,871,360 bytes for the two dense padded arrays in the reported convention. All [own policies and raw scores](../results/known-turn-standard-dcfr/own/manifest.json) were published and GitHub byte verified before reference use.
- The separate [audit admission](../results/known-turn-standard-dcfr/audit-admission/manifest.json) accepted the pinned `886.088<900`-second forecast. Pinned OpenSpiel 2.0.2, installed Apache-2.0 license SHA-256 `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`, independently checked all 24 candidate scalars in 176.936 whole seconds. Maximum difference was `8.881784197001252e-15` chips, below `1e-9`; the [audit](../results/known-turn-standard-dcfr/native/manifest.json) is comparison-only.
- The fixed report completed in 204.761 whole seconds with 48 policy cases, 24 paired contrasts and 42 decision rows × 12 observations. The own path metadata records macOS 27.2.1 arm64, 10 logical CPUs, Python 3.11.17, NumPy 2.4.6 and the committed `uv.lock`; no GPU or paid compute was used. The strict source fingerprint and archive manifests bind the result to rerunnable repository entrypoints.

These four inputs were selected before this test but had already been used extensively. The deterministic full expected trainer consumes no RNG draw; seed 0 is metadata, not independent replication. There is no seed confidence interval, unseen-board or range transfer estimate, full-game exploitability claim, head-to-head match result, or default promotion. The measured improvement is substantial **within this restricted known cohort**; a separate prospective transfer test is needed before wider quality claims.

## Interview checks

1. **What changed?** The complete regret-and-average DCFR(1.5, 0, 2) update; the finite game, exact-turn information and charged work stayed fixed.
2. **What does the independent audit establish?** OpenSpiel agrees with the own exact scalar evaluator to much better than `1e-9` chips on all 24 candidate readouts. It does not test transfer.
3. **Why is the result limited?** The four known games are dependent, training is deterministic, and the policies were not tested on uninspected boards/ranges or full-game play.
