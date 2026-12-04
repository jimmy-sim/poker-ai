# Prospective coherent cubic DCFR average on new physical high-SPR inputs

**Issue #4; December 4, 2026 Pacific.** Publish and GitHub-byte-verify this
plan and its [machine contract](../configs/high-spr-cubic-average-transfer.json)
before drawing a board, constructing a new game, profiling, training, scoring,
or calling a reference. No outcome for this study exists at registration. This
is a separate question from PR #149's negative linear (`gamma=1`) average and
PR #151's negative cross-street splice. Their policies, thresholds, reports
and failures remain unchanged. PR #152's [read-only diagnosis](known-high-spr-splice-turn-loss-result.md)
locates the splice's dry loss but supplies no causal policy fix.

## Question, definition of done, and scope

At matched 80m charged node visits, does a **complete, coherent**
DCFR(1.5, 0, **3**) average improve exact restricted-game exploitability
versus fresh DCFR(1.5, 0, **2**) controls on four score-free physical inputs?
All four use the two previously inspected high-stack-to-pot-ratio (SPR) public
templates, dry/out-of-position and wet/in-position. SPR is remaining stack
divided by the pot. The input cards and range weights are newly selected;
the templates and algorithm family are known development material. These
cases are dependent, deterministic, and **not unseen-template validation**,
independent seed replicates, full-game strength, or a default-promotion test.

