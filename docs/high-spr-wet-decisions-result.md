# Known high-SPR wet decision trace: archive gate failed

**December 7, 2026 Pacific.** [Issue #176](https://github.com/jimmy-sim/poker-ai/issues/176), [PR #177](https://github.com/jimmy-sim/poker-ai/pull/177), and the [prospective protocol](high-spr-wet-decisions.md) fix a read-only diagnosis of two previously inspected wet/IP games. **Classification: inconclusive at the required archive gate.** PR #175 remains return-negative and unaudited; this question cannot repair it.

## What ran

The isolated source at `baa574552d0349f26b54cb93b32c7473a9903083` passed complete exact-source Python 3.11/3.12 base suites (6,118 passed, 73 skipped, 150 deselected each), the fixed optional suites (3.11: 2,601 passed; 3.12: 2,599 passed, 2 skipped), pinned hooks, and five-job [source](https://github.com/jimmy-sim/poker-ai/actions/runs/47773543910) and [receipt](https://github.com/jimmy-sim/poker-ai/actions/runs/47776983585) CI. The [source receipt](../results/high-spr-wet-decisions/source-checks/manifest.json) retains the first failed strict-mypy qualification and the corrected full pass. Its source fingerprint is `813e2af2cbd1880ab29652d172c0175220b278e76ad063381aa7ef022c6bf42c`.

The single fictional [proof](../results/high-spr-wet-decisions/proof/manifest.json) passed without a real policy. The one score-blind four-checkpoint [profile](../results/high-spr-wet-decisions/profile/manifest.json) took 51.854 seconds launcher wall; maximum child load was 8.914219 seconds, child RSS 177,766,400 bytes and parent RSS 59,260,928 bytes. The separate [admission](../results/high-spr-wet-decisions/admission/manifest.json) accepted a conservative **551.313752-second bound below 900 seconds**. Each checkpoint was published and GitHub-byte-verified before the next.

The one admitted own calculation took 47.373 seconds launcher wall, 44.005 seconds internal. Peak child RSS was 236,322,816 bytes and parent RSS was 118,292,480 bytes. Its internal root, forward/backward, terminal-mass and all-row/street reconciliation checks passed across all six fixed cells. The [original own files](../results/high-spr-wet-decisions/own/manifest.json) are retained unchanged. They contain every decision row, including zeros and unfavorable contributions, but `path00.json` and `path01.json` are **uncompressed**. The frozen protocol explicitly requires *compressed authenticated raw output*. The [failure record](../results/high-spr-wet-decisions/archive-failure/result.json) pins both original SHA-256 values and the failed condition. The archive's generated `own_published` status does not satisfy that condition. No separate arithmetic audit, reference comparison, retraining or solver run followed. These are **unaudited partial own outputs**, not a completed decision diagnosis.

| Known game | Opponent | Own DCFR−signed chips | Own turn chips | Own river chips |
| --- | --- | ---: | ---: | ---: |
| high_wet_ip_a | passive | +7.119827371 | +3.081751690 | +4.038075681 |
| high_wet_ip_a | pressure | −0.962643229 | −0.962386476 | −0.000256753 |
| high_wet_ip_a | uniform | −1.400763628 | −1.478831397 | +0.078067768 |
| high_wet_ip_b | passive | +20.602209052 | +10.463202574 | +10.139006477 |
| high_wet_ip_b | pressure | +0.000337913 | +0.000272586 | +0.000065327 |
| high_wet_ip_b | uniform | −0.816761166 | −0.885409092 | +0.068647926 |

The saved own output suggests turn decisions account for most of the three negative cells under DCFR reach and signed continuation. Because the required raw archive format failed, **do not treat that suggestion or its ranked node rows as a verified diagnostic conclusion**. The cases were selected after seeing PR #175's outcomes, so they are dependent known examples even if a later archive recovery validates their arithmetic. Local conditional action values assume the same fixed opponent and signed continuation; they are not action-swap gains or general poker advice.

## Direction review and next decision

The weakness remains poorer fixed-opponent return in three wet/IP cells despite lower restricted-game exploitability. The new evidence is a bounded own trace plus a concrete output-format defect, not an independently audited explanation. A decision about strategy changes therefore remains premature. The smallest distinct next step would be a **new prospective data-only recovery** that authenticates the exact saved raw files, compresses copies without changing their bytes or metrics, and independently checks the published row arithmetic; it must leave PR #177 inconclusive and must not reload policies, retrain, tune, run a solver or reclassify PR #175. If the saved files cannot be authenticated or reconciled, stop that recovery. No default or installed practice change is justified.

## Review questions

1. **Why stop after the own calculation?** Its generated raw files violate the protocol's compressed-archive requirement, a required gate before audit.
2. **Are the displayed turn values a strategy result?** They are unaudited own attribution on two known dependent games, conditional on the fixed opponent and signed continuation.
3. **What can recover the evidence?** Only a separate, preregistered data-only analysis of authenticated saved bytes; the failed PR #177 gate remains recorded.
