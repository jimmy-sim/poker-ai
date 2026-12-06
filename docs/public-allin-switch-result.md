# Public all-in saved-policy switch: negative known-case result

**Question.** Can an observation-only hard switch to the matched signed-control row when the opponent is publicly all-in improve fixed-pressure decisions without giving up DCFR's other-opponent return or restricted-game robustness? [Issue #166](https://github.com/jimmy-sim/poker-ai/issues/166) and the [prospective protocol](public-allin-switch.md) fixed the rule, four authenticated PR #137 own 80m policies, three PR #157 opponents, known assessment cohort, acceptance thresholds and budgets before any hybrid score. Dry B was the design case and cannot rescue the primary dry A/wet A/wet B assessment.

**Verdict: negative under the frozen own gate.** The one corrected-source exact own process completed all four spots in 49.031883 seconds, peak RSS 611,516,416 bytes, below 900 seconds/1.5 billion bytes. It finished before a requested stop signal reached its PID after dry A's first exploitability failure; there was **no second scientific run**. Every output is retained in [own raw](../results/public-allin-switch/own/). The first launch had failed before any score because the log directory already existed; its [failure](../results/public-allin-switch/own/attempt1-failure.md) and the narrow, fully requalified correction remain separate. The own stage passed its internal exact forward/backward return, terminal-mass and game/row guards. The protocol calls for an independent OpenSpiel audit **only if own gates pass**. They did not, so no reference audit was run. These numerical values are own exact calculations, not independently audited or an accepted improvement.

## Exact own root returns

Returns are seat-1 net chips per original weighted root deal, including card removal and every legal river. One initial-pot unit is 36 chips. D is the DCFR saved average; S is the signed saved linear average; H is the fixed public all-in switch. The opponent is always seat 0 and uses only its legal observation. A switched visit is the expected number of reached seat-1 decisions using S under that opponent; it is not a fraction of all information rows. Dry-B D/S values are the previously published PR #163/#165 exact controls, byte-authenticated and not recalculated.

| Spot | Opponent | D chips | S chips | H chips | H−D chips | H−D pots | Switched visits |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| dry A | passive | 15.174120 | 14.880709 | 15.174120 | +0.000000 | +0.000000 | 0.000000 |
| dry A | pressure | 48.062908 | 48.061475 | 48.061475 | −0.001433 | −0.000040 | 1.000000 |
| dry A | uniform | 37.148256 | 36.895504 | 37.374641 | +0.226385 | +0.006288 | 0.499056 |
| wet A | passive | 34.879849 | 36.084311 | 34.879849 | +0.000000 | +0.000000 | 0.000000 |
| wet A | pressure | 10.673422 | 12.262026 | 12.262026 | +1.588604 | +0.044128 | 1.000000 |
| wet A | uniform | 20.619869 | 21.562993 | 21.139904 | +0.520034 | +0.014445 | 0.522039 |
| dry B (design) | passive | 5.707293 | 5.540911 | 5.707293 | +0.000000 | +0.000000 | 0.000000 |
| dry B (design) | pressure | 3.007579 | 5.870552 | 5.870552 | +2.862973 | +0.079527 | 1.000000 |
| dry B (design) | uniform | 4.965899 | 6.392432 | 6.073259 | +1.107360 | +0.030760 | 0.486199 |
| wet B | passive | 52.065228 | 51.908676 | 52.065228 | +0.000000 | +0.000000 | 0.000000 |
| wet B | pressure | 57.965816 | 53.669517 | 53.669517 | **−4.296298** | **−0.119342** | 1.000000 |
| wet B | uniform | 49.237640 | 46.040765 | 47.830638 | **−1.407002** | **−0.039083** | 0.507739 |

The equally weighted **assessment-only** pressure mean H−D is **−0.903042446 chip/deal, or −0.025084512 initial pot**. Only wet A gains ≥0.01 pot; dry A has negligible loss and wet B loses far beyond the −0.01-pot cell guard. Passive has zero switch reach and H=D on all four games. The pressure style always reaches one switched response and H=S there. Thus the rule recovers the motivating dry-B loss by inheriting S, but also inherits S's wet-B pressure weakness. Uniform reaches the switch on roughly half of decisions; wet B has a material uniform regression.

## Restricted-game exploitability gate

Exploitability is the average best-response gain for both seats in this exact finite game, expressed here in chips. It measures vulnerability to an optimized response, not return against a fixed opponent. D/S scores below are PR #137's authenticated published own scores; H was scored on the same exact game. The preregistered assessment guard was H ≤ D + 0.001 pot (**D + 0.036 chip**) and H ≤ 0.01 pot (**0.36 chip**) on each of dry A, wet A and wet B.

