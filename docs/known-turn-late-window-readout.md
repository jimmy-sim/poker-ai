# Test one late average of the saved exact-turn learning paths

**Issue #4; November 28, 2026 (PST). Prospective strength protocol.** This
protocol and its [machine contract](../configs/known-turn-late-window-readout.json)
must be published and GitHub byte verified before constructing a suffix
policy, evaluating one, or inspecting new candidate decisions. It is a
distinct readout test after [PR #122's stopped diagnostic](exact-turn-residual-concentration-result.md),
not a continuation or retry of that missing-vector analysis. No PR #122
ranking is used. No strategy is selected by a favorable prior score.

## Question and prior evidence

The unchanged signed exact-turn learner's linear-average exploitability
improved from 10m to 40m charged work on each of four **already known**
medium out-of-position restricted games in [PR #116](known-turn-collision-medium-transfer-result.md).
Its 40m current policies were much weaker than the 40m whole averages,
so removing early average mass might either help or remove useful
stability. A prior [averaging-history study](averaging-history.md) on a
different sampled game found signed suffix averages **worse** than its
whole average. That is unfavorable prior evidence, not a reason to hide
this fixed test or try several cutoffs. The question here is whether a
**single preselected 10m-to-40m linear suffix** improves the four known
exact-turn saved policies at the same final training work. The test
changes no learning path, regret rule, representation, legal action,
chance/range/payoff, seed or reference input.

## Fixed inputs, policy and outcomes

Use exactly dry A, wet A, dry B, wet B in the machine contract's order,
with the PR #116 signed/full expected/exact acting-turn and river path
indices `01,03,05,07`, deterministic PCG64(0). Every source path's
10m and 40m **linear cumulative strategy masses**, 40m linear-average
control policy, summary and event log are pinned by SHA-256. The
published PR #116 own/report manifests, PR #121 complete report/native
manifests, game contract and `uv.lock` are pinned. These cases have
been trained, evaluated and decision-inspected; they are **not unseen**
transfer or independent seed replicates. Actual first complete-iteration
work is `10,117,956` at the 10m boundary and `40,205,562` at 40m for
every fixed path.

The control is the immutable 40m **whole linear-average** saved policy.
The candidate is `normalize(M_40m - M_10m)`, where `M` is the archived
unnormalized linear strategy mass. Keep the original iteration weights;
do not reset the learning clock. Use the repository's existing legal-row
uniform fallback only for exactly zero suffix mass, with no clipping,
epsilon, mixture, alternate cutoff, temperature or retuning. Replay and
verify all source summaries, event counts, mass receipts, menus, work,
policy hashes, finite nonnegative legal weights, normalization and zero
recall violations **before** any candidate score. If a prerequisite is
absent or subtraction is invalid, stop with the retained failure. Both
readouts represent the same immutable trajectory through 40m actual
work; this is not another training run.

The primary lower-is-better metric is exact restricted-game NashConv/2
in chips divided by the fixed **36-chip initial pot** at 40m work.
NashConv/2 is half the sum of both seats' best-response gains against
the saved policy. Publish all four control/candidate values and paired
candidate-minus-control differences, deterministic range, median and
worst; do not create a seed confidence interval from one path per
known game. Also report turn and river additive best-response gain
totals, positive suffix-mass uniform-reach coverage overall and on
river, zero-mass fallback fraction, recall, policy bytes, runtime,
hardware and peak RSS. Trace **all 42 PR #119 preselected exact rows**
in both policies, including zero-reach rows; no new outcome-ranked row
can replace one. Display cards, board, legal actions, probabilities,
counterfactual/saved-prefix reaches, alternative-action values and
additive gain. Each policy has its own saved opponent and optimized
reply continuation. A row contribution is accounting, not a causal
single-action effect or universal poker advice.

The frozen positive rule requires **all four** candidates `<=0.01`
initial pots, worst `<=0.025`, positive suffix-mass whole uniform-reach
coverage `>=0.95` and zero recall; at least **three of four** paired
changes `<=-0.001`, including a dry and a wet game; the remaining
change `<=+0.001`. A failed absolute/coverage/recall condition or any
paired change `>+0.001` is **negative**. Other complete outcomes are
**inconclusive**. Report every case and both favorable and unfavorable
decisions. No default promotion follows from these known dependent
games, even if the bounded rule passes.

## Ordered safeguards and compute admission

Implement only an isolated suffix reader, exact-source gates, focused
toy mass subtraction/normalization/replay tests, thin stage scripts and
fixed reporting. Preserve all historical source fingerprints and
archives. Publish and GitHub byte verify this protocol before source
work; qualify the exact source with focused tests, Ruff, format, strict
mypy, full local base Python 3.11/3.12 fast suites, optional 3.11/3.12
validation, pinned all-file hooks, source pre/post guards and hosted
3.11 shards/aggregate plus 3.12. Publish and byte verify the qualified
source receipt. Then pass and publish a **fictional-only proof under
180 whole seconds**, without opening these four real masses.

Before any candidate construction or score, make a **separate data-only
own admission** under 180 seconds. It must check every frozen input
digest and PR #121's published full 48-policy/42-row report clock
`197.818184` seconds, upward round to `197.819`, and require the
prospective conservative bound `2*197.819+120=515.638<900` seconds.
The one four-candidate own stage has a hard **900-second whole-process
cap**, a 120-second failure-save reserve **inside** it and strict
**1,500,000,000-byte peak RSS**. This bound is a forecast, not an
observed runtime or permission to extend the cap. Save each completed
game and any partial/failure output durably; no overwrite or retry of
an unfavorable scientific outcome. Publish and GitHub byte verify **all
own policies, scores and partial outcomes before any reference audit**.

The one comparison-only reference audit uses pinned OpenSpiel 2.0.2
and its recorded Apache-2.0 license SHA-256. It must compare each of
the four new saved policy scalars independently within **1e-9 chips**;
no reference strategy may enter construction or learning. A **separate
data-only audit admission** under 180 seconds first checks PR #121's
published 24-policy native-audit clock `174.215380` seconds, rounds
up to `174.216`, and requires `2*174.216+120=468.432<900`. The
candidate-only audit has its own hard 900-second whole cap, 120-second
reserve inside it, strict 1.5-billion-byte RSS and no scientific retry.
Preserve every failure and partial result. A missing input, failed
correctness/qualification/admission/native tolerance, cap or RSS hit
ends this experiment; never loosen the gate or replace the cutoff.

After own publication and the passing reference comparison, produce
one fixed report with all four paired results, the 42 fixed decisions,
limits and classification. Complete exact-report local/optional/hooks/
hosted checks, source-bound final receipt, attributed solo review and
history-preserving merge if eligible. Update work log, learning journal,
roadmap and durable handoff at each checkpoint. Record actual dates and
Codex assistance; human time and personal learning stay unknown unless
Jimmy supplies them. Keep the old scheduler disabled and the rejected
issue-comment endpoint unused; use the PR and repository for status.
