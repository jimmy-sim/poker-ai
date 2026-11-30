# Final DCFR residual map stopped at hosted qualification

> **Correction, November 30:** This initial stop interpretation was premature.
> The receipt-head CI run was automatically canceled by a newer proof push,
> under the workflow's same-ref concurrency rule; its timeout is 35 minutes.
> See the [factual correction](dcfr-final-residual-map-ci-correction.md)
> and [completed fixed map](dcfr-final-residual-map-final-result.md).
> The original account below is retained as the first published interpretation,
> not as the current scientific classification.

**Issue #4; [PR #136](https://github.com/jimmy-sim/poker-ai/pull/136); November 30, 2026 (Pacific). Classification: inconclusive.** The [prospective plan](dcfr-final-residual-map.md) fixed four already known final 40m DCFR averages and a candidate-ranked read-only decision map. No candidate-ranked real-policy row was traced. The required receipt-head [hosted CI run 46428676871](https://github.com/jimmy-sim/poker-ai/actions/runs/46428676871) canceled Python 3.12 fast tests at its unchanged 30-minute job limit, after 85% progress. Its aggregate check then failed because `CHECK_RESULT=cancelled`. The complete [failed-run archive](../results/dcfr-final-residual-map/failed-receipt-head-ci/manifest.json) retains metadata and all four job logs. This gate ends the diagnostic under its frozen stopping rule. Do not restart the map, rerun CI for a favorable result, or treat a local pass as a hosted pass.

The earliest observed failure is the hosted job cancellation at `2026-11-30T13:58:55Z`; the aggregate failure is downstream. No assertion failure appears in the canceled log. The source-head [CI 46424540571](https://github.com/jimmy-sim/poker-ai/actions/runs/46424540571) passed all four jobs on the same isolated source `c87f07c3`; its Python 3.12 job finished in about 22 minutes. The receipt-head added only evidence and documentation. These facts show timing variability but do not identify a cause for the slow run, nor explain PR #131's earlier optional-suite timeouts. The local base Python 3.12 suite also had a long read-bound startup yet passed. No timeout, test scope, coverage, historical hash or tolerance was changed.

## Completed gates and retained limits

- The prospective protocol and contract were GitHub-byte-verified at `bbde54e5` before any candidate-ranked outcome. The isolated source at `c87f07c3` passed three focused tests, both full base `make check` suites (each 5,970 passed, 73 skipped, 150 slow deselected, with Ruff/format/strict mypy), the unchanged 82-file optional Python 3.11 suite (2,601 passed) and Python 3.12 suite (2,599 passed, two skipped), pre/post runtime/source guards, all-file hooks and all four source-head hosted jobs. Their [23-member receipt](../results/dcfr-final-residual-map/source-checks/manifest.json) at `d2d22ceb` was published and GitHub-byte-verified.
- The one [fictional proof](../results/dcfr-final-residual-map/proof/manifest.json) ran at clean receipt head `d2d22ceb`, passed in 1.891 seconds under its 180-second cap, rejected a mismatched scalar, and opened no real policy. It was published at `65e792df` before the canceled hosted outcome became visible. The proof is a software arithmetic check, not a strength result.
- The receipt-head Python 3.11 shards passed; Python 3.12 was canceled during fast tests after 30 minutes and the aggregate failed as a consequence. No data-only compute admission, own row map, reference audit, final decision report, default promotion or new training occurred. The four known-game PR #129 strength results and PR #131's stopped/inconclusive outcome remain unchanged.

**Direction review.** The poker weakness is still the location of residual turn and river gains in the improved 40m DCFR policies, plus untested transfer beyond the known medium OOP template. This milestone produced no new poker-decision evidence; it established that a second hosted run on identical source can exceed the unchanged 30-minute Python 3.12 limit after a previous pass. A completed candidate-ranked map would have selected the next strength hypothesis, but this gate prevents that decision. Repeating the same CI or another broad file-copy investigation would be an unproductive loop. The smallest future distinct diagnostic would prospectively instrument the existing hosted 3.12 suite's test-phase timing and child ownership, without changing the suite or timeout, then use that evidence to decide whether a narrow software correction exists. No such diagnostic is started here. A reliable complete hosted pass under the original limit would change direction; absent it, PR #136 stays draft and unmerged, with no strength claim.

Inspect the retained failure without rerunning anything:

```sh
cat results/dcfr-final-residual-map/failed-receipt-head-ci/result.json
gzip -cd results/dcfr-final-residual-map/failed-receipt-head-ci/python312.log.gz | tail -30
cat results/dcfr-final-residual-map/proof/proof.json
```
