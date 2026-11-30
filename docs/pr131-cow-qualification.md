# Prospective copy-on-write qualification diagnostic after PR #133

**Issue #4, November 29, 2026 Pacific.** This is a new bounded **software
qualification method** for future poker-strength work. [PR #131](https://github.com/jimmy-sim/poker-ai/pull/131)
remains formally inconclusive and stopped at its failed optional Python 3.12
local gate. [PR #133](pr131-optional312-io-result.md) remains inconclusive
about the cause of that failure: its ordinary copy did not finish setup, and
its operator stop exceeded the setup cap by about six seconds. No outcome in
this new diagnostic retroactively qualifies either prior protocol. Publish
and verify this plan before starting a new setup or test.

## Question, control and fixed scope

Can a **same-volume copy-on-write preparation** place the exact historical
Python 3.12 runtime and checkout outside Documents within the unchanged
1,200-second setup and 5 GiB disk caps, then run one complete optional suite
under the original child watchdogs? The historical operational control is
PR #133's single retained bytewise-copy attempt: exact source checkout at
7.316 seconds, interpreter complete at 370.096 seconds, partial optional
environment at 20:06 elapsed, cache absent. That attempt is not a randomized
or matched concurrent control. This new method changes how files are copied;
it does **not** test whether Documents reads caused the old pytest timeouts.
There is no meaningful training seed or poker input selection in this
software diagnostic, and no strategy or strength score may be opened.

Use exactly historical source commit
`8cd3a8a89c49eeebd45385d48ffd194898aff339`, `uv.lock` SHA-256
`db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c`,
and the same 82-file optional list in
[configs/pr131-optional312-io-tests.json](../configs/pr131-optional312-io-tests.json),
SHA-256 `1b65cfd03c27c0a6e2337c79cb3fdb90b03e7e9241c65d6a42b3219a3b05ada1`.
No files from the interrupted PR #133 workdir may be used as inputs. Make one
new disposable checkout and copies of the exact existing CPython 3.12.15,
optional312 environment, uv 0.13.5 binary and offline cache under
`/private/tmp/pr131-cow-qualification-20261129`. Both source and destination
must be on the same APFS volume, verified before copying. Use macOS `cp -cR`
to request `clonefile(2)` for the three runtime trees; if it errors, do not
fall back to an ordinary copy. macOS may itself fall back within `cp -c`, so
record the command, durations and any read-only file/stack observations; a
successful run cannot prove every file was cloned. The source checkout may
use the same local shared-object Git clone as PR #133. Leave every shared
source, environment and cache untouched.

Only inside the copy, rebind the Python symlink, `pyvenv.cfg`, executable
wrappers and editable `poker_ai` `.pth` to the new interpreter, environment
and checkout. Record every changed path with before/after SHA-256 or symlink
target. Verify clean exact Git source and its PR #131 source fingerprint
`1c466473beb5452c05048fea2521da4a8da0f7f9bded5ebd95f0fb98eeae49a9`,
unchanged tracked files, lock, 82 test names and original package versions:
Python 3.12.15, pytest 9.2.0, mypy 1.20.2, NumPy 2.5.4, Numba 0.68.1 and
OpenSpiel 2.0.2 with its pinned installed license. Check actual
`sys.executable`, `sys.prefix`, pytest/mypy wrapper targets, package/import
paths and uv launch target. Keep `UV_OFFLINE=1`, inherited HOME, TMPDIR and
locale, and no `PYTHONPATH` for the suite. Stop before tests on any mismatch.

## Fixed measurement, admission and stop rules

One setup attempt only, at most **1,200 seconds** and **5 GiB** of new disk
data. Use an active in-process whole-setup watchdog that terminates the owned
copy process group by the cap; retain partial files and state. This explicitly
corrects PR #133's between-copy-only cap check without altering any test or
scientific threshold. Record checkout, three copy, rebinding, import and uv
preflight durations; the historical 370-second interpreter copy and 20:06
partial environment justify the change in method, not a forecast of success.
The operational planning allocation is 60 seconds for checkout, 600 for the
three clone requests, 180 for rebinding and preflight, with 360 seconds
reserve inside the fixed cap. If a substage exceeds its allocation but the
whole cap is intact, continue; if the whole cap/disk guard fails, stop.

Only after passed setup and exact environment/source guards, run **one**
unfiltered `uv run --locked --all-extras pytest -q` over the fixed 82 files
with the historical two `subprocess.run(..., timeout=120)` child watchdogs.
No focused run, cache warmup, second full suite or favorable retry. The
complete suite has a separate **2,400-second** outer cap; the total setup,
suite and reporting window is **4,500 seconds**. Preserve stdout/stderr,
exit code, collection/pass/skip/fail counts, elapsed time, source guards and
partial test output. A software failure or timeout is a negative
qualification result for this method, not permission to edit historical
source, expected hashes, tests, tolerances or timeout. An interrupted run is
retained and not silently restarted. No training, reference audit, default
promotion or PR #131 selector follows this check.

**Decision rule:** classify the method **operationally feasible** only if
setup completes within both caps with every path/version/source guard and the
one complete suite passes unchanged. Otherwise classify it **not established**
and stop this method. Even a pass establishes qualification only for this
retrospective source in the relocated environment, not PR #131's historical
publication order, future source heads, unseen poker transfer or file-read
causation. Publish complete/partial/failed evidence and an honest result;
reassess whether a future, separate poker-strength protocol is possible.
