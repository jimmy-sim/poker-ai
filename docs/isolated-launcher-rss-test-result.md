# Fresh-process launcher RSS regression test

**Issue [#182](https://github.com/jimmy-sim/poker-ai/issues/182), draft PR [#183](https://github.com/jimmy-sim/poker-ai/pull/183); December 7, 2026 Pacific.** The one scoped test correction and its complete local qualification **passed** on exact source `45eb9593ebf0a906b39a9d2253edea2130f68da4`. Hosted source/report CI remains pending at this publication checkpoint. This is a test reliability result, not a poker policy improvement. [PR #179](https://github.com/jimmy-sim/poker-ai/pull/179) remains failed at its final local Python 3.12 gate and inconclusive; this correction does not retroactively qualify it.

## What changed and what it checks

The [published prospective plan](isolated-launcher-rss-test.md) fixed the original launcher, 1.5-billion-byte memory cap, one affected test, both Python base suites, the 82-file optional list, hooks, watchdogs and stop rules before any new test outcome. Its four protocol blobs were GitHub-byte-verified. Only the current `tests/test_public_allin_switch.py` changed on the new source commit. The existing-log-directory regression now runs `runner.main()` in a fresh Python child, with only `own` replaced inside that child to capture the input/output paths. The child uses the real `guard` and `peak_rss`; it must exit successfully, return exactly those paths, report a peak below the unchanged cap, leave the prior `job.txt` intact and create no other output. A second fixture makes `peak_rss()` equal to the original cap and verifies that the same guard raises `MemoryError`. The historical `scripts/public_allin_switch/run.py` SHA-256 remains `661286bc1967144d6a49e8092f02150357ee655bd0fc53f362aa2075538a846a`; lock SHA-256 remains `db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c`.

The [complete local evidence](../results/isolated-launcher-rss-test/manifest.json) authenticates 22 retained members: exact commands, environment/import guards, operator source, PIDs, deadlines, full logs, fixed optional list and original operational failures. The single focused Python 3.12 attempt passed `2 passed in 3.29s` (4.168 seconds whole, under 120). Ruff lint and format checks passed before the exact source commit. The first commit hook attempt failed because ambient uv 0.13.9 conflicted with the required 0.13.5; the failure is retained, and unchanged hooks passed after selecting the isolated uv 0.13.5. An initial environment identity helper failed from reading mypy's version through the package root; the failure is retained, then the corrected metadata lookup verified the intended environment before any tests. Neither helper correction changed the test, dependencies, cap or source lock.

| Exact-source role | Complete result | Role wall | Preserved cap |
| --- | --- | ---: | ---: |
| Python 3.11 `make check` | Ruff, format, strict mypy; `6119 passed, 73 skipped, 150 deselected in 1010.11s` | 1020.454 s | 2400 s |
| Python 3.12 `make check` | Ruff, format, strict mypy; `6119 passed, 73 skipped, 150 deselected in 976.52s` | 986.803 s | 2400 s |
| Python 3.11 fixed optional suite | `2601 passed in 495.32s` | 497.110 s | 2400 s |
| Python 3.12 fixed optional suite | `2599 passed, 2 skipped in 430.94s` | 432.802 s | 2400 s |
| Locked all-file hooks | Ruff lint and format passed | 1.153 s | 2400 s |

Every role's source/environment precheck and postcheck passed. The one operator took 2938.326 seconds, below its published 7620-second aggregate local cap, and exited with no owned worker. Its 82-file optional list has SHA-256 `1b65cfd03c27c0a6e2337c79cb3fdb90b03e7e9241c65d6a42b3219a3b05ada1`. [Protocol-head hosted CI](https://github.com/jimmy-sim/poker-ai/actions/runs/47837640279) passed five jobs separately. This report-head CI must still pass before review and merge.

## Interpretation and next decision

The new test isolates the launcher's lifetime peak measurement from earlier pytest allocations without changing the launcher's own guard or increasing its cap. Complete locked local suites passed on this source, including the previously troublesome Python 3.12 full suite. This establishes a more reliable qualification test for future source revisions, not the cause of PR #179's prior allocation: the diagnostic also changed checkout/environment/cache location, and the original failed process had no memory samples. PR #179 stays inconclusive and unmerged. PR #177's inconclusive archive result and PR #175's return-negative/unaudited result also remain unchanged. No policy, training, opponent, reference solver, default or installed practice game changed.

After hosted CI and eligible history-preserving merge, reassess qualified wet/IP evidence before choosing a new poker-strength question. The partial PR #179 rows are useful hypothesis context but not accepted strength evidence. A new question requires its own prospective protocol and gates; repeating PR #179's failed final suite cannot turn it into a positive result.

Inspect the retained local result from a clone:

```sh
python3 -m json.tool results/isolated-launcher-rss-test/result.json
python3 -m json.tool results/isolated-launcher-rss-test/qualification-operator.json
```

**Interview checks.** Q: Why did the old test depend on test order? A: It called a launcher that reads process-lifetime peak RSS inside the long-lived pytest process. Q: What remains unchanged? A: The launcher's 1.5-billion-byte guard, historical commits, source pins and PR #179 failure. Q: Does a passing full suite now show stronger poker decisions? A: No; it only qualifies this test correction for future work, subject to hosted CI.
