# High-SPR DCFR transfer to four physical inputs

**Issue #4, [PR #141](https://github.com/jimmy-sim/poker-ai/pull/141); December 1, 2026 (Pacific).** The frozen four-input comparison is **inconclusive** under its preregistered poker-strength rule. Exact-report local qualification, report-head hosted CI, the published final receipt and its own hosted check passed; the PR history-merged as `a1e268d3` after an attributed Codex solo review. Separate [post-merge main CI](https://github.com/jimmy-sim/poker-ai/actions/runs/46761534693) passed all four jobs on exact merge `a1e268d3` and is retained independently from the PR receipt. The unchanged exact-turn DCFR candidate improved all four 40m-work average exploitability scores against the unchanged signed linear control, but only **two** gains reached the required `0.001` initial-pot effect size. The rule required at least three, including a dry and wet input. No candidate failed the absolute `0.01`-pot, `0.95` whole-coverage or zero-recall limits. The [prospective protocol](dcfr-high-spr-physical-transfer.md) and [machine contract](../configs/dcfr-high-spr-physical-transfer.json) were published before score-free selection; four first-eligible board/range inputs were frozen before proof, profile, admission or training. These are new physical cards on **two previously inspected public templates**, not unseen-template validation.

## Fixed 40m average readout

Exploitability is restricted-game NashConv divided by two and then by the loaded initial pot, which is 4 chips for each input. Lower is better. Each row is one deterministic seed-0-metadata path per arm at matched charged node work; the four rows share two public templates and are dependent. The raw [own archive](../results/dcfr-high-spr-physical-transfer/own/manifest.json) contains all 20m/40m current and average policies, scores, receipts and event logs; the [fixed report](../results/dcfr-high-spr-physical-transfer/report/report.json) retains all 32 cases and 16 paired contrasts.

| Frozen input (turn board) | Control | Candidate | Candidate − control | Whole coverage | Positive-size gain? |
| --- | ---: | ---: | ---: | ---: | --- |
| Dry A (`8h Qs 2d 9d`) | 0.00021091420469893096 | 0.000006079030577005318 | −0.00020483517412192564 | 1.0 | No |
| Wet A (`8s 9d 6s Tc`) | 0.0025097202009325 | 0.0012628148024563385 | −0.0012469053984761613 | 1.0 | Yes |
| Dry B (`9c 2d As 5c`) | 0.006095135463260903 | 0.00293593934693126 | −0.0031591961163296434 | 1.0 | Yes |
| Wet B (`Kc Js As 6c`) | 0.00011549813836550515 | 0.0000018600516913658272 | −0.00011363808667413933 | 1.0 | No |

The paired median is `−0.0007258702862990435` pot across the four dependent inputs (range `−0.0031591961163296434` to `−0.00011363808667413933`). This descriptive spread is not a confidence interval. Dry B's **20m current** candidate score regressed by `+0.010597291882587206` pot despite its favorable 40m average; all 20m/current outcomes remain in the raw report. The frozen negative trigger was an absolute/coverage/recall failure or a **40m average** paired regression exceeding `+0.001`; neither occurred. Thus the classification is inconclusive, not negative or positive. No threshold was changed after observing the results.

## Qualification and resources

