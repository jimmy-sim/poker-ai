# Linear DCFR averaging on two known high-SPR games

**Issue #4; December 3, 2026 Pacific; [prospective protocol](known-high-spr-dcfr-linear-average.md); [raw fixed report](../results/known-high-spr-dcfr-linear-average/report/manifest.json).** The result is **negative** for the frozen two-case development question. Changing only the DCFR strategy-average exponent from `gamma=2` to `gamma=1` worsened both 80m average policies at matched charged work. These physical games were already inspected in PR #144–148. They are dependent known development cases, not unseen validation or independent seed replicates. No default changes.

## Gates and scope

The isolated corrected source passed full Python 3.11/3.12 base and fixed optional suites, all-file hooks and five hosted jobs; the [corrected source receipt](../results/known-high-spr-dcfr-linear-average/corrected-source-checks/manifest.json) preserves complete logs. The first fictional proof failed from a duplicate result keyword; its [full failure archive](../results/known-high-spr-dcfr-linear-average/failed-proof/manifest.json) remains separate. After the narrow correction and full requalification, the [fictional proof](../results/known-high-spr-dcfr-linear-average/proof/manifest.json) passed with zero mass/regret error and identical current path. The fixed [six-path profile](../results/known-high-spr-dcfr-linear-average/profile/manifest.json) and separate [own admission](../results/known-high-spr-dcfr-linear-average/admission/manifest.json) passed the frozen `2×(T+120)=1,180.378<1,800`-second rule. All four 40m/80m current-policy arrays and scalars matched the saved gamma-two controls exactly (maximum error zero). The sole [own run](../results/known-high-spr-dcfr-linear-average/own/manifest.json) took 184.109/1,800 whole seconds, peak RSS 530,890,752 bytes under the strict 1.5-billion limit, with 1.0 whole coverage and zero recall violations. Actual charged work matched control: dry 40,004,124/80,008,248; wet 40,058,284/80,050,026. Full-expected training uses deterministic seed label 0.

Every own candidate policy and score was published and GitHub-byte-verified before the single comparison-only [OpenSpiel 2.0.2 audit](../results/known-high-spr-dcfr-linear-average/native/manifest.json). Its pinned Apache-2.0 license hash was checked; eight saved candidate scalars agreed with the independent evaluator to a maximum `2.4869e-14 < 1e-9` chips. The audit took 28.454/900 whole seconds, peak RSS 538,591,232 bytes. Reference outputs were never training input. The fixed report took 128.006/900 whole seconds, peak RSS 389,840,896 bytes; all 16 policy cases and 280 preregistered row observations reconciled to whole scalars with maximum `2.4564e-14 < 1e-9` chips. The report does not rerun training or the reference evaluator.

## Matched scores

Lower restricted-game NashConv/2 is better. Scores below are **chips**; the initial pot is four chips. The column `turn/river` gives additive chips under each snapshot's own opponent and optimized best-reply continuation. Every row is retained in the raw report, including unfavorable current policies.

| Game | Work | Readout | Gamma-two control score; turn/river | Gamma-one candidate score; turn/river |
| --- | ---: | --- | --- | --- |
| Dry/OOP A | 40m | current | 0.194567; 0.193419/0.001149 | 0.194567; 0.193419/0.001149 |
| Dry/OOP A | 40m | average | 0.021609; 0.009082/0.012527 | 0.037133; 0.022424/0.014709 |
| Dry/OOP A | 80m | current | 0.005003; 0.004996/0.000006 | 0.005003; 0.004996/0.000006 |
| Dry/OOP A | 80m | average | 0.006618; 0.004610/0.002009 | 0.009378; 0.003974/0.005404 |
| Wet/IP B | 40m | current | 0.321597; 0/0.321597 | 0.321597; 0/0.321597 |
| Wet/IP B | 40m | average | 0.003063; 0.000043/0.003020 | 0.007754; 0.001154/0.006599 |
| Wet/IP B | 80m | current | 0.664127; 0/0.664127 | 0.664127; 0/0.664127 |
| Wet/IP B | 80m | average | 0.001445; 0.000005/0.001440 | 0.002861; 0.000290/0.002571 |

At the **primary 80m average** readout, dry candidate minus control was **+0.000690037311 pot** (relative reduction −41.705%), and wet was **+0.000353882340 pot** (−97.949%). The paired range is `[+0.000353882340, +0.000690037311]` pot; worst case is dry. Both candidate scores are below the absolute 0.01-pot ceiling with coverage and recall passing, but both regress by more than the frozen `+0.00005`-pot negative criterion. The control's original PR #144 `0.001`-pot practical-size threshold and failed report outcome remain unchanged. The two dependent deterministic cases support no population uncertainty interval or unseen-transfer claim.

## Fixed decisions explain the tradeoff

