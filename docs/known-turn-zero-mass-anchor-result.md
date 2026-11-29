# Zero-late-mass whole-average fallback: negative known-game result

**Issue #4, [PR #125](https://github.com/jimmy-sim/poker-ai/pull/125); November 28, 2026 (Pacific).** This is the single fixed comparison in the [prospective protocol](known-turn-zero-mass-anchor.md). The candidate copies the unanchored late average wherever its 10m-to-40m legal strategy mass is positive, and copies the same game's published 40m whole average only where that mass is exactly zero. It adds no training. All four inputs were previously inspected dependent development games. The deterministic seed 0 identifies saved paths; it is not an independent replicate.

## Result against both fixed controls

Exact restricted-game NashConv/2 is lower-is-better, divided here by the 36-chip initial pot. Each control and candidate has the same 40,205,562 charged training visits in its source path. Control A (unanchored late average) was scored once in this protocol; Control B (whole average) is the pinned published PR #116 score. The independent audit checked both new policy arms on every game.

| Known game | Candidate | Unanchored A | Whole B | Candidate − A | Candidate − B |
| --- | ---: | ---: | ---: | ---: | ---: |
| dry A | 0.013852601 | 0.013852601 | 0.013575482 | 0 | +0.000277119 |
| wet A | 0.017900743 | 0.017900743 | 0.017677381 | 0 | +0.000223362 |
| dry B | 0.020513731 | 0.020513731 | 0.020656811 | 0 | −0.000143080 |
| wet B | 0.017669122 | 0.017669122 | 0.016751887 | 0 | +0.000917235 |

The candidate range is 0.013852601–0.020513731 pots, median 0.017784932 and worst 0.020513731. The candidate-minus-A median/range are 0/0–0; candidate-minus-B median is +0.000250240 and range −0.000143080 to +0.000917235. All four candidates fail the frozen `<=0.01`-pot absolute condition; none improves by at least 0.001 pots against either control. The frozen classification is **negative**. It does not retroactively change PR #123's failed memory gate or its own inconclusive strength result. No default is promoted.

Candidate and A policy SHA-256 values differ in every game. Exactly zero mass occurs on 3,604/1,888/1,795/3,556 of 8,340 information rows in dry A/wet A/dry B/wet B. All candidate legal rows have coverage 1.0; recall violations are zero. The positive-late-mass *uniform-reach* fractions before fallback are 0.887759/0.966631/0.969807/0.891652 overall and 0.661133/0.851332/0.871747/0.673164 on river. These construction fractions are distinct from final legal policy coverage and do not pass PR #123's separate support rule. The report records per-game turn and river additive best-response gains for all three policies. For candidate and A, those gains are exactly equal by game: dry A turn/river 0.275865/0.222829 chips, wet A 0.353318/0.291109, dry B 0.585641/0.152853, wet B 0.361567/0.274521. This equality is a measured aggregate, not a claim that all action probabilities match.

## Fixed decisions and interpretation

The [report archive](../results/known-turn-zero-mass-anchor/report/manifest.json) retains all 42 previously selected PR #119 turn and river rows. None of these 42 rows changes between candidate and A; do not infer that no other rows changed. For example, on dry A, board `4c Ks 9d Ts`, seat 1 with `5h 7h`, the legal turn actions are check / raise-to-36 / raise-to-182. Candidate and A save probabilities 0.436445/0.557139/0.006415, counterfactual reach 0.199908, and alternative-action values −17.155502/−17.635105/−23.092292 chips. The row's additive best-response accounting is 0.030515 chips. On the `8c` river with `Th Qs` in seat 0, legal check / raise-to-108 / raise-to-146 probabilities are 0.190267/0.064816/0.744917, counterfactual reach 0.004296 and action values −4.567951/−7.286668/−5.838291 chips. Each policy has its **own opponent, reach and optimized best-response continuation**. These are policy-specific diagnostic values, not causal gains from changing one action or universal poker advice. The selected rows do not identify why the changed zero rows leave aggregate exploitability equal; a new prospective diagnostic would be required to distinguish reach, best-reply insensitivity and numerical cancellation.

Inspect the same saved rows without retraining:

```sh
python3 - <<'PY'
import json
from pathlib import Path
report = json.loads(Path('results/known-turn-zero-mass-anchor/report/report.json').read_text())
for row in report['selected_decisions']:
    if row['game'] == 'collision_medium_dry_oop_a' and row['street'] in ('TURN', 'RIVER'):
        print(row['street'], row['board'], row['hole'], row['legal_actions'])
        for arm in ('whole', 'unanchored', 'candidate'):
            print(' ', arm, row[arm])
        if row['street'] == 'RIVER':
            break
PY
```

## Evidence, gates and limits

The [own archive](../results/known-turn-zero-mass-anchor/own/manifest.json) retains eight fresh scores, four candidate snapshots, source/lock/hardware identities, serial child ownership, all per-game times and memory. Its one parent took 124.921 seconds (<900); maximum child peak RSS 675,430,400 bytes (<1.5 billion). The [comparison-only OpenSpiel 2.0.2 audit](../results/known-turn-zero-mass-anchor/native/manifest.json) took 84.529 whole seconds (<900), maximum child peak RSS 851,214,336 bytes, and maximum scalar difference `7.105427357601002e-15` chips (strictly <`1e-9`). The installed Apache-2.0 license SHA-256 is `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`. Own bytes were published and GitHub byte verified before any OpenSpiel call; no reference strategy entered construction or training. The fixed report took 54.209 seconds (<900). Proof, profile, both compute admissions and exact-source qualification are separately archived under `results/known-turn-zero-mass-anchor/`.

Only four related known restricted games and one deterministic source path per game were tested. There is no seed confidence interval, unseen-board transfer or full-game strength claim. Early source qualification interruptions, hook version failure and packaging mismatch remain in the source receipt. Final exact-report local/optional/hosted qualification and PR review are recorded separately after this report publication.
