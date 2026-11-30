# Cross-template DCFR comparison: stopped at source qualification

**Issue #4, [PR #131](https://github.com/jimmy-sim/poker-ai/pull/131), November 29, 2026 (Pacific).** The [prospective protocol](turn-dcfr-template-transfer.md) required all four exact-source local roles, hooks and hosted CI **before** selection. The optional Python 3.12 role failed two historical saved-data regression tests under their unchanged 120-second child watchdogs. The protocol says any failed required source gate ends this experiment **inconclusive for strength**. Therefore no new board was selected, no input cohort was frozen, and no proof, profile, admission, training, policy, own score, reference audit or decision report ran. The effect of DCFR on the proposed low OOP and medium IP inputs is unknown. No default changed.

## Exact qualification evidence

The isolated source commit is `8cd3a8a89c49eeebd45385d48ffd194898aff339`, source fingerprint `1c466473beb5452c05048fea2521da4a8da0f7f9bded5ebd95f0fb98eeae49a9`. The [complete failed receipt](../results/turn-dcfr-template-transfer/failed-source-qualification/manifest.json) binds the four local role logs/receipts, all-file hooks, [source-head hosted CI](https://github.com/jimmy-sim/poker-ai/actions/runs/46350493688), interpreter preflight and focused diagnostics. Every role ran on this clean commit with the published 91-input contract. The original failed source and two 120-second watchdogs are unchanged.

| Gate | Exact outcome |
| --- | --- |
| Focused new source tests | 12 passed; Ruff, format and strict mypy passed on 13 new source/test files. |
| Base Python 3.11 | 5,972 passed; 73 skipped; 150 slow deselected; Ruff, format, strict mypy and post-guard passed. |
| Base Python 3.12 | 5,972 passed; 73 skipped; 150 slow deselected; Ruff, format, strict mypy and post-guard passed. |
| Optional Python 3.11 | 2,601 passed; post-guard passed. |
| Optional Python 3.12 | **Failed:** 2,597 passed, two skipped, two historical tests timed out after 120 seconds in their captured child processes; no post-guard. |
| All-file hooks | Passed on the committed source. A first commit-hook attempt used unpinned uv 0.13.9 and failed before commit; the same source then committed with normal hooks under uv 0.13.5. |
| Hosted source-head CI | All four jobs passed on `8cd3a8a`; it does not replace the failed local optional role. |

The earliest observable optional-3.12 failures are `tests/test_earlier_source_profile.py::test_published_profile_reproduces_all_numeric_exports_without_construction` and `tests/test_archive_reader_edges.py::test_published_archive_query_reproduces_all_exports_in_fresh_child`. Each independently raises `subprocess.TimeoutExpired` at the existing 120-second watchdog; neither is a cascade from the other or from a new PR #131 test. The child stderr was captured but empty in the timeout exception. Both historical tests passed in a focused same-interpreter diagnostic in 9.14 seconds when `src` and `scripts` were supplied on the diagnostic import path. A first stand-alone focused invocation without that path failed **collection** with `ModuleNotFoundError` for `earlier_source_profile_support`; that diagnostic setup error is separate from the full-suite timeouts and is retained.

The full role's preflight verified `sys.executable`, `sys.prefix`, pytest and mypy import paths, and their launcher targets within the **optional312** environment. A later read-only probe confirmed Python 3.12.15, pytest 9.2.0, mypy 1.20.2, NumPy 2.5.4, Numba 0.68.1, OpenSpiel 2.0.2, pinned uv 0.13.5, and `poker_ai`/historical reader imports from this repository. No wrong-interpreter or package mismatch was found. The failed temporary output directories were absent, but these readers hash saved inputs before creating those directories; that observation does **not** establish whether file reads, imports, process scheduling or another suite interaction consumed the watchdog. Read-only stack samples showed the parent waiting on child communication during quiet intervals. A reproducible software defect is not identified. A passing focused test cannot qualify the failed complete optional suite.

## Decision and limits

This is a **qualification failure**, not a measured poker regression or gain. PR #131's prospective failure rule is decisive: do not perform a same-protocol recheck to turn the failed gate into a pass, choose replacement inputs, or collect any strength result under this protocol. The isolated implementation and complete failure evidence remain reviewable on the draft PR. A future investigation would require a distinct authorized prospective plan; none is begun here. No PR #131 trained decisions exist to inspect. The earlier [PR #130 report](turn-dcfr-physical-transfer-result.md) still contains its own representative river decisions, with its separate formally inconclusive qualification limitation.
