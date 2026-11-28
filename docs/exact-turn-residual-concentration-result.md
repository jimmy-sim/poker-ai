# Exact-turn residual map stopped at its frozen input gate

**Issue #4; PR #122; November 28, 2026 (PST). Classification: inconclusive.**

The [prospective protocol](exact-turn-residual-concentration.md) required full
published 8,340-row turn and river additive best-response vectors for each of
the eight fixed 40m saved policies. The first and only admitted read-only trace
stopped after **40.768 whole seconds** (<900) on a `KeyError` for
`turn_row_contributions_chips`, before any game completed. Its
[failure archive](../results/exact-turn-residual-concentration/failure/manifest.json)
retains the job state, exact traceback, start and failure records, and a
field-presence inventory. The signed-control branch calculated a ranking in
memory before the error, but no complete game or ranking was saved; that
partial computation cannot support the registered concentration classifier.
No policy was changed, trained, scored anew, or independently audited.

The earliest cause is a mismatch between the protocol's published-input
assumption and the retained PR #121 report schema. The four signed final
cases contain both full row vectors, inherited from PR #116. The four
clipped final cases contain turn and river **totals**, but no full row
vectors. The missing key is the first trace exception, not a cascade of
later score or ranking failures. This source/data-contract defect was not
caught by the six focused tests, full local/optional suites or hosted CI:
those checks verified the source and existing code paths, not the presence
of every field in the frozen eight-case report. The [source receipt](../results/exact-turn-residual-concentration/source-checks/manifest.json)
and [fictional proof](../results/exact-turn-residual-concentration/proof/manifest.json)
remain valid records of what they checked; neither establishes that the
real published input has the required candidate vectors.

The frozen protocol says a missing row stops the study. We therefore did
not generate candidate vectors from saved policies, alter PR #121 evidence,
weaken the input gate, rerun the trace, change caps, or report a favorable
subset. The planned top-five shares, signed concentration classification,
paired decision details and final success report are **unavailable**. This
is a reproducibility failure, not evidence for or against the clipped
candidate's poker quality. PR #121's separate four-game **negative**
strength result and all of its acceptance failures remain unchanged.

## Checks and publication

- The isolated source at `ecf08753` passed six focused tests, Ruff,
  formatting and strict mypy. Both complete local base suites passed
  5,907 tests each, with 73 skipped and 150 slow deselected; optional
  Python 3.11 passed 2,601 and optional 3.12 passed 2,599 with two
  skips. Pre/post exact-source guards, pinned all-file hooks, pinned
  OpenSpiel license/runtime guards and all four [hosted source-head CI](https://github.com/jimmy-sim/poker-ai/actions/runs/46174584657)
  jobs passed. Source receipt `41e77812` was GitHub byte verified.
- The fictional two-seat/tie proof passed in 1.076 seconds (<180) and
  was published at `c458169f` before admission. The separate data-only
  forecast admitted `2*197.819+120=515.638<900` in 1.097 seconds
  (<180), published at `84eac4ef` before the one real trace. All receipt
  commits were GitHub byte verified.
- The one trace at clean `84eac4ef` failed in 40.768 seconds with zero
  complete games and no persisted ranking. Its hard 900-second cap and
  strict 1,500,000,000-byte RSS limit remain unchanged; peak RSS was not
  recorded before this failure. The raw traceback and failed input
  inventory are retained; no scientific retry occurred.

An independently preregistered future study would need to specify how
each candidate's full row vector is obtained and checked *before* reading
any new concentration outcome. That would be a new input protocol and
qualification, not a patch to this frozen study. Whether such a study is
the best next poker-strength question must be judged against the retained
negative training and rule-change results; this failure supplies no
decision evidence for selecting a learning change.

To inspect the exact failure without recomputation:

```sh
cat results/exact-turn-residual-concentration/failure/result.json
cat results/exact-turn-residual-concentration/failure/input-field-inventory.json
gzip -cd results/exact-turn-residual-concentration/failure/launch.log.gz | tail -25
```
