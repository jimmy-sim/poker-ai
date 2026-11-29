# Zero-row reach recovery: changed rows do not lie on saved paths

**Issue #4, [PR #128](https://github.com/jimmy-sim/poker-ai/pull/128); November 29, 2026 (Pacific).** This is the fixed read-only diagnosis under the [prospective recovery protocol](known-turn-zero-row-reach-recovery.md). It repairs PR #126's selected-example serialization in isolated source without rerunning or revising that inconclusive attempt. All four inputs are previously inspected, dependent development games; deterministic seed 0 is not replication. PR #125's failed strength threshold and negative result are unchanged.

## Fixed result

All four games classify **saved-path unreachable** under the preregistered `1e-12` reach threshold. Of 7,675 changed exact rows, none has positive saved-prefix reach in either policy. Reach-weighted policy total variation and both signed and absolute all-row best-response gain differences are exactly zero in each case. The saved candidate and unanchored control consequently have identical published exploitability, despite visibly different action probabilities at the changed rows. The diagnosis explains why this particular zero-mass fallback did not alter the evaluated play; it is **not a new strength improvement**.

| Known game | Changed turn / river rows | Exploitability, both arms (chips; initial-pot fraction) | Positive-reach changed rows | All-row absolute gain difference (chips) |
| --- | ---: | ---: | ---: | ---: |
| medium/dry OOP A | 13 / 2,849 | 0.498693631; 0.013852601 | 0 | 0 |
| medium/wet OOP A | 2 / 1,187 | 0.644426737; 0.017900743 | 0 | 0 |
| medium/dry OOP B | 3 / 1,093 | 0.738494329; 0.020513731 | 0 | 0 |
| medium/wet OOP B | 14 / 2,514 | 0.636088388; 0.017669122 | 0 | 0 |

The [complete own archive](../results/known-turn-zero-row-reach-recovery/own/manifest.json) saves both policies' legal action probabilities, reach, alternative-action values and additive gain for every exact row, with fixed selected examples. The [fixed report](../results/known-turn-zero-row-reach-recovery/report/report.json) checks each child against the published archive. Both arms have full legal-policy coverage, zero recall violations and independent scalar errors at most `7.106e-15` chips, strictly below `1e-9`. Their turn/river gains remain nonzero; this intervention simply does not touch saved-path decisions. The one parent completed in 151.683 seconds, under the 900-second cap. Four serial child peak RSS values were 671,629,312 / 669,859,840 / 670,728,192 / 671,399,936 bytes, all strictly below 1,500,000,000. The conservative forecast was `336.840 < 900` seconds; elapsed work is not a new forecast.

## A representative river decision and its limits

In medium/dry OOP B, selected exact river row 42 has board `5c 8s Jh 9c 2c`, acting seat 1 holding `5d Kh`, pot 324 chips, and actions `check` / `raise_to 38`. The unanchored probabilities are `[0.5, 0.5]`; the candidate probabilities are `[0.0018817863, 0.9981182137]`. Both have **zero saved-prefix reach**, though counterfactual reach is `1.28079e-5`. Both additive contributions are zero. The displayed alternative-action values are approximately `[162.0000, 185.5503]` chips under each saved policy's fixed opponent and optimized best-reply continuation. Counterfactual reach holds the acting player's reach aside; it is not evidence that the saved policy reaches this node. These local values are neither causal action effects nor universal poker advice. The fixed ranking selected it by reach-weighted variation, then exact information index, without choosing a favorable outcome.

Inspect the same retained decisions and the complete report in Terminal:

```sh
python3 -m json.tool results/known-turn-zero-row-reach-recovery/report/report.json | less
python3 -m json.tool results/known-turn-zero-row-reach-recovery/own/path02/examples.json | less
gzip -dc results/known-turn-zero-row-reach-recovery/own/path02/rows.json.gz | python3 -m json.tool | less
```

The four cases share training design and previously inspected inputs, so there is no unseen-transfer or seed-variability claim. No new policy, training, reference strategy call or default promotion occurred. A new poker-strength intervention would need a separate prospective protocol aimed at decisions that have saved-policy reach; this report does not preregister or start one.
