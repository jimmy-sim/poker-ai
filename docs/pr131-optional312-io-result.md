# PR #133 optional Python 3.12 I/O diagnostic: setup stopped

**November 29, 2026 Pacific. Classification: inconclusive.** The [prospective
plan](pr131-optional312-io-diagnostic.md) asked whether slow file reads caused
two historical PR #131 fresh-child timeouts. Its one isolated setup did not
finish within the fixed 1,200-second cap. No relocated interpreter/environment
preflight, focused test, complete optional suite, observer of a pytest child, or
import-time probe ran. The original two timeouts remain unexplained; [PR
#131](https://github.com/jimmy-sim/poker-ai/pull/131) remains stopped and
inconclusive for poker strength. This report does not qualify or reopen it.

## Exact attempt and retained evidence

The [11-member failed-setup archive](../results/pr131-optional312-io/failed-setup/manifest.json)
retains the one-time setup script, start state, complete emitted log, two
read-only `lsof` snapshots, two one-second stack samples, and the termination
record. The original script bytes are `setup.py.txt` because repository hooks
reject their raw formatting as maintained Python source; the focused hook
failure, an earlier sandbox-cache error, and this packaging choice are also
retained. The script verified clean diagnostic head `10857809`, published lock
SHA-256 `db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c`
and 82-file list SHA-256
`1b65cfd03c27c0a6e2337c79cb3fdb90b03e7e9241c65d6a42b3219a3b05ada1`
before creating `/private/tmp/pr131-optional312-io-20261129`. The exact
historical source `8cd3a8a8` was checked out without a test run. Setup PID
2246 started at 2026-11-30 06:39:40.952894 UTC; the completed checkout took
7.316 seconds, and copying the pinned interpreter finished at 370.096 seconds.
The optional environment copy remained partial, with no cache copy, path
rebinding or launch-context verification.

At the final observed process check, elapsed time was **20:06** and CPU time
was **0:06.23**. The operator sent `SIGTERM` to that owned PID; the shell exited
143 and no child remained. This manual stop was about **six seconds beyond**
the published 1,200-second setup cap. It is recorded as a protocol deviation,
not admitted setup evidence or a reason to extend the cap. The last retained
disk inventory was 3,083,404 KiB overall: checkout 2,785,764 KiB, copied
interpreter 73,624 KiB, and partial environment 224,016 KiB, below the 5 GiB
disk cap. The partial files remain under `/private/tmp` for inspection; the
essential logs and samples are committed in `results/` so they survive a
reboot. No setup or test stage was restarted.

Both one-second samples caught the **setup copier** in `fcopyfile` / kernel
`read`, with an open source file under Documents and an open destination under
`/private/tmp`: first a Python 3.12 `pip/_vendor/msgpack/fallback.py` file,
then the optional environment's `pathspec` `.pyc`. These direct observations
support slow Documents reads **during this copy**. They do not observe either
of the original timed-out pytest children. The samples cannot distinguish
whether those children stalled in imports, archive reads, computation,
scheduling, or another cause. There is no matched full-suite outcome to
compare, no passing relocated qualification, and no poker-strength result.

## Decision and stopping point

The question of file-read causation is **unresolved**. PR #133's one-time
setup stage ended without satisfying its time cap, so the frozen
focused/full/focused comparison is not admissible and will not be retried
under this protocol. This is a concrete qualification blocker for the next
cross-template poker-strength test, not an agent-quality finding. Do not
claim the separate hosted CI pass or the two historical focused passes as a
substitute for the failed local gate.

A future qualification route needs a **new prospective plan** that names an
isolation mechanism and tests its actual source, lock, packages, import paths
and launch targets before any strength work. A bounded copy-on-write checkout
and runtime preparation is one candidate to assess; the present archive does
not validate it. Changing only one location at a time would also be needed
for a causal file-location claim. Repeating equivalent slow copies or the
PR #131 scientific stages would add no valid evidence. No default changes.