The prior gamma-one average retained more early strategy mass and worsened
both inspected whole policies, especially broad river loss. A cubic weight
gives later *whole-policy* iterations more mass without copying decisions
across different saved continuations. This is one direction chosen from
prior evidence, **not a gamma search**. Its dry turn behavior could worsen;
the complete policy and frozen paired metric decide. The [DCFR paper](https://mlanthology.org/aaai/2019/brown2019aaai-solving/)
defines the weighted-average family but does not establish that `gamma=3`
will help these games.

Done requires prospective publication, isolated source and tests, complete
exact-source local/optional/hosted qualification, receipt publication, one
score-free input freeze, fictional proof, fixed profile, separate conservative
admission, one admitted matched-work own study, own publication before a
comparison-only reference audit, fixed decision report, final exact-report
local/optional/hosted checks, and attributed review. A failed required gate
stops **this** study inconclusive before accepted strength classification;
retain all complete/partial/failing records. A complete study is classified
by the exact rule below and is never rerun for a favorable result.

## Frozen source and one-time selection

The [contract](../configs/high-spr-cubic-average-transfer.json) pins its
parent commit, `uv.lock`, the historical DCFR kernel and common full trainer,
the previous 99-file exclusion contract and **four** PR #144 frozen input
files, for a 103-file union. Before selection, authenticate every file and
construct `(sorted three flop ranks, turn rank)` signatures. An absent,
changed, malformed, or duplicate inventory member stops selection. Add each
newly drawn board signature immediately to the within-study exclusion set.
Neither the PR #144 report failure nor PR #145 recovery is changed.

Use one `Generator(PCG64(20261704))` stream in `high_dry_oop_a`,
`high_wet_ip_a`, `high_dry_oop_b`, `high_wet_ip_b` order. In each stratum draw
ordered four-card turn boards without replacement until the **first** has
four distinct ranks, a signature outside the pinned/within-study exclusions,
and the frozen texture. Dry: three flop suits and every flop-rank pair at
least three ranks apart. Wet: exactly two flop suits and flop-rank span at
most four. Limit 10,000 draws per stratum; retain all draws and rejection
reasons. Exhaustion stops, without seed or case replacement. For that first
board draw exactly eight distinct remaining cards in one RNG call, group
them into two private combos per seat, then draw four integer range weights
in `{1,2,3}`. Copy only the pinned public template, replacing board, ranges,
name and `max_tree_nodes=200,000`. Save the raw candidate before construction.
Require at most 200,000 nodes, positive river rows, identical exact tree,
chance, legal-action and payoff arrays in both arms, exact turn/river
information and zero perfect-recall violations. A structural, correctness,
memory or time failure on the first candidate stops; do not redraw.
Selection cannot inspect policy, best response, exploitability or reference
scores. The one-time selection has a 900-second whole cap, 120 seconds of
failure saving **inside** it, and strict per-worker RSS `<1.5bn` bytes.

## Arms, work, measurements and fixed classification

Run **eight fresh full-expected paths**: gamma-two control and gamma-three
candidate on each frozen input. Worker 0 handles four controls and worker 1
four candidates, each in stratum order. Both have exact uniform `t=1`
initialization, alternating complete target-0 then target-1 passes,
identical signed regret matching, `t^1.5/(1+t^1.5)` positive and `1/2`
negative regret discounts, unweighted regret and average increments,
chance-own-reach averaging, representation, action abstraction, payoffs,
fallback and capture. Only the **once-per-complete-iteration** pre-addition
legal strategy-mass decay changes: control `(t/(t+1))^2`, candidate
`(t/(t+1))^3` for `t>=2`. The diagnostic post-warm mass obeys the same
decay. Preserve the historical source files; implement an isolated adapter.
The candidate must have exactly the same current-policy/regret path as the
control on a fictional proof, and identical charged work on real paired
paths. Training consumes no random draw: `PCG64(0)` is metadata, **not seed
replication**. No warm start, changed target order, favorable checkpoint or
other candidate is allowed.

Capture current and average policies at the **first complete** 40m and 80m
charged-work crossings, keeping actual work and overshoot. The **primary**
metric is each 80m average exact restricted-game NashConv/2 in chips divided
by its loaded four-chip initial pot. Lower means less best-response gain.
Report all 32 arm/work/current-or-average scalar cases, four paired
candidate-minus-control 80m average differences, absolute/relative gains,
median/range/worst pair, 40m-to-80m change, turn and river additive loss,
whole and post-initial-river average-reach coverage, recall violations,
information rows, policy bytes, nodes, work, wall time and peak RSS. Four
cases share two templates and deterministic training; their spread is **not**
an independent-sample confidence interval.

A complete result is **positive for this known-template cohort only** if
each candidate 80m average is `<=0.01` initial pots, whole coverage `>=0.95`
and recall violations zero; at least **three of four** pairs improve by
`>=0.00005` pots **and** `>=10%` of their control score, including at least
one dry and one wet; and the fourth regresses by no more than `0.00005`
pots. It is **negative** if any candidate absolute/coverage/recall condition
fails or any 80m pair regresses by **more than** `0.00005` pots. Any other
complete outcome is **inconclusive**. Report the older PR #141/#144
`0.001`-pot practical-size rule as a separate historical comparison; this
new criterion neither changes nor retroactively accepts those studies.
No result promotes a default.

For each **control 80m average**, rank the top three exact turn and top
three exact river rows by additive contribution, ties by row index. Inspect
those same 24 identities in both arms, at both work crossings and both
readouts, retaining unfavorable and zero-reach observations. Report cards,
board, acting seat, pot, concrete legal actions, saved probabilities,
counterfactual and saved-prefix reach, conditional action values and
additive chips. Reconcile full-row and street sums with each whole scalar
to **strictly `<1e-9` chips**; numerical negative-row slack cannot exceed
`1e-12` chips. Each local value assumes that snapshot's own fixed opponent
and an optimized best-response continuation. It is neither a causal
one-action swap nor universal poker advice.

## Compute admission, independent audit and stopping

The previous eight-path high-SPR 80m design's 24-path profile yielded
`T=1150.454906626434` seconds and a conservative
`2×(T+600)=3500.909813252868<7200` bound on **different** physical
inputs. This is context, **not admission**. After the fictional proof,
profile all eight new paths exactly **three times each** to their first
complete 5m work crossing, including construction/capture/own scoring/replay,
under one 900-second whole cap. Preserve every repeat and partial. For each
path use the maximum of its three `whole_path_seconds × 80m /
actual_profile_work` extrapolations; sum four maxima per fixed worker; `T`
is the larger worker sum. Publish a **separate data-only admission** requiring
all guards and strict `2×(T+600)<7200`; equality, missing work or an exceeded
resource bound rejects. Then and only then run the one fixed eight-path
study under a 7,200-second whole cap, 120 seconds of failure saving inside
that cap, and strict per-worker peak RSS `<1,500,000,000` bytes. The same
strict memory cap applies to the 180-second fictional proof and 900-second
profile. Do not reduce work or extend caps after an unfavorable forecast.

Publish and GitHub-byte-verify **all own** complete/partial policies, scores
and failures, then pass their hosted head **before** any reference call. The
prior 48-case OpenSpiel 2.0.2 clock was 383.04340299998876 seconds; the
fixed 32-case planning bound is
`2×ceil_millis(383.04340299998876×32/48)+120=630.726<900` seconds.
Recompute/publish a separate data-only reference admission after own
publication. Independently audit **all 32** saved scalar cases with pinned
OpenSpiel **2.0.2**, installed Apache-2.0 license SHA-256
`cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`,
strict `<1e-9`-chip error, a 900-second whole cap, strict RSS `<1.5bn`,
and 120 seconds in-cap failure saving. Reference outputs are
**comparison-only**, never selection, training or policy inputs.

After publishing/verifying audit, make one fixed decision report under
3,600 whole seconds/strict RSS `<1.5bn`, preserving all cases, paired
contrasts, resource evidence and limitations. Complete full exact-report
local base and optional Python 3.11/3.12 suites, Ruff, format, strict mypy,
all-file hooks and all five hosted jobs, then publish a final receipt and
pass its hosted head. Before selection, the tested isolated source must pass
the same complete exact-source checks with pre/post interpreter/package,
lock, import, historical-source and installed-license guards, and a
GitHub-byte-verified source receipt/hosted head. Qualify a fictional
two-arm mathematical proof first, publish its evidence and pass hosted
CI. Preserve every failure and software correction; a correction requires
retained failure evidence and full applicable requalification. A scientific
gate failure ends this study, without a favorable retry or disguised seed
search. Keep the existing PR and documentation workflow; no scheduler,
paid compute, new dependency, external competition or default promotion.

**Direction review:** The weakness is remaining high-SPR turn/river
best-response gain under otherwise strong DCFR averages. Recent evidence
shows gamma-one worsened whole policies and a cross-street splice failed
because continuation context matters. This fixed test decides whether
later-weighted *coherent* averages improve real saved decisions on new
physical inputs while keeping work and all other updates matched. It is
more useful than another ranking of already inspected rows. A failed source
or compute gate, a material regression, or diffuse new-input weakness
would change direction; the failed study would be retained, not tuned.
