# Independent medium-policy audit: separate recovery passed

[Issue #172](https://github.com/jimmy-sim/poker-ai/issues/172) / [PR #173](https://github.com/jimmy-sim/poker-ai/pull/173). This is the separately registered, data-only [process-isolated audit](medium-audit-memory.md) of the exact policies and own values already published in [PR #171](medium-fixed-opponent-transfer-result.md). PR #171's original audit exceeded its memory cap and remains **inconclusive** under its frozen rule. This pass does not repair or rerun that failed experiment.

## One-run result

The eight cold child processes completed in the registered order. Independent OpenSpiel 2.0.2 checks matched all **8/8 restricted-game exploitability scalars**, and a separate root-to-terminal edge-product ledger matched all **24/24 fixed-opponent returns** against PR #171's published own values. The largest absolute differences were `7.105427357601002e-15` chip for a scalar and `1.4210854715202004e-14` chip for a return; both are strictly below the registered `1e-9`-chip limit. The complete [raw audit](../results/medium-audit-memory/audit/manifest.json) retains each child's policy identity, reference runtime/license, legal-action and mass checks, logs, events and original comparison values.

The whole audit took **145.8383395000128 seconds** against its 900-second cap. Parent peak RSS was **59,686,912 bytes**; the largest child peak was **864,452,608 bytes**, each strictly below 1,500,000,000 bytes. The one [score-blind profile](../results/medium-audit-memory/profile/manifest.json) took 105.370393833 seconds under 120 seconds, and its [pre-audit forecast](../results/medium-audit-memory/admission/manifest.json) was 897.9092893432528 < 900 seconds. The forecast was conservative and was published before the audit; the observed runtime did not change its rule. The fictional proof, tested-source receipt, qualification failures and every stage's source fingerprint remain archived separately.

## All fixed values

`S` is signed regret and `D` is the unchanged DCFR candidate, both saved 80m averages at matched 80,144,862 charged work. Exploitability is in chips in the restricted game; opponent values are seat-1 return in chips from the original weighted root. Seat-1 return means final stack minus its starting 200 chips, and one initial pot is 36 chips. Passive checks or calls; pressure takes the largest supported raise or checks/calls; uniform chooses equally among supported legal actions. Each opponent acts on its legal observation. The game/range, action mapping, card removal and all legal rivers are the frozen PR #171 ones.

| Known game | S exploit | D exploit | S passive | D passive | S pressure | D pressure | S uniform | D uniform |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| medium_dry_oop_a | 0.353363149074 | 0.037757094490 | 35.891500275024 | 36.442987903477 | 34.232748187998 | 43.320468045903 | 30.594212786361 | 31.690254419359 |
| medium_wet_oop_a | 0.364625222317 | 0.030920185176 | 8.956304878201 | 9.741757893800 | 17.343088166258 | 22.283458394093 | 14.192946835007 | 15.411763586891 |
| medium_dry_oop_b | 0.292905259531 | 0.035447256817 | 37.628978741144 | 37.655171023104 | 19.440967849276 | 19.675291645978 | 19.384063227891 | 19.094541755414 |
| medium_wet_oop_b | 0.002111722900 | 0.000061846555 | -8.337804092117 | -8.115971238379 | -18.001290433987 | -18.000025426441 | -15.116612247785 | -15.114944903399 |

This independent audit corroborates the previously published own-only classification: D lowers restricted exploitability in **4/4** known games, with three differences above the registered 0.001-pot improvement threshold, and raises exact fixed-opponent return in **11/12** cells. The prospectively equal-weighted D−S return across those twelve dependent cells is **+1.489637410544 chips = +0.041378816960 initial pots**. Dry B against uniform remains the unfavorable cell, **−0.289521472477 chip = −0.008042263124 pot**; it stays above PR #171's unchanged −0.01-pot cell floor. These are exact finite-game expectations, not sampled confidence intervals or independent population draws.

## Scope, checks and next decision

The policies and four games were previously trained and inspected. They are finite restricted turn/river games, not new-board transfer or competitive full-game Hold'em evidence. The reference was comparison-only; OpenSpiel 2.0.2's installed Apache-2.0 license SHA-256 is `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`. No reference output entered training or selection. No policy, source pin, failed PR #171 archive, acceptance threshold, budget or default changed.

Before any saved-policy opening, the [exact-source receipt](../results/medium-audit-memory/source-checks/manifest.json) records full Python 3.11.17/3.12.15 `make check` passes (6,110 passed/73 skipped/150 slow deselected each), fixed optional suites (2,601 passes on 3.11; 2,599 passes/two skips on 3.12), Ruff/format/strict mypy, ten focused tests, pinned hooks and hosted source/receipt checks. The [fictional proof](../results/medium-audit-memory/proof/manifest.json) matched forward and backward arithmetic at −38.296875 seat-1 chips with terminal mass one, inside its time/memory caps. Profile, admission and audit archives were each committed and remotely byte verified before the next stage. The prior two intentionally interrupted obsolete-source local suites and the ambient-uv hook failure remain in the source receipt; neither is represented as a passing full suite.

At the exact report head `02d364c11934c036f8e735d3bd3746aa438a7f86`, both full local base suites again passed 6,110/73 skipped/150 slow deselected, with Ruff/format/strict mypy; the fixed optional suites passed 2,601 each, and pinned all-file hooks passed. The [final check receipt](../results/medium-audit-memory/final-checks/manifest.json) retains all four job records/full logs, exact environments, 2,400-second watchdogs, link/table checks and [five-job hosted report-head CI](https://github.com/jimmy-sim/poker-ai/actions/runs/47723678809). The raw-audit-head CI was automatically cancelled when the report push superseded it; its aggregate job failed only because `CHECK_RESULT=cancelled`, and that log is retained separately. Receipt-head CI and solo review remain pending until separately verified.

**Direction review.** The audit removes the specific memory-blocked verification gap and makes the dry-B/uniform loss, small wet-B gain and broader known-game DCFR advantage reliable *within these frozen games*. It does not resolve whether this advantage generalizes, why the dry-B uniform tradeoff persists, or how a playable full-game agent would perform. The next poker-quality question should be chosen prospectively from these weaknesses after final checks, without repeating this audit or treating these known inputs as unseen. No new experiment is registered here.

Inspect the saved paired returns without executing a solver:

```sh
python3 - <<'PY'
import json
from pathlib import Path
r = json.loads(Path('results/medium-audit-memory/audit/result.json').read_text())
for i in range(0, 8, 2):
    signed, dcfr = r['rows'][i:i + 2]
    print(signed['game'])
    for s, d in zip(signed['returns'], dcfr['returns'], strict=True):
        print(s['opponent'], 'D-S chips', d['observed_chips'] - s['observed_chips'])
PY
```

For the previously saved turn/river decision attribution, inspect `results/medium-fixed-opponent-transfer/returns/summary.json` using the command in the [PR #171 report](medium-fixed-opponent-transfer-result.md#direction-review-and-next-decision). The audit checks roots; it does not claim a new decision-level causal decomposition.
