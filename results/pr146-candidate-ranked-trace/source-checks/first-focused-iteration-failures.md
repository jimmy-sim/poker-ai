# Focused source iteration before qualification

December 2–3, 2026 Pacific, uncommitted isolated source only; no saved-policy
trace or scientific calculation was run.

- First 8 synthetic tests passed in 3.62 seconds. Ruff lint failed on two
  overlong lines (script lines 124 and 287); strict mypy failed on an Any
  return and reusing a list-typed variable for one float. These were fixed.
- Second 8 synthetic tests passed in 2.18 seconds; Ruff lint and strict mypy
  passed. Ruff format check required five layout changes, applied by Ruff.
- Read-only manifest inspection found the prior PR #146 raw archive status is
  `completed_read_only`; the new guard initially expected `completed`.
  Corrected the guard before source publication or real trace. The published
  prior archive was not edited.
- First source commit hook attempt failed before committing: shell resolved
  uv 0.13.9 while the repo requires uv 0.13.5; both Ruff hook launchers exited
  2 on that version guard. No test was skipped or receipt published. Retry the
  *software commit* with the already pinned repository uv 0.13.5, preserving
  this failure; this is not a scientific run.
- First complete exact-source local qualification attempt at committed
  `63a373f852e53b4070d3a35db459f87c2e25e1cf` stopped in base3.11:
  environment guard, Ruff lint and format passed; full strict mypy failed
  because the new test imported `verify_members` through a module that did
  not explicitly export it. Operator PID56911 exited failed; child PID57039
  exited2. Full log and JSON remain in this directory as `base311.*` and
  `operator.json`. No optional suite, hooks or trace ran. Correction imports
  the guard from its defining module. One subsequent focused Ruff import-order
  failure was fixed before another commit; full strict mypy then passed 1,323
  source files.
- The first **receipt-packaging preflight** used system Python, which cannot
  import `poker_ai`; it raised `ModuleNotFoundError: No module named 'poker_ai'`
  while importing the parent evidence guard, before creating an archive or
  performing any saved-policy trace. Reinvoke the unchanged package builder
  with the verified pinned base3.11 interpreter; no source or receipt byte was
  changed by this environment mismatch.
