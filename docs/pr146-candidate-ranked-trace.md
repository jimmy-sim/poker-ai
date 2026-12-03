# Prospective candidate-ranked saved-policy trace

**Issue #4; December 2, 2026 Pacific.** Publish and byte-verify this plan on a
separate stacked PR before calculating new traces. PR #144 remains stopped
inconclusive at its failed report gate; PR #145's recovery remains separately
inconclusive; PR #146's read-only diagnosis remains intact. This milestone asks
where the *remaining* candidate best-response gain lies on two already known
physical inputs. It does not reassess their frozen strength acceptance.

## Inputs, ranking, and readouts

Use only PR #144's saved 80m **average** policies for both unchanged arms on
`high_dry_oop_a` and `high_wet_ip_b`, seed metadata zero. Pin PR #146 head
`dbfb9d4e5804c132c1f205d8fdc5ac13260f7eeb`, PR #146 raw analysis gzip
SHA-256 `e35719d6fef7da4e6818018041d4bbed89e20d61ed2c4ace56dad6b70a49ed51`,
its manifest `37d85aa17fb0897837b391962169bdeb0777693b00451b700eb6d017a54437a1`,
PR #145 report manifest
`2cc5fcec7fb2644e73bdb0fb5fea96d989ba18e8daaa44f5f05ae75f2db57fc9`,
PR #144 own manifest
`edc220e93c8809d9be7f203c71bf4bad335b5a4947baa84ea9c596cdcb789544`,
and lock `db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c`.
Authenticate their complete manifests, member hashes, Git ancestry, clean
source and exact saved snapshot receipts before the run. Keep historical bytes
and source pins unchanged.

Rank candidate 80m-average exact information rows by **descending published
additive contribution in chips**, breaking ties by ascending exact row index.
Use exactly the top **three turn rows** on dry/OOP A and top **32 river rows** on
wet/IP B. This selects 35 fixed row identities using only already published
candidate accounting, not cards, action patterns, control effects or favorable
strength. Retain the full rankings and report selected cumulative share of
each street and whole candidate exploitability; no target share is required.
If 32 wet/IP B rows cover little residual, report diffuse loss rather than
extend selection. Show ranks 1–3 individually and summarize all 32.

For each selected row, reproduce acting seat, hole cards, board, pot, legal
actions, control and candidate saved probabilities in the same legal order,
counterfactual and saved-prefix reaches, conditional alternative-action values
in chips, and each arm's additive contribution. Authenticate exact row identity
and each row's published additive value. For both arms on both spots, require
full-row sum, turn/river sum and saved/native exploitability agreement within
`1e-9` chips; negative row slack at most `1e-12`. Preserve every selected
row in raw JSON, including unfavorable comparisons. Display a fixed small
sample: ranks 1–3 on each target street plus wet/IP B ranks 16 and 32.
No re-ranking by action values, reach, observed cards or improvement.

The opponent is each arm's own fixed saved opponent policy, and continuation
is its own optimized best reply. Thus local values and additive gains locate
loss under those assumptions, not causal one-action swaps or universal poker
advice. Arms can have different opponent and continuation mixtures. These
deterministic cases are dependent known development inputs on two inspected
templates; do not claim unseen transfer or independent uncertainty.

## Qualification, resources, and stopping

Use an isolated trace adapter and focused synthetic tests for ties, fixed
selection, missing/altered archive members, identity mismatch, and additive
reconciliation. Before any trace outcome, publish tested source and complete
exact-source base Python 3.11/3.12 suites, both fixed optional suites, Ruff,
format, strict mypy, all-file hooks, all five hosted jobs, a byte-verified
qualification receipt and its five hosted jobs. No reference solver call,
retraining, input change, policy tuning, or extra dependency.

The prior PR #145 report computed 32 saved cases in 131.942 seconds. This
adapter computes four case traces (two arms × two spots) and 35 row identities.
A conservative allowance treats the *entire* prior 32-case time as the four
case cost, adds 60 seconds for authentication/output, and doubles:
`2 × (132 + 60) = 384 < 900` seconds. This is an admission forecast from
existing timing, not a new profile. The one read-only run has a **900-second
whole wall cap**, 30 seconds reserved for saving failure inside it, and strict
peak RSS `<1,500,000,000` bytes. Use a persistent ignored run folder with
owner, PID, exact command, source revision, interpreter, lock, start, deadline,
logs, exit and partial output. Inspect existing workers before launch. Never
silently restart an interrupted attempt.

Any missing/altered pin or snapshot, source/local/optional/hosted gate failure,
identity or reconciliation failure, wall/memory breach, or interrupted trace
ends this diagnosis with retained evidence. Publish raw result and byte-verify
it **before interpretation**; pass its hosted gate. Then publish a concise
report with all selected rows retained in raw evidence, coverage and limits,
three review Q&As, work log, journal, roadmap/direction review and durable
handoff. Complete documentation/diff/link/evidence checks and final hosted CI.
The decision enabled is whether a subsequent *separately prospective*
representation or learner experiment has a concrete card/action target; if
the selected rows remain diffuse or conditional values do not distinguish
mechanisms, report that uncertainty and choose no tuned change from this data.
