# Final 40m DCFR residual decision map

**November 30, 2026 (Pacific); issue #4, [PR #136](https://github.com/jimmy-sim/poker-ai/pull/136). Classification: informative diagnostic, not a new poker-strength result.** This final report supersedes the [premature inconclusive report](dcfr-final-residual-map-result.md). The [correction](dcfr-final-residual-map-ci-correction.md) retains the original canceled CI evidence and explains why the later source qualification was valid. The [prospective plan](dcfr-final-residual-map.md) fixed all four already known 40m DCFR averages and all ranking rules before this trace.

The one admitted read-only trace completed all four games in 43.947 whole seconds (43.828 internal), below the frozen 900-second cap; maximum RSS was 643,448,832 bytes, below the strict 1,500,000,000-byte cap. It retained all 8,340 exact information-row gains per game. Every row sum and turn/river sum reconciled to the published PR #129 own score within the fixed `1e-9`-chip tolerance. The [complete own vectors](../results/dcfr-final-residual-map/own/manifest.json) were published and GitHub-byte-verified at `a4951ddb` before the fixed report ran. The report ran once from that clean published head in 2.034 seconds; its [raw report](../results/dcfr-final-residual-map/report/manifest.json) fixes the selected rows and all values below.

**Exact-report qualification:** On clean `59e35e9b`, local base Python 3.11 and 3.12 each passed Ruff, format, strict mypy, and 5,970 fast tests (73 skipped, 150 slow deselected). The unchanged 82-file optional suites passed 2,601 tests on 3.11 and 2,599 with two skips on 3.12, with pre/post pinned interpreter, import-path, NumPy/Numba/OpenSpiel, license and source guards. All-file hooks and all four [hosted report-head jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/46456407005) passed. The [complete final-check receipt](../results/dcfr-final-residual-map/final-checks/manifest.json) retains local and hosted logs plus an earlier pretest launcher failure: inherited uv 0.13.9 was rejected by the locked uv 0.13.5 guard, then the same suite ran under the existing pinned launcher. No test scope, timeout or source pin changed. Receipt-head CI and merge are separate later outcomes.

| Known game | NashConv/2, chips | Turn gain | River gain | Turn share | Turn top-ten share | River top-ten share | Routing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| dry A | 0.105389236 | 0.047291779 | 0.058097457 | 44.87% | 98.15% | 8.86% | split |
| wet A | 0.163257118 | 0.082665971 | 0.080591147 | 50.63% | 69.05% | 5.77% | split |
| dry B | 0.123110472 | 0.091526916 | 0.031583556 | 74.35% | 91.90% | 7.24% | turn dominant |
| wet B | 0.139637445 | 0.065521169 | 0.074116276 | 46.92% | 99.24% | 11.80% | split |

The fixed 50% top-ten rule labels every turn **concentrated** and every river **distributed**. Each game has only 60 positive turn rows but 8,274–8,280 positive river rows. A targeted turn-information or training question is therefore more plausible than treating the largest river row as the whole weakness; the substantial distributed river residual also needs a separate mechanism test. The 60 versus thousands count reflects this fixed restricted game and estimator, not full-game frequency. These four games share a template and are dependent; they provide no unseen transfer or seed uncertainty.

## Representative saved decisions

Each row below is the largest **candidate-ranked** turn or river contribution in that game. `p` and `V` follow the listed legal-action order. Values are chips under an exact optimized best-reply continuation against the candidate's **own saved opponent**. `R` is chance-times-opponent counterfactual reach; `G` is the additive NashConv/2 contribution in chips. The same-index PR #116 control gain in the last column is descriptive because the opponent, reach and continuation differ. No causal single-action swap or universal poker advice follows from these numbers.

