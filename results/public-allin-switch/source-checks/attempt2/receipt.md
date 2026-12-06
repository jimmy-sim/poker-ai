# Corrected-source requalification receipt

Software-only correction source `4720fc6f51056924defac6dcc0e7dce7e2ec611e` changes the own launcher to permit an existing log directory and adds a regression test. The original no-score failed launch is retained in [`own/attempt1-failure.md`](../../own/attempt1-failure.md). The policy rows, switch condition, opponents, metrics, caps, lockfile, historic `src/` files and protocol were not changed.

Focused checks on the correction: Ruff lint/format, strict mypy and **5 tests passed**. Complete local `make check` on this exact source passed lint, formatting, strict mypy and **6,085 passed, 73 skipped, 150 slow deselected** in **989.77 seconds**. [Job](job.txt), [full log](make-check.log) and [exit 0](make-check.exit) retained; log SHA-256 `75a5f181362a720601531fcb99aa1637fb75f47e4ff647c86f0201dec70b8e03`. Pinned all-file hooks passed ([log](hooks.log), [exit 0](hooks.exit)).

The original-config optional `validate_engine.py` again passed 1,000 hands/10,039 actions each under isolated locked Python 3.11.17/NumPy 2.4.6 and Python 3.12.16/NumPy 2.5.4 with PokerKit 0.7.7. [3.11 raw](engine-311.json), [3.12 raw](engine-312.json), logs and exits are retained. Raw SHA-256 values: `48d48237133d6bbb9dbc471874495583403150ff62bcc5102231a1345c039a0b` and `1ea5fda1bac07b011b1c5ea034520846430a450ea6a328915af568c8c94292f8`.

The previous source-head CI 47647563809 passed for the earlier launcher. This changed source requires its own exact-head hosted CI to pass before renewed proof/profile/admission. No real hybrid return or exploitability has been calculated.
