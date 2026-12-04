# Exact-turn loss concentration in the failed street splice

**Issue #4; December 3, 2026 Pacific.** This is the fixed, read-only report for
the [prospective PR #152 protocol](known-high-spr-splice-turn-loss.md). Its
[complete raw trace](../results/known-high-spr-splice-turn-loss/raw/manifest.json)
was published and byte-verified before interpretation; all five [raw-head
checks](https://github.com/jimmy-sim/poker-ai/actions/runs/47280463912) passed.
The [fixed report JSON](../results/known-high-spr-splice-turn-loss/report/result.json)
applies the registered rule to those same rows. PR #151's independently audited
**negative** poker-strength result remains negative; this diagnosis makes no
new policy, training run or unseen-input claim.

## Fixed answer

The additional dry/OOP A 80m turn loss of the street splice versus the
complete gamma-one policy is **top-three concentrated** under the registered
50% rule. Of `0.070244815831` chips of gross positive turn deterioration,
exact rows **4455**, **71** and **0** contribute `0.040049098558`,
`0.028402024391` and `0.001762195064` chips, respectively. Together they
account for **99.95515994%** of the gross; row 4455 alone accounts for
57.01360034%. Six improving rows offset `0.000059299939` chips, leaving a
net **`+0.070185515893` chips**, or `+0.017546378973` four-chip initial pots,
of turn loss. The top ten positive rows account for 99.99999977% of gross.
The full 40-row signed distribution, including 20 exact zeros, is in the
[raw result](../results/known-high-spr-splice-turn-loss/raw/result.json).

The same three IDs lead at 40m, where the top three account for 99.90092555%
of gross deterioration. That checkpoint is dependent evidence from the same
deterministic training trajectories. Wet/IP B's 80m turn deterioration is
also concentrated in relative terms, but its net size is only
`+0.000017585177` chips; its river subtotal is much larger.

| Known game / work | Gamma-two whole | Gamma-one whole | Splice whole | Gamma-two turn / river | Gamma-one turn / river | Splice turn / river | Splice − gamma-one turn | Positive / improving / zero turn rows | Top 1 / 3 / 10 gross-positive share |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Dry/OOP A 80m | 0.00661821292 | 0.00937836216 | 0.0795184181 | 0.00460964473 / 0.00200856819 | 0.00397449111 / 0.00540387105 | 0.074160007 / 0.00535841113 | +0.0701855159 | 14 / 6 / 20 | 0.570136003 / 0.999551599 / 0.999999998 |
| Dry/OOP A 40m | 0.0216092052 | 0.0371328088 | 0.173322302 | 0.00908199497 / 0.0125272103 | 0.0224242404 / 0.0147085684 | 0.14498558 / 0.0283367225 | +0.122561339 | 12 / 8 / 20 | 0.635460068 / 0.999009256 / 1 |
| Wet/IP B 80m | 0.00144517075 | 0.00286070011 | 0.00179025077 | 0.00000546440 / 0.00143970635 | 0.000289562233 / 0.00257113788 | 0.000307147410 / 0.00148310336 | +0.0000175852 | 5 / 5 / 10 | 0.99355008 / 0.999999994 / 1 |
| Wet/IP B 40m | 0.00306302315 | 0.00775389407 | 0.00440931687 | 0.00004346675 / 0.0030195564 | 0.00115444639 / 0.00659944767 | 0.00122388635 / 0.00318543052 | +0.0000694400 | 5 / 5 / 10 | 0.99338089 / 0.999999975 / 1 |

All scores and contributions are **NashConv/2 chips**: half the sum of the
two seats' best-response gains in the restricted, four-chip initial-pot
games. Lower whole exploitability is better. Each policy's exact-row turn and
river contributions add to its published scalar; maximum observed
reconciliation error was `8.576472865229334e-15 < 1e-9` chips. The dry 80m
splice also exceeds gamma two by `0.072900205214` chips overall, as PR #151
already established. This diagnosis cannot change that failed acceptance.

## Representative decisions and the continuation assumption

At **dry 80m** the splice and complete gamma-one policy have identical saved
**turn probabilities by construction**. They have different river policies,
and best responses are recomputed against each complete policy. For the two
largest rows, the changed conditional call values coincide with a large
increase in best-response loss while most saved turn mass remains on fold:

| Exact turn row; acting seat; cards; board | Legal actions (vector order) | Gamma-one / splice saved probabilities | Gamma-one / splice conditional action values, chips | Counterfactual reach; saved-prefix reach | Gamma-one / splice additive loss, chips |
| --- | --- | --- | --- | ---: | ---: |
| 4455; seat 1; `2c Jh`; `4h 7c Ad Kd` | fold, call, raise to 16, raise to 198 | `[0.991497, 0.008393, 0.000088, 0.000023]` / identical | `[-2, -2.073070, -6.180113, -58.037810]` / `[-2, -1.858588, -6.179561, -58.037810]` | 0.573719494 / 0.573719494 | 0.000643689 / 0.040692788 |
| 71; seat 1; `6c 9d`; `4h 7c Ad Kd` | fold, call, raise to 16, raise to 198 | `[0.948614, 0.051268, 0.000095, 0.000022]` / identical | `[-2, -2.001864, -6.067582, -58.037801]` / `[-2, -1.791178, -6.066943, -58.037801]` | 0.286859747 / 0.286859747 | 0.000249068 / 0.028651092 |
| 0; seat 0; `6d Ah`; `4h 7c Ad Kd` | check, raise to 4, raise to 198 | `[0.065469, 0.802570, 0.131961]` / identical | `[2.290512, 2.303197, 2.248926]` / `[2.121513, 2.300710, 2.248926]` | 0.333333333 / 0.333333333 | 0.001332037 / 0.003094232 |
| 6730; seat 0; `5h 8h`; `4h 7c Ad Kd` | check, raise to 4, raise to 198 | `[0.002033, 0.889584, 0.108383]` / identical | `[1.652381, 1.874876, 1.849335]` / `[1.810616, 1.876182, 1.849335]` | 0.666666667 / 0.666666667 | 0.001073517 / 0.001014359 |

Row 6730 is the fixed, **improving** example; it was not replaced by a more
favorable row. The gamma-two control and both 40m snapshots, plus dry
improving rows 4420 and 1, are retained for exactly these identities in the
72-record [raw observation grid](../results/known-high-spr-splice-turn-loss/raw/result.json).
At 40m, rows 4455 and 71 retain the same qualitative pattern: splice and
gamma-one saved turn probabilities match, while their conditional call
values and additive losses differ. Their splice-minus-gamma-one losses are
`+0.078000509` and `+0.042416901` chips.

For **wet/IP B 80m**, the largest positive turn delta is row **21**, seat 0
with `7c Ac` on `6d 5h 4h Ks` and legal actions fold, call, raise to 16,
raise to 198. Gamma-one and splice both save probabilities
`[0.397946, 0.040927, 0.250216, 0.310912]`; their conditional values are
`[-2, 0.364991, 2.538021, -0.594528]` and
`[-2, 1.651389, 4.925093, -0.594528]`. Counterfactual and prefix reach
are both `0.000025385473`, and additive loss increases from
`0.000036413` to `0.000058462` chips. This row explains 99.355% of wet
gross positive **turn** deterioration, but the absolute turn change is tiny
beside wet river loss. Improving wet row 4045 and all selected 40m rows
remain in the raw archive.

Each conditional action value is computed against that **snapshot's own
fixed opponent policy with an optimized best-response continuation**. The
reach weights are those used for its exact-row best-response accounting.
The values are local diagnostic quantities, **not** causal gains from
swapping a single action, a recommendation against the actual opponent, or
universal poker advice. Even when the saved turn probabilities match, a
changed river policy changes the evaluation context. This report does not
separate opponent river behavior from all other continuation effects.

## Coverage, resources, limits and next decision

At dry 80m, seat 0 / seat 1 best-response gains are
`0.007483316 / 0.011273408` chips under complete gamma one and
`0.010129070 / 0.148907767` under the splice; seat 1 accounts for most of
the change. At wet 80m the corresponding gains are
`0.001853875 / 0.003867526` and `0.000794276 / 0.002786226` chips.
All 12 fixed policy/point seat gains, player-zero game values, serialized
policy byte counts and coverage are in the [fixed report JSON](../results/known-high-spr-splice-turn-loss/report/result.json).
Whole exact-row coverage is 1.0 for every saved policy. Post-initial-river
average support is 1.0 for the parents and 0.877826087 dry / 0.781159420
wet for the splice. These support values do not establish a causal source
of exploitability. Parent per-policy runtime and peak memory were not
recorded in their saved summaries; the prior complete gamma-one report
took 128.005649709 whole seconds and 389,840,896 peak RSS bytes, and the
PR #151 composite own run took 23.910597542 whole seconds and 477,020,160
peak RSS bytes. The **one PR #152 trace** took `23.014587458 < 900` whole
seconds, with `458,358,784 < 1,500,000,000` peak RSS bytes. These are
execution times, not human work hours.

**Direction review.** The weakness is the large residual dry turn
best-response gain in a whole policy whose turn probabilities look like
the complete gamma-one parent. The new evidence narrows the *location* to
three exact turn rows, especially two seat-1 fold/call decisions, and shows
that their values change when the river continuation changes. It does not
prove which river decisions cause that change or that repairing these two
known rows would generalize. The most useful next strength question is a
prospective, matched-work **coherent whole-policy** learning or averaging
mechanism that avoids the failed cross-street splice, with transfer measured
on inputs selected without strength outcomes. A separate protocol must fix
that mechanism, controls, inputs, work, forecast and thresholds before any
training. Do not tune the failed splice or call these known cases unseen.
If further read-only work is chosen first, it must answer a distinct causal
continuation question with a bounded plan; another ranking of the same rows
would add little decision value.

To inspect the same representative saved decisions without rescoring or
training, run from the repository root:

```sh
python3 - <<'PY'
import json
from pathlib import Path
r = json.loads(Path('results/known-high-spr-splice-turn-loss/raw/result.json').read_text())
for row in r['observations']:
    if row['game'] == 'high_dry_oop_a' and row['work_label'] == 80_000_000 and row['exact_info'] in (4455, 71, 0, 6730):
        print(row['exact_info'], row['arm'], row['hole'], row['board'], row['legal_actions'], row['saved_probabilities'], row['counterfactual_reach'], row['saved_prefix_reach'], row['alternative_action_values_chips'], row['additive_contribution_chips'])
PY
```

Change `80_000_000` to `40_000_000` to compare those same IDs at the earlier
checkpoint. Both games are previously inspected, deterministic and dependent;
there is no seed replication, population uncertainty estimate, unseen
validation or default promotion. The licensed OpenSpiel audit from PR #151
remains comparison-only historical evidence; this diagnosis made no new
reference call and used no reference strategy.

## Three review questions

1. **How can identical turn probabilities have different row losses?** The
   fixed opponent and best-response continuation are evaluated against each
   complete policy; the two complete policies have different river behavior.
2. **What does 99.9552% measure?** The three largest positive dry 80m turn-row
   deltas divided by the gross sum of *positive* turn deltas. It is not a
   fraction of whole-game exploitability or a population estimate.
3. **Did the splice improve poker play?** No. Its registered strength result
   remains negative on both known games; this report locates part of that
   failure and does not qualify a new default.
