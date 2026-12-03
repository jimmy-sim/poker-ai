# Fixed saved-checkpoint decisions: bounded read-only result

**December 3, 2026 Pacific; [prospective plan](pr147-saved-checkpoint-persistence.md); [PR #148](https://github.com/jimmy-sim/poker-ai/pull/148).** The [raw archive](../results/pr147-saved-checkpoint-persistence/raw/manifest.json) at `f93c333e` (manifest SHA-256 `22aef8ada6045b5d66b136d125c0f8a9ca002a3354547c6e69e623f8b684ed4a`) was published and all 11 GitHub blobs byte-verified before interpretation. All five [raw-head hosted jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/47119033465) passed at that exact head. This is a descriptive comparison of 16 already saved, deterministic policies on two **known, dependent** physical inputs; there was no retraining, new input, reference solver, policy adjustment or default promotion. PR #144's original report failure stays stopped inconclusive; PR #145's recovery stays separately inconclusive; PR #146/#147 remain diagnoses.

The first admitted PR #148 trace failed **before policy replay** in a new `pot`/`pot_chips` identity guard; its [full archive](../results/pr147-saved-checkpoint-persistence/failed-trace/manifest.json) remains unchanged. The narrow source correction passed both full base suites (6,047 each), both optional suites (2,601/2,599), strict mypy, Ruff/format, hooks, and all five [source-head](https://github.com/jimmy-sim/poker-ai/actions/runs/47111888414) and [receipt-head](https://github.com/jimmy-sim/poker-ai/actions/runs/47115479153) hosted jobs. The separate [corrected source receipt](../results/pr147-saved-checkpoint-persistence/corrected-source-checks/manifest.json) was byte-verified before this one corrected trace. It finished in **32.277088209/900 seconds**, with peak RSS **469,450,752 < 1,500,000,000 bytes** and no timeout. Independent verification found zero difference from the published 16 scalars and 280 selected-row contributions. The maximum full-row/scalar reconciliation error was **2.456368441983159e-14 < 1e-9 chips**; the negative-row guard was `>= -1e-12` chips.

## All fixed scores and coverage

Exploitability is restricted-game NashConv/2 in chips; divide by the four-chip initial pot for the published fraction. An additive row is half of one seat's unilateral best-response gain. `Selected` is the original three dry turn or 32 wet river IDs; `group` is dry row 71 or the fixed first 26 wet `8c 8d` IDs. Every arm, work label and current/average readout is retained. Values are chips. `Share` is selected/target-street; undefined means the denominator is at most `1e-12` chips.

| Known game | Arm | Work | Readout | Whole | Target street | Selected | Share | Group |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| dry/OOP A | control | 40m | current | 0.0453771188 | 0.0453771188 | 0.0228575125 | 50.372331% | 0.0228575125 |
| dry/OOP A | control | 40m | linear_average | 0.13814862 | 0.115189777 | 0.0629806671 | 54.67557% | 0.0230375067 |
| dry/OOP A | control | 80m | current | 2.22044605e-16 | 1.48029737e-16 | 1.48029737e-16 | undefined | 0 |
| dry/OOP A | control | 80m | linear_average | 0.0185717263 | 0.013565947 | 0.0105573249 | 77.8222479% | 0.0017079242 |
| dry/OOP A | DCFR | 40m | current | 0.194567241 | 0.193418585 | 0.0859693653 | 44.4473137% | 0.0695642663 |
| dry/OOP A | DCFR | 40m | average | 0.0216092052 | 0.00908199497 | 0.00830712604 | 91.4680758% | 0.00025869743 |
| dry/OOP A | DCFR | 80m | current | 0.00500286736 | 0.00499642314 | 0.00499642314 | 100% | 0.00499499421 |
| dry/OOP A | DCFR | 80m | average | 0.00661821292 | 0.00460964473 | 0.00455056171 | 98.718274% | 0.0038798016 |
| wet/IP B | control | 40m | current | 0.841454523 | 0.841454523 | 0.0595856694 | 7.08127032% | 0 |
| wet/IP B | control | 40m | linear_average | 0.0202603488 | 0.0185417481 | 0.00218631871 | 11.79133% | 5.54223449e-06 |
| wet/IP B | control | 80m | current | 0.978617471 | 0.978617471 | 0.0628281621 | 6.42009405% | 0 |
| wet/IP B | control | 80m | linear_average | 0.00933389714 | 0.00890379802 | 0.00153838818 | 17.2778872% | 0.00112165507 |
| wet/IP B | DCFR | 40m | current | 0.321596721 | 0.321596721 | 0.0551175339 | 17.1387114% | 0.0135315542 |
| wet/IP B | DCFR | 40m | average | 0.00306302315 | 0.0030195564 | 0.00119983821 | 39.7355786% | 0.00105084651 |
| wet/IP B | DCFR | 80m | current | 0.664126719 | 0.664126719 | 0.0228613105 | 3.44231151% | 0.000584225069 |
| wet/IP B | DCFR | 80m | average | 0.00144517075 | 0.00143970635 | 0.000864411027 | 60.0407872% | 0.000794410399 |

The 80m average candidate's dry three rows cover **98.718%** of turn loss and row 71 alone covers **84.167%**; the wet 32 cover **60.041%** of river loss and the fixed 26 cover **55.179%**. The remaining wet 39.959% is outside the fixed 32. At 80m current, the wet candidate's same 32 rows cover only 3.442% of its much larger river loss; the unselected rows therefore matter and a selected-group contrast is not a whole-policy result.

## Prescribed group contrasts

For 40m→80m **average** within each arm, the ratio denominator is 40m. `Persistent` means 80m group chips are at least half of 40m and exceed `1e-6` chips, exactly as preregistered. Whole scores are above; the current policies are diagnostic readouts, never replacements for the frozen average comparison.

| Game | Arm | Group 40m | Group 80m | Change | 80m/40m | Persistent |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| dry/OOP A | control | 0.0230375067 | 0.0017079242 | -0.0213295825 | 0.074136677 | no |
| dry/OOP A | DCFR | 0.00025869743 | 0.0038798016 | 0.00362110417 | 14.9974493 | yes |
| wet/IP B | control | 5.54223449e-06 | 0.00112165507 | 0.00111611283 | 202.383185 | yes |
| wet/IP B | DCFR | 0.00105084651 | 0.000794410399 | -0.000256436107 | 0.755971871 | yes |

At a fixed work label, the next table gives average minus current group chips and average/current where current exceeds `1e-12`. Current and average are different readouts of the same saved path; the ratio is descriptive, not a temporal growth rate.

| Game | Arm | Work | Current group | Average group | Average−current | Average/current |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| dry/OOP A | control | 40m | 0.0228575125 | 0.0230375067 | 0.000179994235 | 1.00787462 |
| dry/OOP A | control | 80m | 0 | 0.0017079242 | 0.0017079242 | undefined |
| dry/OOP A | DCFR | 40m | 0.0695642663 | 0.00025869743 | -0.0693055689 | 0.00371882639 |
| dry/OOP A | DCFR | 80m | 0.00499499421 | 0.0038798016 | -0.00111519262 | 0.776737956 |
| wet/IP B | control | 40m | 0 | 5.54223449e-06 | 5.54223449e-06 | undefined |
| wet/IP B | control | 80m | 0 | 0.00112165507 | 0.00112165507 | undefined |
| wet/IP B | DCFR | 40m | 0.0135315542 | 0.00105084651 | -0.0124807077 | 0.077658966 |
| wet/IP B | DCFR | 80m | 0.000584225069 | 0.000794410399 | 0.000210185331 | 1.35976774 |

At matched work/readout, the next table gives candidate minus control group chips and candidate/control where control exceeds `1e-12`. The whole paired scores are retained in the first table.

| Game | Work | Readout | Control group | DCFR group | DCFR−control | DCFR/control |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| dry/OOP A | 40m | current | 0.0228575125 | 0.0695642663 | 0.0467067538 | 3.04338744 |
| dry/OOP A | 40m | average | 0.0230375067 | 0.00025869743 | -0.0227788093 | 0.0112294022 |
| dry/OOP A | 80m | current | 0 | 0.00499499421 | 0.00499499421 | undefined |
| dry/OOP A | 80m | average | 0.0017079242 | 0.0038798016 | 0.0021718774 | 2.27164742 |
| wet/IP B | 40m | current | 0 | 0.0135315542 | 0.0135315542 | undefined |
| wet/IP B | 40m | average | 5.54223449e-06 | 0.00105084651 | 0.00104530427 | 189.607009 |
| wet/IP B | 80m | current | 0 | 0.000584225069 | 0.000584225069 | undefined |
| wet/IP B | 80m | average | 0.00112165507 | 0.000794410399 | -0.000327244669 | 0.708248393 |

**Dry turn:** the candidate's fixed row 71 average loss rises from `0.00025869743` to `0.0038798016` chips (**15.0×**) while its whole exploitability falls from `0.0216092052` to `0.00661821292` chips. The control's row falls 92.59%. At 80m average the candidate's row is `0.0021718774` chips *worse* than control even though its whole score is `0.0119535134` chips *better*. This is a localized remaining weakness, not a failed whole-policy strength gate or proof that one action swap helps.

**Wet river:** the candidate's fixed 26-row average group falls 24.40% from `0.00105084651` to `0.000794410399` chips, so it remains above the prospectively fixed persistence threshold. The whole candidate score also falls from `0.00306302315` to `0.00144517075` chips. The control group's 40m denominator is tiny (`5.54223449e-06`), making its 202× ratio sensitive to scale; its whole score improves too. The candidate group moves from worse than control at 40m average to `0.000327244669` chips lower at 80m average. Current-policy wet whole scores remain much larger than average scores in both arms and have different row coverage; this is averaging sensitivity, not a causal averaging ablation.

## Fixed representative cards and local values

All rows have their published rank and exact ID. `p` and conditional action values `Q` follow the listed legal-action order; `cf/prefix` are counterfactual/saved-prefix reach. Values and additive loss are chips. The raw archive retains full precision and all 35 fixed rows for each of 16 snapshots. The displayed representatives were fixed in the plan.

**Dry/OOP A rank 1, row 71:** seat 1, hole `6c 9d`, turn board `4h 7c Ad Kd`, pot 8; legal `fold / call / raise_to 16 / raise_to 198`.

| Arm | Work | Readout | p | cf / prefix | Q | Additive |
| --- | ---: | --- | --- | --- | --- | ---: |
| control | 40m | current | [1, 0, 0, 0] | 0.242525056 / 0.242525056 | [-2, -1.8115, -3.9794, -56.2235] | 0.0228575125 |
| control | 40m | linear_average | [0.751301, 0.244446, 0.00419447, 5.78041e-05] | 0.214928724 / 0.214928724 | [-2, -1.73069, -3.87119, -54.6605] | 0.0230375067 |
| control | 80m | current | [1, 0, 0, 0] | 0.240629601 / 0.240629601 | [-2, -2.05932, -4.25326, -59.0318] | 0 |
| control | 80m | linear_average | [0.936376, 0.062559, 0.0010501, 1.44714e-05] | 0.234298722 / 0.234298722 | [-2, -1.98772, -4.14984, -57.8672] | 0.0017079242 |
| DCFR | 40m | current | [1, 0, 0, 0] | 0.293422833 / 0.293422833 | [-2, -1.52584, -6.09993, -58.235] | 0.0695642663 |
| DCFR | 40m | average | [0.821258, 0.17871, 3.12576e-05, 1.24831e-06] | 0.276103053 / 0.276103053 | [-2, -2.0094, -5.97558, -57.5494] | 0.00025869743 |
| DCFR | 80m | current | [0.999999, 1.05027e-06, 0, 0] | 0.293587324 / 0.293587324 | [-2, -1.96597, -6.11635, -58.3249] | 0.00499499421 |
| DCFR | 80m | average | [0.977501, 0.0224954, 3.93203e-06, 1.5703e-07] | 0.291361305 / 0.291361305 | [-2, -1.97278, -6.09729, -58.2199] | 0.0038798016 |

**Wet/IP B ranks 1 and 16:** rows 2 and 1451 are both seat 1 with `8c 8d`, pot 4; boards `6d 5h 4h Ks 2c` and `6d 5h 4h Ks 9h`. Both have legal `check / raise_to 4 / raise_to 198`. At each of the eight snapshots, their saved `p`, `cf/prefix`, `Q` and additive chips are exactly equal; the table displays their shared observations. Other fixed `8c 8d` rows remain in the raw archive.

| Arm | Work | Readout | p | cf / prefix | Q | Additive per row |
| --- | ---: | --- | --- | --- | --- | ---: |
| control | 40m | current | [1, 0, 0] | 0 / 0 | [0, 0, 0] | 0 |
| control | 40m | linear_average | [0.967399, 0.0325853, 1.60908e-05] | 0.00031119648 / 0.000311081698 | [1.15062, 1.12932, -40.8893] | 2.13162865e-07 |
| control | 80m | current | [1, 0, 0] | 0 / 0 | [0, 0, 0] | 0 |
| control | 80m | linear_average | [0.991832, 0.00816438, 4.03161e-06] | 0.000121460442 / 0.000121449215 | [1.45459, 2.17076, -25.5404] | 4.31405796e-05 |
| DCFR | 40m | current | [0.897092, 0.0995209, 0.00338662] | 4.65108807e-05 / 4.65108807e-05 | [2, 26.872, 7.09117] | 0.000520444392 |
| DCFR | 40m | average | [0.929455, 0.0674744, 0.00307081] | 0.000102079143 / 0.000102076746 | [1.67186, 2.48548, -9.13349] | 4.04171733e-05 |
| DCFR | 80m | current | [0.81787, 0.18213, 0] | 7.32519256e-05 / 7.32519256e-05 | [-1.41393, -4.78243, -170.048] | 2.24701949e-05 |
| DCFR | 80m | average | [0.849777, 0.148905, 0.00131805] | 8.63236451e-05 / 8.63233901e-05 | [1.72699, 2.54415, -7.69717] | 3.05542461e-05 |

**Wet/IP B rank 32, row 4035:** seat 0, hole `Qh Qs`, board `6d 5h 4h Ks 2c`, pot 4; legal `check / raise_to 4 / raise_to 198`.

| Arm | Work | Readout | p | cf / prefix | Q | Additive |
| --- | ---: | --- | --- | --- | --- | ---: |
| control | 40m | current | [0, 0, 1] | 0.0113636364 / 0.0113636364 | [2, 2, 2] | 0 |
| control | 40m | linear_average | [0.0174454, 0.033188, 0.949367] | 0.0113617347 / 0.0113617347 | [3.09579, 2.75961, 3.23345] | 0.00010297959 |
| control | 80m | current | [0, 0, 1] | 0.0113636364 / 0.0113636364 | [2, 3.33333, 2] | 0.00757575758 |
| control | 80m | linear_average | [0.00437223, 0.0083177, 0.98731] | 0.0113631598 / 0.0113631598 | [2.2746, 3.0289, 3.21216] | 3.19507598e-05 |
| DCFR | 40m | current | [0, 0, 1] | 0.0113636364 / 0.0113636364 | [3.07504, 3.39518, 3.07683] | 0.00180879245 |
| DCFR | 40m | average | [0.00221074, 0.00445099, 0.993338] | 0.0113635296 / 0.0113635296 | [2.81333, 2.87857, 3.33218] | 1.79888509e-05 |
| DCFR | 80m | current | [0.0165051, 0, 0.983495] | 0.0113636364 / 0.0113636364 | [2.94434, 2.85506, 4.85689] | 0.000179356892 |
| DCFR | 80m | average | [0.00155543, 0.00111859, 0.997326] | 0.0113636229 / 0.0113636229 | [3.05343, 2.90345, 3.39636] | 6.16338257e-06 |

Each trace fixes **that snapshot's own saved opponent** and computes an optimized best-reply continuation. Reaches, opponents and continuation values can change between snapshots. These local `Q` values are conditional diagnostics, **not causal action-swap gains or universal poker advice**. A zero counterfactual reach makes its local values irrelevant to that snapshot's additive loss. Identical wet rows do not prove a collision: the frozen exact-to-partition map is identity. Only two saved work labels exist, so neither a convergence rate nor the cause of a changing row can be inferred. This deterministic, dependent known-case study supplies no independent-seed or population generalization claim.

## Direction review and next decision

**Weakness:** one dry turn decision worsens in the 80m average despite lower whole exploitability, and a wet river group still carries over half of the 80m average river residual. **New evidence:** the exact dry row does not disappear with more work; the wet group shrinks 24.40% but passes the fixed persistence rule. Current/average contrasts are large and sometimes reverse local rankings. **Decision enabled:** a future, separately preregistered matched-work learner or averaging intervention can target these fixed decisions while measuring whole policy exploitability and nonselected rows. **Usefulness and stop:** this is the smallest remaining strength question on these known cases within existing permissions; change direction if a conservative compute forecast fails, the source gates fail, or a matched-work candidate does not improve the frozen whole-policy criterion. Do not relabel the existing known cases as unseen or tune a candidate to these evaluation readouts. No next experiment is started by this report.

Inspect the same published decisions without rerunning policy traces:

```sh
python3 - <<'PYDECISIONS'
import json
from pathlib import Path
r=json.loads(Path('results/pr147-saved-checkpoint-persistence/raw/raw-trace.json').read_bytes())
for c in r['cases']:
    if c['game']=='high_dry_oop_a': rows=c['rows'][:1]
    else: rows=[c['rows'][i] for i in (0,15,31)]
    for x in rows:
        print(c['game'],c['arm'],c['work_label'],c['readout'],
              x['rank'],x['hole'],x['board'],x['legal_actions'],
              x['saved_probabilities'],x['counterfactual_reach'],
              x['saved_prefix_reach'],x['alternative_action_values_chips'],
              x['additive_contribution_chips'])
PYDECISIONS
```

### Three review questions

1. **Does the 15× dry-row increase mean 80m training worsened overall?** No. The candidate's whole average exploitability fell from 0.0216092 to 0.00661821 chips; additive loss moved between rows and opponents.
2. **Does the wet 26-row persistence establish a river-information collision?** No. The exact partition is identity, and equal saved probabilities or values can arise for other reasons.
3. **Can current/average contrasts identify the best learning change?** No. They are different readouts with changed reaches and continuations; a separate fixed-budget intervention is required for causality.
