# Prospective diagnosis of four saved high-SPR decisions

**Issue #4; 2026-12-02 Pacific.** Publish and GitHub-byte-verify this separate
plan before calculating new diagnostic readouts. [PR #144](https://github.com/jimmy-sim/poker-ai/pull/144)
stopped inconclusive at its failed report gate. [PR #145](pr144-report-recovery-result.md)
independently verified a **data-only inconclusive** report; neither outcome is
reclassified here. This is one read-only analysis, not a new strength experiment.

## Fixed source, scope and question

Why did only two of the four frozen physical inputs meet the unchanged
`0.001`-initial-pot practical paired improvement? Use **all four** known physical
inputs in PR #144's order, both arms, both 40m/80m work checkpoints, and current
and respective average readouts. No retraining, selection, changed threshold,
solver call, policy tuning, new reference data or default promotion.

Pin PR #145 head `da4b00d215f4cedb75ed76996ce8e913407a9f37`, the compressed
saved report SHA-256 `379c35442ea0274c628ae04cbabbe3df039026dded10807e060950ce9d3ddcc3`,
its decompressed JSON SHA-256
`fa860e33bdf50050b0d0ad0be0f2903ccfe11e1e4921e32e16e9145759cc3d75`,
report manifest `2cc5fcec7fb2644e73bdb0fb5fea96d989ba18e8daaa44f5f05ae75f2db57fc9`,
source receipt `5e99921ea4f83a02878eb88beb029056c903dc4c763f4fdef5eb9e7a311e84a0`,
final receipt `bfb329c1b8e99d491cc85ac6ed8e28f8f5dcb1a59a0975ff50671a8479724869`,
own manifest `edc220e93c8809d9be7f203c71bf4bad335b5a4947baa84ea9c596cdcb789544`,
native manifest `427c7310890dfa1697d105856a4f9eceafef2ef13338670f89f4c3fc571979d8`,
and lock `db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c`.
Authenticate complete manifest inventories, member hashes and Git ancestry before
the one analysis run. Preserve every historical source pin and archive byte.

## Prescribed comparisons and node selection

For each input at 80m average, report control and candidate restricted-game
exploitability divided by the four-chip initial pot; **gain = control − candidate**
(positive favors candidate), **relative reduction = gain/control** when control
is positive, and **practical shortfall = 0.001 − gain** (positive misses the
frozen rule). Show the mathematical maximum gain under nonnegative candidate
exploitability, equal to the control score. Label a baseline below `0.001` as
incapable of clearing the rule even if candidate exploitability reached zero.
Separately identify substantial candidate residual using its absolute 80m score
and the frozen `0.01` absolute bound; do not confuse a small gain with a weak
candidate when the baseline is already near zero. Retain all four, including
unfavorable intermediate checkpoints; no case or readout selection.

Report 40m and 80m current and respective average exploitability for both arms,
40→80 changes within each arm/readout, and current-versus-average contrasts at
each checkpoint. These are descriptive deterministic paths, not independent
replicates, causal tests or extrapolated convergence. For every 80m average
case, reproduce full turn and river additive sums and their fractions of total
exploitability, with `|turn + river − scalar| < 1e-9` chips and row negative slack
at most `1e-12` chips. State any zero-total fraction as undefined.

Rank **all** candidate 80m average exact row contributions within each street
by descending additive chips, ties by exact row index. Report the top three
indices and their share of candidate turn/river residual for each input. The
recovered raw report supplies detailed cards/actions/values only for the
preselected **control** 80m average top-three rows per street. Never describe
unavailable candidate top-row details as observed. For a reproducible
representative in each input/street, choose the published control-ranked row
with the largest **candidate** 80m average additive contribution, ties by exact
index; retain all 24 published rows in raw output. Show exact row index, cards,
board, seat, legal actions, both saved 80m average action distributions,
counterfactual and saved-prefix reach, alternative-action values in chips, and
both additive contributions. Report whether that row is among the global
candidate top three. If no candidate top-three row has published detail, state
the missing cards/actions/values rather than infer them.

The opponent in each trace is that arm's saved opponent policy; continuation is
the optimized best reply. Additive contributions locate exploitability under
those assumptions. Local action values are conditional diagnostics, **not**
causal one-action swaps or universal poker advice. The two arms can have
different saved opponents and reply continuations, so node values are not a
matched counterfactual intervention.

## Hypotheses, decision and resource gates

Assess four explanations without fitting to these outcomes: (1) low control
baseline mathematically limits gain; (2) incomplete convergence is suggested
only by 40→80 movement, with two checkpoints insufficient to establish an
asymptote; (3) averaging effects are described by current-versus-average
contrasts, not causally established; (4) information grouping is held fixed
between arms, and aggregate information-row counts/coverage cannot isolate
specific collision effects. Label unresolved causes explicitly and name the
missing evidence needed to distinguish them. No population generalization or
seed confidence interval: paths are deterministic and spots share two known
templates.

Implement one isolated, standard-library report script plus tests for hashes,
four-spot/32-case grid, ranking ties, threshold arithmetic, additive
reconciliation and absent detail. Publish tested source, complete exact-source
Python 3.11/3.12 base and fixed optional local suites, Ruff/format/strict mypy,
all-file hooks, and five hosted CI jobs; publish/byte-verify a qualification
receipt and pass receipt-head CI **before** the one diagnostic calculation.
Existing PR #144/#145 source and results must not change. Keep the script thin
and output raw JSON plus a concise report, work log, journal and roadmap.

One analysis run has a **120-second whole wall cap**, with 10 seconds reserved
for failure saving **inside** the cap, and strict peak RSS
`<1,500,000,000` bytes. This is a pure
JSON pass over one 8.5 MB decompressed report, 32 cases and 24 detailed rows;
the conservative planning allowance is `2 × (30-second parse/analysis allowance
+ 10-second save allowance) = 80 < 120` seconds. This is a prospective bound,
not a measured performance claim. Run once on a clean published source/receipt
head, record PID, command, interpreter, lock, runtime, memory, deadline and log
outside temporary-only storage; never silently restart. A missing/altered pin,
incomplete grid, failed reconciliation, qualification/CI failure, time/memory
failure, or interrupted attempt stops with retained evidence. Do not search for
favorable nodes or rerun unfavorable outcomes. Publish raw analysis before a
final interpretive report; for evidence/documentation-only final changes use
manifest/diff/link checks and required hosted CI. A source change requires full
requalification.

**Direction review:** The poker weakness is uncertain high-SPR transfer despite
four directional gains. This read-only milestone decides whether the misses are
explained by the baseline floor or leave substantial candidate residual worth a
future bounded training/representation question. It is more useful than another
validation-speed investigation. If archived node detail cannot distinguish
convergence, averaging or grouping causes, stop with that uncertainty and a
specific next protocol recommendation; do not begin it here.