| Spot | D chips | S chips | H chips | H−D chips | H−D pots |
| --- | ---: | ---: | ---: | ---: | ---: |
| dry A | 0.032361 | 0.209806 | **0.190929** | +0.158568 | +0.004405 |
| wet A | 0.035720 | 0.270348 | **0.278831** | +0.243111 | +0.006753 |
| dry B (design) | 0.036797 | 0.396423 | 0.369159 | +0.332361 | +0.009232 |
| wet B | 0.034968 | 0.283638 | **0.280091** | +0.245124 | +0.006809 |

All three assessment spots violate the **relative** exploitability guard even though each remains under the absolute 0.36-chip ceiling. The pressure mean, two-of-three gain count, wet-B pressure cell and wet-B uniform cell also fail. These are predeclared negative conditions; no alternate rule, threshold, case or training work was tried.

## What the decisions show and do not show

The switch is a policy intervention at an observed public all-in, not an opponent detector. On the known dry-B K♥5♦ turn board `5c 8s Jh 9c`, facing a 182-chip call with fold/call menu `(0, 1)`, saved D chooses fold/call `(0.3000588912, 0.6999411088)` while S and H choose `(0.0000110009, 0.9999889991)`. PR #161 independently established that this particular call is better against the frozen uniform opponent under its local conditioning. That example is **not** a causal explanation of every root change, an instruction for general poker play, or a newly selected validation case. To inspect the same saved row without scoring another experiment:

```sh
uv run --locked python - <<'PY'
from pathlib import Path
from poker_ai.cards import format_card
from scripts.public_allin_switch.evaluate import load_spot
m, d, s, h, selected = load_spot(Path.cwd(), "dry-b")
t = m.source
for i, use_s in enumerate(selected):
    if not use_s or t.owners[i] != 1:
        continue
    state = t.states[t.representatives[i]]
    if state.dealer is None:
        continue
    obs = state.dealer.observe(1)
    if ({format_card(c) for c in obs.hole_cards} == {"Kh", "5d"}
        and [format_card(c) for c in obs.board] == ["5c", "8s", "Jh", "9c"]
        and obs.legal_actions is not None
        and obs.legal_actions.call_amount == 182):
        key = t.keys[i]
        print("board", [format_card(c) for c in obs.board], "hand", [format_card(c) for c in obs.hole_cards])
        print("actions", t.menus[i], "D", d[key][1], "S", s[key][1], "H", h[i])
        break
PY
```

All four games are previously inspected finite development cases, with deterministic saved training policies and three scripted opponents. Exact root enumeration has no deal-sampling interval, but these dependent cases do not estimate population or full-game performance. The failed exploitability guard says this generic all-in switch is an unsafe robustness tradeoff; it does **not** prove DCFR training has a defect. An opponent-specific response could still be valuable, but would need a distinct prospective rule and validation design that does not use these outcomes as untouched assessment. No default or installed practice policy changes.

## Verification and publication boundary

The corrected source and launcher regression passed the complete local suite (6,085 passed, 73 skipped, 150 slow deselected), pinned hooks, optional original-config Python 3.11/3.12 engine checks, and all five exact-head [hosted source jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/47651688054). The corrected fictional proof, score-blind four-spot profile and conservative admission were separately published and byte verified before the sole own process. On the negative report head, complete local `make check` again passed 6,085/73/150 in 988.19 seconds; both optional 1,000-hand engine checks, pinned hooks, five-file relative-link validation and arithmetic reconciliation of all twelve own cells passed. [Retained final logs and exits](../results/public-allin-switch/final-checks/) distinguish local results from the pending report-head hosted CI. The own files were published before any possible reference use; the failed gate prohibited that comparison-only reference audit.

**Direction review.** The weakness was poor dry-B pressure/uniform all-in defense. The new evidence shows the public all-in flag alone cannot select the right saved row across the known games: it copies S's wet-B pressure loss and sharply increases exploitability. This rules out this generic hard switch under its fixed guards. The next useful question is whether a more robust response can be *specified before* observing scores on genuinely new board/range inputs, with a separate training/evaluation boundary; another hindsight rule tuned on these four known spots would not test that. No follow-up experiment began in this milestone.

**Interview checks.** (1) Why can a strategy gain against pressure yet fail exploitability? Pressure is one fixed opponent; exploitability allows an optimized response to either seat. (2) Why is dry B excluded? It supplied the design rationale, so it is not independent assessment. (3) Why did the reference audit not run? The prospective own gate failed, and the protocol conditioned comparison-only reference use on an own pass.

Codex assisted with code, calculations and this report. No human time or personal learning was reported.
