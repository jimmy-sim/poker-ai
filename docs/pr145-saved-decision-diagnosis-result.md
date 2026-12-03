# Four-input saved-decision diagnosis — bounded read-only result

**2026-12-02 Pacific, [prospective protocol](pr145-saved-decision-diagnosis.md), [PR #146](https://github.com/jimmy-sim/poker-ai/pull/146).** The complete [raw analysis](../results/pr145-saved-decision-diagnosis/analysis/manifest.json) was published before this interpretation. It used only the exact PR #145 recovered report and the already published comparison-only scalar audit. [PR #144](https://github.com/jimmy-sim/poker-ai/pull/144) remains stopped at its failed report gate; [PR #145](https://github.com/jimmy-sim/poker-ai/pull/145) remains separately verified **inconclusive**. No new training, spot selection, solver use, policy tuning, threshold change or default promotion occurred.

The [qualified source receipt](../results/pr145-saved-decision-diagnosis/source-checks/manifest.json)
records eight focused synthetic tests, both complete base Python3.11/3.12
suites (**6,029 passed each, 73 skipped, 150 slow deselected**), optional3.11
(**2,601 passed**), optional3.12 (**2,599 passed, 2 skipped**), Ruff/format,
strict mypy and hooks. All five [source-head CI jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/47032955378),
[receipt-head jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/47038961286),
and [raw-analysis-head jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/47041816594)
passed at their separate publication checkpoints. The one JSON-only run exited0
in **3.852452/120 seconds**, peak RSS **93,634,560<1.5 billion** bytes.

## Why only two met the practical threshold

Exploitability is restricted-game NashConv/2 divided by the four-chip initial pot; smaller is better. Gain is control minus DCFR, so positive favors DCFR. Shortfall is `0.001 − gain`; a positive value misses the frozen practical gain. A nonnegative candidate cannot gain more than the control's entire exploitability.

| Spot | Control 80m avg | DCFR 80m avg | Gain | Relative reduction | Shortfall vs 0.001 | Baseline floor? |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| high_dry_oop_a | 0.00464293159 | 0.00165455323 | 0.00298837836 | 64.364% | -0.00198837836 | No |
| high_wet_ip_a | 9.1254883e-05 | 1.26957037e-06 | 8.99853127e-05 | 98.609% | 0.000910014687 | Yes |
| high_dry_oop_b | 0.000550525016 | 5.60446029e-05 | 0.000494480413 | 89.820% | 0.000505519587 | Yes |
| high_wet_ip_b | 0.00233347428 | 0.000361292689 | 0.0019721816 | 84.517% | -0.000972181596 | No |

**The two misses are baseline-limited by construction:** wet/IP A's control score is `0.0000912549` and dry/OOP B's is `0.000550525`, each below the required `0.001` gain. Even a zero-exploitability candidate could not pass on either input. DCFR nevertheless reduced their respective control scores by **98.609%** and **89.820%**. Their candidate residuals are `0.00000126957` and `0.0000560446` initial pots, respectively. Thus the missed absolute-size rule on these two known inputs does not establish substantial candidate weakness. Dry/OOP A and wet/IP B clear the practical rule; dry/OOP A has the largest remaining candidate residual (`0.00165455` pots), though it still passes the frozen candidate absolute `≤0.01` bound. All four candidate whole coverages are `1.0`, recall violations zero, and no paired regression exceeds `+0.001`.

## Training checkpoints and averaging

All values below are initial-pot fractions. `Average change` is 80m minus 40m for the respective arm's prescribed average policy; negative is improvement. `Current` is a saved instantaneous policy, a separate descriptive readout. Both arms have one deterministic path per input, not independent seeds.

| Spot | Arm | 40m current | 40m average | 80m current | 80m average | Average change |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| high_dry_oop_a | Control | 0.0113443 | 0.0345372 | 5.55112e-17 | 0.00464293 | -0.0298942 |
| high_dry_oop_a | DCFR | 0.0486418 | 0.0054023 | 0.00125072 | 0.00165455 | -0.00374775 |
| high_wet_ip_a | Control | 0 | 0.000364112 | 0 | 9.12549e-05 | -0.000272857 |
| high_wet_ip_a | DCFR | 2.71802e-07 | 8.20445e-06 | 2.71802e-07 | 1.26957e-06 | -6.93488e-06 |
| high_dry_oop_b | Control | 0.000108245 | 0.002199 | 0.000108245 | 0.000550525 | -0.00164847 |
| high_dry_oop_b | DCFR | 0 | 0.000670728 | 5.55112e-17 | 5.60446e-05 | -0.000614684 |
| high_wet_ip_b | Control | 0.210364 | 0.00506509 | 0.244654 | 0.00233347 | -0.00273161 |
| high_wet_ip_b | DCFR | 0.0803992 | 0.000765756 | 0.166032 | 0.000361293 | -0.000404463 |

All eight prescribed average policies improve from 40m to 80m. That observation is consistent with ongoing finite-budget learning but cannot establish a convergence rate or predict a further checkpoint. Current policies behave differently: wet/IP B current scores worsen in both arms (`0.210364→0.244654` control; `0.0803992→0.166032` DCFR) while their averages improve. In dry/OOP A and B, some 80m current scores are much lower than the corresponding averages. Averaging can therefore materially change the readout, but these saved contrasts do not causally identify averaging as the reason for the paired gains or misses. The frozen comparison remains 80m **average**, not a post hoc choice of current policy.

## Where residual exploitability sits

The saved report reconciles all 32 case row sums and turn-plus-river totals to their scalars. Maximum reconciliation error is `2.456368441983159e-14 < 1e-9` chips; the prior independent native scalar maximum error is `2.4868995751603507e-14 < 1e-9` chips. The table gives DCFR's 80m average residual by street. `Top-three share` ranks candidate rows by additive chips within the street, ties by exact row index. The published card/action traces were originally selected from the **control** top three; `river detail` counts candidate top-three river rows that overlap those fixed traces.

| Spot | Candidate turn / river (chips) | Turn / river share | Candidate top-three share: turn / river | Candidate river top-three detail? |
| --- | ---: | ---: | ---: | --- |
| high_dry_oop_a | 0.00460964473 / 0.00200856819 | 69.651% / 30.349% | 98.718% / 2.712% | 0/3 |
| high_wet_ip_a | 4.7811981e-06 / 2.97083362e-07 | 94.150% / 5.850% | 96.878% / 3.743% | 3/3 |
| high_dry_oop_b | 0.00018541617 / 3.87622415e-05 | 82.709% / 17.291% | 82.635% / 9.424% | 0/3 |
| high_wet_ip_b | 5.46440297e-06 / 0.00143970635 | 0.378% / 99.622% | 87.785% / 6.367% | 0/3 |

Dry/OOP A's candidate residual is mostly turn (**69.651%**), and its top three candidate turn rows carry **98.718%** of that street's residual; all three have saved detailed traces. Wet/IP B's candidate residual is almost entirely river (**99.622%**), but its three largest candidate river rows carry only **6.367%** of river loss and **none** is among the saved control-ranked detailed rows. Dry/OOP A and B also have no detailed trace for their candidate river top three. The archived scalar row arrays identify those indices and contributions, but do **not** provide their cards, legal actions, probabilities, reaches or action values. We cannot describe those unseen details or claim the displayed control-ranked river row is the candidate's largest mistake.

## Fixed representative decision rows

The prospective rule takes, for each spot and street, the highest **candidate** additive contribution among the three already published control-ranked rows, ties by exact row index. These eight rows are not chosen for favorable action changes. `p` follows the listed legal-action order; reach is counterfactual/saved-prefix; action values and additive contributions are in chips. The complete raw archive retains all 24 published rows and eight observations per row.

- **high_dry_oop_a turn row 71** (candidate global top three: yes): board `4h 7c Ad Kd`, seat 1 hole `6c 9d`, legal `fold / call / raise_to 16 / raise_to 198`. Control p `[0.936376, 0.062559, 0.0010501, 1.44714e-05]`, reach cf/prefix `0.234299/0.234299`, action values chips `[-2, -1.98772, -4.14984, -57.8672]`, additive chips `0.00170792`. Candidate p `[0.977501, 0.0224954, 3.93203e-06, 1.5703e-07]`, reach cf/prefix `0.291361/0.291361`, action values chips `[-2, -1.97278, -6.09729, -58.2199]`, additive chips `0.0038798`.
- **high_dry_oop_a river row 5805** (candidate global top three: no): board `4h 7c Ad Kd 9d`, seat 1 hole `2c Jh`, legal `fold / call`. Control p `[0.783208, 0.216792]`, reach cf/prefix `0.00339168/5.01059e-05`, action values chips `[-6, -184.006]`, additive chips `0.000966802`. Candidate p `[0.940162, 0.0598382]`, reach cf/prefix `0.00761261/1.45133e-05`, action values chips `[-6, -16.8643]`, additive chips `4.71752e-06`.
- **high_wet_ip_a turn row 0** (candidate global top three: yes): board `2c 4c 5s 7h`, seat 1 hole `5c Kd`, legal `check / raise_to 4 / raise_to 198`. Control p `[6.48982e-05, 0.489908, 0.510027]`, reach cf/prefix `0.666667/0.666667`, action values chips `[0.988665, 2.00054, 2.00007]`, additive chips `0.000102566`. Candidate p `[4.4736e-07, 0.0955326, 0.904467]`, reach cf/prefix `0.666667/0.666667`, action values chips `[1.69036, 2, 2]`, additive chips `3.40564e-07`.
- **high_wet_ip_a river row 209** (candidate global top three: yes): board `2c 4c 5s 7h 3d`, seat 1 hole `5c Kd`, legal `fold / call`. Control p `[0.395758, 0.604242]`, reach cf/prefix `0.00462731/3.00304e-07`, action values chips `[-2, -198.696]`, additive chips `1.78458e-05`. Candidate p `[0.958424, 0.0415759]`, reach cf/prefix `0.00401816/1.79757e-09`, action values chips `[-2, -101.199]`, additive chips `3.70685e-09`.
- **high_dry_oop_b turn row 1** (candidate global top three: yes): board `2s 5d Jh 7h`, seat 1 hole `Th Jc`, legal `check / raise_to 4 / raise_to 198`. Control p `[0.000153784, 0.465278, 0.534568]`, reach cf/prefix `0.666622/0.666622`, action values chips `[1.99776, 2.0008, 2.0001]`, additive chips `0.000124793`. Candidate p `[0.000548979, 0.502931, 0.49652]`, reach cf/prefix `0.666655/0.666655`, action values chips `[1.3851, 2.00014, 2.00006]`, additive chips `0.000125664`.
- **high_dry_oop_b river row 6731** (candidate global top three: no): board `2s 5d Jh 7h 2d`, seat 0 hole `2c Qc`, legal `check / raise_to 4 / raise_to 198`. Control p `[0.0597276, 0.207513, 0.732759]`, reach cf/prefix `1.7736e-06/1.77348e-06`, action values chips `[14.3719, 72.6142, 41.3231]`, additive chips `2.34166e-05`. Candidate p `[0.110275, 0.627206, 0.26252]`, reach cf/prefix `6.24949e-06/6.24938e-06`, action values chips `[2.07485, 2.24952, 2.07261]`, additive chips `2.05308e-07`.
- **high_wet_ip_b turn row 4045** (candidate global top three: yes): board `6d 5h 4h Ks`, seat 0 hole `Qh Qs`, legal `fold / call / raise_to 16 / raise_to 198`. Control p `[3.45206e-07, 0.25088, 0.219192, 0.529928]`, reach cf/prefix `2.02897e-05/2.02897e-05`, action values chips `[-2, 28.889, 35.2189, 17.2657]`, additive chips `0.000112628`. Candidate p `[1.71673e-09, 0.127045, 0.343562, 0.529393]`, reach cf/prefix `5.85954e-07/5.85954e-07`, action values chips `[-2, 10.5132, 20.7612, 8.47716]`, additive chips `2.2867e-06`.
- **high_wet_ip_b river row 5000** (candidate global top three: no): board `6d 5h 4h Ks Jc`, seat 0 hole `Qh Qs`, legal `check / raise_to 4 / raise_to 198`. Control p `[0.00275377, 0.01497, 0.982276]`, reach cf/prefix `0.0113632/0.0113632`, action values chips `[2.2912, 4.44285, 5.77917]`, additive chips `0.00016823`. Candidate p `[2.51917e-06, 0.000166188, 0.999831]`, reach cf/prefix `0.0113636/0.0113636`, action values chips `[2.21499, 4.41973, 5.90853]`, additive chips `1.45867e-06`.

Each trace fixes that arm's **saved opponent policy** and an **optimized best-reply continuation**. The two arms need not have the same opponent mixture or reply continuation. The additive numbers locate best-response gains in their own traces; local alternative-action values are conditional diagnostics, not causal single-action swaps or universal poker advice. For example, dry/OOP A turn row 71 has higher candidate local contribution than control even though DCFR has lower total exploitability on that spot. This is a residual location, not proof that its changed fold probability caused a global regression.

## What the evidence can distinguish

- **Low baseline:** established for both practical-threshold misses by the nonnegative exploitability bound, with large relative reductions and small candidate residuals.
- **Incomplete convergence:** all averages improve between 40m and 80m, but only two checkpoints and no independent trajectories exist. Current policies are not monotone, especially wet/IP B. Further-work behavior remains a hypothesis.
- **Averaging:** current-versus-average gaps are large and vary by input. They show readout sensitivity, not a causal averaging ablation. The frozen average rule is unchanged.
- **Information grouping:** the two arms use the same exact turn/river representation under the frozen protocol. Saved aggregate information-row and exact-row counts match within each spot (`9,240` dry; `5,540` wet) and whole coverage is complete. Those counts cannot identify a specific collision or show that grouping explains a learner difference. Candidate-ranked river cards/actions are absent on three spots, so their local mechanisms remain unknown.

These four physical inputs are dependent cases on two previously inspected public templates. Training paths are deterministic; the seed label is metadata, not replication. No population, unseen-template, independent-sample interval or full-game claim follows. The original PR #144 failed report outcome and PR #145 data-only inconclusive outcome remain intact.

**Recommended next bounded experiment, not started:** preregister a saved-policy, candidate-ranked trace audit focused on the dry/OOP A turn and wet/IP B river residuals, with exact row-selection and coverage rules, a fixed compute cap, and the same archive/source gates. Its purpose would be to obtain the missing cards, actions, reaches and conditional values for candidate-ranked losses before proposing any learner or representation change. On wet/IP B, the top three river rows explain only 6.367% of river residual, so the selection rule should cover a predeclared cumulative share rather than assume three rows suffice. Any later training comparison needs its own prospective matched-work protocol; this report does not authorize it.

To inspect the eight fixed representatives and all 24 published rows without rerunning analysis:

```sh
python3 - <<'PYDECISIONS'
import gzip, json
from pathlib import Path
path = Path('results/pr145-saved-decision-diagnosis/analysis/raw-analysis.json.gz')
report = json.loads(gzip.decompress(path.read_bytes()))
for spot in report['spots']:
    for row in spot['representatives']:
        print(spot['game'], row['street'], row['board'], row['hole'],
              row['legal_actions'], row['observations'])
PYDECISIONS
```

### Three review questions

1. **Why can a strong relative reduction miss the practical rule?** The rule requires a fixed `0.001`-pot absolute gain; if the control score is smaller, nonnegative candidate exploitability makes that gain impossible.
2. **Are row action values an instruction to take the listed best action?** No. They are conditional on a saved opponent and optimized continuation, and the traces differ by arm.
3. **Do improving 40m→80m averages prove convergence or broader strength?** No. Two dependent deterministic checkpoints neither establish an asymptote nor validate transfer to new templates.

**Final verification passed:** the [five-member final receipt](../results/pr145-saved-decision-diagnosis/final-checks/manifest.json)
records exact report-head documentation links, unchanged source hashes, full
source/raw archive integrity, eight representative rows, and all five
[hosted report-head jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/47044226920)
on `31c462e0`. This completes only the bounded read-only diagnosis. It does not
change PR #144 or PR #145's inconclusive outcomes, merge either PR, promote a
default, or start the recommended follow-up.
