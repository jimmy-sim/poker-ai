# PR #134 copy-on-write qualification result: setup gate failed

**November 30, 2026 Pacific. Classification: operational method not established.**
The [prospective protocol](pr131-cow-qualification.md) allowed one same-volume
APFS copy-on-write setup within 1,200 seconds and 5 GiB, followed by one
complete unchanged optional Python 3.12 suite only if every setup and source
guard passed. The single setup hit its active wall-time watchdog before the
offline cache finished copying. No environment rebinding, preflight, optional
suite, poker training, score or reference comparison ran. [PR #131](https://github.com/jimmy-sim/poker-ai/pull/131)
remains stopped and inconclusive; this result does not reopen or qualify it.

## One retained attempt

The [20-member failed-setup archive](../results/pr131-cow-qualification/failed-setup/manifest.json)
contains the operator start/failure records, full emitted logs, stage PIDs and
completed-stage receipts, one read-only stack sample and open-file listing,
and the separately passed four-job [receipt-head hosted CI](https://github.com/jimmy-sim/poker-ai/actions/runs/46381681642).
The clean operator head was `47577ac8393821356b30475321cf52933807f0ff`;
the copied checkout was the frozen historical `8cd3a8a89c49eeebd45385d48ffd194898aff339`.
The operator started at **09:00:36 UTC**. Local `make check` (5,963 passed,
73 skipped), all-file hooks and four source-head hosted jobs had already
passed on its source; the four receipt-head hosted jobs passed independently.

| Stage | Observed elapsed | Result |
| --- | ---: | --- |
| Local shared-object clone | 0.047 s | exited 0 |
| Exact historical checkout | 4.505 s | exited 0 |
| `cp -cR` pinned Python | 5.238 s | exited 0 |
| `cp -cR` optional environment | 1,047.171 s | exited 0 |
| `cp -cR` offline cache | partial | stopped by setup watchdog |

The setup failure receipt reports **1,198.003 seconds** and **3,446,059,008
bytes** under `du`, below the 5 GiB disk cap. The cache was still partial
(about 24 MiB on the final inventory, versus about 802 MiB in the source).
The operator first detected `clone-cache whole-stage deadline`; its SIGALRM
then interrupted the child-termination wait, so the final exception is
`DeadlineExceeded`. Read-only process inspection after the failure found
neither the operator PID 10338 nor its cache child PID 10654 alive. The
partial work tree remains at `/private/tmp/pr131-cow-qualification-20261129`
for inspection and is not an admissible environment or input to another run.

During the environment copy, one stack sample placed the copier in
`clonefileat`, and `lsof` showed an open source file under Documents. The
copier advanced through different files but took over 17 minutes for the
environment. This supports a slow setup operation; it does **not** identify
why the two original PR #131 pytest children timed out. A successful
`cp -cR` command also would not prove every file was cloned. No original
failing child was observed here, and there is no relocated full-suite result.

## Decision and direction review

The remaining poker weakness is cross-template transfer of the exact-turn
DCFR gain. This work produced **no new poker evidence**. It tested whether a
fully copied isolated Python 3.12 runtime could unblock exact-source
qualification under the existing cap; the answer is **not established**.
The method has ended at its required setup gate. Repeating either ordinary
or copy-on-write full-tree copying, or extending the cap, would be an
unproductive loop. The distinct decision-relevant diagnostic would observe
the original class of stalled pytest child directly in its existing pinned
environment, under a separately published bounded plan and original
watchdogs, to determine whether imports, archive reads, or computation
dominate. Its outcome could justify a narrow environment remedy or reveal
that file location is unrelated. Until then, the original timeout cause and
cross-template poker effect remain unknown. No default changes.
