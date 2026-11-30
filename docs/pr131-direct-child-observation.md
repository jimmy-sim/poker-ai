# Prospective direct observation of the PR #131 Python 3.12 child timeouts

**Issue #4, November 30, 2026 Pacific.** PR #131 remains stopped and
inconclusive at its failed required source gate. [PR #133](pr131-optional312-io-result.md)
and [PR #134](pr131-cow-qualification-result.md) each stopped while preparing
a copied environment, before running a relocated test. Their setup-copy
samples do not observe either original timed-out child. This distinct
software diagnostic uses the **existing pinned optional Python 3.12
environment without copying or modifying it**. Publish and verify this plan
and a checked observer source before any new checkout or test measurement.
No result here retroactively repairs PR #131 or qualifies a new poker run.

## Question and fixed input

Do the same two historical saved-data child tests stall during file reads,
imports, or computation when run in one complete suite with a read-only
observer? The remaining poker weakness is unknown transfer of the exact-turn
DCFR gain to low OOP and medium IP templates; reliable source qualification
is a concrete blocker to that comparison. The original [failed source gate](https://github.com/jimmy-sim/poker-ai/blob/55f0b1153f7182d80c3f3beeded10e39b9083511/docs/turn-dcfr-template-transfer-result.md)
had 2,597 passed, two skipped and two 120-second fresh-child timeouts; the
same two tests passed alone. The separate passive I/O note and setup-copy
samples never observed those children. No training seed, board selection,
policy or poker score is involved.

Use historical commit `8cd3a8a89c49eeebd45385d48ffd194898aff339`,
lock SHA-256 `db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c`,
and the fixed 82-file list
[configs/pr131-optional312-io-tests.json](../configs/pr131-optional312-io-tests.json),
SHA-256 `1b65cfd03c27c0a6e2337c79cb3fdb90b03e7e9241c65d6a42b3219a3b05ada1`.
Create one fresh shared-object Git clone and detached checkout under the
ignored `results/runs/pr131-direct-child-20261130/checkout` on the **same
Documents volume** as the original failing suite. Do not use either partial
PR #133/#134 tree. Leave the pinned CPython 3.12.15 and optional312
environment at their existing paths. Verify clean historical HEAD and source
fingerprint `1c466473beb5452c05048fea2521da4a8da0f7f9bded5ebd95f0fb98eeae49a9`,
lock, test list, actual `sys.executable`/`sys.prefix`, pytest 9.2.0, mypy
1.20.2, NumPy 2.5.4, Numba 0.68.1, OpenSpiel 2.0.2 and source/import paths
before the test. Stop on any mismatch.

Run **one** complete unfiltered 82-file suite with the pinned environment's
`bin/python -m pytest -q` from that checkout, passing `PYTHONPATH` as exactly
its `src` and `scripts` directories. Route `XDG_CACHE_HOME`, `MPLCONFIGDIR`
and `NUMBA_CACHE_DIR` to new paths inside the run directory. The two tested
child functions already
set those same paths explicitly and retain their unmodified 120-second
`subprocess.run` watchdogs. Set `PYTHONDONTWRITEBYTECODE=1` and route
discretionary caches to this new run directory to avoid shared environment
and cache writes; retain inherited HOME, TMPDIR and locale. Do not invoke
`uv run`, synchronize packages, clear caches, change source, or run focused
tests. This direct launcher and isolated caches differ from PR #131's `uv
run --locked --all-extras pytest -q`, so **even a full pass is diagnostic
only, never exact-source qualification or evidence of a filesystem cause**.
Record the launch difference and inspect pre/post environment/package paths.

## Observation, caps and decision

The historical detached checkout took 4.505 seconds in PR #134 and 7.316
seconds in PR #133. A conservative tenfold allowance on the slower observation
is 73.16 seconds, below the fixed **600-second** setup cap; setup overhead and
Documents variance still make that a forecast, not an admission. The original
full optional suite took 1,835.36 seconds; a 1.2 multiplier forecasts
2,202.43 seconds, below the fixed 2,400-second suite cap. No longer run is
admitted on a failed setup or preflight. The single setup has a 600-second
wall cap and 4 GiB new-disk cap. The one full suite has a 2,400-second outer
cap, with the original 120-second inner
child watchdogs unchanged; the total setup/measurement/report cap is 3,600
seconds. Use active process-group stops at outer caps, retain partial output,
and never restart an interrupted attempt silently. During the suite, a
separate read-only observer tracks the pytest process and its `python -c`
fresh children. For each of the two child PIDs, collect PID/PPID, elapsed and
CPU time, RSS, `lsof` paths and one-second `sample` stacks near 20, 50, 80
and 110 seconds of child lifetime, at most eight sample sets total and at
least 20 seconds apart per child. Record observer errors. The observer must
not signal, patch, attach a debugger to, or extend the tests.

Preserve full suite stdout/stderr, exit code, collection/pass/skip/fail
counts, elapsed time, pre/post guards, observer records and source revision.
A Documents-read explanation is **supported in this launch context** only
if a timed-out child has at least two read-blocked stack samples on
identified Documents paths, at most **one CPU second accumulated between
samples at least 20 seconds apart**, and no active report computation. A
reproduced timeout with at least **10 CPU seconds accumulated in one such
interval** or repeated identified non-I/O waits argues against slow reads
as its proximate cause in this context. A passing suite, missing child samples, mixed traces,
or changed launch behavior is inconclusive about PR #131. There is one
attempt, no favorable retry, no suite substitution for PR #131's failed
gate, and no poker training/reference/default action. Report the smallest
qualification remedy supported by the trace; if no decisive trace appears,
stop equivalent attempts and report the blocker rather than expanding
infrastructure work.
