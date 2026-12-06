# Exact dry-B saved-policy returns across three frozen opponents

**Result, December 6, 2026 Pacific.** [Issue #164](https://github.com/jimmy-sim/poker-ai/issues/164) / [PR #165](https://github.com/jimmy-sim/poker-ai/pull/165) followed the [prospective protocol](dry-b-other-opponents.md). The unchanged PR #137 final 80m own DCFR average has a **small exact advantage against passive** and a **substantial exact disadvantage against pressure**, while PR #163 already established a disadvantage against uniform. The [one own result](../results/dry-b-other-opponents/own/receipt.md) and [separate independent audit](../results/dry-b-other-opponents/audit/receipt.md) agree within the frozen `1e-9` chip tolerance. This is an opponent-dependent tradeoff on one already known finite game, not a new training or default result. PR #157's original sampled classifications remain unchanged.

## Frozen calculation and checks

The game is original dry B, turn board `5c 8s Jh 9c`, 36-chip root pot, 182 chips behind each player, seat 1 as the saved bot, original action abstraction and weighted physical joint ranges. The calculation integrates all **25** compatible weighted hand pairs, every **44** legal river per pair and each policy's saved action probabilities over 133,131 tree nodes. Seat-0 passive checks if legal, otherwise calls; pressure takes the largest supported legal raise, otherwise checks/calls. Both rules use only seat 0's legal `Observation`; the bot uses its own saved information row. Seat-1 value is final stack minus 200 chips, equivalent to the negative of seat-0 zero-sum payoff; 36 chips equal one initial-pot unit.

Seven focused analytic, malformed-input and real-archive tests passed. The [source receipt](../results/dry-b-other-opponents/source-checks/receipt.md) records complete local `make check` (**6,080 passed, 73 skipped, 150 slow deselected**, Ruff/format and strict typing), pinned hooks, and passed exact-source and receipt-head hosted CI. The one own process took **12.239/600 seconds**, peak **543.6/1,500 MB** RSS, and wrote both complete 4,170-bot-row raw files after each checked opponent. The separate audit took **12.839/600 seconds**; its memory guard did not trip, but exact audit peak RSS was not recorded. It independently propagated reach from the root and signed continuation from engine terminal payouts, checking every saved row, legal menu, root, terminal mass and contribution. The source, lockfile, game, policies and historical receipts are unchanged. Final report-head local/hosted checks are reported separately on PR #165 and its final receipt.

## Exact whole-policy returns

All values are seat-1 chips per original weighted root deal. DCFR minus signed is the paired whole-policy difference. The uniform row is **the already published PR #163 exact result**, not a new run.

| Opponent | DCFR chips | Signed chips | Exact difference chips | Exact difference /36-chip pot | Turn component chips | River component chips |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Passive | +5.707293007133986 | +5.540910811034694 | **+0.16638219609929195** | +0.004621727669424776 | +0.01934729696311225 | +0.14703489913618084 |
| Pressure | +3.0075787710454573 | +5.870551942841712 | **−2.8629731717962548** | −0.07952703254989596 | −2.862973171796246 | 0.0 |
| Uniform, PR #163 | +4.965898950508864 | +6.3924323115912145 | **−1.4265333610823507** | −0.03962592669673196 | −0.9738011499438569 | −0.4527322111384964 |

For each newly computed opponent, candidate/control forward terminal mass differs from one by less than `1e-10`; forward and backward returns and the sum of all decision components agree within `1e-9` chip. The audit recomputed **all 4,170 rows per opponent** from authenticated saved policies rather than trusting the raw aggregate. Exact enumeration is conditional on these fixed game and opponent inputs and has no deal-sampling confidence interval.

PR #157's unchanged 512-pair sampled estimates on dry B were **−0.14453125 chips/deal** against passive (−0.0040147569 pot; four-block 95% interval [−0.1182439,+0.1102144]), **+2.55078125 chips/deal** against pressure (+0.0708550 pot; [−0.1519590,+0.2936690]), and **−4.90234375 chips/deal** against uniform (−0.1361762 pot; [−0.2266334,−0.0457191]). Passive and pressure sampled point signs disagree with their exact values, but **both exact values lie inside their preregistered sampled intervals**. The uniform exact value is outside its rounded four-block interval as PR #163 already documented. Those intervals describe deal/action sampling in four dependent blocks, not training-seed or population uncertainty. The PR #157 aggregate remains **inconclusive**, and its historical cell classification is not rewritten by this analysis.

## Additive decision accounting

Use signed control S as the reference. At every physical bot node x, weight by the absolute reach under DCFR D, fixed opponent and chance, then multiply each difference in action probability `D(a|I(x))−S(a|I(x))` by the signed-policy continuation value `Q_S(x,a)`. Aggregate by saved information row and street. The resulting components telescope to `V(D)−V(S)`; they depend on this reference and continuation convention. A row's action values assume the stated opponent stays fixed and signed control continues after that action. They are conditional diagnostic values, not causal changes from swapping one action while retaining all other DCFR continuations, and not universal poker advice. All 4,170 rows, including zero-reach and unfavorable rows, remain in the raw files.

For the tables, `D/S` are candidate and signed probabilities in legal action order, `Q_S` is the conditional seat-1 action value in chips, and `d_D` is absolute candidate reach from the original root. Display values are rounded for reading; the raw rows contain the values used for exact reconciliation. Each list is ordered by the protocol's signed component rule, with key tie breaks.

**Passive: five largest unfavorable components.** The passive opponent never bets, so these rows are bot initiative choices rather than responses to an all-in.

| Hand; board suffix | Legal actions | D / S | `d_D`; `Q_S` chips | Component chips |
| --- | --- | --- | --- | ---: |
| 3♦4♦; turn | check, raise 36, raise 182 | (.723308,.276681,.000012) / (.725434,.274559,.000007) | .300000; (−59.725,−140.709,−178.636) | −0.051719 |
| 3♦4♦; river 2♣ | check, raise 36, raise 182 | (.807682,.140883,.051435) / (.865114,.129461,.005425) | .003945; (−18,−54,−200) | −0.034660 |
| 3♦4♦; river 2♥ | check, raise 36, raise 182 | (.807682,.140883,.051435) / (.865114,.129461,.005425) | .003945; (−18,−54,−200) | −0.034660 |
| K♥5♦; river 4♠ | check, raise 108, raise 146 | (.902510,.083696,.013794) / (.002492,.561126,.436382) | .000972; (+13.5,+40.5,+50) | −0.027509 |
| 3♦4♦; river 8♦ | check, raise 36, raise 182 | (.936178,.006199,.057624) / (.966243,.001786,.031972) | .004932; (−18,−54,−200) | −0.023808 |

**Passive: five largest favorable components.**

| Hand; board suffix | Legal actions | D / S | `d_D`; `Q_S` chips | Component chips |
| --- | --- | --- | --- | ---: |
| K♥5♦; turn | check, raise 36, raise 182 | (.465585,.534346,.000069) / (.535443,.464062,.000495) | .100000; (+38.888,+50.335,+50) | +0.079980 |
| K♣7♥; river T♠ | check, raise 36, raise 182 | (.000000,.016940,.983059) / (.000004,.113260,.886737) | .003709; (+18,+54,+200) | +0.052161 |
| K♣7♥; river 6♠ | check, raise 36, raise 182 | (.000000,.014986,.985014) / (.000004,.084451,.915545) | .004173; (+18,+54,+200) | +0.042321 |
| 3♦4♦; river 5♠ | check, raise 108, raise 146 | (.232515,.511515,.255971) / (.122026,.362942,.515032) | .001509; (−47.25,−141.75,−175) | +0.028757 |
| Q♣7♦; river T♠ | check, raise 36, raise 182 | (.000000,.018573,.981427) / (.000004,.111824,.888172) | .001978; (+18,+54,+200) | +0.026935 |

**Pressure: all five nonzero decision components, losses then gains by magnitude.** The opponent's maximum legal raise is the immediate turn all-in in this game. No river bot decision is reached, hence the exact river contribution is zero; this does not mean the river is irrelevant to showdown payouts.

| Hand | Legal actions | D / S | `d_D`; `Q_S` chips | Component chips |
| --- | --- | --- | --- | ---: |
| K♥5♦ | fold, call 182 | (.300059,.699941) / (.000011,.999989) | .100000; (−18,+50) | **−2.040326** |
| K♣7♥ | fold, call 182 | (.872453,.127547) / (.999845,.000155) | .300000; (−18,−30.909) | −0.493354 |
| Q♣7♦ | fold, call 182 | (.850878,.149122) / (.999648,.000352) | .200000; (−18,−29.091) | −0.329997 |
| 3♦4♦ | fold, call 182 | (1.000000,.000000) / (.999989,.000011) | .300000; (−18,−178.636) | +0.000520 |
| J♠8♦ | fold, call 182 | (.000000,1.000000) / (.000011,.999989) | .100000; (−18,+152.727) | +0.000184 |

The three pressure losses sum to **−2.8636769813420515 chips**; two small gains total **+0.0007038095458054053**, reconciling to **−2.8629731717962548** within tolerance. K♥5♦ alone accounts for about **71.27% of the net pressure loss by magnitude** under this allocation. It reaches with probability **0.1** against pressure, compared with **1/30** against uniform in PR #163, so its root component is about three times the PR #163 **−0.680109-chip** component. Under passive the immediate all-in defense node is unreachable; K♥5♦'s reached turn initiative row instead contributes **+0.079980 chip**. K♣7♥ and Q♣7♦ turn defense against pressure lose by *calling too often* when call values are below folding, whereas K♥5♦ loses by folding too often when call value exceeds folding. The evidence rules out a blanket “call more” or “fold more” fix. On passive turn initiative, K♣7♥ contributes −0.000294 chip and Q♣7♦ contributes −0.016013 chip; their river continuations can differ. These values depend on the same saved policies, opponent and signed-continuation convention.

## Decision and limits

This is **not a consistent DCFR disadvantage across all three fixed styles**: passive is slightly favorable, while uniform and pressure are unfavorable. Pressure's loss is a concentrated response to its deterministic all-in, whereas passive leads to different reached turn/river choices. The sign pattern supports an **opponent-specific tradeoff**, not proof of a trainer defect. It also does not prove that a particular adaptive policy would improve broader play. Both policies were trained deterministically on this previously inspected finite game; the three scripted opponents are not representative of unseen boards, a poker population or full-game Hold'em. No reference solver, retraining, new random deal, policy tuning or default promotion occurred.

**Direction review:** The poker weakness is a concentrated turn defense against an always-max-raise opponent, with a smaller uniform loss and slight passive gain. The new evidence identifies where the saved policies differ and shows that PR #157's four-block samples can misstate per-cell signs while still having broad intervals. It enables considering a separate, prospectively guarded question about whether a legal-observation opponent-aware policy can improve *matched* fixed-opponent return without worsening exploitability or other styles. The existing evidence does not justify changing training, selecting favorable hands, or promoting either saved checkpoint. A new protocol must define adaptation information, controls, fresh assessment inputs, robustness gates and compute before any outcome; if those inputs or guards are unavailable, the next step is to document that gap rather than relabel these known cases as unseen. No next experiment was run as part of this report.

**Review questions.** (1) Why can pressure and passive signs differ? The opponents choose different legal actions, changing which bot decisions are reached. (2) Why is the pressure river component zero? The fixed max raise is all-in on the turn, leaving no later bot action, although river cards still decide showdowns. (3) Why can a sampled point estimate disagree with the exact sign? Four finite random blocks include deal and action noise; both passive and pressure exact values remain inside their original broad intervals. Codex assisted; human time and personal learning were not reported.

Inspect the published rows without rerunning the scientific calculation:

```sh
python3 -m json.tool results/dry-b-other-opponents/audit/audit.json
python3 -c 'import json; x=json.load(open("results/dry-b-other-opponents/own/pressure.json")); print(*[(r["hand"], r["board"], r["reach"], r["component_chips"], r["conditional_action_values"]) for r in sorted(x["rows"], key=lambda r:r["component_chips"])[:5]], sep="\n")'
```

Recomputing outcomes to look for a better sign is not an inspection step and is prohibited by this frozen one-run protocol.
