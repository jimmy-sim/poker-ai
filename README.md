# Poker AI

[![CI](https://github.com/jimmy-sim/poker-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/jimmy-sim/poker-ai/actions/workflows/ci.yml)

I'm developing a poker simulator and learning agents to explore how strategies
improve, where they fail, and how to measure the difference. My long-term goal is
to make the Hold'em agent stronger and understand the decisions it learns.

**Competitive full-game Hold'em strength has not been established.** The current
agents are research prototypes, with most experiments in small, specified games.

## Current work and research history

The main question in [issue #4](https://github.com/jimmy-sim/poker-ai/issues/4) is
what information a sampled learner needs. Can a smaller description of the cards
preserve important decisions? How much of a weakness comes from lost information,
and how much from training?

[One saved river example](docs/river-distinction-diagnosis.md) gives the agent a
full house on two boards, yet the best reply to the same saved opponent switches
between folding and calling. A hand-category label misses the distinction. The
experiments test richer descriptions at fixed training work, then inspect the
remaining mistakes. The [full-expectation study](docs/medium-dry-full-expectation-result.md)
improved two already known river spots against its sampled control. The later
[four-game clipped-regret test](docs/known-turn-clipped-transfer-result.md)
was negative under its frozen strength gates. A
[saved-policy diagnosis](docs/exact-turn-residual-concentration-result.md)
stopped at its input gate before it could classify where exact-turn
decision losses concentrate.
The [standard DCFR test](docs/known-turn-standard-dcfr-result.md) improved
all four frozen known exact-turn games at matched 40m work and passed its
original absolute and paired gates. These finite known-game results do not
establish unseen or full-game strength.

## What currently works

The Python package includes an immutable 2–6-seat Hold'em engine with side pots,
5–7-card evaluation, and exact and Monte Carlo equity. Learning code covers CFR
variants for Kuhn and Leduc, sampled CFR for heads-up Hold'em, card/action
abstractions, and resumable checkpoints. Evaluation includes independent solver
comparisons, duplicate-deal matches, and a recorded public API pilot.
[Bayesian opponent modeling and conditional risk analysis](docs/phase5-extensions.md) are
separate extensions. Research agents currently play heads-up.

<a id="architecture-and-current-strength-work"></a>

## Architecture

```mermaid
flowchart LR
    Cards[Cards and evaluator] --> Engine[Hold'em engine]
    Engine --> Training[CFR and sampled CFR]
    Abstraction[Card and action abstractions] --> Training
    Training --> Checkpoint[Saved average strategies]
    Checkpoint --> Evaluation[Matches and spot metrics]
    Engine --> Export[Finite-game export]
    Export --> Reference[OpenSpiel comparison]
    Reference --> Audit[Independent metric checks]
    Evaluation --> Audit
```

Reference strategies never enter training. The [roadmap](docs/roadmap.md) connects
these components to the original development plan and continuing research.

## Validation and results

| Study | Result and scope |
| --- | --- |
| [Hand evaluation](docs/phase1-verification.md) | Zero disagreements with Treys across all 2,598,960 five-card hands and 2,000,000 seeded six/seven-card samples. The latter checks are sampled. |
| [Toy-game solvers](docs/phase2-solvers.md) | Maximum matched-iteration exploitability disagreement with OpenSpiel: 1.39e-16 ante chips/hand on the configured Kuhn and Leduc runs. |
| [Compact sampled representation](docs/compact-sampled.md) | Harder known game's median exploitability: 2.390% of the initial pot, exceeding the fixed 1% target. This candidate failed its accuracy test. |
| [Full expected river updates](docs/medium-dry-full-expectation-result.md) | On the already known medium/dry spot at 10m charged work, exact restricted-game exploitability was 0.6700% of the initial pot versus 3.5656% for the fixed B4 control median. The frozen two-known-spot rule passed; generalization and full-game strength remain untested. |
| [Standard DCFR exact-turn update](docs/known-turn-standard-dcfr-result.md) | On four already known dependent dry/wet medium games at matched 40m work, candidate final average exploitability was 0.293%–0.453% of the initial pot versus 1.358%–2.066% for the frozen control. All original gates passed; independent scalar audit agreed within `8.89e-15` chips. Unseen transfer and full-game strength remain untested. |
| [Duplicate-deal evaluation](docs/phase4-evaluation.md) | 36,000 simulated hands, 1,000 independent deck clusters, and no positive advantage confirmed across six opponents by the primary familywise test. Its low power leaves uncertainty. |

Exploitability measures vulnerability to a best response in the specified game;
lower is better. Reports use NashConv/2, normalized by the starting pot for
postflop percentages. It is different from full-game win rate. The linked reports
retain all controls, failed outcomes, assumptions, and reproduction instructions.
Gameplay is limited to simulation and permitted public bot benchmarks.

## Development

Install Git, Make, and [uv](https://docs.astral.sh/uv/getting-started/installation/)
**0.13.5**, then:

```sh
git clone https://github.com/jimmy-sim/poker-ai.git
cd poker-ai
make setup
make check
```

Setup uses the committed lockfile. Checks cover lint, formatting, strict typing,
and fast tests; long validation runs are separate. Python 3.11 and 3.12 are pinned
in CI. See [CONTRIBUTING.md](CONTRIBUTING.md) for the development workflow and
individual reports for optional dependencies and historical checkouts.

### Play a practice hand

On the locally installed practice setup, type `poker` from any Terminal folder.
Its menu offers the four qualified saved DCFR spots, complete baseline play,
and quit. The saved spots are restricted turn/river situations, not a trained
full-game agent. After a completed saved-spot hand, you may review the bot's
saved action probabilities and sampled actions; this is not an optimality
judgment. The menu opens without loading a policy; selecting a spot
shows a loading notice while its published archive is authenticated. Explicit
commands such as `poker --mode baseline`,
`poker --mode saved-spot --spot wet-b --seed 7`, and `poker --help` bypass the
menu. In a repository checkout, use
`.venv/bin/python scripts/play_heads_up.py --mode menu` for the same menu.

Use `poker --save` to opt into a readable local session history while keeping
the normal menu. The command prints the unique file path under
`~/Library/Application Support/poker-ai/sessions/`; completed hands are written
after settlement, including the saved-policy decision review even if you
decline the on-screen review. An unfinished hand is omitted. Plain `poker`
does not save history. Open the newest file with
`open -t "$(ls -t "$HOME/Library/Application Support/poker-ai/sessions/"*.txt | head -1)"`.

```sh
.venv/bin/python scripts/play_heads_up.py
```

Play complete heads-up hands against an existing heuristic baseline. This does
not load the trained restricted-spot research policies. Use `--bot always_call`
for a passive opponent or `--bot random` for a random legal-action baseline.
Enter `fold`, `check`, `call`, or `raise 12`; a raise is the **total** street
commitment, not twelve extra chips. The prompt shows legal bounds. `quit` exits.
Dashed move dividers and new-hand/result banners keep the action easy to follow.

Blinds are 1/2, stacks reset to 200 each hand, and the button alternates. Opponent
cards are revealed at showdown and stay hidden after a fold. Use `--seed 7` to
repeat the same session given the same actions, or `--stack 100` for shorter
stacks. Results are practice chips, not an estimate of playing strength.

### Play a saved research-policy spot

```sh
.venv/bin/python scripts/play_heads_up.py --mode saved-spot --seed 7
.venv/bin/python scripts/play_heads_up.py --mode saved-spot --spot wet-a --seed 7
```

This **restricted-spot research-policy play** loads one authenticated PR #137
80-million-work DCFR average. Choose `dry-a` (the default), `wet-a`, `dry-b`,
or `wet-b`; all four are known medium out-of-position turn games. You play
seat 0 against the saved seat-1 policy from the chosen game's weighted
physical-card ranges, with 36 chips in the pot and 182 behind each player.
Only the published check/call, pot-size raise, and all-in abstraction is
available. The bot sees its own cards and public actions, never yours; its
cards remain hidden except at showdown. Missing archives, unsupported states,
and actions outside the saved policy stop with an error rather than selecting
a baseline action. See the [scope and verification record](docs/saved-policy-spot-play.md).
This mode is not a full-game trained agent. The [fixed-opponent evaluation
protocol](docs/saved-policy-multispot-evaluation.md) and its [inconclusive
four-spot result](docs/saved-policy-multispot-result.md) document the separate
conditional play comparison; interactive hands are not a strength estimate.

### Read one local Poker Now screenshot

On the separately installed Mac practice setup, run `poker-image "/path/to/image.png"`
from any folder. The command uses local Apple Vision OCR and simple card/dealer
shape checks on one explicitly selected image. It prints a draft table state,
asks which seat is yours, and lets you correct fields before confirming. Use `?`
when a field or seat is unknown. Add `--user-folded` if you already folded;
that separate report yields “No current action needed.” Action buttons alone
do not establish whose turn it is. To save confirmed observations, answer `y`
at the final prompt or pass `--export "/path/to/new-state.json"`. Automatic
exports go to `~/Library/Application Support/poker-ai/screenshot-states/` as
private, unique JSON files. The JSON keeps image observations, your report,
corrections, and the confirmed state separate. The selected image is not copied.

This is a manual, local import for play-money study, tested on two related
Poker Now layouts. Small or darkened text/cards may stay unknown; check every
field before saving. It does not watch the screen, connect to a table, infer
missing betting history, provide move advice, or use the saved heads-up policies.
In a checkout with the helper compiled beside the Python script, run
`.venv/bin/python scripts/poker_now_reader.py IMAGE`.

### Review a screenshot beside its table state

On the separate local Mac installation, run `poker-review` from any Terminal
folder. It opens a compact page on `127.0.0.1` only. Select or drop one PNG/JPEG,
review the image beside the reader's draft, identify your seat, correct fields,
then validate and save. Reopen a prior JSON from the page without repeating OCR.
Close the browser tab **and press Ctrl+C in the Terminal** to stop the local
server. The existing `poker` and `poker-image` commands remain separate.

The page labels image observations, inferences, user reports, corrections and
unknowns. An editable field is not proof that OCR read it correctly. It does not
infer whose turn it is from buttons, reconstruct betting history or provide
move advice. Saved JSON uses unique mode-0600 files in
`~/Library/Application Support/poker-ai/screenshot-states/`. The image remains
in memory for the current session; **keeping a private image copy is an
explicit, unchecked option** when saving. Without that copy, a reopened state
is still editable but its image preview is unavailable. Missing or damaged
copies are reported without losing the saved state. Personal images and local
state never go to a hosting service.

### Calculate one offline turn or river all-in call

On the separately installed Mac setup, run this complete synthetic **turn**
example from any Terminal folder:

```sh
poker-call --hero As Ad --board 2c 3d 4h 5s --pot 60 --call 20 --range 'QcQd:2,AhKd:1,6c7d:1,AsKh:3' --single-pot-chip-ev
```

`AsKh` is blocked by hero's ace. The other three physical hands each have 44
legal river cards after both hands and the four-card board are removed, giving
132 hand/river worlds. The calculator first normalizes the surviving hand
weights 2:1:1, then deals each hand's remaining river uniformly. For `QcQd`,
38 rivers win and six tie (the four sixes and two remaining aces put a straight
on the board). `AhKd` ties on all 44 and `6c7d` loses on all 44. The result is
43.181818% win, 31.818182% tie, 25% loss and **59.090909% equity**. Calling
20 into a current contestable pot of 60 has 25% break-even equity and
`(13/22)*(60+20)-20 = +27.272727` incremental chips. This is complete
enumeration under the supplied range, not proof that the range is correct.

The original **river** example remains:

```sh
poker-call --hero As Ad --board 2c 3d 4h 5s 9c --pot 60 --call 20 --range 'QcQd:2,AhKd:1,6c7d:1' --single-pot-chip-ev
```

The range lists **physical** opponent two-card hands and nonnegative weights;
`QcQd:2` has twice the raw weight of a `:1` hand. Cards use `T` for ten and
`c/d/h/s` for suits. Alternatively, `--range-file path.json` reads
`{"hands":[{"cards":["Qc","Qd"],"weight":2}]}`; each physical combination
appears once, in either card order. These weights must reflect what the opponent
could hold **after reaching this betting action**. The command removes hands
blocked by hero or the board and renormalizes the legal weights; it never
supplies a missing or empty range.

For the example, two weighted wins, one tie and one loss give 50% win, 25% tie,
25% loss, and 62.5% equity. With 60 chips already in the pot and 20 more to
call, break-even equity is 20/(60+20) = 25%. Fold EV is zero and call EV is
`0.625*(60+20)-20 = +30` **incremental hero chips**, so this one supplied
range favors a call. The equal-weight split of a tie is included. Previously
committed chips are sunk; these numbers are not the research subgame-root
returns. At absolute call-EV magnitude at most `1e-9` chip, the command reports
“indifferent within tolerance.” In a checkout, use
`.venv/bin/python scripts/poker_river_call.py` with the same arguments.

`--single-pot-chip-ev` is a required assertion that this is heads-up, the turn or river
all-in call closes betting, P is the **single contestable pot before hero calls**
and includes only the opponent's matched all-in contribution, C is hero's
additional call, and chip EV is the intended objective. The calculator checks
finite positive P/C and P >= C, but those numbers cannot prove the absence of
side pots, unmatched excess or tournament-payout effects. Do not use it when
those facts are unresolved. It does not infer a range or call amount from a
screenshot, connect to a game, model future actions, or give general strategy.
Confirmed screenshot JSON is not auto-imported: its board may be incomplete and
it does not reliably establish this call amount, range or pot accounting.
Use it only for historical or simulated hands, away from live tables.

### Explore the project

```sh
.venv/bin/python scripts/inspect_public_board.py Ac Kc 2d 7c 7d
.venv/bin/python scripts/inspect_compact_information.py --interactive
.venv/bin/python scripts/report_suit_pipeline.py
```

These show a board representation, browse saved strategy decisions (`q` quits),
and read the latest validation-cost result. They do not start training.

## Layout

Core code is in [src/poker_ai](src/poker_ai/), with [tests](tests/),
[experiment configs](configs/), and [entry scripts](scripts/). Reviewed evidence
lives in [results](results/); generated runs and checkpoints are normally ignored.

## Reading further

- [Learning journal](docs/learning-journal.md): plain-English explanations and separately recorded personal practice.
- [Work log](docs/work-log.md): dated changes, experiments, checks, and PRs.
- [Solver comparisons](docs/solver_validation.md): methods, licenses, results, and limitations.
- [Interview notes](docs/interview-guide.md): verified project claims and technical questions.

The [original packaging report](docs/phase6-verification.md) and
[runtime-record correction](docs/ci-runtime-correction.md) preserve earlier
snapshots and corrections. Current checks are in [GitHub Actions](https://github.com/jimmy-sim/poker-ai/actions).

## Assistance and references

Codex has assisted with implementation, testing, experiment execution, and writing.
Specific attribution remains in the journal and work log. Treys and PokerKit
supply mechanics checks; OpenSpiel supplies reference algorithms and game values.
Versions and licenses are recorded in the [mechanics](docs/phase1-verification.md)
and [solver-validation](docs/solver_validation.md) reports.

## Recorded study summaries

The sections below are maintained by the existing report generators. They keep
complete summary tables and their qualifications available without making the
front page a running experiment log.

<details>
<summary>Expand generated solver, evaluation, public-pilot, and extension summaries</summary>

<!-- SOLVER_VALIDATION_RESULTS_BEGIN -->
### Reproduced external-solver comparison

Exact-game CFR variants matched OpenSpiel 2.0.2 within **1.39e-16 ante chips/hand** exploitability at matched iterations.

Five **turn subgames**, two physical combos per player, matched full-pot/all-in actions. Primary own agent: eight potential buckets, 1,000 global self-play iterations, three fixed seeds. Entries below are seed means; raw reports include seed ranges, node frequencies, hand-class EVs and all ablations.

| Turn subgame | Action gap (pp) | Turn / river (pp) | Own exploit. / pot | Hero EV gap vs ref. / pot | Trained-policy reach |
| --- | ---: | ---: | ---: | ---: | ---: |
| dry_high_oop | 37.23 | 37.23 / 37.83 | 10.6715 | -0.5874 | 58.3% |
| wet_high_ip | 34.64 | 34.64 / 37.24 | 11.0141 | -0.2263 | 58.3% |
| dry_low_oop | 49.98 | 49.98 / 34.15 | 0.1650 | -0.0930 | 8.3% |
| wet_medium_oop | 31.05 | 31.19 / 30.81 | 1.2075 | -0.3209 | 5.1% |
| dry_medium_ip | 31.29 | 44.44 / 24.92 | 0.4896 | -0.1930 | 0.0% |

Action gap is reference-reach-weighted per-node action MAE, in percentage points. Exploitability is NashConv/2; EV compares the hero policy against the same reference opponent. Pot-normalized EV gaps use root-pot units. These are exact restricted-game expectations, not measured full-game win rates.

Own restricted exploitability exceeds the reference in 5/5 spots; hero EV against the same reference opponent is lower in 5/5. Trained-policy coverage spans 0.0–58.3% of reference decision reach; the rest uses explicit uniform fallbacks. Three training seeds do not establish a population confidence interval.

![Root strategy by the two configured hand classes](results/solver-validation/strategy-heatmap.png)

Reproduce: `make validate-solvers` (minutes on the recorded Mac; optional solver/evaluator/plot dependencies are installed from the lockfile). No commercial solver data are used. See [the technical writeup](docs/solver_validation.md) for methodology, licenses, convergence, diagnostics and limits.
<!-- SOLVER_VALIDATION_RESULTS_END -->

<!-- EVALUATION_RESULTS_BEGIN -->
### Local duplicate-deal evaluation

**36,000 simulated hands**, six fixed opponents, 3 frozen own training seeds. The same **1,000 independently drawn decks** are reused across both seats, fixed agents and opponents; each comparison has N=1,000 independent clusters. It does not have one independent sample per hand or per training seed. Stakes: 100bb; matched full-pot/all-in grid.

| Opponent | mbb/hand | Approx. 95% CLT CI | Conservative 95% Hoeffding CI | Adjusted p bound | Paired variance ratio |
| --- | ---: | ---: | ---: | ---: | ---: |
| random | +2400.6 | [+1100.4, +3700.8] | [-6188.8, +10990.0] | 1 | 0.505 |
| always_call | +1953.5 | [+517.9, +3389.1] | [-6635.9, +10542.9] | 1 | 0.192 |
| always_raise | +4051.6 | [+2373.4, +5729.8] | [-4537.8, +12641.0] | 1 | 0.418 |
| tight_aggressive | -2508.6 | [-3349.9, -1667.3] | [-11098.0, +6080.8] | 1 | 0.729 |
| equity | -9201.3 | [-10447.1, -7955.6] | [-17790.7, -611.9] | 0.174 | 0.511 |
| openspiel_ismcts | +1206.8 | [+63.9, +2349.7] | [-7382.6, +9796.2] | 1 | 0.457 |

Predeclared six-opponent family test: **0/6 positive advantages and 0/6 nonzero means pass** the conservative Bonferroni–Hoeffding criterion. Pointwise approximate CLT intervals suggest differences, but they are not the predeclared primary significance rule. Failure of that test does not establish zero advantage; its worst-case bound has low power at this N. Point-estimate losses occur against tight_aggressive, equity. The small ISMCTS opponent is a limited search baseline, not an equilibrium strategy or competitive poker benchmark.

Estimated paired/covariance-omitted variance ratios: **0.192–0.729**. This is the documented variance-reduction alternative to AIVAT; no AIVAT estimator or independent unpaired-match experiment is claimed. All raw hand records, own fallback counts, seed results and failures are retained.

![Win rates and pointwise intervals](results/evaluation/winrate-intervals.png)

Reproduce with `make evaluate-agents`; `make report-evaluation` re-audits and renders existing raw results without replaying matches. See [the evaluation writeup](docs/phase4-evaluation.md) for policy definitions, reference license/rule checks and limitations. No real-money client is used.
<!-- EVALUATION_RESULTS_END -->

<!-- PUBLIC_PILOT_BEGIN -->
### Public Slumbot protocol pilot

The predeclared **100-hand** anonymous 200bb pilot completed with **-345.50bb net** (**-3,455 mbb/hand**). The approximate IID 95% interval is [-11,315, 4,405] mbb/hand; the much wider conditional-IID Hoeffding interval is [-57,779, 50,869]. Both contain zero. Server independence is unverified: this is an API and translation pilot, not evidence of a winning agent.

All 100 settlements replay offline, including 95 independently checked fold settlements. The remaining showdown outcomes use server net winnings; no opponent-card showdown verification is claimed. Saved average rows were found at 141/155 decisions (91.0%); 11 unseen and 3 unaveraged rows used fallback. There were no shadow/depth failures, 0 decisions with clipped raises and 0 with unavailable raise mass. However, 73/155 decisions had nonzero history-size approximation, and 55/141 decoded distributions had nonzero output-grid approximation. Legal translation does not preserve strategy or EV.

The server controls deals and its unreported policy version, so the live outcomes cannot be reproduced from client seeds. Sanitized logs reproduce recorded accounting and statistics. No API results train or update the agent; this pilot remains separate from open-source solver validation and the 100bb duplicate study.

Recorded evidence: `results/slumbot/public-pilots/pilot-20261103T072514.940829Z.json`. Re-render and verify without network: `uv run --locked python scripts/render_public_pilot.py --report results/slumbot/public-pilots/pilot-20261103T072514.940829Z.json`.
<!-- PUBLIC_PILOT_END -->

<!-- EXTENSIONS_BEGIN -->
### Selected quantitative extensions

Own finite-type Bayesian models: **72,000 censored toy hands**, **360 exact checkpoint profiles**. Each table cell is the final-checkpoint mean over both seats and three training histories. Positive NLL improvement means better held-out public-transcript prediction under a fixed blueprint logging policy. EV gains are exact **ante chips/hand versus the same own scripted opponent**, relative to the own CFR+ blueprint. Those gains include exploitation already available from the prior; they do not isolate the benefit of learning.

| Game | Opponent scenario | NLL improvement (nats) | Guarded EV gain | Unrestricted EV gain |
| --- | --- | ---: | ---: | ---: |
| kuhn | uniform | +0.0441 | +0.0738 | +0.3101 |
| kuhn | calling_station | +0.4407 | +0.1103 | +0.1517 |
| kuhn | aggressive | +0.4961 | +0.1479 | +0.2185 |
| kuhn | value | +0.0979 | +0.0456 | +0.1398 |
| kuhn | misspecified | +0.0622 | +0.0438 | +0.1352 |
| kuhn | switching | -0.0040 | +0.0161 | +0.0697 |
| leduc | uniform | +0.2628 | +0.0493 | +1.6662 |
| leduc | calling_station | +0.7489 | +0.0895 | +0.8345 |
| leduc | aggressive | +0.7410 | +0.2128 | +1.9847 |
| leduc | value | +0.1930 | +0.0514 | +1.0290 |
| leduc | misspecified | -0.0808 | +0.0333 | +0.6661 |
| leduc | switching | -0.5055 | +0.0600 | +1.2003 |

The model improves predictions on included stationary types but can worsen them under misspecification or drift. A root-level exploitation mixture is certified to lose at most **0.1 chip/hand** of blueprint worst-case security in these exact games. This permits some degradation; it is not a Hold'em guarantee or a game-value safety claim.

![Bayesian learning and security](results/extensions/bayesian-leduc.png)

Conditional bankroll study: **120 cells**, 10,000 independent paths per cell, 1,000 steps/path. In the synthetic binary p=.55 model with sizing chosen at that assumed edge, persistence 0: threshold crossing 18.1%; persistence 0.8: threshold crossing 72.5%. The specified uncertainty set gives a robust fraction of **0**. All fixed-stake Monte Carlo controls match finite-horizon exact ruin probabilities within the predeclared reported tolerance. Fractional threshold crossing is not literal bankruptcy. Return laws, fees, stationarity and stake scaling are model assumptions; no positive real-world edge or bankroll recommendation follows.

![Conditional bankroll sensitivity](results/extensions/bankroll-risk.png)

`make analyze-extensions` reproduces both studies, posterior audit, tables and figures offline. No external solver or public benchmark outputs enter learning. See [methods, limitations and interview answers](docs/phase5-extensions.md).

### Measured-return risk and fee sensitivity

All five own scripted opponents are included; OpenSpiel and Slumbot outcomes are excluded. Each fitted law contains 1,000 original deck clusters, each retaining three frozen own policies × two seats. A simulated step is one **six-hand block**, not one independent hand.

| Own opponent | Gross mbb/hand | Five-opponent lower bound | Fitted fraction | Robust fraction |
| --- | ---: | ---: | ---: | ---: |
| random | +2,400.6 | -7,196.5 | 0.5361 | 0.0000 |
| always_call | +1,953.5 | -7,643.6 | 0.3607 | 0.0000 |
| always_raise | +4,051.6 | -5,545.5 | 0.5384 | 0.0000 |
| tight_aggressive | -2,508.6 | -12,105.6 | 0.0000 | 0.0000 |
| equity | -9,201.3 | -18,798.4 | 0.0000 | 0.0000 |

**5/5 confidence-robust fractions are zero before fees.** The positive fitted fractions in some matchups depend on the empirical return law being correct; resampling does not independently establish its mean. The study includes half/full fitted sizing and confidence-robust sizing across 45 cells, each with 10,000 paths of 1,000 blocks. Five-opponent one-sided Bonferroni–Hoeffding bounds cover the same fixed target as the original duplicate study, not a population of training seeds.

The 0/5/10 bb/100 fixed costs are illustrative, not a real site's pot-rake schedule. No positive edge was established by the primary match test even before fees; positive fee-adjusted point estimates cannot prove an edge survives realistic rake.

![Measured-return risk sensitivity](results/extensions/empirical-bankroll.png)
<!-- EXTENSIONS_END -->

</details>
