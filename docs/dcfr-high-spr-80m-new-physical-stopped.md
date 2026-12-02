# PR #144 bounded 80m physical-transfer study: stopped before strength classification

**Issue #4 · December 2, 2026 (Pacific) · [PR #144](https://github.com/jimmy-sim/poker-ai/pull/144).** The frozen four-input study reached its required decision-report gate and stopped **inconclusive before an accepted poker-strength classification**. The single report attempt failed at the missing `own/started.json` archive path. The complete [stop archive](../results/dcfr-high-spr-80m-new-physical/stop/manifest.json) retains the exact traceback, job/exit, source head and passing predecessor CI. No report retry, raw-result edit, source-pin change, threshold change or default promotion occurred.

## What completed

- The [prospective protocol](dcfr-high-spr-80m-new-physical.md) and 99-file exclusion contract were published before four score-free first-eligible physical inputs were selected. These use **two known public high-SPR templates**; they are new physical cards/ranges, not unseen-template validation. The [selection archive](../results/dcfr-high-spr-80m-new-physical/selection/manifest.json) retains 61 board draws and all first candidates.
- The isolated source fingerprint `6a28a881ea54f0b7adcd0b6e7b423e32e715ca5bbcbef9b47a17285da4ec42c7` passed complete local base Python 3.11/3.12 (6,016 tests each), fixed optional 3.11/3.12 (2,601 and 2,599/two skips), Ruff, format, strict typing, hooks, and hosted source/receipt gates before selection. The [source receipt](../results/dcfr-high-spr-80m-new-physical/source-checks/manifest.json) retains full logs and failed preparation notes. All subsequent exact-head hosted checkpoints through the independent audit passed five jobs each, including [native-head CI](https://github.com/jimmy-sim/poker-ai/actions/runs/46857186796) on `ae945d33705764b07e5c31ac13445a0a983c50ca`.
- The one fictional proof passed; the one 24-path profile completed in 195.290/900 seconds, maximum worker RSS 500,334,592 bytes. A separate [own compute admission](../results/dcfr-high-spr-80m-new-physical/admission/manifest.json) passed `2×(1001.3335440546762+600)=3202.6670881093523<7200` seconds.
- The one [matched 40m/80m own run](../results/dcfr-high-spr-80m-new-physical/own/manifest.json) completed in 352.997/7200 seconds; eight paths, four saved policies per path, identical charged work per control/candidate pair, zero recall violations, maximum worker RSS 469,614,592 bytes. All own policies, scores and logs were published and GitHub-verified **before** reference use. Training is deterministic; seed `0` is metadata, not independent replication.
- A separate [reference admission](../results/dcfr-high-spr-80m-new-physical/audit-admission/manifest.json) passed `630.726<900` seconds from a pinned 48-case clock. The sole pinned OpenSpiel 2.0.2 [comparison-only audit](../results/dcfr-high-spr-80m-new-physical/native/manifest.json) checked all 32 saved scalars in 124.245/900 seconds, with maximum error `2.4868995751603507e-14<1e-9` chips and peak RSS 675,840,000 bytes. Installed Apache license SHA-256 `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` matched the pin. Reference strategies never entered selection or training.

## Provisional own readout

The table uses saved **80m average** exploitability divided by each game's initial pot (4 chips); lower is better. All four paired directions favor the candidate, but only two attain the frozen `0.001`-pot practical-size gain. These are dependent physical inputs on two known public templates. Coverage is read directly from the four saved candidate captures, **1.0** in each; recall violations are zero. The failed fixed report means the table and coverage have **not** passed its additive decision trace and final source gates.

| Input | Signed control | Exact-turn DCFR | Candidate − control | Practical gain ≥0.001? |
| --- | ---: | ---: | ---: | :---: |
| Dry/OOP A | 0.004642932 | 0.001654553 | −0.002988378 | Yes |
| Wet/IP A | 0.000091255 | 0.000001270 | −0.000089985 | No |
| Dry/OOP B | 0.000550525 | 0.000056045 | −0.000494480 | No |
| Wet/IP B | 0.002333474 | 0.000361293 | −0.001972182 | Yes |

The frozen positive rule required at least **three** practical-size paired gains including dry and wet, all candidate absolute/coverage/recall gates and no material regression. Even if the report had completed, the saved paired gains would not meet its positive effect-size rule. The actual experiment stopped at the required report gate, so **no formal positive, negative or scientific-effect classification was accepted**. There is no seed confidence interval, population estimate, unseen-template claim or full-game strength claim.

## Exact stop and cause

The one fixed report launcher PID 77492/child PID 77880 used source `ae945d33`, pinned base Python 3.11.17 and original 3,600-second whole cap with 120-second in-cap reserve. It exited **1 after 118.917 seconds**, without timeout. Its traceback identifies the first failure at [`report.py` line 433](../scripts/dcfr_high_spr_80m_new_physical/report.py): `FileNotFoundError` opening `results/dcfr-high-spr-80m-new-physical/own/started.json`. The immutable own archive has the start record at `own/raw/started.json` (SHA-256 `25a53709dae5bf9e85c6c63386315ad0b5fc697c9be825092418c7b54b438409`). The prior `own/study` directory access omission was corrected by a relative link and all eight saved policies replayed through it before reference use; the final file read was a distinct missed path. A proposed file link for `own/started.json` fails the existing archive inventory guard because it adds an unlisted file. The source fingerprint includes the frozen report module. Rewriting the published manifest or changing that source would invalidate the existing evidence chain. No workaround was used.

The report produced no `report.json`. Its missing coverage/decision artifact, additive turn/river reconciliation and final exact-report local base/optional/hooks and hosted checks remain **unresolved**. The study stays stopped and PR #144 remains open/unmerged. A distinct future repair would need a prospectively specified versioned archive/source contract and full requalification; this report does **not** authorize repeating this experiment or reclassifying its results.

## Inspect saved decisions

From the repository root, this command prints the same saved dry A river decision at 80m average work for both arms. Row 2 represents seat 0 with `6d Ah` on board `4h 7c Ad Kd 2c`; the legal actions are `check`, `raise_to 4`, `raise_to 198`. The saved probabilities are conditional on this game's board, ranges, action abstraction and training; they are not universal poker advice.

```sh
python3 - <<'PY'
import gzip, json
from pathlib import Path
root = Path('results/dcfr-high-spr-80m-new-physical/own/raw/study')
for arm, file in (
    ('control', root/'path00/80000000-linear_average.json.gz'),
    ('candidate', root/'path01/80000000-average.json.gz'),
):
    with gzip.open(file, 'rt') as stream:
        saved = json.load(stream)
    print(arm, 'actions', saved['actions'][2], 'probabilities', saved['policy'][2])
PY
```

The 40m snapshots live beside these files; the [four frozen spots](../configs/dcfr-high-spr-80m-new-physical-freeze.json) and [native rows](../results/dcfr-high-spr-80m-new-physical/native/raw/events.jsonl) allow paired input and scalar inspection. The final additive decision values were **not** saved because the report failed.

## Interview questions

1. **What does exploitability measure here?** A best-response gain against a saved strategy in the fixed abstract game, normalized by its initial pot; it does not establish performance against real opponents.
2. **Why is the result inconclusive despite four favorable directions?** Only two gains reached the predeclared practical-size threshold, and the mandatory decision report failed before final qualification.
3. **Why not add the missing file and rerun the report?** The archive guard binds a complete published file inventory; adding a file invalidates that receipt, while source edits change the exact-source fingerprint. The frozen study cannot be repaired by silently changing its evidence chain.
