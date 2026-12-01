# High-SPR DCFR accounting transfer: fixed two-game result

**Issue #4; December 1, 2026 (Pacific).** This is the one comparison fixed by the [prospective protocol](dcfr-high-spr-accounting-transfer.md) and [machine contract](../configs/dcfr-high-spr-accounting-transfer.json). The tested isolated source fingerprint is `c61bd4ec113f639e43c3f4079ebc2953cc75e1df15aa80996e6ebb04894018a7`. Historical control and DCFR learner updates, exact turn/river information, action abstraction and averaging are unchanged. The adapter independently projects cumulative DCFR mass, enforces the original absolute `1e-12` recurrence guard and strict `<1e-12` saved-policy distance, while retaining the original mass. [PR #138](dcfr-80m-known-template-survey-result.md) remains stopped and inconclusive.

## Fixed result and scope

The single admitted four-path run reached both 20m and 40m charged-node crossings on each arm of both **previously inspected** Phase 3.5 games. The primary readout is exact restricted-game NashConv/2 divided by the loaded four-chip initial pot. NashConv/2 is half the sum of the two players' unilateral best-response gains; smaller is less exploitable in that finite game. Averages are the primary policies. PCG64(0) is metadata: this full-expected trainer consumed no random draw, so there is no seed replication or seed confidence interval.

| Known game | Actual matched 40m work | Signed control average | DCFR candidate average | Candidate minus control | Candidate whole coverage | Candidate recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Dry/OOP high SPR | 40,004,124 | 0.006050202227403684 | 0.0005388360841725448 | -0.005511366143231139 | 1.0 | 0 |
| Wet/IP high SPR | 40,058,284 | 0.0014813120494838738 | 0.0003929817230170496 | -0.0010883303264668243 | 1.0 | 0 |

The frozen rule requires each candidate average at most 0.01 initial pots, coverage at least 0.95, zero recall violations, and both paired differences at most -0.001. All pass, so the **qualified result is positive on these two known, dependent high-SPR games**. The two paired differences have descriptive median -0.0032998482348489816, minimum -0.005511366143231139 and maximum -0.0010883303264668243; these are not independent samples. No unseen-input, full-game or default-policy conclusion follows.

The [raw report](../results/dcfr-high-spr-accounting-transfer/report/report.json) retains all 16 current/average cases and eight matched-work contrasts. At 20m the dry average paired difference was -0.025455909259623266 and the wet average difference -0.003328887505796685 pots. **Wet 20m current regressed** by +0.0007195433737460233 pots, while both arms' 40m current policy scores were zero; these secondary readouts do not replace the frozen 40m-average primary test. The single own grid took 94.666628208 seconds under its 7,200-second cap. Peak worker RSS was 427,409,408 bytes under 1.5 billion; each arm had 9,240 exact information rows on dry and 5,540 on wet, with unchanged corresponding policy-table bytes 6,504,960 and 3,900,160. Post-initial-river coverage at 40m was dry 0.974775 control/0.981411 candidate and wet 0.986974 control/0.993603 candidate.

## Independent and additive checks

All four [audit-admission hosted jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/46649021719) passed before the one pinned OpenSpiel 2.0.2 comparison-only audit. Its [16-scalar archive](../results/dcfr-high-spr-accounting-transfer/native/manifest.json) records maximum own-versus-reference error `1.3322676295501878e-15` chips, strictly below `1e-9`; whole time 50.673/900 seconds and peak RSS 627,867,648 bytes. The installed Apache-2.0 license hash is pinned in the protocol. Reference outputs were never training inputs. All four [audit-head hosted jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/46654206358) then passed before the one fixed report.

The report sums each exact decision row's best-response gain separately by street. The maximum 16-case discrepancy between turn plus river contributions and total exploitability is `2.498001805406602e-16` chips, below `1e-9`; no row exceeded the `-1e-12` numerical negative slack. At 40m average, the decompositions in **chips** were:

