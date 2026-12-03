# PR #144 saved-policy report recovery — data-only result

**2026-12-02; separate [prospective recovery protocol](pr144-report-recovery.md),
PR #145.** The [original PR #144 report attempt](../results/dcfr-high-spr-80m-new-physical/stop/manifest.json)
failed its required gate while reading `own/started.json` and remains **stopped
inconclusive before accepted strength classification**. This report is a distinct
analysis of the identical saved policies and already published comparison-only
audit. It does not repair the original publication order or qualify PR #144 for
merge or default promotion.

## Exact recovery and checks

The isolated reporter changes only the two archive reads to `own/raw/study` and
`own/raw/started.json`; executable report calculations, diagnostics, metrics and
thresholds are equivalent by AST regression. Original source, protocol, receipts,
own and native archive bytes are unchanged. The [source receipt](../results/pr144-report-recovery/source-checks/manifest.json)
records complete Python 3.11/3.12 base and optional local checks, hooks, and
all five [source-head hosted jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/47011866441).
All nine original source/selection/proof/profile/admission/own/audit-admission/
native/stop archives authenticated; the stop and report source hashes match the
prospective pins. All five [receipt-head CI jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/47018796325)
passed before the one report child started. A first system-Python launcher
preflight lacked `poker_ai`; its saved failure record confirms no report child,
job log or output was created. The guarded launcher then used pinned Python
3.11.17, uv0.13.5, NumPy2.4.6 and the unchanged lock.

The **one data-only report child** exited0 without timeout in **131.941665459 /
3600 seconds**, peak RSS **890,732,544 < 1,500,000,000 bytes**. The
[nine-member recovery archive](../results/pr144-report-recovery/report/manifest.json)
contains the complete compressed raw report, immutable job/exit/launcher records,
both CI records and logs, preflight failure and independent verification. Raw
report SHA-256 is `fa860e33bdf50050b0d0ad0be0f2903ccfe11e1e4921e32e16e9145759cc3d75`.

The reporter reproduced **32/32** saved-policy scores and independent audit
identities, **24** fixed top-three-per-street decision rows with eight saved
observations each, and all fixed coverage/recall and additive checks. Maximum
independent scalar error was `2.4868995751603507e-14 < 1e-9` chips. Maximum
turn-plus-river reconciliation error was `2.456368441983159e-14 < 1e-9` chips;
minimum row contribution `−7.10155352284773e-19 ≥ −1e-12` chips.

## Frozen 80m average readout

Exploitability is a fraction of the initial pot; lower is better. Delta is
candidate minus matched-work control. The exact saved values are in the raw
report; the table rounds to nine significant digits.

| Known physical input | Control | Candidate | Delta | Practical gain ≥0.001? |
| --- | ---: | ---: | ---: | --- |
| Dry/OOP A | 0.00464293159 | 0.00165455323 | −0.00298837836 | Yes |
| Wet/IP A | 0.0000912548830 | 0.00000126957037 | −0.0000899853127 | No |
| Dry/OOP B | 0.000550525016 | 0.0000560446029 | −0.000494480413 | No |
| Wet/IP B | 0.00233347428 | 0.000361292689 | −0.00197218160 | Yes |

All four candidate policies satisfy the absolute `≤0.01` pot-fraction bound,
whole coverage `1.0 ≥ 0.95`, and zero recall violations. No case regresses by
more than the frozen `+0.001` limit. Only **two of four** meet the required
`−0.001` practical gain, versus the positive rule's **at least three**, including
dry and wet. No negative rule triggers. Thus the **recovered data-only
classification is inconclusive**. This agrees with the earlier provisional
directional readout but remains distinct from the original *failed qualification*
classification, which is also inconclusive. All four candidate 80m average scores
are below their own 40m scores, but the fixed study has one deterministic path per
arm and input; these are dependent cases on known public templates, with no
independent seed interval, unseen-template or full-game claim.

## Representative saved decisions

The raw report includes every fixed top-three turn and river row per game. For
example, the largest control-ranked turn contribution is dry/OOP A, board
`4h 7c Ad Kd`, seat0 hole `5h 8h`, legal `check / raise_to 4 / raise_to 198`.
At 80m average, control probabilities are `0.004759 / 0.727460 / 0.267781`,
candidate `0.000631 / 0.902386 / 0.096983`; control/candidate additive
contributions are `0.005306 / 0.000290` chips. Control counterfactual and saved
prefix reaches are both `0.666667`; its alternative-action values are
`1.746299 / 1.829971 / 1.772014` chips. On the river in the same game, board
`4h 7c Ad Kd 9d`, seat1 hole `2c Jh`, legal `fold / call`, the control probabilities
are `0.783208 / 0.216792`, candidate `0.940162 / 0.059838`; control/candidate
contributions are `0.000967 / 0.00000472` chips. Control counterfactual reach is
`0.00339168`, saved-prefix reach `0.0000501059`, and alternative values are
`−6 / −184.0063` chips. These are additive exploitability contributions under the
saved opponent and optimized reply continuation; the action values are local
diagnostics, not causal swaps or universal poker advice. The fixed control policy
ranks these rows; they were not selected to show favorable candidate outcomes.

To inspect all saved decisions from a repository checkout:

```sh
python3 - <<'PY'
import gzip, json
from pathlib import Path
path = Path('results/pr144-report-recovery/report/raw-report.json.gz')
report = json.loads(gzip.decompress(path.read_bytes()))
for row in report['diagnostics']:
    print(row['game'], row['street'], row['board'], row['hole'],
          row['legal_actions'], row['observations'])
PY
```

**Final recovery gates passed:** the [final check receipt](../results/pr144-report-recovery/final-checks/manifest.json)
records exact report-head Python3.11 and 3.12 base suites (**6,021 passed,
73 skipped, 150 slow deselected each**), optional3.11 (**2,601 passed**),
optional3.12 (**2,599 passed, 2 skipped**), all-file hooks, and all five
[hosted report-head jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/47022429364)
on `4857a03e`. This verifies the **separate recovered analysis**; it does not
retroactively pass PR #144's original fixed report gate. PR #144 remains
open/draft and unmerged.
