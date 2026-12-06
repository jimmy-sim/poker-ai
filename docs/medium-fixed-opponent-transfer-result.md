# Medium-turn fixed-opponent transfer: inconclusive final acceptance

[Issue #170](https://github.com/jimmy-sim/poker-ai/issues/170) / [draft PR #171](https://github.com/jimmy-sim/poker-ai/pull/171). This report closes **this frozen experiment** at its required independent-audit resource gate. The prospective [protocol](medium-fixed-opponent-transfer.md), [own-only report](medium-fixed-opponent-transfer-own.md), [complete own policy archive](../results/medium-fixed-opponent-transfer/own/manifest.json), [complete exact return archive](../results/medium-fixed-opponent-transfer/returns/manifest.json), [separate reference admission](../results/medium-fixed-opponent-transfer/native-admission/manifest.json), and [retained partial audit](../results/medium-fixed-opponent-transfer/native/manifest.json) preserve the publication order and all outcomes. No failed cap, threshold, input or policy was changed or retried.

## Result and what it means

On four score-free selected physical-card versions of **known** medium-turn public games, unchanged exact-turn DCFR D received the same 80,144,862 charged work as signed-regret control S. D lowered exact restricted-game exploitability on all four, with three paired improvements beyond the registered 0.001-initial-pot threshold. D's exact return against the fixed passive, pressure and uniform opponents was higher in 11 of 12 cells; the prospectively equal-weighted D−S mean was **+1.489637410544 chips = +0.041378816960 initial pots**. Dry B versus uniform was the one regression, **−0.289521472477 chip = −0.008042263124 pot**, above the frozen −0.01-pot cell floor. The own-only performance classification is **positive**. Every own exact root and its turn/river decision components reconciled within `1e-9` chip, and the full matrix is in the own report and raw archive.

The required comparison-only audit **failed its original 1.5-billion-byte RSS gate** before completion. Its [failure record](../results/medium-fixed-opponent-transfer/native/failure.json) retained 15 of 24 forward-root checks and five of eight OpenSpiel scalar checks. Completed rows agreed with published own returns within **7.18e−13 chip** and native scalar comparisons within **5.33e−15 chip**, both beneath the fixed `1e-9` tolerance. The audit stopped after the dry-B signed arm, before dry-B DCFR and either wet-B arm. The error path says “native audit time or RSS cap reached”; launcher log birth and failure file birth are 91 seconds apart, well below the 780-second internal deadline, so the RSS branch is the supported cause. The exact peak was not saved, and the report does not invent one. OpenSpiel 2.0.2, pinned Apache-2.0 license SHA `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`, was used only after own results were published and only for comparison.

Under the frozen rule, a failed required audit ends the study with **inconclusive final strength acceptance**, even though the own-only performance numbers passed. The 15 passing partial audit rows do not substitute for the missing nine. We did not restart the audit, raise the cap, split the same run after observing failure, change tolerances, or promote a default. The policies remain finite restricted-game research artifacts, not unseen-board or competitive full-game Hold'em evidence; the four trained inputs and 12 exact cells are dependent, with no sampling interval or population inference.

## Checks and retained failures

- Exact-source local Python 3.11.17 and 3.12.15 full `make check` passed 6,100 tests/73 skips/150 slow deselections each, with Ruff, format and strict mypy. The prescribed fixed 82-file optional suites passed 2,601 on 3.11 and 2,599/two skipped on 3.12.15. Ten focused tests, pinned hooks, source-head [CI](https://github.com/jimmy-sim/poker-ai/actions/runs/47688908061) and receipt-head [CI](https://github.com/jimmy-sim/poker-ai/actions/runs/47691574655) passed. The source [receipt](../results/medium-fixed-opponent-transfer/source-checks/manifest.json) retains ambient uv, wrong Python patch, cumulative-RSS and extra unfiltered-suite failures separately from passing qualification.
- One selection passed in 35.661 seconds/538.460 MB, retaining all 29 draws. The first fictional proof was retained as unmetered; one unchanged-source metered requalification passed in 2.269 seconds/61.850 MB. The 24-path profile passed in 308.762 seconds/988.660 MB worker peak, then conservative 80m admission gave 4,498.095 < 7,200 seconds. The one own run passed in 334.888 seconds/970.752 MB worker peak.
- Score-blind fixed-return load profile passed in 43.996 seconds/736.412 MB, its admission was 447.992 < 900 seconds, and the one exact return run passed in 48.832 seconds/645.988 MB. The own-only root, terminal-mass, row-sum and legal-probability arithmetic passed. A first result formatter's null averaging-support assumption and a first result-local lint failure were retained and corrected without retraining or recomputing any root.
- Native admission was prospectively 727.682 < 900 seconds. The single comparison-only audit stopped at the unchanged RSS guard, with 15/24 forward roots and 5/8 scalar checks saved. **This required gate did not pass.** Source and evidence commits were published and byte verified before crossing each selection, proof, profile, admission and own-before-reference boundary. Any hosted final-report CI and review state must be reported separately; they cannot repair the failed audit.

## Direction review and next decision

The poker weakness remains the unreliable relationship between lower exploitability and chip return. This one cohort's own results show that D can improve both on several trained physical inputs, but dry B/uniform still loses expected chips, especially across river decisions, while wet B's exploitability gain is very small. The immediate blocker is concrete: the independent reference process exceeded its unchanged memory cap despite a time forecast based on earlier games. The smallest justified **separate prospective capability question** is whether a memory-bounded, read-only audit can authenticate these existing published policies and roots without rerunning training, selecting cards, changing metrics, or recovering this experiment's failed gate retroactively. Any such follow-up needs its own issue, protocol, source qualification, forecast and publication boundaries. It must retain this failure as PR #171's final outcome. No policy change or default promotion follows from this report.

To inspect the archived decisions without writing, use:

```sh
python3 - <<'PY'
import json
from pathlib import Path
p = Path('results/medium-fixed-opponent-transfer/returns/summary.json')
r = json.loads(p.read_text())
for cell in r['cells']:
    if cell['game'] == 'medium_dry_oop_b' and cell['opponent'] == 'uniform':
        print('root D-S chips:', cell['difference_chips'])
        print('turn/river chips:', cell['street_components_chips'])
        print('largest unfavorable:', cell['top_unfavorable'][0])
PY
```