At dry/OOP A's fixed rank-one **turn** row 71, holding `6c 9d` on `4h 7c Ad Kd`, legal actions are `fold`, `call`, `raise_to 16`, `raise_to 198`. The gamma-two 80m average saves probabilities `[0.977501, 0.022495, 0.00000393, 0.000000157]`, counterfactual/saved-prefix reach `0.291361/0.291361`, and conditional action values `[-2.000000, -1.972780, -6.097289, -58.219923]` chips. Its additive loss is `0.003879802` chips. Gamma one saves `[0.948614, 0.051268, 0.0000954, 0.0000224]`, reach `0.286860/0.286860`, values `[-2.000000, -2.001864, -6.067582, -58.037801]` and loss `0.000249068` chips: this fixed row improves **93.58%**. Yet total dry turn loss only falls by `0.000635154` chips while river loss rises by `0.003395303`, yielding the `+0.002760149`-chip whole regression. Improving the previously ranked turn mistake did not improve the whole policy.

At wet/IP B's fixed rank-one **river** row 2, holding `8c 8d` on `6d 5h 4h Ks 2c`, legal actions are `check`, `raise_to 4`, `raise_to 198`. Gamma two saves probabilities `[0.849777, 0.148905, 0.001318]`, counterfactual/saved-prefix reach `0.000086324/0.000086323`, conditional values `[1.726990, 2.544150, -7.697173]` chips and additive loss `0.000030554` chips. Gamma one saves `[0.866428, 0.131896, 0.001676]`, reach `0.000104185/0.000104174`, values `[1.624121, 2.274984, -11.740127]` and loss `0.000030596` chips. The fixed 26-row `8c 8d` group changes only `+0.000001095` chips (+0.138%), while whole wet river loss rises `+0.001131432` and turn loss `+0.000284098` chips. Rank 16 on river `9h` has the same displayed arrays under the saved snapshot; rank 32 with `Qh Qs` on river `2c` changes from `[0.001555, 0.001119, 0.997326]` to `[0.002585, 0.004129, 0.993286]`, with additive loss `0.000006163` to `0.000016854` chips. All 35 fixed IDs and their full cards, actions, reaches, probabilities and values at both checkpoints and both readouts are in the raw report.

The additive amounts reconcile with each published scalar, but their local conditional values use **each snapshot's own fixed opponent** and an optimized best-reply continuation. Comparing these rows across arms is descriptive, not a causal action swap under one shared opponent or universal poker advice. The report does not identify which particular average update caused the remaining river losses; a distinct prospective test would be needed. It does show that retaining more early strategy mass can fix a prominent turn row while worsening other decisions enough to fail the whole-policy criterion.

## Runtime, limits and next decision

The candidate's dry/wet path durations were 79.582/71.026 seconds; prior saved gamma-two paths were 89.844/79.689 seconds with worker peaks 355,778,560/469,614,592 bytes. The candidate run's whole peak was 530,890,752 bytes. These jobs used different source revisions and scheduling, so their clocks are resource records, not a controlled speed comparison. Hosted CI and waiting time are separate from measured local execution; no human time is inferred.

**Direction review.** Weakness: dry turn and wet river decisions remain exploitable even as whole scores improve with work. Evidence: linear averaging fixed dry row 71 but worsened both whole 80m averages, with independently confirmed scalars and a wet river group that barely moved. Decision: retain gamma two as the known-case control and reject this gamma-one variant for the frozen criterion. A justified next question should target the newly increased **dry river** residual or the wet residual outside the fixed 26-row group, using a distinct prospective protocol and without tuning on these known cases while claiming unseen evaluation. No new experiment or default change is part of this report.

To inspect the same saved decisions in Terminal:

```sh
python3 - <<'PY'
import json
from pathlib import Path
data = json.loads(Path('results/known-high-spr-dcfr-linear-average/report/result.json').read_bytes())
for case in data['cases']:
    if case['work_label'] == 80_000_000 and case['readout'] == 'average':
        rows = case['fixed_rows']
        ranks = (1,) if case['game'] == 'high_dry_oop_a' else (1, 16, 32)
        print(case['game'], case['arm'], case['exploitability_chips'])
        for row in rows:
            if row['rank'] in ranks:
                print(row['rank'], row['hole'], row['board'], row['legal_actions'],
                      row['saved_probabilities'], row['counterfactual_reach'],
                      row['saved_prefix_reach'], row['alternative_action_values_chips'],
                      row['additive_contribution_chips'])
PY
```

**Interview checks.** Q: Why is this negative if dry row 71 improved? A: The declared metric is the whole 80m average; its larger river loss outweighed that row. Q: Does exact current-policy parity prove a stronger average? A: No; it isolates the changed averaging path and lets the paired score decide. Q: Are these two games independent validation? A: No; both were known and inspected before this protocol, and the trainer is deterministic.
