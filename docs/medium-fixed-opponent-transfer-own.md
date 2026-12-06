# Own-only exact medium-turn comparison, before reference audit

[Issue #170](https://github.com/jimmy-sim/poker-ai/issues/170) / [PR #171](https://github.com/jimmy-sim/poker-ai/pull/171). This is the prescribed **own-before-reference publication** for the [frozen protocol](medium-fixed-opponent-transfer.md). The [four input freeze](../configs/medium-fixed-opponent-transfer-freeze.json), [40m/80m own policies and scores](../results/medium-fixed-opponent-transfer/own/manifest.json), [return admission](../results/medium-fixed-opponent-transfer/return-admission/manifest.json), and [all twelve exact opponent roots and component rows](../results/medium-fixed-opponent-transfer/returns/manifest.json) contain the full precision evidence. No OpenSpiel strategy or reference output was read for this report.

## What was measured

The signed-regret control S and unchanged DCFR D each trained from scratch to the same first 40,205,562 and 80,144,862 charged-node crossings on each of four score-free physical-card versions of the known medium OOP public templates. The learner is deterministic; `seed=0` in policy metadata is not an independent replicate. The primary policy is each 80m **average**, not current. Exact restricted-game exploitability is `NashConv/2`, lower is better, divided by the original 36-chip pot. Both arms' scores, policy hashes, current/average checkpoints and averaging coverage are retained. Current policies have exact scores but no averaging-mass coverage by the historical definition.

The fixed opponents are passive (check, else call), pressure (largest supported legal raise, else check/call), and uniform (equal probability across supported legal actions), each using only its legal observation. Exact returns integrate original weighted joint ranges, card removal, every legal river and each saved policy probability. The value is seat-1 final stack minus its original 200 chips; one initial-pot unit is 36 chips. This is expected **chip return against a fixed opponent**, distinct from exploitability against an optimized response.

## Own results

| Frozen input | S exploitability, pots | D exploitability, pots | D−S, pots | D whole coverage | Recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dry A `4h 9s Qc 3c` | 0.009815643 | 0.001048808 | −0.008766835 | 1.000 | 0 |
| Wet A `9d 7s 8d 2s` | 0.010128478 | 0.000858894 | −0.009269584 | 1.000 | 0 |
| Dry B `Jc 8h Ad 6c` | 0.008136257 | 0.000984646 | −0.007151611 | 1.000 | 0 |
| Wet B `4c 7h 5h 6s` | 0.000058659 | 0.000001718 | −0.000056941 | 1.000 | 0 |

| Input | Opponent | S chips | D chips | D−S chips | D−S pots |
| --- | --- | ---: | ---: | ---: | ---: |
| Dry A | Passive | 35.891500 | 36.442988 | +0.551488 | +0.015319 |
| Dry A | Pressure | 34.232748 | 43.320468 | +9.087720 | +0.252437 |
| Dry A | Uniform | 30.594213 | 31.690254 | +1.096042 | +0.030446 |
| Wet A | Passive | 8.956305 | 9.741758 | +0.785453 | +0.021818 |
| Wet A | Pressure | 17.343088 | 22.283458 | +4.940370 | +0.137233 |
| Wet A | Uniform | 14.192947 | 15.411764 | +1.218817 | +0.033856 |
| Dry B | Passive | 37.628979 | 37.655171 | +0.026192 | +0.000728 |
| Dry B | Pressure | 19.440968 | 19.675292 | +0.234324 | +0.006509 |
| Dry B | Uniform | 19.384063 | 19.094542 | **−0.289521** | **−0.008042** |
| Wet B | Passive | −8.337804 | −8.115971 | +0.221833 | +0.006162 |
| Wet B | Pressure | −18.001290 | −18.000025 | +0.001265 | +0.000035 |
| Wet B | Uniform | −15.116612 | −15.114945 | +0.001667 | +0.000046 |

The frozen equal-weight 12-cell mean D−S is **+1.489637410544 chips = +0.041378816960 initial pots**. Eleven cells favor D; dry B versus uniform loses 0.008042 pot, above the fixed −0.01-pot regression floor. All D absolute exploitability/coverage/recall gates pass, three of four paired exploitability gains exceed 0.001 pot including dry and wet, the fourth does not regress, every return cell meets the floor, and the fixed mean exceeds +0.01 pot. Thus the **own-only performance classification is positive** under the registered thresholds. Final software acceptance and any independent reference audit are still pending; this is not a default promotion.

## Reconciled decision examples

The [machine-readable summary](../results/medium-fixed-opponent-transfer/returns/summary.json) retains the top three favorable and unfavorable decision rows for every one of the 12 cells, including board, own hand, legal menu, both saved probability vectors, reach, conditional action values and root contribution. All 12 × 4,170 information-row contributions reconcile to their exact root differences within `1e-9` chip. The decomposition uses **D reach and S downstream continuation** against the fixed opponent. Its row values are conditional on that continuation, so another reference or continuation could allocate the same root difference differently. They are not isolated causal action swaps or universal poker advice.

- The largest favorable term is dry A against pressure: with `3s 5s` on `4h 9s Qc 3c`, facing an immediate turn decision, the legal menu is fold/call. D uses `[0.279966, 0.720034]`, S `[0.621697, 0.378303]`. D reach is 0.25; conditional fold/call values are about `−18.000/+69.421` chips under S continuation. This row contributes **+7.468652** of the +9.087720-chip root difference. Dry A pressure has +9.087720 turn and zero river contribution because the pressure path settles on the turn.
- The sole negative return cell is dry B against uniform. Its turn subtotal is **+0.234677** chips, river subtotal **−0.524198**, reconciling to **−0.289521** chips. At one turn row with `9d Ts` on `Jc 8h Ad 6c`, legal check/raise-to-36/raise-to-182 probabilities are D `[0.366375, 0.633617, 0.000009]` versus S `[0.448214, 0.550927, 0.000859]`, D reach `0.083333`; conditional values are `[+14.066, −16.492, +1.562]` chips. That row contributes **−0.209684** chips. The river loss is distributed across many smaller rows; for example with `2d 8s` on `Jc 8h Ad 6c 9s`, fold/call/raise-to-146 probabilities are D `[0.583834, 0.342397, 0.073768]` versus S `[0.075097, 0.617828, 0.307076]`, D reach `0.000355852`, and conditional values `[−54, +81, +131]` chips. This river row contributes **−0.028591** chips.

The exact evaluation finished in 48.832 seconds with peak RSS 645,988,352 bytes under the 900-second/1.5-GB caps. Terminal probability mass for each cell is one within `1e-10`; a separate arithmetic pass re-summed roots, forward values, turn/river terms and row contributions. These are four dependent trained **development** games on known public templates. The exact returns have no Monte Carlo sampling interval, but they do not establish unseen-board transfer, population performance or full-game Hold'em strength.

**Next gate:** publish and byte verify this complete own-only result before opening any pinned comparison-only OpenSpiel output. If the separate reference forecast admits, run the independent exploitability and forward-return audit under its original cap; otherwise retain the own result with an inconclusive software acceptance conclusion.
