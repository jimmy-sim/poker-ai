# Serial saved-policy resource preflight: pass on four known games

**November 28, 2026 (Pacific); issue #4, PR #124.** The prospective
[protocol](known-turn-streaming-preflight.md) tested whether one fresh
child per fixed game could verify and save the unchanged PR #123
10m-to-40m signed exact-turn suffix policy without a new strength score.
The answer is **yes for this fixed four-game resource check**. This is
not evidence that the suffix policy plays better.

## Fixed result

The one admitted [raw run](../results/known-turn-streaming-preflight/own/manifest.json)
used source fingerprint
`5e83fc16da648c3ed15fb4dc5932ee6d7724f93902049416a7a1289c5e024ae3`
at clean head `1d00ad3999b9b756e7f38ae37d32bced8ea0c570`.
It retained four policy files and receipts, with zero training, zero
candidate-score calls, zero reference calls and zero recall violations.
Each child used the original fixed policy snapshots and work crossings
10,117,956 and 40,205,562 with deterministic seed 0. The four games
were previously inspected; they are **known, dependent development
cases**, not unseen transfer evidence.

| Fixed order and game | Child seconds | Peak child RSS bytes | Positive late-mass rows / 8,340 | River positive rows / 8,280 |
| --- | ---: | ---: | ---: | ---: |
| 0 dry A | 23.450 | 649,248,768 | 4,736 | 4,689 |
| 1 wet A | 23.541 | 650,772,480 | 6,452 | 6,395 |
| 2 dry B | 23.667 | 650,526,720 | 6,545 | 6,489 |
| 3 wet B | 23.727 | 648,495,104 | 4,784 | 4,738 |

The program completed in 101.746 seconds; the launcher completed in
104.352 seconds, below the frozen 900-second whole cap. The maximum
per-child peak RSS was 650,772,480 bytes, strictly below the
1,500,000,000-byte limit. All four legal policy receipts matched the
saved bytes, and the fixed order and completeness rules passed. The
[fixed report](../results/known-turn-streaming-preflight/report/manifest.json)
classifies this as `resource_pass_only` and records every game's
support and policy hash.

Positive suffix-mass **uniform-reach coverage** is 0.887759, 0.966631,
0.969807 and 0.891652 overall in table order; river coverage is
0.661133, 0.851332, 0.871747 and 0.673164. The corresponding
zero-mass legal-row fallback fractions are 0.432134, 0.226379,
0.215228 and 0.426379. These are construction diagnostics, not
exploitability or a strength acceptance decision. In particular, the
first and fourth overall values fall below PR #123's frozen 0.95
coverage criterion; that failed PR remains inconclusive at its earlier
memory gate and is not reclassified here.

The published [source qualification](../results/known-turn-streaming-preflight/source-checks/manifest.json)
passed both base Python versions, both optional validation suites,
pinned hooks and all four exact source-head [CI jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/46197047854).
The [fictional proof](../results/known-turn-streaming-preflight/proof/manifest.json)
passed in 1.013 whole seconds under 180, and separate
[data-only admission](../results/known-turn-streaming-preflight/admission/manifest.json)
passed in 1.373 under 180 using the frozen conservative
`4*101.611+120=526.444<900` forecast. Each checkpoint was published
and GitHub byte verified before the next stage.

Final exact-report local qualification passed: base Python 3.11 and
3.12 each had 5,918 passing tests, 73 skips and 150 slow tests
deselected, plus Ruff, format, strict mypy and pre/post clean-source
archive guards. Optional Python 3.11 passed 2,601 tests; optional
3.12 passed 2,599 with two skips; all-file hooks passed. The first
report-head [hosted run](https://github.com/jimmy-sim/poker-ai/actions/runs/46200515124)
is retained as **failed/canceled**: Python 3.12 reached 97% of fast
tests and hit the unchanged 35-minute job limit, causing the aggregate
check to fail; both 3.11 shards passed and no test assertion failed.
One same-source operational recheck, attempt 2, passed Python 3.12
and the aggregate check with all four jobs successful. The
[final receipt](../results/known-turn-streaming-preflight/final-checks/manifest.json)
retains both attempts, local logs and guards. The recorded machine is
Darwin 27.2.0 arm64, model Mac16,10 with 25,769,803,776 bytes physical
memory, uv 0.13.5, Python 3.11.17 for the run and lockfile SHA-256
`db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c`.

## Interpretation and limits

PR #123's one-process attempt failed the same strict RSS criterion with
a live observation of at least 1,608,187,904 bytes and zero complete
games. That retained failure is an **unmatched, descriptive resource
control**, never rerun. This new process arrangement passes feasibility
for the four frozen games. A different operating system or machine may
use different memory and time. The late-window policy remains unscored;
there is no paired exploitability result, uncertainty estimate about
play, reference comparison or default promotion here. A new
prospective strength protocol is required before evaluating these
saved policies against controls.

For a read-only inspection of the resource result and policy receipts
from the repository root:

```sh
python3 - <<'PY'
import json
from pathlib import Path
p = Path('results/known-turn-streaming-preflight/own')
for i in range(4):
    row = json.loads((p / f'game{i:02d}.json').read_text())
    print(row['game'], row['peak_rss_bytes'], row['policy_receipt']['policy_sha256'])
PY
```

**Interview checks.** Why one child per game? It releases one game tree
before the next starts, so peak memory is measured per child. Does
passing memory mean better poker decisions? No; none of these policies
was scored. Can the four games establish transfer? No; all four were
already known development cases and share fixed historical training
paths.
