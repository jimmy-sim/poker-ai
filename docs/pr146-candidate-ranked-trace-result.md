# Candidate-ranked saved-policy trace: one bounded result

**December 3, 2026 Pacific; [prospective plan](pr146-candidate-ranked-trace.md);
[PR #147](https://github.com/jimmy-sim/poker-ai/pull/147).** This is a read-only
trace of four already saved 80m average policies on two **known**, dependent
physical inputs. The complete [raw archive](../results/pr146-candidate-ranked-trace/raw/manifest.json)
was published and all 11 GitHub blobs byte-verified before this interpretation.
All five [raw-head hosted jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/47076531310)
passed exact `0c665175`. No retraining, new input, policy tuning or reference
solver call occurred. PR #144's failed report remains stopped inconclusive;
PR #145's recovery remains separately inconclusive; PR #146's four-input
diagnosis and all frozen thresholds are unchanged.

## Coverage and scalar reconciliation

Exploitability is restricted-game NashConv/2 in chips, divided by the four-chip
initial pot for the published score. An additive row is half of one seat's
unilateral best-response gain. The 35 rows were ranked by the **candidate's
published additive chips** with exact row index breaking ties, before reading
their cards or action values. All selected rows, including unfavorable arm
comparisons, are in `raw/raw-trace.json`.

| Known input / target street | Published control / candidate total (chips) | Selected candidate chips | Share of candidate street / whole | Recomputed maximum full-row error |
| --- | ---: | ---: | ---: | ---: |
| dry/OOP A turn, top 3 | 0.0185717263 / 0.00661821292 | 0.00455056171 | 98.7183% / 68.7582% | 3.16e-16 chips |
| wet/IP B river, top 32 | 0.00933389714 / 0.00144517075 | 0.000864411027 | 60.0408% / 59.8138% | 2.08e-16 chips |

Both totals divide by four to reproduce the PR #145/146 published
initial-pot scalars. Every exact row, turn/river sum and scalar reconciled
within the unchanged `1e-9`-chip tolerance; independent verification checked
four saved cases, 35 selected rows and 70 arm observations with **zero**
selected-row difference from the archived vectors. The one guarded trace
finished in **29.812323/900 seconds**, peak RSS **469,630,976<1.5 billion**
bytes. Its exact source, command, environment, PID, deadline, log and output
are retained in the raw archive and persistent run folder.

## Dry/OOP A: three turn decisions

All three share turn board **`4h 7c Ad Kd`**. The top row alone contributes
`0.003879802` chips, **84.1670% of the candidate turn residual** and
58.6231% of its whole residual. The other two rows contribute
`0.000380326` and `0.000290434` chips. The saved control's contribution is
*lower* than the candidate's at the top row, despite the candidate's lower
whole-spot exploitability; its two other turn rows are much larger in control.
Thus a single local arm comparison cannot explain the global paired gain.

For each arm below, `p` and conditional action values `Q` follow the listed
legal actions. `cf/prefix` are counterfactual/saved-prefix reach; values and
additive contributions are chips. Full precision is in the raw archive.

- **Rank 1, exact row 71, seat 1, `6c 9d`, pot 8;**
  legal `fold / call / raise_to 16 / raise_to 198`.
  Control: `p=[.936376,.062559,.00105010,.0000144714]`,
  `cf/prefix=.234299/.234299`,
  `Q=[-2,-1.987719,-4.149842,-57.867220]`,
  additive `0.001707924`.
  Candidate: `p=[.977501,.0224954,.000003932,.000000157]`,
  `cf/prefix=.291361/.291361`,
  `Q=[-2,-1.972780,-6.097289,-58.219923]`,
  additive `0.003879802`. Under this candidate's fixed-opponent/optimized
  continuation trace, calling has a slightly higher local value than folding;
  this conditional difference is **not** an instruction to call in play.
- **Rank 2, exact row 0, seat 0, `6d Ah`, pot 4;**
  legal `check / raise_to 4 / raise_to 198`.
  Control: `p=[.0139805,.653769,.332251]`,
  `cf/prefix=.333333/.333333`,
  `Q=[2.414776,2.439409,2.376456]`,
  additive `0.003543404`.
  Candidate: `p=[.0646442,.817480,.117876]`,
  same `cf/prefix=.333333/.333333`,
  `Q=[2.110981,2.111320,2.092147]`,
  additive `0.000380326`.
- **Rank 3, exact row 6730, seat 0, `5h 8h`, pot 4;**
  same three legal actions.
  Control: `p=[.00475889,.727460,.267781]`,
  `cf/prefix=.666667/.666667`,
  `Q=[1.746299,1.829971,1.772014]`,
  additive `0.005305997`.
  Candidate: `p=[.000631023,.902386,.0969829]`,
  same `cf/prefix=.666667/.666667`,
  `Q=[1.810253,1.952153,1.944093]`,
  additive `0.000290434`.

## Wet/IP B: a repeated river pattern, with a residual tail

The fixed 32 candidate-ranked rows cover 60.0408% of candidate river
residual. The top three alone cover only 6.3668%; ranking was **not** extended
after observing that fact. Within the 32 fixed rows, 26 are seat 1 with
`8c 8d` on different river cards and account for **55.1786%** of all candidate
river residual; five are seat 1 with `7h Js` and account for **4.4340%**;
one is seat 0 with `Qh Qs` and accounts for **0.4281%**. The remaining
39.9592% of candidate river residual lies outside this fixed trace. Each
selected row has legal actions `check / raise_to 4 / raise_to 198`.

The prospectively displayed ranks **1, 2, 3 and 16** are exact rows
`2, 71, 131, 1451`, respectively: seat 1, hole `8c 8d`, pot 4, boards
`6d 5h 4h Ks 2c`, `6d 5h 4h Ks 2d`, `6d 5h 4h Ks 2h`,
and `6d 5h 4h Ks 9h`. Each has the same saved observations at displayed
precision (and the same exact probability/value arrays in the raw trace):

| Arm | `p` in legal order | `cf/prefix` | Conditional `Q` chips | Additive chips per row |
| --- | --- | --- | --- | ---: |
| Control | `[.991832,.00816438,.000004032]` | `.000121460/.000121449` | `[1.454588,2.170756,-25.540421]` | 0.0000431406 |
| Candidate | `[.849777,.148905,.00131805]` | `.0000863236/.0000863234` | `[1.726990,2.544150,-7.697173]` | 0.0000305542 |

**Fixed displayed rank 32, exact row 4035**, is seat 0, hole `Qh Qs`,
board `6d 5h 4h Ks 2c`, pot 4, with the same three legal actions.
Control: `p=[.00437223,.00831770,.987310]`,
`cf/prefix=.0113632/.0113632`,
`Q=[2.274597,3.028896,3.212159]`, additive `0.0000319508`.
Candidate: `p=[.00155543,.00111859,.997326]`,
`cf/prefix=.0113636/.0113636`,
`Q=[3.053430,2.903452,3.396355]`, additive `0.00000616338`.
All 32 physical boards, holes and arm observations are retained in raw JSON;
the five `7h Js` rows are included there, without choosing an extra
representative after viewing outcomes.

The 26 `8c 8d` rows share identical saved probabilities and conditional
values across distinct river cards. This establishes a **repeated trace
pattern**, not its cause. The archive does not identify the partition row
assigned to each exact decision, and identical values can also arise from
payoff-equivalent continuations. These data alone cannot distinguish river
information grouping from finite-budget averaging or strategic equivalence.
Likewise, dry/OOP A's concentrated row does not establish that changing one
action would improve the whole policy.

Each arm's trace fixes **that arm's own saved opponent policy** and an
**optimized best-reply continuation**. Opponent and continuation mixtures can
differ across arms. Conditional local values are diagnostic under those fixed
assumptions; they are not causal action-swap gains or universal poker advice.
These deterministic cases share known public templates and have no
independent-seed or population-generalization interpretation.

**Direction review:** weakness: dry/OOP A's turn residual and wet/IP B's
diffuse river residual. New evidence: one dry turn row dominates that street,
and 26 wet river rows repeat the same `8c 8d` action/value pattern while the
fixed top 32 explain 60.04% of river loss. Decision enabled: inspect exact
information-to-partition membership before proposing a river representation
change; the current trace cannot assign the repeated pattern to a collision.
This is the smallest justified next check within existing permissions because
it could identify a representation weakness or rule one out. Change direction
if the partition rows are already distinct or the mapping audit fails;
then a separate prospective matched-work learner/averaging question would be
needed. No next experiment or default promotion is implied by this report.

To inspect the same fixed rows without rerunning policy traces:

```sh
python3 - <<'PYDECISIONS'
import json
from pathlib import Path
r=json.loads(Path('results/pr146-candidate-ranked-trace/raw/raw-trace.json').read_bytes())
for spot in r['inputs']:
    for row in spot['rows']:
        print(spot['game'], row['rank'], row['board'], row['hole'],
              row['legal_actions'], row['observations'])
PYDECISIONS
```

### Three review questions

1. **Does the dry turn's largest row prove one action change improves global
   play?** No. Its values fix that arm's opponent and optimized continuation;
   the whole policy's reach and response could change after an intervention.
2. **Do identical wet river probabilities prove an information collision?**
   No. The exact-to-partition mapping is absent from this trace, and distinct
   decisions can have the same strategy or payoff.
3. **Is the wet river residual fully explained by the top 32 rows?** No.
   They cover 60.0408%, leaving 39.9592% outside the frozen trace.
