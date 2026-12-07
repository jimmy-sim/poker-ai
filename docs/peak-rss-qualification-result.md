# Python 3.12 peak-RSS qualification diagnostic

**Issue [#180](https://github.com/jimmy-sim/poker-ai/issues/180), PR [#181](https://github.com/jimmy-sim/poker-ai/pull/181); December 7, 2026 Pacific.** The one prospectively fixed focused test and one unchanged full suite both **passed** in a new isolated checkout and environment. PR #179's original final local failure **did not reproduce here**, but its cause remains **unresolved**, and PR #179 remains **inconclusive and ineligible for merge**. This diagnostic does not retry or retroactively qualify that experiment.

## Fixed source, attempts and exact observations

The [prospective plan](peak-rss-qualification-diagnostic.md) was published and all four changed blobs GitHub-byte-verified before new RSS measurements; [protocol-head CI](https://github.com/jimmy-sim/poker-ai/actions/runs/47824910127) passed all five jobs. A disposable detached checkout remained clean at PR #179's exact report source `8801f968400c966c5f10559dd926e6a4b07b5304`, with `uv.lock` SHA-256 `db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c`. A new source-linked offline environment outside Documents used uv 0.13.5, Python 3.12.15, NumPy 2.5.4, pytest 9.2.0 and mypy 1.20.2. The [complete evidence archive](../results/peak-rss-qualification/manifest.json) includes the exact one-attempt observer script, environment identity, setup, all raw test logs, 0.5-second process samples and CI records. An initial preflight helper falsely rejected uv's version string because it included build metadata; that helper failure is retained, and exact version-token parsing passed before either test. No dependency, historical source, test, cap or policy was changed.

| Attempt | Exact command | Outcome | Whole wall | Pytest RSS samples | Maximum sampled current pytest RSS |
| --- | --- | --- | ---: | ---: | ---: |
| Focused fresh process | `uv run --locked pytest -q tests/test_public_allin_switch.py::test_own_launcher_accepts_existing_log_directory` | `1 passed in 2.37s` | 3.761 s of 120 s | 6 | 67,239,936 bytes |
| Full unchanged Python 3.12 suite | `make check` | `6135 passed, 73 skipped, 150 deselected in 965.43s`; Ruff, formatting and strict mypy passed | 975.310 s of 2400 s | 1840 | 1,740,210,176 bytes |

The full suite's pytest process was PID 50820. The first retained sample at or above the historical **1,500,000,000-byte** guard was **1,564,950,528 bytes at 2026-12-07 13:31:23.029092 UTC**. Its largest sampled current RSS was **1,740,210,176 bytes at 13:34:38.302967 UTC**, near the end of the same passing process. The focused process was PID 50767. The sampler recorded PID, parent PID, command, timestamp and current RSS for this command's process family; the [result JSON](../results/peak-rss-qualification/result.json) summarizes it, and the archived attempt records contain the log SHA-256 hashes. No test was retried.

The historical guard in `scripts/public_allin_switch/run.py` reads `resource.getrusage(...).ru_maxrss`, a process-lifetime peak. The full suite passed its guard test and later the **same pytest process** was sampled above the guard's numerical threshold. This is evidence that the test's result can depend on when a process peak occurs relative to the test. It does **not** identify which test or allocation caused PR #179's earlier peak. External `ps` current-RSS samples are not exact `ru_maxrss` readings and can miss shorter spikes. The new checkout, environment and cache paths differ from PR #179's failed local run, so a pass cannot be attributed to one changed factor.

## Historical failure and decision

[PR #179's preserved failed final-check receipt](https://github.com/jimmy-sim/poker-ai/blob/21911eb4667cb321e253d11a9e6970fe4330f871/results/high-spr-wet-row-recovery/final-checks/manifest.json) records `1 failed, 6134 passed, 73 skipped, 150 deselected` on Python 3.12; the earliest failure was this historical launcher test raising `MemoryError: frozen peak RSS cap reached`. The same-source earlier local suites passed, [report-head hosted CI](https://github.com/jimmy-sim/poker-ai/actions/runs/47817480275) passed five jobs, and the later [failure-publication hosted CI](https://github.com/jimmy-sim/poker-ai/actions/runs/47823775973) also passed five jobs. Those passed runs and this new diagnostic are separate from, and do not replace, the failed required local result. PR #179 remains **inconclusive**; PR #177 remains inconclusive at its archive gate, and PR #175 remains return-negative/unaudited.

The narrowest future reliability change would be to evaluate the historical launcher's memory guard in its own fresh process or otherwise scope the memory assertion to the code under test, while preserving its 1.5-billion-byte limit. Historical source pins prevent retroactive edits to the old experiment, and changing the required test's execution model needs a separate prospective review and full qualification. Repeating PR #179's final suite for a pass would not repair its frozen result. No new poker training, strength claim, default or installed-game change follows this diagnostic. The work can return to poker-quality questions after a separately approved or prospectively qualified way to make this gate reliable; the present evidence does not identify the exact original allocation.

Inspect the archived summary and the precise observer source from a clone:

```sh
python3 -m json.tool results/peak-rss-qualification/result.json
sed -n '1,220p' results/peak-rss-qualification/observe_attempt.py.txt
```

**Interview checks.** Q: Does a passing fresh-process test erase the earlier full-suite failure? A: No; the frozen PR #179 gate retains its failed local result. Q: Why can a process-peak guard be order-sensitive? A: `ru_maxrss` remembers the highest memory use earlier in the same process, even after memory is freed. Q: Does a later sampled RSS over 1.5 billion bytes prove the original failure's cause? A: No; it establishes a plausible timing mechanism, while the original allocation and changed-location effects remain unknown.