The isolated source at `395a65fd` passed the exact-source full base Python 3.11/3.12 suites, optional 3.11/3.12 suites, Ruff, formatting, strict mypy, all-file hooks and [source-head hosted CI](https://github.com/jimmy-sim/poker-ai/actions/runs/46690970222). The [source receipt](../results/dcfr-high-spr-physical-transfer/source-checks/manifest.json), [one-time selection](../results/dcfr-high-spr-physical-transfer/selection/manifest.json), [fictional proof](../results/dcfr-high-spr-physical-transfer/proof/manifest.json), [24-path profile](../results/dcfr-high-spr-physical-transfer/profile/manifest.json), [separate own admission](../results/dcfr-high-spr-physical-transfer/admission/manifest.json), own results, [reference admission](../results/dcfr-high-spr-physical-transfer/audit-admission/manifest.json) and [native audit](../results/dcfr-high-spr-physical-transfer/native/manifest.json) were published and GitHub-byte-verified in that order, with four-job hosted CI passed at each completed boundary before the next stage. The study ran once in `208.54917845799355/7,200` whole seconds, with maximum worker RSS `463,421,440<1,500,000,000` bytes. The conservative profile forecast was `2×(495.0854441668253+600)=2,190.1708883336505<7,200`. All eight paths completed 40m work, matched their paired charged work at 20m and 40m, and had zero recall violations. Each dry path used 9,240 exact information rows and about 6.50 MB of two-table storage; each wet path used 5,540 rows and about 3.90 MB. No seed-replication claim applies to this deterministic trainer.

Pinned comparison-only OpenSpiel **2.0.2** used the installed Apache-2.0 license SHA-256 `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`. Its separate 32-case admission bound was `630.726<900` seconds. The one independent [32-scalar audit](../results/dcfr-high-spr-physical-transfer/native/manifest.json) finished in `124.74308524999651/900` seconds, peak RSS `690,814,976<1,500,000,000` bytes, and maximum own/reference error `1.554312234475219e-14<1e-9` chips. Reference strategies were never loaded into training or the candidate policy. The fixed report ran in `119.41096070798812/3,600` seconds; its maximum turn-plus-river additive residual was `4.871103520542874e-15<1e-9` chips. All four [report-head hosted jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/46742611276) passed exact `51e6e0be`. The subsequent one exact-report local operator on that same commit passed base Python 3.11 and 3.12 full suites (6,006 passed, 73 skipped, 150 slow deselected each), fixed optional Python 3.11 (2,601 passed) and 3.12 (2,599 passed, two skipped), Ruff, formatting, strict mypy, all-file hooks and pinned pre/post environment, import, launcher, license and source guards. Its [final receipt](../results/dcfr-high-spr-physical-transfer/final-checks/manifest.json) retains complete logs and an initial **packaging-only** failure: invoking the receipt helper with system Python lacked the editable `poker_ai` import; the unchanged helper succeeded with verified base311 without rerunning science or qualification. The receipt was published and GitHub-byte-verified at `ba783f26`; all four [receipt-head hosted jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/46757485732) passed. The history-preserving PR merge did not change the scientific classification. Separate [post-merge main CI](https://github.com/jimmy-sim/poker-ai/actions/runs/46761534693) passed all four jobs on the merge commit; its complete log and JSON persist under ignored `results/runs/dcfr-high-spr-physical-final-20261201/`.

## Representative saved decisions

The report ranks exactly three turn and three river information rows per game by the **control's saved 40m average additive exploitability contribution**, then shows both arms and both work checkpoints. Its 24 selected rows were fixed by that rule, not chosen for favorable candidate examples. The following are two rank-1 rows; values are chips under the **saved opponent and optimized reply continuation**. Counterfactual reach omits the acting player's own action probability. The local alternative-action values are diagnostic under each saved profile and its continuation; comparing them across arms is not a causal action swap or universal poker advice.

| Row | Legal actions | Control 40m average probabilities | Candidate 40m average probabilities | Control → candidate additive contribution (chips) |
| --- | --- | --- | --- | ---: |
| Dry B turn, board `9c 2d As 5c`, hole `3s 4s`, seat 1, pot 4 | check; raise to 4; raise to 198 | `[0.012388, 0.475827, 0.511785]` | `[0.409315, 0.266550, 0.324135]` | 0.003571840 → 0.000583658 |
| Wet A river, board `8s 9d 6s Tc Kd`, hole `Jh Ad`, seat 0, pot 4 | check; raise to 4; raise to 198 | `[0.532193, 0.008810, 0.458998]` | `[0.511075, 0.000922, 0.488003]` | 0.000476067 → 0.000016909 |

For dry B's turn row, control and candidate counterfactual reaches are `0.4997204251290442` and `0.4999893566245807`. Their saved-profile alternative values are `[2.0565942869399456, 2.0811649872395477, 2.0538273956408157]` and `[2.0134570898174107, 2.017057022032798, 2.01440017338693]` chips. For wet A's river row, reaches are `0.007490786216174162` and `0.007541811081563058`; alternative values are `[-2.0, -4.032794704449111, -1.7981538042161447]` and `[-2.0, -3.093425664963113, -2.007121923387119]` chips. The full raw report gives exact saved probabilities, prefix reach, legal actions, row identities, and values for every checkpoint and selected row.

Inspect the same dry B turn decision at 20m and 40m, for current and average policies, from the repository root:

```sh
python3 - <<'PY'
import json
from pathlib import Path
r = json.loads(Path('results/dcfr-high-spr-physical-transfer/report/report.json').read_text())
row = next(x for x in r['diagnostics'] if x['game'] == 'high_dry_oop_b' and x['street'] == 'TURN' and x['control_final_rank_within_street'] == 1)
print({k: v for k, v in row.items() if k != 'observations'})
for item in row['observations']:
    print(item['arm'], item['work_label'], item['readout'], item['saved_probabilities'], item['counterfactual_reach'], item['alternative_action_values_chips'])
PY
```

Change `high_dry_oop_b`/`TURN` to `high_wet_ip_a`/`RIVER` to inspect the river example. The report's row contributions sum to exploitability over the exact restricted game; a single row's local values or contribution should not be presented as whole-game advice.

## Limits and next decision

The four physical inputs came from a preregistered score-free stream but share two historically inspected public templates; they are not independent population samples. The trainer is deterministic and `seed=0` is metadata, not a replication. Whole coverage1.0 does not erase variation in post-initial-river reach coverage, which ranges from about `0.709` to `0.994` for candidate 40m averages. This study does not establish full-game or unseen-template strength, and no default is promoted. After final qualification, the result can justify a **separate prospective** question about why small control baselines yield improvements below the fixed practical effect size; it cannot justify changing this study's threshold or rerunning its inputs.

Three review questions: **What did matched work control?** Equal charged node visits at each checkpoint, not independent randomness or equal wall time. **What did the OpenSpiel audit validate?** The saved exploitability scalars within the preregistered chip tolerance, without training on reference strategies. **Why is the outcome inconclusive despite four favorable directions?** Only two of four paired 40m average gains meet the fixed `0.001`-pot minimum for a positive transfer claim.

Codex assisted. Human time and personal learning were not reported.
