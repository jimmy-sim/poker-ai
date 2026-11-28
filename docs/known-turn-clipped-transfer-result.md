# Clipped-regret transfer on four known exact-turn games: negative

**Issue #4, [PR #121](https://github.com/jimmy-sim/poker-ai/pull/121), November 28, 2026 (PST).** The [prospective protocol](known-turn-clipped-transfer.md) fixed four previously inspected collision-containing medium out-of-position games, the 24 immutable signed/linear/linear PR #116 control policies, one clipped/linear/linear candidate path per game, exact matched work, gates and caps before candidate outcomes. The candidate changed only accumulated negative-regret clipping; representation, traversal, action abstraction and averaging were unchanged. This is one deterministic path per dependent known game, not a seed replication or unseen transfer test.

## Fixed primary result

The lower-is-better score is exact restricted-game NashConv/2 (half the sum of both seats' best-response gains) divided by the fixed 36-chip initial pot. Each final policy reached **40,205,562 actual charged visits** at the 40m label. The [complete own archive](../results/known-turn-clipped-transfer/own/manifest.json), [candidate-only independent audit](../results/known-turn-clipped-transfer/native/manifest.json) and [fixed report](../results/known-turn-clipped-transfer/report/manifest.json) preserve all 48 10m/20m/40m current/average policies, 24 matched-work contrasts and 42 preregistered decision rows.

| Known game | Signed control | Clipped candidate | Candidate minus control | Candidate turn / river gain, chips |
| --- | ---: | ---: | ---: | ---: |
| Dry A | 0.013575482 | 0.017259353 | +0.003683871 | 0.346701 / 0.274635 |
| Wet A | 0.017677381 | 0.019613175 | +0.001935795 | 0.351290 / 0.354784 |
| Dry B | 0.020656811 | 0.017172359 | −0.003484453 | 0.435017 / 0.183188 |
| Wet B | 0.016751887 | 0.016805663 | +0.000053776 | 0.341211 / 0.263793 |

**Negative under the frozen gates.** Every candidate exceeds the `0.01`-pot absolute limit, and dry A and wet A exceed the `+0.001` paired regression limit. The paired range is `−0.003484453` to `+0.003683871`, median `+0.000994785`; worst candidate `0.019613175` is below the separate `0.025` worst cap, but that cannot rescue the absolute failures. The 40m average candidate turn/river additive gains are included in the table; they are best-response accounting under each saved opponent, not isolated local-action effects. All four candidate whole-tree coverage fractions are `1.000`, with zero recall violations. Post-initial-river positive-average reach coverage is `0.992960`, `0.996403`, `0.999973`, `0.992742` in table order. Each candidate table uses 5,871,360 bytes. The one own run finished in **136.226 whole seconds** (<7,200) with peak dry/wet worker RSS **971,227,136 / 970,309,632 bytes** (<1.5 billion). No policy, case, seed, threshold or budget was changed or retried after this result.

The intermediate 10m average paired differences were `−0.013094222`, `+0.024503664`, `+0.011519053`, `+0.010411009` in table order; at 20m they were `+0.006227269`, `+0.009140289`, `−0.000861970`, `+0.014433400`. These changing signs show that the early dry A gain did not persist to the prospectively chosen 40m primary endpoint. They do not authorize selecting a favorable checkpoint.

## Inspect the fixed decision rows

The 42 rows were selected in PR #119 before this candidate was trained. On dry A's `4c Ks 9d Ts` turn with `2d Js` (exact information row 3228), actions are check, raise to 36 and raise to 182. At 40m linear average, signed control probabilities are `[0.204245, 0.782425, 0.013329]` versus clipped `[0.266350, 0.690981, 0.042669]`; additive best-response contributions are `0.017948` and `0.022838` chips. The clipped row has counterfactual and saved-prefix reach `0.297895`, with alternative-action values `[-13.569302, -13.440229, -16.227938]` chips under **its own saved opponent and optimized best-reply continuation**. Its higher local diagnostic contribution is compatible with, but does not causally explain, the whole-game dry A regression.

On wet B's `Ad Kc Jd 9s` turn with `8d Tc` (row 4831), actions are fold, call, raise to 144 and raise to 182. Signed probabilities are `[0.238908, 0.760890, 0.000171, 0.000031]` versus clipped `[0.286902, 0.710342, 0.001655, 0.001102]`; additive contributions are `0.027189` and `0.035626` chips. Clipped counterfactual and saved-prefix reaches are `0.148357` and `0.147665`; its alternative values are `[-18.000000, -16.595202, -45.454479, -45.402267]` chips under its own saved opponent and optimized continuation. The whole wet B score barely changed, illustrating why selected-row diagnostics cannot be substituted for aggregate exploitability. These values are restricted-game diagnostics, **not universal poker advice**.

From the repository root, inspect the same preselected decisions across both arms and all checkpoints:

```sh
python3 - <<'PY'
import json
from pathlib import Path

report = json.loads(Path('results/known-turn-clipped-transfer/report/report.json').read_text())
for row in report['diagnostics']:
    if (row['game'], row['exact_info']) not in {
        ('collision_medium_dry_oop_a', 3228),
        ('collision_medium_wet_oop_b', 4831),
    }:
        continue
    print(row['game'], row['street'], row['board'], row['hole'], row['legal_actions'])
    for item in row['observations']:
        print(item['arm'], item['work_label'], item['readout'],
              'probabilities=', item['saved_probabilities'],
              'reach=', item['counterfactual_reach'],
              'prefix_reach=', item['saved_prefix_reach'],
              'action_values_chips=', item['alternative_action_values_chips'],
              'additive_gain_chips=', item['additive_contribution_chips'])
PY
```

## Qualification and limits

The [exact-source receipt](../results/known-turn-clipped-transfer/source-checks/manifest.json) binds base Python 3.11/3.12 fast suites (5,901 passed each, 73 skipped and 150 slow deselected), optional 3.11 (2,601 passed), optional 3.12 (2,599 passed/two skipped), lint, format, strict mypy, pinned hooks, guards and all four [hosted source jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/46161350595). The fictional proof passed in 1.018 seconds without real-policy access. Twelve fixed 5m profile paths completed in 147.903 seconds with peak worker RSS below 1.5 billion bytes; separate admission fixed `T=393.026481` and `2*(2T+600)=2,772.105923<7,200`. The independently admitted pinned OpenSpiel 2.0.2 audit finished all 24 candidate policies in 174.215 seconds (<900); maximum scalar difference was `1.2434497875801753e-14` chips (<`1e-9`). The Apache-2.0 license pin is in the protocol and raw audit. Reference strategies were comparison-only and never entered learning. Initial ad hoc focused-check failures remain in the source receipt.

Final exact-report local base Python 3.11/3.12 each passed 5,901 fast tests, 73 skipped and 150 slow deselected, with Ruff, format, strict mypy and pre/post source/archive/runtime/lock guards. Optional 3.11 passed 2,601 tests; optional 3.12 passed 2,599 with two skipped; pinned all-file hooks passed. All four [hosted report-head CI46166153309](https://github.com/jimmy-sim/poker-ai/actions/runs/46166153309) jobs passed. The [final receipt](../results/known-turn-clipped-transfer/final-checks/manifest.json) binds their exact logs and the unchanged negative classification. Its publication, receipt-head CI and solo review remain separate before merge.

This negative result is for four already known, structurally selected restricted games under matched work. The single deterministic path per arm/input and dependence among games do not support a confidence interval, unseen-board claim or full-game strength claim. The old controlled-learning clipped advantage on a different known game did not extend uniformly to these four cases; PR #100's different B4/q8 clipping result was also negative. The next research question should be distinct and prospectively registered from these retained outcomes. This candidate is not promoted as a default.
