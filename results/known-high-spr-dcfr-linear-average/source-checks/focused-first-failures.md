# Initial focused source checks, December 3, 2026 Pacific

Source branch `research/pr148-dcfr-linear-average`, protocol head `c7d1040bc3ff70ca7b1de8d4e1ea8121e4e912ab`; uncommitted isolated kernel/learning/tests only. Pinned uv0.13.5, Python3.11.17 base environment, locked offline cache.

- `uv run --locked pytest -q tests/test_high_spr_dcfr_linear_average_math.py`: **4 passed** in 0.04s.
- Targeted `ruff check`: **exit1**, three I001 import-order failures in new `learning.py`, `learning_kernel.py`, and test import block. `ruff format --check`: **passed**, four files already formatted.
- Targeted `mypy --strict`: **exit1**, `tests/test_high_spr_dcfr_linear_average_math.py:43` reused `row` inferred as NumPy signed integer for a Python-int lookup index. No poker policy, score, proof or profile was run. These are new-source hygiene failures; correction changes no protocol, regret or mass recurrence.

- After copied isolated capture adapter and two fictional capture tests, six focused tests, targeted Ruff lint and strict mypy passed. Targeted Ruff format check **exit1** only on redundant parentheses in new `capture.py` gamma-one recurrence; no real-policy measurement. Format correction follows.
