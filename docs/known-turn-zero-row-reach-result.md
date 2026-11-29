# Zero-row reach diagnosis: inconclusive after a serialization defect

**Issue #4, [PR #126](https://github.com/jimmy-sim/poker-ai/pull/126); November 28, 2026 (Pacific).** This is the outcome of the single read-only attempt in the [prospective protocol](known-turn-zero-row-reach.md). The four fixed inputs are previously inspected, dependent development games. No policy was trained, modified, promoted or compared with a new reference strategy.

## Result and limits

**Inconclusive.** The first of four serial game children failed while constructing a selected-row record. Zero games completed and no new changed-row counts, reach vectors, additive best-response gains, selected decisions or scores were saved. This attempt cannot classify the changed zero-mass rows as saved-path unreachable, trace-insensitive, offsetting or otherwise; it provides no new poker-strength conclusion. [PR #125's negative four-known-game result](known-turn-zero-mass-anchor-result.md) and its failed absolute threshold remain unchanged.

The [published raw failure archive](../results/known-turn-zero-row-reach/own-failure/manifest.json) binds the source, lock, machine receipt, command, PIDs, whole-job state, child traceback and every generated partial file. Its machine-readable [summary](../results/known-turn-zero-row-reach/own-failure/result.json) records 30.843150791 whole launcher seconds, 28.368148458 child seconds, and 669,450,240 bytes of child peak RSS. The attempt stayed below the frozen 900-second whole cap and strict 1,500,000,000-byte child cap. These resource observations do not pass a poker-strength gate. The other three game children were never started.

## Earliest failure and qualification

The earliest exception is `TypeError: dict() got multiple values for keyword argument 'exact_info'` in `scripts/known_turn_zero_row_reach/child.py` while building the first selected example. The reused `row_identity()` helper already returns `exact_info`; the new serializer also supplied `exact_info=info`. The parent's `child_failed` record and exit code 1 follow from that child exception. This is a software serialization defect, not evidence that the policies have zero reach, that the best reply is insensitive, or that the numerical/memory/time gates failed. Some trace computation happened in memory before the exception, but no complete row evidence was retained; it is not a reportable outcome.

Before the attempt, the complete-row source passed exact local base Python 3.11/3.12 (5,935/6,016 tests passed), pinned optional Python 3.11/3.12 (2,601/2,599 passed), strict typing, Ruff, all-file hooks, and all four [source-head CI jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/46236033089). The [source receipt](../results/known-turn-zero-row-reach/source-checks/manifest.json) retains the first Python 3.12 typing failure and the superseded source's passing checks separately. The fictional [proof](../results/known-turn-zero-row-reach/proof/manifest.json), data-only [profile](../results/known-turn-zero-row-reach/profile/manifest.json), and conservative [admission](../results/known-turn-zero-row-reach/admission/manifest.json) passed and were published before the failed real attempt. Admission fixed `4 × 54.210 + 120 = 336.840 < 900` seconds, 780 seconds internal stop, and strict child RSS below 1.5 billion bytes. All publication checkpoint blobs and normal-clone archive gates passed before this report.

The PR #126 protocol allows one real parent with no retry. **No second PR #126 run will start.** A later software-repair investigation can use the published failure as its reason, but it needs a distinct prospective protocol, isolated correction and fictional test for the duplicate-key path, full exact-source local/optional/hosted requalification, its own compute admission, and a new one-shot outcome boundary. It must keep the original known inputs, selection rules and scientific limits visible; it cannot treat this absent outcome as an unfavorable result to optimize against. This report makes no default change.

Inspect the retained failure in Terminal:

```sh
cat results/known-turn-zero-row-reach/own-failure/result.json
gzip -dc results/known-turn-zero-row-reach/own-failure/path00.log.gz | tail -n 18
```

There are no new PR #126 representative river decisions to inspect. Prior saved-policy examples remain in [PR #125's report](known-turn-zero-mass-anchor-result.md), under its fixed opponent and best-response continuation assumptions; they are not universal poker advice.