| Known game | Arm | Turn gain | River gain | Total gain |
| --- | --- | ---: | ---: | ---: |
| Dry/OOP | Signed control | 0.017281487782095702 | 0.006919321127519171 | 0.024200808909614735 |
| Dry/OOP | DCFR candidate | 0.0014158999256378671 | 0.000739444411052209 | 0.0021553443366901792 |
| Wet/IP | Signed control | 0.004466674503022987 | 0.0014585736949126386 | 0.005925248197935495 |
| Wet/IP | DCFR candidate | 0.001339736560929789 | 0.0002321903311386284 | 0.0015719268920681984 |

The [report archive](../results/dcfr-high-spr-accounting-transfer/report/manifest.json) retains the top three control-40m-average turn and top three river rows per game, tie-broken by exact row index. For each fixed row it shows the same cards/board/legal actions and all arms/readouts at both checkpoints, including saved probabilities, chance-times-opponent counterfactual reach, saved-prefix reach, optimized-continuation alternative-action values, and additive contribution. The opponent is each *same case's saved opponent policy*; continuation is that case's optimized best reply. These rows are exploitability contributions, not causal one-action swaps or universal poker advice. For example, on dry `As 7d 2c 9h`, `Ad Ah` at the top control turn row had control probabilities `[0.0088873, 0.4489630, 0.5421496]` over check, raise to 4 and raise to 198, and additive gain 0.0077741 chips; candidate probabilities were `[0.0088178, 0.5144502, 0.4767321]` with gain 0.0008015 chips under its own saved-opponent/continuation assumptions. The candidate's lower gain does not identify one probability change as its cause.

## Reproduction and limits

Review the [source receipt](../results/dcfr-high-spr-accounting-transfer/source-checks/manifest.json), [proof](../results/dcfr-high-spr-accounting-transfer/proof/manifest.json), [profile](../results/dcfr-high-spr-accounting-transfer/profile/manifest.json), [own admission](../results/dcfr-high-spr-accounting-transfer/admission/manifest.json), [own policies and scores](../results/dcfr-high-spr-accounting-transfer/own/manifest.json), [reference admission](../results/dcfr-high-spr-accounting-transfer/audit-admission/manifest.json), native audit and raw report in that order. The first own archive and its byte-identical layout correction remain in history. The signed and candidate 40m score and decision commands below read the saved report without retraining:

```sh
python3 - <<'PY'
import json
from pathlib import Path
r = json.loads(Path('results/dcfr-high-spr-accounting-transfer/report/report.json').read_text())
for row in r['cases']:
    if row['work_label'] == 40_000_000 and row['readout'] in ('linear_average', 'average'):
        print(row['game'], row['arm'], row['exploitability_fraction_initial_pot'], row['turn_contribution_chips'], row['river_contribution_chips'])
for row in r['diagnostics']:
    if row['control_final_rank_within_street'] == 1:
        print(row['game'], row['street'], row['board'], row['hole'], row['legal_actions'])
        for observation in row['observations']:
            if observation['work_label'] == 40_000_000 and observation['readout'] in ('linear_average', 'average'):
                print(observation['arm'], observation['saved_probabilities'], observation['counterfactual_reach'], observation['alternative_action_values_chips'], observation['additive_contribution_chips'])
PY
```

The games share a public high-SPR setting and were already inspected; they are a bounded development comparison. There is one deterministic trajectory per arm/game. This result cannot isolate a population effect, different public templates or full Hold'em play. PR #138's original guard failure is not repaired by this separate experiment. The [final exact-report receipt](../results/dcfr-high-spr-accounting-transfer/final-checks/manifest.json) binds passing complete base Python 3.11/3.12 suites, optional Python 3.11/3.12 suites, all-file hooks, actual runtime/source guards, and all four passing [report-head hosted jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/46659078473) on `0442ccdd`. Its publication, own hosted receipt gate, solo review and history-preserving merge remain pending at this checkpoint. No default is promoted.

## Interview questions

1. **What does a lower NashConv/2 mean here?** Against each finite-game saved policy, the sum of players' best-response gains is smaller; it is not a live-match win-rate estimate.
2. **Why is the independent OpenSpiel audit needed?** It checks all 16 own scalars against a pinned comparison-only implementation under a strict chip tolerance, without supplying training targets.
3. **Do the turn and river rows prove which action should be taken?** No. Their values assume the case's saved opponent and optimized best-reply continuation; they locate exploitability contributions rather than universal action advice.
