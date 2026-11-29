# Test a whole-average fallback only where late strategy mass is absent

**Issue #4; November 28, 2026 (Pacific). Prospective saved-policy
strength protocol.** Publish this document and its
[machine contract](../configs/known-turn-zero-mass-anchor.json) on a
focused branch and PR, then GitHub byte verify them **before** any new
policy construction, score or decision inspection. This is a distinct
intervention following [PR #124's resource-only result](known-turn-streaming-preflight-result.md).
PR #123's failed 1.5-billion-byte gate and inconclusive strength result
remain unchanged. PR #124 saved four unscored policies; it did not
evaluate them. No new candidate outcome exists at this registration.

## Question and rationale

The [earlier averaging-history study](averaging-history.md#late-support-needs-its-own-interpretation)
proposed changing only the zero-window-mass fallback before blaming
missing updates for weakness. The unchanged signed exact-turn learner
was stronger than its q8 counterpart in several matched-work known
games, yet remained above its absolute exploitability target. PR #118's
50:50 q8/exact mixture and PR #121's clipped-regret candidate failed
their frozen gates. PR #124 showed positive 10m-to-40m strategy mass
covered only 0.887759 and 0.891652 of uniform reach overall on dry A
and wet B. That construction diagnostic does not establish that the
fallback hurts play. **Question:** does replacing only exactly
zero-late-mass legal rows with the corresponding 40m whole-average
probabilities improve this fixed saved policy at matched work?

## Fixed cases, controls and candidate

Use **all four** already trained, scored and inspected PR #116 medium
out-of-position collision games in this order: dry A, wet A, dry B,
wet B; source path indices `01,03,05,07`. There is no new screen,
exclusion, spot search or outcome-based subset. These are dependent,
**known development games**, not unseen transfer. The original paths
used deterministic PCG64(0); seed 0 identifies fixed saved bytes and
does not constitute replication. No training runs. Both arms share
the same exact acting-turn/river representation, game/ranges/action
abstraction, chance/payoff, 36-chip initial pot and 40,205,562 actual
charged visits at the 40m crossing.

- **Control A:** all four published PR #124 unanchored
  `normalize(M40-M10)` policies, whose exactly zero late-mass rows use
  the original uniform legal fallback. Score all four once in this new
  protocol as the direct intervention control; do not relabel the
  resulting scores as a completion or retry of PR #123.
- **Control B:** the pinned PR #116 signed exact-turn 40m whole linear
  average, with its previously published exact score and policy
  receipt. It represents the same immutable training work.
- **Candidate:** copy Control A's probabilities **bit for bit** on every
  row with positive legal late strategy mass. At exactly zero late
  mass, copy Control B's legal probabilities **bit for bit**. Determine
  the zero mask only from the pinned `M40-M10` mass receipts and require
  nonnegative finite legal mass. No epsilon, support threshold,
  blending coefficient, new cutoff, clipping, selected action, new
  learning path or changed legal menu is allowed.

The [machine contract](../configs/known-turn-zero-mass-anchor.json)
pins all four PR #124 policy file/semantic hashes, PR #116 whole
control hashes and scores, source path identities, parent manifests,
PR #123 failure, prior timing records, lockfile and historical
averaging note. Preserve every old protocol, result and source pin.
Implement only new isolated modules/adapters and tests.

## Outcomes and prospective classification

The primary lower-is-better metric is exact restricted-game
NashConv/2 in chips divided by the fixed 36-chip initial pot. NashConv/2
is half the sum of both seats' best-response gains against the saved
policy. Save all eight new Control A/candidate scores and four pinned
Control B scores; report both sets of paired candidate-minus-control
differences, each case, deterministic range, median and worst. The four
cases and one deterministic path per case do **not** justify a seed
confidence interval or an independence claim. Report turn and river
additive gain totals, all 42 previously selected PR #119 decision rows
for both newly scored policies and the pinned whole control, legal
actions, saved probabilities, reach, alternative-action values and
opponent/continuation assumptions. A row gain is additive accounting
against a policy-specific best reply, not a causal action edit or
universal poker advice. Also report policy hashes, zero-row fraction,
late-mass and candidate fallback coverage overall/river, recall,
runtime, peak child RSS, hardware, source revision/dirty state and lock.

Classify a **positive fallback intervention** only if every candidate
is `<=0.01` initial pots and the worst is `<=0.025`; legal candidate
policy coverage is `>=0.95`, recall violations are zero, and both
independent scalar audits pass strict `<1e-9` chips. For **each**
control separately, at least three of four paired changes must be
`<=-0.001` pots including a dry and wet game, with the remaining change
`<=+0.001`. An absolute/coverage/recall failure or any paired
regression `>+0.001` is a **negative** strength result. Other complete
outcomes are **inconclusive**. A reference mismatch or missing required
qualification invalidates scoring and stops **inconclusive**, not a
poker regression. Report all measured contrasts even if a gate fails;
never select a favorable control or subset. This rule does not amend
or retroactively pass PR #123's separate positive-late-mass coverage
criterion, which PR #124's construction diagnostics fall below for
two cases. No default promotion follows even from a positive result.

## Ordered gates and caps

1. Publish and GitHub byte verify this prospective protocol and
   contract before any new candidate construction, score or decision
   inspection. Qualify isolated source with focused fictional mask,
   receipt, legal normalization, positive-row identity and zero-row
   control identity tests; Ruff, format, strict mypy, complete base
   Python 3.11/3.12 local fast suites, pinned optional validation on
   both runtimes, all-file hooks, historical source guards and all
   hosted 3.11 shards/aggregate plus 3.12. Publish/verify its exact
   source receipt. Retain any qualification failure.
2. Pass a **fictional-only proof under 180 whole seconds**: four toy
   row masks, exact copy identities, zero-mass fallback, legal
   normalization, serial child ownership and no reference influence.
   Publish/verify before real scoring. A separate **data-only profile
   under 180 seconds** may read only the already published PR #118 and
   PR #124 timing/resource receipts; it must not score or construct a
   new candidate. Publish/verify it before admission.
3. A separate **own admission under 180 seconds** checks every frozen
   input digest and the conservative planning bound. Round PR #118's
   published 99.003772875-second four-policy own launcher **up** to
   99.004, and PR #124's maximum 23.727150625-second construction
   child **up** to 23.728. Allow two full four-policy scoring clocks,
   four construction clocks and 120 seconds reserve **inside** the
   unchanged 900-second whole cap:
   `2*99.004+4*23.728+120=412.920<900`. This is a forecast, not a
   measured speed guarantee. Rejecting it stops the study.
4. If admitted, one parent runs exactly four fresh child processes in
   fixed order, each reading one game's published paths and scoring
   both fixed new policies once. Children never overlap or retry. The
   hard **whole launcher cap is 900 seconds**, internal stop 780 with
   120 reserved to retain failure, and strict **peak RSS per child is
   below 1,500,000,000 bytes**. Check memory after construction and
   each score. Save complete/partial policies, own scores, per-street
   accounting, paths, logs and failures. Publish and GitHub byte
   verify every own result **before** any reference call. No score
   from PR #124's resource run may be invented.
5. Only after own publication, a separate **comparison-only audit
   admission under 180 seconds** checks the published PR #118 native
   launcher clock 103.161513792 seconds rounded **up** to 103.162.
   Two four-policy audits plus 120 inside-cap reserve give
   `2*103.162+120=326.324<900`. The one fixed OpenSpiel 2.0.2 audit
   is capped at 900 whole seconds and strict 1.5-billion-byte worker
   RSS. Pin its installed Apache-2.0 license SHA-256 from the contract;
   use reference outputs only to verify own scores, never to construct
   policies or choose a result. Strict scalar error `<1e-9` chips.
   Publish the complete/partial audit before the fixed report.
6. Run one fixed report under 900 seconds from published own and audit
   bytes, reconcile turn/river accounting and all 42 fixed rows, then
   complete final source-bound local, optional, hooks and hosted checks,
   attributed solo review and history-preserving merge if eligible.

Any required gate failure stops **this** experiment with retained
failure and partial results. Do not extend caps, change thresholds,
retry an unfavorable scientific outcome, retune the fallback, inspect
new candidate decisions before registration, or start a different
candidate in this protocol. Software defects require retained failure
evidence and full requalification. This bounded known-game study makes
no unseen-board, full-game or default-strength claim.
