# Known-game 80m DCFR matched-work comparison

**November 30, 2026 (Pacific); issue #4; [PR #137](https://github.com/jimmy-sim/poker-ai/pull/137).** The frozen [protocol](known-turn-dcfr-80m.md) asked whether the unchanged exact-turn DCFR learner improves when trained from scratch to the first 80m complete work crossing, compared with its published 40m average and a freshly trained signed-regret control at matched 80m work. The [complete machine report](../results/known-turn-dcfr-80m/report/report.json) applies the preregistered rule and classifies the result **positive on these four known, dependent games**. The original report publication was conditional; its exact-report local and hosted checks subsequently passed and are retained in the [final receipt](../results/known-turn-dcfr-80m/final-checks/manifest.json). This is not a default promotion or unseen-transfer result.

## Fixed comparison and results

All eight deterministic paths used the same four previously inspected medium out-of-position games, ranges, finite tree, exact-turn/river representation, action abstraction and 36-chip initial pot. Each arm saved current and average policies at actual 40,205,562 and 80,144,862 charged visits. PCG64(0) is metadata for full expected traversal, not an independent seed replicate. Every fresh 40m policy and scalar reproduced its prior publication with zero error. Lower exact restricted-game NashConv/2 is better; it is half the sum of the two unilateral best-response gains, in chips.

| Known game | Published 40m DCFR average | Fresh 80m DCFR average | Fresh 80m signed average | DCFR turn gain 40m → 80m |
| --- | ---: | ---: | ---: | ---: |
| Dry A | 0.105389236 | **0.032360779** | 0.209805765 | 0.047291779 → **0.016031803** |
| Wet A | 0.163257118 | **0.035720036** | 0.270348031 | 0.082665971 → **0.015222448** |
| Dry B | 0.123110472 | **0.036797164** | 0.396423040 | 0.091526916 → **0.024942539** |
| Wet B | 0.139637445 | **0.034967512** | 0.283637829 | 0.065521169 → **0.014632089** |

Every candidate 80m average is at most 0.001023 initial pots, below the 0.01-pot absolute gate, with whole-tree coverage 1.0 and zero recall violations. All four incremental and matched-control differences improve by more than 0.001 pots; all four candidate turn gains decline by more than 0.005 chips. Thus every positive criterion passes, including both board textures; none of the negative criteria is triggered. Post-initial-river reach coverage for candidate averages ranges from 0.942597 to 0.972179; it is reported separately from the required whole-tree coverage. The report's 32 exact turn-plus-river row totals reconcile with their scalar scores to within 6.22e-15 chips. Its 40 fixed decision rows each include both arms at both work checkpoints.

The one eight-path study took 327.746 whole seconds under the 7,200-second cap and peaked at 967,081,984 worker RSS bytes, below the strict 1.5GB limit. The separate 24-path profile forecast `2 × (1,580.126369 + 600)=4,360.252739` seconds had admitted it. The pinned OpenSpiel 2.0.2 Apache-2.0 comparison-only audit checked all 32 scalars in 260.599/900 whole seconds, peaked at 1,259,520,000 RSS bytes, and found maximum error 1.1990408666e-14 chips against the strict 1e-9-chip threshold. Its installed license SHA-256 was `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`. No reference output entered training.

## Representative fixed decisions

These rows were selected in the published PR #136 map **before** this 80m run. They show each saved policy against its **own opponent policy** with an optimized best-response continuation. The alternative-action values are conditional diagnostic values, not causal action swaps, and no row is universal poker advice.

