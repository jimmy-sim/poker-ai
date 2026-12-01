# DCFR mass-accounting diagnostic: numerical feasibility only

**Issue #4; November 30, 2026 (Pacific).** The [prospective protocol](dcfr-mass-accounting-diagnostic.md) and [machine contract](../configs/dcfr-mass-accounting-diagnostic.json) were published at `4ddf9a48` before this diagnostic. The one [own run](../results/dcfr-mass-accounting-diagnostic/own/manifest.json) was published at `be07b169` before this interpretation. [PR #138](dcfr-80m-known-template-survey-result.md) remains stopped and **inconclusive before poker-strength classification**; this result does not repair or replay it.

## Question and fixed outcome

Can independently evaluated cumulative DCFR average-strategy mass satisfy the historical absolute recurrence guard while leaving normalized probabilities within the fixed strict `1e-12` distance? **Yes on the one preregistered saved path and synthetic fixture.** The protocol classifies this as **positive numerical feasibility only**, with no poker-policy training, exploitability score, reference call, or default promotion.

| Fixed archived path, iteration 6,669 | Historical saved control | Independent projected mass |
| --- | ---: | ---: |
| Legal entries | 752 | 752 |
| Entries above unchanged absolute `1e-12` guard | 5 | 0 |
| Largest absolute recurrence residual | `2.2737367544323206e-12` | `3.308722450212111e-24` |

The largest absolute normalized action-probability difference between saved and projected mass was `4.071279577409433e-25`, below the prospectively strict `1e-12` gate. The five historical violations and their maximum exactly reproduce the previously inspected [PR #138 failure](../results/dcfr-80m-known-template-survey/own-failure/manifest.json); the diagnostic did not choose another path. The archived input was the fixed `study/path01` warm, 40m cumulative and post-warm mass only. Its SHA-256, historical kernel/capture hashes, source fingerprint and per-member evidence are pinned in the protocol and [raw result](../results/dcfr-mass-accounting-diagnostic/own/result.json).

For the saved and projected cumulative masses, the nonfinite-entry count was **0**, negative-entry count **0**, nonpositive-row-total count **0**, and missing or mismatched-row count **0**: each would have raised before the complete result was written. All three fixed archive members were present. These counts are inferred from the fail-closed checks rather than serialized as separate counters; warm and post-warm component negativity and finite row totals were not serialized as independent readouts. That limits what this feasibility check establishes about a future trainer.

The synthetic fixture used two rows, two legal actions, fixed deterministic increments and 7,000 iterations with no RNG draws. The projection passed the same guard at every fixed checkpoint:

| Iteration | Historical residual maximum | Historical entries above guard | Projected residual maximum | Largest normalized probability difference | Projection versus 50-digit decimal maximum |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 0 | 0 | 0 | 0 | `1.2335811384723961e-17` |
| 100 | `7.105427357601002e-15` | 0 | 0 | `2.220446049250313e-16` | `4.477895904830648e-15` |
| 1,000 | `1.5631940186722204e-13` | 0 | 0 | `3.3306690738754696e-16` | `1.3625158184615067e-13` |
| 6,669 | `3.865352482534945e-12` | 2 | 0 | `8.881784197001252e-16` | `4.743280672004642e-12` |
| 7,000 | `2.6147972675971687e-12` | 2 | 0 | `4.996003610813204e-16` | `3.249747031815675e-12` |

All projected-versus-decimal deviations were below the fixed inclusive `1e-9` mass-unit gate. The synthetic control's later absolute drift shows why a mathematically equivalent running float64 accumulation can fail an **absolute** check on a large mass. The projection uses the saved float64 warm and post-warm components and one final rounding; its small decimal-reference deviation is not zero. This supports a numerical-accounting explanation, but does not prove the exact cause of every historical rounding step or validate a modified trainer.

## Source, resource and publication checks

- Isolated tested source `2db5c5c4` left the historical learner, capture, guard, tolerance and source pins unchanged. Four focused tests passed. The single complete guarded local operator passed base Python 3.11 and 3.12 `make check` (919.596 and 894.689 seconds), optional Python 3.11 and 3.12 suites (532.347 and 466.352 seconds), and all-file hooks. Its [22-member source receipt](../results/dcfr-mass-accounting-diagnostic/source-checks/manifest.json) retains full logs, pre/post runtime and import guards, and the corrected first focused lint failure.
- Protocol, source, source-receipt and separate [admission](../results/dcfr-mass-accounting-diagnostic/admission/manifest.json) hosted CI each passed all four exact-head jobs. The data-only forecast was the prospectively fixed `2×(5+30)=70<120` whole seconds; it did not open the saved masses.
- One read-only diagnostic child exited normally. Its external whole time was `0.446988709` seconds under the 120-second cap; internal measured computation was `0.031372666` seconds, and peak RSS was `24,133,632` bytes below strict `1,500,000,000`. The ten own-archive member hashes, committed archive gates and all 13 own-commit GitHub blobs matched. Full job PIDs, command, environment, deadlines and logs are in that archive. There was no retry.
- The separately published [own-head CI](https://github.com/jimmy-sim/poker-ai/actions/runs/46596155388) passed all four jobs on `be07b169`; its full log and metadata are retained in `results/runs/dcfr-mass-accounting-diagnostic-own-20261130/` in this checkout. This hosted check is distinct from the earlier local qualification.

## Scope and next decision

The **poker weakness** is still unknown DCFR quality beyond the four dependent known medium OOP games. The **new evidence** is that independent mass accounting satisfies the original guard on the one already inspected failed path and fixed fixture without materially changing their normalized averages. The **decision enabled** is whether to preregister an isolated trainer-accounting implementation and a bounded new cross-template poker-strength test. That is the most useful next step within existing permissions only if it preserves the exact mathematical update, source pins, full qualification, matched work and scientific gates; more general validation-speed work has no measured need here. A failure to preserve policy probabilities or the original guard in that separate implementation, or an unfavorable later paired exploitability result, would change direction. **No such implementation or strength experiment starts in this PR.** The saved input was already inspected, so this is not unseen transfer.

Inspect the fixed evidence without rerunning its one-time outcome:

```sh
jq '{status, archived, synthetic, whole_seconds, peak_rss_bytes}' results/dcfr-mass-accounting-diagnostic/own/result.json
cat results/dcfr-mass-accounting-diagnostic/own/exit.json
```

There are no newly trained river decisions to inspect. PR #138's partial policies remain failure evidence and must not be treated as completed paired strategies.

## Three review questions

1. **Why can a tiny relative rounding error fail this guard?** It compares absolute mass residuals with `1e-12`, even when a cumulative mass is around 1,112.
2. **Does a passing projection prove better poker play?** No. It only tests arithmetic feasibility on one saved path and a fixed synthetic trace; no exploitability was computed here.
3. **Can PR #138 now be called positive?** No. Its own run stopped before complete paired outcomes and remains inconclusive under its frozen protocol.

Codex assisted. No human time, personal learning or independent human review is implied.
