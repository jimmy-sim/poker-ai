# Independent audit of the saved medium-turn policies

[Issue #184](https://github.com/jimmy-sim/poker-ai/issues/184) / [PR #185](https://github.com/jimmy-sim/poker-ai/pull/185). The [prospective plan](medium-fixed-audit-recovery.md) and [one launch correction](medium-fixed-audit-launch-correction.md) fixed the eight saved PR #171 policy arms, four trained games, three opponents, checks and limits before this result. The [67-file corrected audit archive](../results/medium-fixed-audit-recovery/audit/manifest.json) retains every arm, process record, preflight and independent arithmetic check. The [first audit's missing-package failure](../results/medium-fixed-audit-recovery/failed-audit-attempt-1/manifest.json) is separate and unchanged.

## Fixed comparison and outcome

Seat 1 return is final stack minus 200 chips. One initial pot is 36 chips. S is the signed-regret control and D is the unchanged exact-turn DCFR candidate at matched 80,144,862 charged work. The frozen seat-0 opponents use only legal observations: passive, pressure and uniform over supported legal actions. Each cell is an exact root calculation over the original weighted ranges, blocked cards, legal rivers and saved action probabilities, not a sampled deal. Positive D−S favors D.

| Trained game | Opponent | S chips | D chips | D−S chips | D−S initial pots |
| --- | --- | ---: | ---: | ---: | ---: |
| Dry OOP A | Passive | 35.891500275024 | 36.442987903477 | +0.551487628454 | +0.015319100790 |
| Dry OOP A | Pressure | 34.232748187998 | 43.320468045903 | +9.087719857905 | +0.252436662720 |
| Dry OOP A | Uniform | 30.594212786362 | 31.690254419359 | +1.096041632997 | +0.030445600917 |
| Wet OOP A | Passive | 8.956304878201 | 9.741757893800 | +0.785453015599 | +0.021818139322 |
| Wet OOP A | Pressure | 17.343088166258 | 22.283458394093 | +4.940370227835 | +0.137232506329 |
| Wet OOP A | Uniform | 14.192946835007 | 15.411763586890 | +1.218816751884 | +0.033856020886 |
| Dry OOP B | Passive | 37.628978741144 | 37.655171023104 | +0.026192281960 | +0.000727563388 |
| Dry OOP B | Pressure | 19.440967849276 | 19.675291645977 | +0.234323796702 | +0.006508994353 |
| Dry OOP B | Uniform | 19.384063227892 | 19.094541755414 | **−0.289521472478** | **−0.008042263124** |
| Wet OOP B | Passive | −8.337804092117 | −8.115971238379 | +0.221832853738 | +0.006162023715 |
| Wet OOP B | Pressure | −18.001290433987 | −18.000025426441 | +0.001265007546 | +0.000035139098 |
| Wet OOP B | Uniform | −15.116612247784 | −15.114944903402 | +0.001667344382 | +0.000046315122 |

All 24/24 independently calculated forward roots and 8/8 comparison-only OpenSpiel 2.0.2 scalars agree with the [original published own evidence](https://github.com/jimmy-sim/poker-ai/blob/646e83f2/docs/medium-fixed-opponent-transfer-own.md) within the frozen `1e-9` chip tolerance. The largest root discrepancy is `2.798e-12` chip and largest native scalar discrepancy `7.105e-15` chip. All twelve paired differences reconcile; the equal-weight 12-cell D−S mean is **+0.041378816959542 initial pots**, compared with the original own value `+0.041378816959557`. Eleven cells favor D; dry B/uniform loses `0.008042263124` initial pot. This **passes this separate audit's acceptance rule and independently corroborates the saved own-only pattern**. It does not change [PR #171's original failed required memory audit and inconclusive final acceptance](https://github.com/jimmy-sim/poker-ai/blob/646e83f2/docs/medium-fixed-opponent-transfer-result.md).

The single corrected launch followed a no-policy, no-solver check of the actual child interpreter, source import, NumPy/Numba, pinned OpenSpiel version and Apache-2.0 license hash. Eight children each completed in at most 15.245/90 seconds with maximum sampled RSS 835,305,472/1,500,000,000 bytes. The parent completed in 126.300/780 internal seconds, and the outer operator in 127.388/900 seconds; sampled parent RSS was at most 78,315,520 bytes. Probability mass, legal actions, blocked cards, zero-sum payouts and terminal accounting passed inside each arm. A separately implemented arithmetic check of saved JSON confirmed the roots, scalars, paired differences and mean without loading policies or the reference.

The checked games are four dependent, previously trained finite physical-card inputs. This is corroboration on known cases, with no independent training-seed variation, unseen-board transfer claim, population interval or full-game competitive result. The largest gain is dry OOP A/pressure; dry OOP B/uniform remains an unfavorable poker decision outcome. The next research question, if authorized separately, should target that residual tradeoff using a new prospective plan. No policy was modified or promoted.

## Reproduction and checks

From the repository root, inspect the sealed raw result and rerun the data-only arithmetic checker without recomputing poker values:

```sh
python3 results/medium-fixed-audit-recovery/audit/independent-check.py.txt
python3 -m json.tool results/medium-fixed-audit-recovery/audit/result.json
```

The archived launch/preflight JSON names the exact source `055733ee0c43afb2f791c31986873ebf603c2cff`, Python 3.11.17 optional environment, commands, owner, PIDs, deadlines and durable original logs. The [full correction requalification receipt](../results/medium-fixed-audit-recovery/requalification/manifest.json) and [passing hosted receipt-head run](https://github.com/jimmy-sim/poker-ai/actions/runs/47993252839) precede this corrected launch.

The separate [16-member final-check receipt](../results/medium-fixed-audit-recovery/final-checks/manifest.json) authenticates complete exact-report-head `037e832b5aa91da165fc67f042b39ce0965402f3` logs: locked Python 3.11 `make check` had `6217 passed,150 deselected`; locked Python 3.12 had `6213 passed,4 skipped,150 deselected`; fixed optional Python 3.11 had `2601 passed`, and optional Python 3.12 had `2599 passed,2 skipped`; all-file pinned hooks passed. The source-bound operator took `3094.076/7620` seconds and each role stayed below its 2400-second cap. Actual interpreter, NumPy, pytest/mypy, source path and lock guards passed before and after each suite; both optional roles also verified pinned Numba/OpenSpiel/license. The Python 3.12 base environment retained optional packages from prior qualification, so its skip count differs from the earlier clean-base run; the prescribed complete suite still ran and passed. [Report-head hosted CI 47997392618](https://github.com/jimmy-sim/poker-ai/actions/runs/47997392618) passed all five jobs. Receipt-head hosted CI and review are separate pending gates until reported by the PR.

### Phase review questions

1. **Does a positive D−S chip return prove lower exploitability?** No. The fixed-opponent return and restricted exploitability are different measures; this audit checked already published values rather than training a policy.
2. **Does a complete new audit repair PR #171's failed audit?** No. PR #171 stopped at its original strict memory gate, and its final acceptance remains inconclusive. PR #185 is a separately published audit of saved evidence.
3. **Why is the mean not a population estimate?** The twelve cells share four trained, selected game inputs and saved deterministic policies. Equal weights were fixed in advance for this panel, without random sampling of the broader game.