- **Dry B turn, exact information row 4824:** board `5c 8s Jh 9c`, seat 0 holds `2c 2h`, with `check`, `raise_to 36`, `raise_to 182`. The candidate 80m average assigns probabilities `0.0312, 0.9688, <0.0001`; its alternative-action values are approximately `-4.3955, -4.4276, -12.2416` chips, counterfactual and saved-prefix reach each `0.2`, and additive best-response gain `0.003116375` chips. At candidate 40m the same row's gain was `0.016315282`; the matched signed 80m gain was `0.034343576`. Each value uses that policy's own opponent and continuation.
- **Wet A river, exact information row 2016:** board `7s 9h 6s 2s 9c`, seat 1 holds `2d Ts`, with the same three legal actions. The candidate 80m average assigns `0.5694, 0.4306, <0.0001`; its alternative-action values are approximately `13.2700, 13.3747, 3.9360` chips, counterfactual reach `0.004058`, saved-prefix reach `0.003861`, and additive gain `0.000115572` chips. Candidate 40m gain was `0.000688509`; matched signed 80m gain was `0.000947848` under their own opponent policies and continuations.

From the repository root, inspect any fixed row and all four saved averages with:

```sh
python3 - <<'PY'
import json
from pathlib import Path
r = json.loads(Path('results/known-turn-dcfr-80m/report/report.json').read_text())
for game, info in [('collision_medium_dry_oop_b', 4824), ('collision_medium_wet_oop_a', 2016)]:
    row = next(x for x in r['diagnostics'] if x['game'] == game and x['exact_info'] == info)
    print(game, row['street'], row['board'], row['hole'], row['legal_actions'])
    for o in sorted(row['observations'], key=lambda x: (x['arm'], x['work_label'])):
        print(o['arm'], o['work_label'], o['saved_probabilities'],
              o['counterfactual_reach'], o['saved_prefix_reach'],
              o['alternative_action_values_chips'], o['additive_contribution_chips'])
PY
```

## Evidence, limits and decision

The [source receipt](../results/known-turn-dcfr-80m/source-checks/manifest.json), [fictional proof](../results/known-turn-dcfr-80m/proof/manifest.json), [complete profile](../results/known-turn-dcfr-80m/profile/manifest.json), [own admission](../results/known-turn-dcfr-80m/admission/manifest.json), [all own policies and scores](../results/known-turn-dcfr-80m/own/manifest.json), [reference admission](../results/known-turn-dcfr-80m/audit-admission/manifest.json), [independent audit](../results/known-turn-dcfr-80m/native/manifest.json) and [report archive](../results/known-turn-dcfr-80m/report/manifest.json) retain the commands, hashes, runtimes, raw data, failed launchers and corrected own-publication layout. The original own manifest remains inside the corrected archive and at its first publication commit `c24d78ce`; the source and scientific outputs did not change.

The four inputs are dependent development games and have been trained and inspected repeatedly. This deterministic comparison gives no seed variance or unseen-transfer estimate. Exploitability is restricted to these finite games, not full no-limit hold'em. Current-policy scores are included in the machine report but are not acceptance readouts; the 80m **average** is. A positive result supports continuing to investigate turn weaknesses under a separate prospective plan after this PR completes; it does not authorize a new default.

At exact report head `c9a1d441`, base Python 3.11 and 3.12 each passed Ruff, format, strict mypy and 5,975 fast tests (73 skipped, 150 slow deselected). Optional Python 3.11 passed 2,601 tests; optional 3.12 passed 2,599 with two skips. Both optional environments passed pre/post interpreter, package, import-path and source guards. All-file hooks and all four [hosted report-head jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/46531452988) passed. The [17-member final receipt](../results/known-turn-dcfr-80m/final-checks/manifest.json) retains complete logs, job metadata, source binding and CI output. These checks qualify the reported result on the four known games; they do not supply transfer or statistical independence.

### Three check questions

1. **Why compare with a fresh signed learner at 80m?** It distinguishes the DCFR learner's result from an improvement caused only by spending more work.
2. **Why is this not seed replication?** Full expected traversal consumes no random draw; different seed labels would duplicate the same trajectory.
3. **What does a turn-row gain measure?** Its contribution to the exact unilateral best response against that saved opponent policy, with optimized continuation. It is not a universal action recommendation.
