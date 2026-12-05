# Four known saved-policy spots: fixed-opponent result

**December 5, 2026 (PST). Outcome: inconclusive for DCFR superiority; playable capability qualified, pending final report-head CI and review.** [Issue #156](https://github.com/jimmy-sim/poker-ai/issues/156) and [PR #157](https://github.com/jimmy-sim/poker-ai/pull/157) follow the [prospective protocol](saved-policy-multispot-evaluation.md) committed at `f459a7e2` before these outcomes. Four previously studied PR #137 medium out-of-position turn games are supported: dry A (`4c Ks 9d Ts`), wet A (`7s 9h 6s 2s`), dry B (`5c 8s Jh 9c`), and wet B (`Ad Kc Jd 9s`). Each uses its exact authenticated own 80m DCFR average as the playable policy and its matched signed 80m average as the comparison control. These are known finite subgames, not unseen boards or complete Hold'em.

## Fixed comparison

The one published [raw own evaluation](../results/saved-policy-multispot/evaluation/pairs.jsonl) has all **6,144 pairs / 12,288 hands**: 128 paired deals in each of four PCG64 seed blocks (`20261251`–`20261254`) for every spot and opponent. Both arms replay the same sampled physical hands and future river, with separately reset action streams. The opponents use only seat 0's legal observation: passive check/call, pressure largest supported raise or check/call, and uniform supported-action sampling. Seat 1's return is final stack minus 200 chips, including its half of the 36-chip root pot; the other seat's return sums to zero. The [machine report](../results/saved-policy-multispot/report/report.json) authenticates the committed raw SHA-256 `ce0b7b6fc8f1dae40e755bbca232f431777fa75a1e3da4505916306c667a9934`, requires the full fixed grid, and retains exact values.

Each cell has **512 pairs**. Means are seat-1 chips and, in parentheses, 36-chip root pots. Δ is DCFR minus signed control in pots. Intervals are the preregistered two-sided 95% Student-t intervals over the four 128-deal block means; these quantify deal/action sampling conditional on these games and opponents.

| Spot | Opponent | Control chips (pots) | DCFR chips (pots) | Paired Δ pots | 95% CI pots |
|---|---|---:|---:|---:|---:|
| dry-a | passive | 17.332 (0.4814) | 17.305 (0.4807) | -0.0008 | [-0.0767, +0.0752] |
| dry-a | pressure | 55.344 (1.5373) | 55.344 (1.5373) | +0.0000 | [+0.0000, +0.0000] |
| dry-a | uniform | 37.023 (1.0284) | 37.973 (1.0548) | +0.0264 | [-0.2865, +0.3392] |
| wet-a | passive | 40.047 (1.1124) | 37.977 (1.0549) | -0.0575 | [-0.1245, +0.0095] |
| wet-a | pressure | 12.215 (0.3393) | 8.809 (0.2447) | -0.0946 | [-0.2231, +0.0338] |
| wet-a | uniform | 21.715 (0.6032) | 17.949 (0.4986) | -0.1046 | [-0.4534, +0.2442] |
| dry-b | passive | 11.184 (0.3107) | 11.039 (0.3066) | -0.0040 | [-0.1182, +0.1102] |
| dry-b | pressure | 5.613 (0.1559) | 8.164 (0.2268) | +0.0709 | [-0.1520, +0.2937] |
| dry-b | uniform | 10.336 (0.2871) | 5.434 (0.1509) | -0.1362 | [-0.2266, -0.0457] |
| wet-b | passive | 60.367 (1.6769) | 60.016 (1.6671) | -0.0098 | [-0.0227, +0.0031] |
| wet-b | pressure | 51.961 (1.4434) | 56.996 (1.5832) | +0.1399 | [+0.0366, +0.2431] |
| wet-b | uniform | 45.090 (1.2525) | 48.125 (1.3368) | +0.0843 | [-0.0980, +0.2666] |

The next table gives all four paired Δ block means in seed order, DCFR and control return win/tie/loss counts against the fixed opponent, and pairwise DCFR-better/equal/worse counts. A return win means positive root-relative chips, not a full-game match win. Most pairs have equal returns because these policies often take the same path.

| Spot | Opponent | B1 | B2 | B3 | B4 | DCFR W/T/L | Control W/T/L | Paired better/equal/worse |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| dry-a | passive | +0.0234 | -0.0412 | -0.0399 | +0.0547 | 225/19/268 | 225/19/268 | 11/485/16 |
| dry-a | pressure | +0.0000 | +0.0000 | +0.0000 | +0.0000 | 211/6/295 | 211/6/295 | 0/512/0 |
| dry-a | uniform | +0.1337 | -0.1858 | +0.2431 | -0.0855 | 237/6/269 | 240/7/265 | 15/481/16 |
| wet-a | passive | -0.0486 | -0.0855 | -0.0017 | -0.0942 | 328/21/163 | 328/21/163 | 19/457/36 |
| wet-a | pressure | -0.1814 | -0.0473 | -0.0078 | -0.1419 | 83/0/429 | 91/0/421 | 4/496/12 |
| wet-a | uniform | -0.4097 | +0.0868 | -0.1107 | +0.0152 | 175/2/335 | 181/2/329 | 17/471/24 |
| dry-b | passive | +0.0239 | -0.0864 | +0.0799 | -0.0334 | 204/1/307 | 204/1/307 | 16/476/20 |
| dry-b | pressure | +0.2049 | +0.1024 | -0.1263 | +0.1024 | 89/0/423 | 78/0/434 | 21/475/16 |
| dry-b | uniform | -0.1892 | -0.1814 | -0.0868 | -0.0872 | 121/0/391 | 126/0/386 | 12/474/26 |
| wet-b | passive | -0.0069 | -0.0165 | +0.0004 | -0.0161 | 337/48/127 | 337/48/127 | 8/493/11 |
| wet-b | pressure | +0.1024 | +0.1024 | +0.1181 | +0.2365 | 192/0/320 | 176/0/336 | 16/491/5 |
| wet-b | uniform | -0.0004 | +0.0239 | +0.2517 | +0.0621 | 253/3/256 | 236/3/273 | 21/478/13 |

Across 12 equally weighted cells, the paired mean is **−0.0071705 pot**. Equal-weight block means are −0.0290075, −0.0273799, +0.0266565, and +0.0010489 pots; their interval is **[−0.0492413, +0.0349003]**. Only **4/12** cell means favor DCFR, and dry B versus uniform has an upper interval bound of **−0.0457 pot**, below the frozen −0.01 regression screen. Wet B versus pressure has a favorable interval, but the positive aggregate rule fails; the negative aggregate rule also fails because the aggregate interval spans zero. The registered classification is therefore **inconclusive**, with a retained cell-level regression. No policy was tuned, deal or seed removed, threshold changed, or second evaluation run started.

## Qualification, resource use, and playability

The [source receipt](../results/saved-policy-multispot/source-checks/receipt.md) binds exact source `0c9f240a` and the four-module digest `9e7b317cd1e40911dea3161779c8bf4d7222f76ae9b5e3311fd4b74d128255ec`. The full clean-head `make check` passed Ruff, format, strict mypy and **6,042 tests** (73 skipped, 150 slow deselected) in 995.51 seconds; 36 focused real-archive/Terminal tests, all-file hooks, 1,000/1,000 optional engine traces, and [source CI](https://github.com/jimmy-sim/poker-ai/actions/runs/47508803077) passed. [Receipt-head CI](https://github.com/jimmy-sim/poker-ai/actions/runs/47510761596) also passed. The Documents-based 40-minute preparation timeout, interrupted focused read and initial offline optional-package setup failure are retained separately; none is treated as a pass. Final report-head checks and hosted CI are tracked separately below when complete.

The score-blind [profile](../results/saved-policy-multispot/profile/result.json) used 192 pairs and **42.3345 seconds** total, with four-tree load **42.1617 seconds**, hand work **0.0979 seconds**, peak RSS **579,223,552 bytes**, and an empty raw file. The separately published [admission](../results/saved-policy-multispot/admission/result.json) computed the frozen bound `2L + 64H + 120 = 210.5896 < 900` seconds. The one evaluation used **45.0301 seconds** total, with load **41.8636 seconds**, hand work **3.0744 seconds**, and peak RSS **578,715,648 bytes**, below the 900-second and 1.5-billion-byte limits. These times are measured execution; hosted waiting and local environment stalls are separate.

First-process prompt timings on the same Mac mini and isolated Python were **10.566s dry A, 10.519s wet A, 10.698s dry B, 10.699s wet B** (one launch each; [probe](../results/saved-policy-multispot/report/startup_probe.py) and [raw timings](../results/saved-policy-multispot/report/startup.json)). The selected spot alone is loaded, but full archive/source authentication makes first launch noticeably slow. Verification is not skipped. The interface keeps baseline mode, hides bot cards until showdown, shows exact supported actions, conserves payouts, and rejects unsupported states or raise sizes without a fallback. No practice installation or permanent `poker` shortcut changed.

To try the feature in a checkout after `make setup`:

```sh
.venv/bin/python scripts/play_heads_up.py --mode saved-spot --spot dry-a --seed 7
.venv/bin/python scripts/play_heads_up.py --mode saved-spot --spot wet-a --seed 7
.venv/bin/python scripts/play_heads_up.py --mode saved-spot --spot dry-b --seed 7
.venv/bin/python scripts/play_heads_up.py --mode saved-spot --spot wet-b --seed 7
```

Type `quit` at the prompt. Omit `--spot` for dry A; omit `--mode saved-spot` for the unchanged baseline. `--spot` with baseline mode or an unsupported action/size is rejected. The [interface guide](saved-policy-spot-play.md) explains scope and menus.

## Limits and direction

This is an opponent-play simulation on four dependent, known, finite turn-start games and three scripted opponents, not evidence of unseen-board transfer, a competitive full-game agent, or independent training-seed replication. The t intervals use only four random deal/action blocks; their sampling dependence and the fixed range/board cohort limit interpretation. The result does not support promoting DCFR as a default. It also does not show that the signed control is generally better; one opponent/spot cell has a clear regression while several are uncertain or identical.

**Direction review:** The weakness was uncertainty about whether qualified strategy differences translate into actual decisions against fixed legal opponents. This milestone shows playable four-spot coverage and reveals a dry-B/uniform loss and mixed wet-B behavior despite prior exploitability gains. It enables retaining the capability without a superiority claim and asking, in a separate future milestone, whether authenticated policies can cover and be evaluated on genuinely uninspected board/range inputs. Within existing permissions, that broader coverage question is more decision-relevant than another infrastructure benchmark. The inconclusive aggregate and cell regression change direction away from default promotion or simply expanding the same known-case fixed-opponent study. No new experiment is started here.

**Review questions.** (1) Why pair deals? Both policies face the same sampled cards and future river, reducing chance noise while allowing their actions to diverge. (2) What does the interval cover? Monte Carlo deal/action variation for these four fixed blocks and games, not variation from retraining or poker populations. (3) Why can the software ship with an inconclusive score? Software correctness and strength superiority were separate prospective criteria; the restricted interface can be useful without claiming DCFR is a better default.

Final report-head local/hosted checks, review, merge state and any remaining jobs are tracked on [PR #157](https://github.com/jimmy-sim/poker-ai/pull/157) and in the durable capability handoff; this dated measurement report does not retroactively certify those later gates.
