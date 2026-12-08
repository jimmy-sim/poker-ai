# New physical-input medium DCFR comparison: negative result

**Issue [#186](https://github.com/jimmy-sim/poker-ai/issues/186), PR [#187](https://github.com/jimmy-sim/poker-ai/pull/187), December 8, 2026 Pacific.** The [prospective protocol](medium-dcfr-new-cohort.md) and exclusions preceded selection and outcomes. The unchanged signed control and DCFR(1.5,0,2) candidate each trained to matched 80,144,862 charged work on four score-blind selected physical board/range inputs. The full [own archive](../results/medium-dcfr-new-cohort/own/manifest.json) and [exact-return archive](../results/medium-dcfr-new-cohort/returns/manifest.json) retain every 40m/80m checkpoint, policy, score, twelve opponent cells and decision contributions. No trained default or practice installation changed.

## Frozen classification

**Negative.** The candidate met the absolute exploitability/coverage rule on all four and the equal-weight mean return increased by `+0.011033350822354853` initial pots. But only two of four exploitability reductions reached the required `0.001`-pot magnitude (three were required), and two exact opponent-return cells violated the fixed `−0.01`-pot floor: dry A/uniform and dry B/passive. The per-cell regressions independently force the registered negative classification. The complete negative own result stops the comparison before the comparison-only OpenSpiel audit; no reference output was loaded. A positive mean cannot override a prespecified per-cell floor.

## Final 80m exploitability

Seat-1 chips are final stack minus the 200-chip starting stack. One initial pot is 36 chips. All eight arms have whole-policy coverage 1.000 and zero recall violations. Lower exploitability is better. Differences are DCFR minus signed.

| New input | Board | Signed (pots) | DCFR (pots) | Difference (pots) |
|---|---|---:|---:|---:|
| medium_dry_oop_a | `Td Ah 5c 7c` | 0.000057364680 | 0.000001954465 | -0.000055410215 |
| medium_wet_oop_a | `Ad Ts Jd 3d` | 0.000132774622 | 0.000001600959 | -0.000131173663 |
| medium_dry_oop_b | `9c Qh 3s 8s` | 0.001819833902 | 0.000089382715 | -0.001730451187 |
| medium_wet_oop_b | `5c 8c 4d Kd` | 0.008494515943 | 0.000696239285 | -0.007798276658 |

## Exact fixed-opponent root returns

Each opponent chooses only among supported legal actions from its own observation. Positive return is good for the candidate seat; differences are DCFR minus signed, in initial-pot units. The twelve cells are retained separately rather than hidden in the aggregate.

| Input | Opponent | Signed (chips) | DCFR (chips) | Difference (pots) |
|---|---|---:|---:|---:|
| medium_dry_oop_a | passive | 131.768667060 | 131.813551171 | +0.001246781 |
| medium_dry_oop_a | pressure | 138.927488344 | 138.929257372 | +0.000049140 |
| medium_dry_oop_a | uniform | 111.040198793 | 110.391952480 | -0.018006842 |
| medium_wet_oop_a | passive | -11.936864042 | -9.678857631 | +0.062722400 |
| medium_wet_oop_a | pressure | -18.001322764 | -18.000026063 | +0.000036019 |
| medium_wet_oop_a | uniform | -15.903830956 | -15.806517380 | +0.002703155 |
| medium_dry_oop_b | passive | 4.772496507 | 0.971972901 | -0.105570100 |
| medium_dry_oop_b | pressure | -17.981238782 | -17.999861006 | -0.000517284 |
| medium_dry_oop_b | uniform | -12.074299469 | -12.261812172 | -0.005208686 |
| medium_wet_oop_b | passive | 12.281291647 | 13.441810739 | +0.032236641 |
| medium_wet_oop_b | pressure | 21.374460633 | 26.577326304 | +0.144524046 |
| medium_wet_oop_b | uniform | 18.006244074 | 18.660901886 | +0.018184939 |

Equal-weight mean of all 12 paired differences: **+0.011033350822 pots**. All opponents and four games receive equal registered weight. These are exact finite-tree expectations, without Monte Carlo confidence intervals; the four trained inputs are dependent known-template development cases.

## Where the two material return losses occur

The [dry A/uniform file](../results/medium-dcfr-new-cohort/returns/medium_dry_oop_a.json) gives `−0.648246312376` chip total: turn contributions `−0.660435881164`, river `+0.012189568788`. Its largest negative turn component is `−0.264979274126` chip at `7d Ts` on `Td Ah 5c 7c`, pot 36, no call. With check / raise-to-36 / raise-to-182 legal, the signed probabilities are `0.00071345 / 0.59806591 / 0.40122064`; DCFR uses `0.00006709 / 0.52486161 / 0.47507130`. Under signed continuation against frozen uniform, those conditional action values are `138.3199 / 136.7330 / 104.4545` chips, with DCFR reference reach `0.11111111`.

The [dry B/passive file](../results/medium-dcfr-new-cohort/returns/medium_dry_oop_b.json) gives `−3.800523605717` chips total: turn `+0.003163323472`, river `−3.803686929189`. Its largest negative river component is `−0.288915916554` chip at `6c Tc` on `9c Qh 3s 8s Jh`, pot 36, no call. With check / raise-to-36 / raise-to-182 legal, signed uses `0.00000244 / 0.17152107 / 0.82847648`; DCFR uses `0.00000005 / 0.75925154 / 0.24074842`. Conditional action values under signed continuation against passive are `14.4 / 43.2 / 160.0` chips, with DCFR reference reach `0.004208745159`. These components are additive telescoping terms under **DCFR reach and signed continuation**. They are not isolated causal action-swap gains or universal poker advice; the sum across every decision and both streets equals each exact root difference.

## Checks and limits

The 24 score-blind five-million-work paths completed under 900 seconds/1.5 billion bytes. The frozen training forecast was `4441.2774714568295 < 7200` seconds, and the one matched run took 329.123 outer seconds. The four-policy-pair load profile took 43.673 inner seconds; exact-return forecast `447.34649708200595 < 900`; the one exact evaluation took 49.863 outer seconds and peaked at 687,833,088 sampled bytes. Independent read-only arithmetic across all 12 cells and 50,040 decision rows found worst terminal-mass error `2.205e−13`, forward-vs-root error `2.842e−14` chip and additive reconciliation error `3.091e−14` chip, each within the frozen `1e−9`-chip tolerance. Source qualification and frozen-cohort/admission-head hosted checks passed before the scientific run. Final source-bound qualification at the negative-report head passed: Python 3.11 base `6234 passed,150 deselected`, Python 3.12 base `6230 passed,4 skipped,150 deselected`, fixed 82-file optional 3.11 `2601 passed`, optional 3.12 `2599 passed,2 skipped`, and pinned all-file hooks. The aggregate local operator took 3080.797714 seconds under its unchanged 7620-second cap; every command stayed under 2400 seconds. Pre/post checks pinned actual interpreter, NumPy, Numba, OpenSpiel 2.0.2, its Apache-2.0 license, lock SHA-256 and source import paths. All five [report-head hosted jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/48050135189) passed. The [final check receipt](../results/medium-dcfr-new-cohort/final-checks/manifest.json) retains the complete local and hosted logs. A first uncommitted packaging attempt failed on a `gzip.open` argument; its incomplete manifest and failure note are retained in the durable parent work directory, and the final 15-member receipt independently verifies every included byte.

These four new physical boards/ranges were drawn once under the fixed exclusion inventory, on public templates already studied. They are **not** unseen-template transfer, independent training-seed replication, a population estimate or full-game competitive strength. Lower exploitability did not ensure better exact return against all fixed opponents. The negative result does not justify changing the installed playable agent or a default. PR #171 remains originally inconclusive after its failed audit; PR #185 separately authenticated the old four development games and is not recast as new-input evidence.

Inspect a representative decision (from the repository root):

```sh
jq '[.opponents[] | select(.opponent=="passive") | .rows[]] | min_by(.component_chips) | {board,hand,street,pot,call_amount,actions,signed_probabilities,candidate_probabilities,reach,conditional_action_values,component_chips}' results/medium-dcfr-new-cohort/returns/medium_dry_oop_b.json
```

**Next decision, not started here:** A distinct prospective study would need to test whether the large dry-B passive river loss reflects opponent-specific value extraction across more score-blind physical inputs, with explicit return safeguards. This result does not establish a training defect or authorize policy tuning on these evaluation outcomes.
