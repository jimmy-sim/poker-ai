# Fixed late-window readout stopped at its memory gate

**Issue #4; November 28, 2026 (PST). Result: inconclusive.** The one
[prospectively registered readout](known-turn-late-window-readout.md) did
not produce a complete poker-strength comparison. The immutable
control and candidate definition, games, 10m/40m work crossings,
thresholds and resource caps were not changed. The earlier unfavorable
signed suffix result on a different sampled game remains relevant prior
evidence, but it cannot substitute for this missing four-game result.

The isolated source at `38960d70` passed base Python 3.11/3.12,
optional Python 3.11/3.12, hooks and all four
[source-head hosted checks](https://github.com/jimmy-sim/poker-ai/actions/runs/46186991385).
The [source receipt](../results/known-turn-late-window-readout/source-checks/manifest.json),
[fictional proof](../results/known-turn-late-window-readout/proof/manifest.json)
and [own admission](../results/known-turn-late-window-readout/admission/manifest.json)
were published and GitHub byte verified in order. Proof took 0.917
whole seconds under 180, using no real mass. The separate data-only
admission took 0.950 whole seconds under 180 and accepted the frozen
`2*197.819+120=515.638<900`-second forecast.

The first and only admitted own run began at clean head `5029ee3c`
and stopped after **101.611 whole-process seconds** with
`MemoryError: strict late-window RSS cap reached`. Its program elapsed
time was 98.610 seconds. A process sample while it ran showed
**1,570,496 KiB = 1,608,187,904 bytes RSS**, already above the strict
**1,500,000,000-byte** cap. The exact peak was not saved; the sample
is a lower bound. The run remained below its 900-second time cap.
The [failure archive](../results/known-turn-late-window-readout/failure/manifest.json)
retains the job state, traceback, process observation, start record and
partial `path00/policy.json.gz` bytes.

The source preflight retained all four scoring contexts and suffix
arrays together before scoring. That retention is a plausible cause
of the memory overage, but no separate attribution profile was run.
The code checked RSS after writing the first candidate policy, so the
memory limit had already been exceeded before its error was saved.
Four suffix policies were constructed in memory and the first was
scored in memory, but **zero game records, candidate scores or paired
exploitability values were durably saved**. The partial path00 policy
is retained as failed-run evidence, not treated as an eligible result
or selected for favorable decisions. No candidate probabilities or
score were inspected to guide a change.

Because the required resource gate failed, this experiment ends here.
There is no positive or negative poker-strength inference, no paired
seed or case summary, no 42-row decision report, no reference audit and
no default promotion. PR #121's negative clipped-transfer finding and
PR #122's inconclusive missing-vector diagnosis remain unchanged.
Previously inspected dry/wet games remain **known development games**;
even a complete result would not establish unseen transfer or
full-game play.

A distinct prospective follow-up may test a streaming two-pass reader
that verifies all frozen inputs before scoring while releasing each
context. It would need a new question, fixed memory and time forecasts,
controls, gates and source qualification before any new real outcome.
It cannot relabel this memory failure as a passed PR #123 run, extend
this cap or silently retry the same scientific stage. The next
research decision should remain about poker quality once the concrete
memory blocker is addressed.