| Game/street, seat, exact row | Hole; board | Legal actions | Saved `p` | `R` | Alternative `V` | Candidate `G`; control same-index `G` |
| --- | --- | --- | --- | ---: | --- | --- |
| dry A turn, 1, 3228 | 2d Js; 4c Ks 9d Ts | check / raise 36 / raise 182 | .19429 / .80565 / .00006 | .299976 | -14.227 / -14.346 / -16.827 | .014348; .017948 |
| dry A river, 0, 7278 | Th Qs; 4c Ks 9d Ts Js | check / raise 108 / raise 146 | .07577 / .60558 / .31865 | .003096 | 26.564 / 27.212 / 25.674 | .000834; .000735 |
| wet A turn, 1, 3228 | 9c Ac; 7s 9h 6s 2s | check / raise 36 / raise 182 | .57594 / .42281 / .00126 | .226071 | 11.601 / 11.374 / 8.489 | .011309; .064896 |
| wet A river, 1, 2016 | 2d Ts; 7s 9h 6s 2s 9c | check / raise 36 / raise 182 | .61138 / .38839 / .00022 | .004083 | 13.035 / 13.627 / 4.010 | .000689; .002004 |
| dry B turn, 0, 4824 | 2c 2h; 5c 8s Jh 9c | check / raise 36 / raise 182 | .03329 / .96657 / .00014 | .200000 | -4.235 / -4.403 / -12.249 | .016315; .076606 |
| dry B river, 0, 5688 | 2c 2h; 5c 8s Jh 9c 5d | check / raise 108 / raise 146 | .50601 / .46618 / .02781 | .000790 | 44.036 / 42.449 / 41.795 | .000306; .000523 |
| wet B turn, 1, 3228 | 9d Qs; Ad Kc Jd 9s | check / raise 36 / raise 182 | .41235 / .58737 / .00028 | .249976 | 5.198 / 4.795 / -0.750 | .029774; .120128 |
| wet B river, 0, 4832 | 8d Tc; Ad Kc Jd 9s 2d | check / raise 108 / raise 146 | .00001 / .40252 / .59747 | .003523 | -54.000 / 30.363 / 32.611 | .001235; .000087 |

The top candidate turn rows often mix substantially between check and a smaller raise even where the optimized continuation favors check; dry B row 4824, for instance, checks 3.3% while the check value exceeds the smaller-raise value by about 0.168 chips under this response. The wet B river row instead allocates roughly 40% to the smaller raise although the larger raise has the higher optimized-continuation value in this local accounting. These are diagnostic examples selected by the frozen ranking, not prescriptions for play. The full raw report retains the top five rows per street, PR #129's preselected control-ranked union, exact saved probabilities, prefix and counterfactual reaches, values and same-index control contributions.

## Interpretation and next decision

The observed concentration suggests a separately preregistered **turn-focused mechanism test** using unchanged saved policies and an independently specified control, before changing the representation or training. The test should ask whether residual turn gain is driven by policy mixing/convergence at a small set of exact rows or by information/action abstraction. This report alone cannot separate those causes. River gain is numerically substantial but diffuse, so a single hand patch is unsupported. The PR #129 [pinned OpenSpiel 2.0.2 scalar audit](../results/known-turn-standard-dcfr/native/manifest.json) remains comparison-only; no reference policy was loaded here and no new reference run was made. No default is promoted.

**Direction review.** The weakness is residual exploitability after the 40m DCFR improvement. The new evidence is a full candidate-ranked map: concentrated turn and distributed river gains, with dry B turn dominant. This enables a bounded choice between turn mechanism hypotheses, but does not itself demonstrate better play. A fixed mechanism test is the most useful next step within present permissions because another broad file-I/O investigation would not answer a poker question. A failed exact-report qualification, a later causal counterexample, or evidence that the selected turn rows are numerically unstable would change that direction; no frozen gate is relaxed here.

**Inspection:** `python3 -m json.tool results/dcfr-final-residual-map/report/report.json | less` shows all fixed decisions. For a compact top-row view:

```sh
python3 - <<'PY'
import json
from pathlib import Path
r = json.loads(Path('results/dcfr-final-residual-map/report/report.json').read_text())
for game in r['rows']:
    for street in ('turn', 'river'):
        i = game[street]['top_five_indices'][0]
        d = next(row for row in game['selected_decisions'] if row['exact_info'] == i)
        print(game['game'], street, d['hole'], d['board'], d['legal_actions'], d['candidate_saved_probabilities'], d['candidate_alternative_action_values_chips'], d['candidate_additive_gain_chips'])
PY
```

**Interview check.** Q: What does a row's additive gain measure? A: Its contribution to NashConv/2 against that saved policy's own opponent with optimized continuation. Q: Why can the control's same-index gain differ? A: Its opponent, reach and optimized continuation differ. Q: Does a concentrated turn residual prove a representation defect? A: No; convergence and abstraction are still competing explanations.

Codex assisted with the analysis and report; human hands-on time was not reported.
