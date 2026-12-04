# Street-selected saved-average policy: negative on two known games

**Issue #4, PR #151; December 3, 2026 Pacific.** This is the fixed report
for the [prospective protocol](known-high-spr-street-splice.md) and its
[pre-outcome clock correction](known-high-spr-street-splice-amendment-1.md).
The one candidate takes every exact turn row from the saved `gamma=1` average
and every exact river row from the saved `gamma=2` average at matched 40m/80m
work. The gamma-two policy at the same game/work is the control. The two games
were already inspected, are dependent development cases, and are not unseen
validation. No training, card selection, weight tuning or policy retry occurred.
PR #144's original report failure, PR #145's separate inconclusive recovery,
and PR #149's negative gamma-one result remain separate outcomes.

## Result and frozen decision

Exploitability is exact restricted-game NashConv/2 in chips; the displayed
pot fraction divides by the four-chip initial pot. Lower is better. `Δ` is
splice minus same-work gamma-two control; positive means worse play.

| Game | Charged work | Gamma-two control, pots | Gamma-one parent, pots | Splice, pots | Δ, pots | Splice turn / river loss, chips |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| dry/OOP A, 40m | 40,004,124 | 0.005402301311 | 0.009283202208 | 0.043330575578 | +0.037928274267 | 0.144985579831 / 0.028336722482 |
| dry/OOP A, 80m | 80,008,248 | 0.001654553229 | 0.002344590540 | 0.019879604532 | +0.018225051303 | 0.074160007003 / 0.005358411126 |
| wet/IP B, 40m | 40,058,284 | 0.000765755788 | 0.001938473516 | 0.001102329218 | +0.000336573429 | 0.001223886352 / 0.003185430518 |
| wet/IP B, 80m | 80,050,026 | 0.000361292689 | 0.000715175028 | 0.000447562694 | +0.000086270005 | 0.000307147410 / 0.001483103365 |

At 80m, the relative reductions `(control − splice)/control` are
**−1101.51% dry** and **−23.878% wet**; the paired range is
`[+0.000086270005,+0.018225051303]` pots, with dry worst. Dry's splice
also misses the frozen `<=0.01`-pot absolute limit. Both 80m pairs exceed
the `+0.00005`-pot material-regression boundary. Therefore the frozen
classification is **negative**, not positive or inconclusive. The earlier
PR #144 `0.001`-pot practical-size rule is a separate historical rule and
does not replace this experiment's absolute and paired gates. This candidate
is not promoted.

The [own archive](../results/known-high-spr-street-splice/own/manifest.json)
contains all four policies, exact-row contributions and the fixed 35
decision IDs at both checkpoints. Whole coverage is 1.0 and recall
violations are zero in every case. Inherited post-initial-river coverage is
0.877826 dry and 0.781159 wet; it is reported separately from whole
coverage. Each turn-plus-river contribution sum matches its whole score
within `1.70e-14` chips, below the `<1e-9`-chip rule. Policy files are
37,972/37,876 bytes dry and 26,525/26,425 bytes wet at 40m/80m. The one
own process took 23.911/900 whole seconds, peak RSS 477,020,160 bytes
against the strict 1.5-billion-byte cap. Case scorer clocks in the raw
record are nested/overlapping measurements, so they are not added as run
wall time. The separate comparison-only [OpenSpiel 2.0.2 audit](../results/known-high-spr-street-splice/native/manifest.json)
took 34.176/900 whole seconds, peak RSS 642,531,328 bytes, and agrees
with all four own scalars within `4.951594689828198e-14` chips (fixed
limit `<1e-9`). The installed Apache-2.0 license SHA-256 is
`cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`.
Reference outputs were used only after own publication, for numeric audit.
The [fixed report JSON](../results/known-high-spr-street-splice/report/result.json)
and its manifest retain the classification and every paired readout.

## Representative fixed decisions

The following are descriptive *composite-policy* readouts from the
preregistered selected IDs, not card-picked recommendations. For each row,
the displayed action values are conditional chip values for the acting seat
against this saved policy's fixed opponent and an optimized best-response
continuation. Counterfactual reach omits the acting player's own earlier
choice probabilities; the separate saved-prefix reach includes the observed
policy prefix. Local additive loss contributes to this policy's BR gain. A
cross-policy change in loss is not a causal one-action swap gain, because
opponents, reach and continuations can change with the whole policy.

| 80m game / exact ID | Acting seat, hole; board | Legal actions | Saved splice probabilities | Counterfactual / saved-prefix reach | Conditional action values, chips | Additive loss, chips |
| --- | --- | --- | --- | --- | --- | ---: |
| dry A / 71 | seat 1, `6c 9d`; `4h 7c Ad Kd` | fold, call, raise to 16, raise to 198 | 0.948614, 0.051268, 0.000095, 0.000022 | 0.286860 / 0.286860 | −2.000, −1.791, −6.067, −58.038 | 0.028651092 |
| dry A / 0 | seat 0, `6d Ah`; `4h 7c Ad Kd` | check, raise to 4, raise to 198 | 0.065469, 0.802570, 0.131961 | 0.333333 / 0.333333 | 2.122, 2.301, 2.249 | 0.003094232 |
| wet B / 2 | seat 1, `8c 8d`; `6d 5h 4h Ks 2c` | check, raise to 4, raise to 198 | 0.849777, 0.148905, 0.001318 | 0.0000863236 / 0.0000863145 | 1.727, 2.544, −7.697 | 0.0000305511 |

The wet `8c 8d` row is one of 32 frozen river IDs; its other selected
boards and all 40m observations remain in the own archive. The representative
dry turn row alone cannot explain the whole result without the other rows and
recomputed best responses. Both seat gains, game value, all exact-row losses,
reach weights and saved probabilities are retained in that archive.

To inspect the same selected decisions from a repository checkout:

```sh
python3 - <<'PY'
import json
from pathlib import Path
rows = json.loads(Path('results/known-high-spr-street-splice/own/result.json').read_text())['rows']
for row in rows:
    print(row['game'], row['work_label'], row['exploitability_fraction_initial_pot'])
    for decision in row['selected_rows']:
        if decision['exact_info'] in (71, 0, 2):
            print(decision['exact_info'], decision['hole'], decision['board'],
                  decision['legal_actions'], decision['saved_probabilities'],
                  decision['counterfactual_reach'],
                  decision['alternative_action_values_chips'])
PY
```

## Interpretation and next decision

The fixed splice does **not** preserve the gamma-two whole-policy result.
Its dry 80m river contribution is small relative to its 0.074160-chip turn
contribution, consistent with the changed turn policy creating a different
exploitable continuation despite identical saved river action probabilities.
The independently checked whole scores reject this candidate under the
registered known-case criterion. They do not isolate whether the dry loss is
caused by policy incompatibility across streets, turn averaging, convergence,
or another mechanism; those are hypotheses. There is no seed-based
uncertainty estimate: the trainer was deterministic, and the two selected
games/checkpoints are dependent. These restricted games do not establish
population transfer or full-game poker strength.

**Direction review:** The poker weakness remains large exploitable turn and
river decisions in high-SPR restricted games. This test answers whether a
simple whole-street saved-policy combination can carry the known dry-turn
change without losing whole-policy strength; it cannot. Further work, if
justified after PR #151's final checks, should address turn/river interaction
with its own prospective mechanism and qualification, rather than adjusting
this failed splice or choosing favorable cards/weights. Stop this experiment
at its fixed negative result and do not promote a default.
