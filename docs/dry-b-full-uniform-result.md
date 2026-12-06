# Exact dry-B complete-policy return against uniform

**Result, December 5, 2026 Pacific.** [Issue #162](https://github.com/jimmy-sim/poker-ai/issues/162) / [PR #163](https://github.com/jimmy-sim/poker-ai/pull/163) followed the [prospective protocol](dry-b-full-uniform.md), qualified source, and one capped exact calculation on the original known dry-B turn game. This is a **negative fixed-opponent comparison for the saved DCFR policy**, not a failed software gate or a general ranking of poker agents. The [single raw own result](../results/dry-b-full-uniform/own/exact.json) and [separate independent audit](../results/dry-b-full-uniform/audit/audit.json) agree within the frozen `1e-9` chip tolerance. Historical PR #157 sampled data, PR #159 diagnosis and PR #161 local exact result remain unchanged.

## Fixed game, policies and accounting

The public turn board is `5c 8s Jh 9c`, with a 36-chip starting pot, 182 chips remaining behind each seat and seat 1 acting as the saved-policy bot. The PR #137 final 80m own DCFR average and matched signed-control linear average are authenticated by their original archive/source/snapshot receipts. The chance tree uses all **25** original weighted compatible hand pairs, card removal and **44** legal rivers per pair, or **1,100** physical worlds. The 133,131-node finite action tree preserves the supported legal action abstraction. At every seat-0 decision the PR #157 uniform opponent chooses each supported legal action with equal probability from its own legal observation. It does not use hidden bot cards; the bot policy uses only its own observation row. No new deals, random action samples, training or solver outputs enter this calculation.

Seat-1 return is final stack minus 200 chips, equivalently the negative of the tree's seat-0 zero-sum payoff. One initial-pot unit is **36 chips**. Terminal engine payouts and chip conservation were checked across the complete tree. Exact chance and terminal probability mass, legal action rows and observation-only mapping passed the prospective guards. The source-local suite passed **6,065 tests**, strict mypy, Ruff/format and pinned hooks; source and receipt-head hosted CI passed. [Source receipt](../results/dry-b-full-uniform/source-checks/receipt.md) retains the first test-path, import and ambient-uv failures. The one own run took **11.579511/600 seconds** and **541,081,600/1,500,000,000 peak resident bytes**; [raw receipt](../results/dry-b-full-uniform/own/receipt.md) records source `406bdc2e`, lock and artifact hashes, command, log and PIDs. The independent audit took **12.525623/600 seconds**; its exact peak memory was not recorded, but its 1.5-billion-byte guard did not trip. It recomputed all **4,170** bot decision rows from authenticated policies and engine payouts rather than trusting the raw sums. [Audit receipt](../results/dry-b-full-uniform/audit/receipt.md) preserves its command/log and checks. Final report-head local/hosted checks are reported separately when complete.

## Root result and relation to the sampled study

| Complete saved policy vs uniform | Exact chips per original root deal | Initial-pot units |
|---|---:|---:|
| DCFR final 80m average | +4.965898950508864 | +0.1379416375141351 |
| Signed-control final 80m linear average | +6.3924323115912145 | +0.1775675642108671 |
| DCFR minus signed | **−1.4265333610823507** | **−0.03962592669673196** |

The exact result **confirms the sampled regression's direction** on this fixed game/opponent. PR #157's 512-pair sampled mean was **−4.90234375 chips/deal (−0.1361762 pot)**, which is **3.4758103889 chips more negative**, about **3.44 times** the exact loss magnitude. Its four-block 95% t interval in pot units, **[−0.2266, −0.0457]**, narrowly misses the exact `−0.0396259` by about **0.006074 pot (0.219 chip)** above the reported upper bound. The exact value is deterministic conditional on these frozen ranges, policies and opponent. The sampled interval describes deal/action sampling with only four dependent blocks; an approximate 95% interval need not contain the exact value every time. This discrepancy alone is not evidence of a policy-loading or payout defect: PR #159 replayed every saved sample, and the present independent tree audit agrees with the exact root values. It does argue against treating the sampled point magnitude or narrow interval as a calibrated broad-strength estimate.

## Additive decision attribution

Let D be DCFR, S the signed control and U the frozen uniform opponent. For each **physical** bot decision node `x`, the reported component is `d_D,U(x) × Σ_a [D(a|I(x)) − S(a|I(x))] Q_S,U(x,a)`: `d` is the absolute probability of reaching `x` from the original root under chance, U and D's prior actions; `Q` is seat-1 action value with **S continuation** after `a`. Values and reaches are aggregated over opponent cards and hidden river worlds that share the bot's acting information row. This performance-difference identity telescopes: the 4,170 row components sum to **−1.4265333610823532 chips**, within `2.5e-15` chips of the direct root difference. **Turn: −0.9738011499438569 chips; river: −0.4527322111384964 chips.** The allocation depends on choosing candidate reach and signed continuation; reversing the reference can change individual components and street totals while preserving the root difference. These are reconciled policy-difference terms, not unconditional action advice or independently swappable causal effects.

The largest **unfavorable** and **favorable** rows below retain representative cards, action menus, saved probabilities in action order, candidate root reach and signed-continuation conditional action values. All values are seat-1 chips relative to the original root. Each row's component multiplies its reach by the probability-weighted action-value difference.

| Bot hand; board; decision | Legal actions | D probabilities; S probabilities | D reach | `Q_S` by action, chips | Component, chips/root deal |
|---|---|---|---:|---|---:|
| K♥5♦; `5c 8s Jh 9c`; face immediate all-in | fold, call | `(.300059,.699941)`; `(.000011,.999989)` | .0333333 | `(−18,+50)` | **−0.68010855** |
| K♣7♥; same turn; face immediate all-in | fold, call | `(.872453,.127547)`; `(.999845,.000155)` | .1000000 | `(−18,−30.9091)` | −0.16445136 |
| Q♣7♦; same turn; face immediate all-in | fold, call | `(.850878,.149122)`; `(.999648,.000352)` | .0666667 | `(−18,−29.0909)` | −0.10999908 |
| 4♦3♦; river `Tc` after `5c 8s Jh 9c` | fold, call, raise to 144, raise to 182 | `(.445219,.000000085,.325606,.229175)`; `(.999991,.0000041,.0000025,.0000025)` | .00054796 | `(−18,−54,−96.3333,−73)` | −0.02088273 |
| Q♣7♦; same turn; face a smaller bet with raise option | fold, call, raise to 182 | `(.610482,.003182,.386336)`; `(.702324,.021632,.276043)` | .00759844 | `(−54,−16.0339,+66.4545)` | **+0.09562502** |
| Q♣7♦; same turn; four-action menu | fold, call, raise to 144, raise to 182 | `(.413400,.496887,.015612,.074101)`; `(.454913,.474974,.040071,.030041)` | .0666667 | `(−18,−5.5765,−1.3747,+12.4545)` | +0.08049552 |
| J♠8♦; river `Kc` after `5c 8s Jh 9c` | fold, call, raise to 146 | `(.000021,.193680,.806299)`; `(.000003,.944582,.055415)` | .00006116 | `(−54,+64.8,+121)` | +0.00258075 |

The K♥5♦ row alone is **47.68% of the net −1.426533-chip difference by magnitude** under this attribution convention; favorable components offset some losses. The 4♦3♦ river loss ties at **−0.02088273** on `Tc`, `Td` and `Th` rivers, so one displayed card is representative rather than a selected unique worst case. The raw file contains every row, including other unfavorable and zero-reach decisions. K♣7♥ and Q♣7♦ reveal the opposite error from K♥5♦: DCFR calls more often when signed-continuation call value is **below** folding against this uniform opponent. A blanket “call more” adjustment would therefore be contradicted by the same evidence.

PR #161's K♥5♦ conditional comparison is reconciled under identical reach/opponent/continuation: fold **−18**, call **+50**, DCFR/signed mixtures **+29.5959953993/+49.9992519417** chips, conditional gap **−20.4032565423** and root reach **1/30**, yielding **−0.6801085514** chip/root deal. Because the call is all-in, there is no later bot continuation at this node; its local term exactly matches the corresponding complete-policy attribution. It remains **one component**, not the whole-policy loss. PR #159's −1,814-chip K♥5♦ sampled path subtotal and first-divergence totals are descriptive realized partitions, not these exact policy-difference terms.

## Decision and limits

The verified finding is an opponent-specific known-game loss for the unchanged DCFR average, with a concentrated K♥5♦ fold and additional overcalls and river actions. This says **nothing by itself** about unseen boards/ranges, population opponents, exploitability against a best response, or competitive full-game Hold'em. The two saved policies are deterministic training outputs; the exact expectation removes evaluation sampling noise but supplies no training-seed uncertainty. The fixed uniform opponent is simple and not a proxy for equilibrium play. Opponent adaptation may trade away robustness, and these diagnostics do **not** justify changing the learner or promoting either default.

**Smallest proposed next poker-quality question, not started:** preregister a known dry-B-only opponent-aware action-selection comparison that keeps the two checkpoints fixed, tests the specifically diagnosed turn decisions against uniform **and** the already defined passive/pressure styles, and enforces an exploitability/other-opponent regression guard. This would test whether any improvement in exploiting one fixed opponent can be retained without an obvious robustness loss; it would remain development evidence and need a separate protocol, source gates and budgets. No policy was altered here.

**Questions to explain the result.** (1) Why does the exact loss differ from the sampled loss? Exact integration removes deal/action sampling variation; the four-block sampled interval is approximate and narrowly missed this fixed truth. (2) Why do row components add? Candidate root reaches and signed continuation values form a telescoping performance-difference identity. (3) Why is calling with K♥5♦ not general advice? Its +50-chip call value is conditional on this frozen board, range, all-in action and uniform opponent; other hands on the same board have negative call values. Codex assisted; human time and personal learning were not reported.

Inspect without recomputation from the repository root:

```sh
python3 -m json.tool results/dry-b-full-uniform/audit/audit.json
python3 -c 'import json; x=json.load(open("results/dry-b-full-uniform/own/exact.json")); print(x["pr161_row"]); print(*[(r["hand"],r["board"],r["component_chips"]) for r in sorted(x["rows"], key=lambda r:r["component_chips"])[:5]],sep="\n")'
```

Recalculation requires the locked source-linked environment and a **new** output path; it is unnecessary for inspecting the published evidence and is not authorized as a scientific retry.
