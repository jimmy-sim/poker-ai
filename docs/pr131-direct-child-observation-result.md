# PR #135 direct-child diagnostic: full suite passed without a stalled child

**November 30, 2026 Pacific. Classification: inconclusive about the cause of
PR #131's timeouts.** The [prospective plan](pr131-direct-child-observation.md)
allowed one historical checkout and one complete optional Python 3.12
diagnostic suite, with read-only samples of the two fresh children if they
remained alive long enough. Both stages completed under their fixed caps.
The suite passed, and the observer took **zero target-child sample sets**.
There is no direct trace of either original 120-second stall. PR #131's
required local optional suite remains failed and its poker-strength study
remains stopped/inconclusive; this later diagnostic cannot repair it.

## Exact attempt and retained records

The [19-member raw archive](../results/pr131-direct-child-observation/diagnostic/manifest.json)
retains the setup and suite commands, owner/test PIDs, complete test output,
preflight and pre/post source guards, timings, official four-job
[receipt-head CI](https://github.com/jimmy-sim/poker-ai/actions/runs/46400423259),
and the empty observer outcome. Its operator source at `62d4d06f` had
already passed full local `make check`, all-file hooks and four source-head
hosted jobs, with the [checked source receipt](../results/pr131-direct-child-observation/source-checks/manifest.json)
published and byte-verified at `01a96c5b` before setup.

| Stage | Observed result | Frozen gate |
| --- | ---: | ---: |
| Shared-object clone | 0.047 s, exit 0 | Within setup |
| Exact historical checkout | 4.633 s, exit 0 | Within setup |
| Whole setup and preflight | 10.210 s, 2,852,577,280 bytes | 600 s, 4 GiB |
| One full optional Python 3.12 suite | 2,599 passed, two skipped, exit 0; pytest 460.44 s, operator 465.140 s | 2,400 s |
| Target-child samples | zero | At most eight |

The checkout was exact historical `8cd3a8a89c49eeebd45385d48ffd194898aff339`
on the original Documents volume. The preflight verified the original
source fingerprint `1c466473beb5452c05048fea2521da4a8da0f7f9bded5ebd95f0fb98eeae49a9`,
lock and 82-file list; actual optional environment Python 3.12.15,
pytest 9.2.0, NumPy 2.5.4, Numba 0.68.1, mypy 1.20.2, OpenSpiel 2.0.2
and pinned license; and imports from the historical checkout. Pre/post
source and import guards were byte-equal. Owner PID 17845 and pytest PID
18147 exited; no local diagnostic worker remains. The complete ignored
checkout and live logs remain under
`results/runs/pr131-direct-child-20261130/`, outside temporary-only storage.
The prior PR #133/#134 partial trees were not used or changed.

The test command used that pinned environment's `bin/python -m pytest -q`
over the same 82 files. It set `PYTHONPATH` to the historical checkout's
`src` and `scripts`, disabled bytecode writes, and routed discretionary
caches into the run directory. PR #131 used `uv run --locked --all-extras
pytest -q` and a different checkout path. The current suite was faster
than PR #131's failed 1,835.36-second suite, but launcher, cache, checkout
path, and run conditions all differ. This is **not** a matched timing
comparison or an exact-source qualification pass for PR #131. The two
original 120-second child watchdogs were unchanged; neither timed out in
this run. Zero sample sets could reflect short child lifetimes or missed
matching; the record cannot distinguish them. It provides no evidence that
the original stalls were file reads, imports, computation or something else.

## Direction review and stopping rule

The poker weakness remains unknown transfer of exact-turn DCFR gains to
low OOP and medium IP public templates. This diagnostic produced **no new
poker outcome**. It showed that the pinned packages and historical source
can complete one full direct-launch suite on the original volume, but did
not identify the original timeout cause or supply a qualifying publication
gate. That answer is useful for avoiding an unsupported filesystem fix;
another equivalent suite or full-tree copy is not justified. The published
plan's no-trace stop rule ends this diagnostic now. A future poker-strength
question should be chosen from saved strategy evidence and must pass its
own prospective exact-source local, optional and hosted gates before any
policy measurement. If its optional gate fails, retain that distinct failure
and assess a concrete defect; do not reuse this diagnostic pass, relax
watchdogs or rerun PR #131. No default or reference strategy changed.
