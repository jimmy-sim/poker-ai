# PR #153: coherent cubic averaging on known high-SPR templates

**Outcome: inconclusive, with a required report gate incomplete.** The sole
matched-work own comparison and independent scalar audit completed. The fixed
decision report did not run because its qualified reader requires a path that
the authenticated own archive does not contain. No default was promoted.

The [prospective protocol](high-spr-cubic-average-transfer.md) fixed four
score-free selected physical inputs drawn from two **known public templates**,
DCFR gamma-two control and coherent gamma-three candidate, deterministic
seed-zero paths, matched 40m/80m charged work, and the 80m average acceptance
rule. The [frozen cohort](../results/high-spr-cubic-average-transfer/selection/manifest.json),
[one-time own archive](../results/high-spr-cubic-average-transfer/own/manifest.json)
and [32-scalar comparison-only audit](../results/high-spr-cubic-average-transfer/native/manifest.json)
preserve every path and policy. The pinned OpenSpiel 2.0.2 audit's maximum
own-versus-reference difference was `3.3306690738754696e-15` chips, below
`1e-9`; reference strategies were never training inputs.

## Published 80m average scores

All scores and differences are fractions of each game's initial pot. A
negative candidate-minus-control difference favors the candidate.

| Known-template physical input | Control | Candidate | Candidate minus control | Relative gain | Frozen gain-size pass |
| --- | ---: | ---: | ---: | ---: | --- |
| dry/OOP A | 0.000055104325 | 0.000003269758 | −0.000051834567 | 94.066% | Yes |
| wet/IP A | 0.000021146896 | 0.000017330522 | −0.000003816373 | 18.047% | No |
| dry/OOP B | 0.000138141207 | 0.000040460980 | −0.000097680227 | 70.710% | Yes |
| wet/IP B | 0.000025138152 | 0.000002312186 | −0.000022825966 | 90.802% | No |

All four directions favor gamma-three; only the two dry pairs reach the fixed
`0.00005`-pot absolute gain and `10%` relative-gain rule. The prospective
positive rule requires at least three qualifying pairs including a wet case.
There is no material regression, so the own-only scientific classification is
**inconclusive**, not negative or positive. Every candidate score is below the
fixed `0.01`-pot absolute ceiling; whole coverage is 1.0 and recall violations
are zero. The historical `0.001`-pot gain rule is met by zero pairs. The
matched 40m/80m snapshots remain in the same archive; no rerun or spot/seed
selection occurred after the outcome.

The whole own launcher took 362.834/7200 seconds and peak worker RSS was
468,402,176 bytes, below 1.5 billion. The independent audit took
141.631/900 seconds and peak RSS was 678,281,216 bytes. The conservative
own admission was `3434.3251491215287<7200` seconds. These are observed
and forecast resource figures, not independent strength replications.

## Report gate and limits

All five [audit-head hosted checks](https://github.com/jimmy-sim/poker-ai/actions/runs/47331799994)
passed at exact audit commit `dd584e16`. Before the fixed decision report,
the unchanged archive guard authenticated all 108 own and 12 native members.
The qualified report source then requires `own/started.json`, but the own
archive lists `own/raw/started.json` only. A tentative relative file link
failed the exact inventory guard and was removed. The [retained preflight](../results/high-spr-cubic-average-transfer/report-preflight/manifest.json)
records both paths, the authenticated bytes and the focused failed check.
The original archive, manifest, policies, scores and source fingerprint are
unchanged. **No fixed decision/accounting report or final exact-report
qualification was run.** PR #153 remains draft and incompletely qualified;
this defect cannot be treated as a passed gate.

The four cases are dependent physical variants of previously inspected
templates and the trainer is deterministic at the recorded seed. They provide
neither independent seed uncertainty nor unseen-template, full-game, or
playable-agent evidence. The missing report means selected cards, actions,
probabilities, reach and additive turn/river contributions have **not** been
verified for this PR. Local action values from any later trace would assume a
fixed saved opponent and optimized best-reply continuation, and would not be
universal poker advice or causal action-swap gains.

To inspect a saved final average policy and its exact score without rerunning
training, from the repository root use:

```sh
python3 -m json.tool results/high-spr-cubic-average-transfer/own/raw/study/path00/summary.json | less
gzip -dc results/high-spr-cubic-average-transfer/own/raw/study/path00/80000000-average.json.gz | python3 -m json.tool | less
```

Paths `00/01`, `02/03`, `04/05`, and `06/07` are the matched control/candidate
pairs for dry A, wet A, dry B and wet B, respectively. These raw policy arrays
are authenticated snapshots; the blocked fixed report has not mapped them to
verified representative card decisions.
