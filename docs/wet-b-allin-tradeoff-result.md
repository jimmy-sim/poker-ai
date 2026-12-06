# Why the public all-in switch loses on wet B

**Answer.** [Issue #168](https://github.com/jimmy-sim/poker-ai/issues/168) traced the already negative [PR #167](public-allin-switch-result.md) switch using its [prospective, read-only protocol](wet-b-allin-tradeoff.md). Under the frozen pressure opponent, the switch H gains **+2.8629731717962548 chips** per root deal over DCFR D on known dry B and loses **−4.296298345643528 chips** on known wet B. The wet-B loss is almost entirely one reached turn decision: Q♠9♦ on `Ad Kc Jd 9s`, facing a 182-chip call. H copies the matched signed policy's near-certain fold although D calls 15.77% and the fixed-opponent, D-continuation call value is about +91.82 chips versus −18 to fold. That row contributes **−4.30269599236827 chips**; small other terms net +0.006397646724742 chip. This explains the switch's exact wet-B fixed-opponent return difference. It does **not** make the switch acceptable, show a trainer defect or prescribe a new rule.

## Exact roots and complete additive accounting

Both original finite games use weighted joint ranges, card removal, every legal river and the PR #137 final 80m own policy probabilities. Seat 0 is PR #157 **pressure**: largest supported legal raise, otherwise check/call, using only its own legal observation. Bot seat 1's terminal return is its final stack minus 200 chips, the negative of tree seat 0's payoff. One initial-pot unit is **36 chips**. H uses S's complete row only when its acting observation shows the opponent publicly all-in, a positive call and supported fold/call; elsewhere H uses D. These are exact deterministic expectations, without deal sampling or a confidence interval.

| Known game | D chips | H chips | H−D chips | H−D initial pots | Favorable terms | Unfavorable terms | Turn | River |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| dry B | 3.0075787710454573 | 5.870551942841712 | +2.8629731717962548 | +0.07952703254989596 | +2.8636769813420515 | −0.0007038095458054053 | +2.862973171796246 | 0 |
| wet B | 57.96581561742656 | 53.66951727178303 | −4.296298345643528 | −0.11934162071232023 | +0.007393705365988014 | −4.303692051009503 | −4.296298345643515 | 0 |

The **additive attribution** uses H's root-to-node reach, including original range/chance mass and H's earlier actions, times the H-minus-D action-mixture difference evaluated with **D continuation** against the same fixed pressure opponent. Every seat-1 information row is retained in [dry-B raw](../results/wet-b-allin-tradeoff/own/dry-b.json) and [wet-B raw](../results/wet-b-allin-tradeoff/own/wet-b.json), including zero and unfavorable rows. The declared absolute-value rank breaks ties by information index. Only five of 4,170 bot rows per game have a nonzero component; all five are immediate turn fold/call responses. Under this pressure opponent, H reaches one such response and coincides with S there. There are no reached switched river terms. Changing the reference policy or continuation convention would change individual attribution terms, even though the root difference remains fixed. Local action values are conditional on the bot's information, the fixed opponent and the D continuation; they are not single-action causal-swap estimates or universal poker advice.

## Every nonzero decision term

Each row has public pot **218 chips**, a **182-chip call**, opponent public stack **0**, bot public stack **182**, legal action order **fold, call**, and D-continuation fold value **−18 chips**. Cards and boards are the bot's own hand and public board; no realized hidden opponent hand enters the decision. `D call` and `H/S call` are saved call probabilities; fold is the complement. `Reach` is H's weighted root reach. `Call value` is the conditional value, in net seat-1 chips, after calling and then following D with pressure fixed. Full precision, action codes, fold/call probabilities and all rows are in the raw files.

| Game / own cards | Board | D call | H/S call | Reach | Call value | Root component, chips |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| dry B K♥5♦ | `5c 8s Jh 9c` | 0.699941109 | 0.999988999 | 0.100000 | +50.000000 | **+2.040325654** |
| dry B K♣7♥ | `5c 8s Jh 9c` | 0.127547122 | 0.000155225 | 0.300000 | −30.909091 | +0.493354077 |
| dry B Q♣7♦ | `5c 8s Jh 9c` | 0.149121534 | 0.000352282 | 0.200000 | −29.090909 | +0.329997251 |
| dry B 4♦3♦ | `5c 8s Jh 9c` | 0.000000217 | 0.000011001 | 0.300000 | −178.636364 | −0.000519696 |
| dry B J♠8♦ | `5c 8s Jh 9c` | 0.999999783 | 0.999988999 | 0.100000 | +152.727273 | −0.000184114 |
| wet B Q♠9♦ | `Ad Kc Jd 9s` | 0.157688784 | 0.000968069 | 0.250000 | +91.818182 | **−4.302695992** |
| wet B 9♣7♠ | `Ad Kc Jd 9s` | 0.000016959 | 0.000649883 | 0.125000 | +75.454545 | +0.007393705 |
| wet B A♠5♠ | `Ad Kc Jd 9s` | 0.999999783 | 0.999988999 | 0.250000 | +171.818182 | −0.000511755 |
| wet B K♥T♥ | `Ad Kc Jd 9s` | 0.999999783 | 0.999988999 | 0.125000 | +175.454545 | −0.000260779 |
| wet B 3♠2♣ | `Ad Kc Jd 9s` | 0.000000217 | 0.000011001 | 0.250000 | −100.909091 | −0.000223525 |

For wet B, the leading negative term is slightly larger in magnitude than the entire loss because one favorable response offsets it. Dry B has three meaningful favorable turn terms: one extra call with K♥5♦ and two avoided losing calls. Both games present the **same public pot, call and stack state** at these reached turn responses, but their boards, own hands and original weighted ranges differ. Thus public all-in status alone does not distinguish when copying S helps. This contrast is an explanation of two outcome-selected cases, not evidence for fitting a board/hand exception. PR #167's relative exploitability failures across three assessment games remain negative and unchanged. No reference solver or new deal was run here.

## Checks, scope and next decision

The protocol was published before any new node values. Source-linked Python 3.11 full `make check` passed **6,090/73 skipped/150 slow deselected**, Ruff/format/strict mypy; both original-config Python 3.11/3.12 optional engine checks passed **1,000 hands/10,039 actions each**; pinned hooks and exact source-head [CI 47663432699](https://github.com/jimmy-sim/poker-ai/actions/runs/47663432699) passed all five jobs. The fictional proof passed 4/4 before the score-blind 21.417s/558 MB profile and 642.266s conservative admission. The **one own process** finished in 22.297/900s, peak RSS 568,967,168/1.5 billion bytes. It checked original source/policy/raw hashes, joint/chance mass, blocked cards, legal action menus, observation mapping, zero-sum terminal payouts, forward/backward roots and additive reconciliation within `1e-9` chip. Both complete own files were published/byte verified before the separate [arithmetic audit](../results/wet-b-allin-tradeoff/audit/audit.json) re-summed every stored component and matched each PR #167 root within `1e-9` chip in 0.105s/92 MB. This audit is independent arithmetic over the saved rows, **not** an independent tree solver or an OpenSpiel audit. Final report-head local/optional/hooks/hosted verification and review are reported separately in the final receipt; software qualification does not reverse the failed PR #167 switch verdict.

**Direction review.** The poker weakness is inconsistent all-in defense, not a demonstrated trainer defect. The trace identifies a concentrated wet-B cost but cannot justify a hand-specific patch from known outcomes. The smallest useful later strength step would prospectively specify a general response mechanism and test it on genuinely uninspected board/range inputs with a separate robustness guard; if such inputs or qualification are unavailable, document that gap. Do not repeat this known-case panel, increase work budgets, or promote a default.

**Inspect without recomputing:**

```sh
python3 - <<'PY'
import json
from pathlib import Path
for name in ('dry-b', 'wet-b'):
    x = json.loads((Path('results/wet-b-allin-tradeoff/own') / f'{name}.json').read_text())
    rows = {r['info']: r for r in x['rows']}
    print(name, x['hybrid_minus_dcfr_chips'], x['street_components_chips'])
    for i in x['ranking']['absolute_top_ten']:
        r = rows[i]
        print(i, r['hand'], r['board'], r['actions'], r['reach'],
              r['dcfr_probabilities'], r['hybrid_probabilities'],
              r['conditional_action_values'], r['component_chips'])
PY
```

**Interview checks.** (1) Why can one row exceed the total wet-B loss? Other rows offset it. (2) Why are all components on the turn? Pressure reaches its all-in response before any river decision where H differs from D. (3) Why does this not prove a new response rule? The two games were selected after their outcomes and all broader robustness gates for H already failed.

Codex assisted with the calculator, checks and report. No human time or personal learning was reported.
