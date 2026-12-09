# Supported saved-policy turn spots

Issue [#154](https://github.com/jimmy-sim/poker-ai/issues/154) adds a
**restricted-spot research-policy play** option to the existing Terminal
interface. The default command still plays complete heads-up hands against a
heuristic baseline. Issue [#156](https://github.com/jimmy-sim/poker-ai/issues/156)
extends `--mode saved-spot` to all four known PR #137 medium OOP turn games:
`dry-a`, `wet-a`, `dry-b`, and `wet-b`. Omitting `--spot` keeps `dry-a`.
The [fixed four-spot opponent evaluation](saved-policy-multispot-result.md)
is inconclusive for DCFR superiority, with a retained dry-B/uniform loss;
this play mode makes no strength or default-promotion claim.

The installed `poker` command opens a short menu when given no arguments.
It lists each spot's four-card turn board, 36-chip starting pot and 182 chips
behind each player, plus baseline play and quit. It does not open a saved
policy until a spot is selected, then displays a loading notice while the
existing authenticated loader verifies that spot. Explicit `--mode`, `--spot`,
`--seed` and `--help` use the command-line route without menu interaction.
The menu explains the restricted turn/river scope once; the saved action and
observation safeguards below are unchanged. The installed copy retains the
historical Git objects needed by the archive verifier. On the staged Mac mini
installation, the menu appeared in 0.076–0.087 seconds and the four selected
spots took 10.997–11.181 seconds from selection to the action prompt.

After a completed saved-spot hand, `Review bot decisions? [y/n]` optionally
shows each bot turn/river decision. It displays the public board at that time,
the exact supported actions and raise-to amounts, the saved probability of
each action, the action sampled during play, and every action tied for the
largest probability. The review records the authenticated policy row from the
same acting observation used for sampling; it consumes no additional random
draws. It never shows private cards or future public cards from a decision
point, and a fold does not reveal the bot's hand. An aborted hand has no review.
These are saved strategy frequencies, not action values: a less-likely sampled
action is not automatically a mistake. Declining review proceeds to the usual
repeat-deal prompt. Nothing is stored as a persistent hand history.

```sh
make setup
.venv/bin/python scripts/play_heads_up.py --mode saved-spot --seed 7
.venv/bin/python scripts/play_heads_up.py --mode saved-spot --spot wet-a --seed 7
```

The loader authenticates PR #137's own, report, and final-check archives and
historical source fingerprint before opening **only the selected** final
80m average: path 02 for dry A, 03 for wet A, 06 for dry B, or 07 for wet B.
Each path is the exact-turn DCFR candidate, deterministic training seed 0,
80,000,000 charged work label. The fixed policy SHA-256 values and matched
signed controls are in the [prospective evaluation plan](saved-policy-multispot-evaluation.md).
It validates the snapshot metadata, row order, probabilities, game and action
encoding against the original exact information tree. No training or reference
solver is invoked.

Dry A starts on `4c Ks 9d Ts`; the other three boards and weighted ranges
come from their own authenticated game definitions. Each has pot 36,
182 chips behind per player, button/acting seat 1/0 and future river chance.
The human is seat 0 and the saved bot is seat 1. The
permitted betting actions are check or call, pot-size raise, and all-in when
legal. The prompt shows only actions represented in the published tree. An
invalid size can be corrected at the prompt; an observation or saved policy
row outside this exact game is rejected. No baseline strategy fills gaps.
The bot receives its own `Observation`, not the human's private cards. Bot
cards are revealed only at showdown.

The `--seed` option reproduces chance and bot sampling for the same sequence
of human actions. It is not an independent training seed: the checkpoint is
fixed and deterministic. This interactive mode is a usability demonstration
of a **known finite subgame**. It does not by itself measure general play, performance
against people, unseen transfer, or full-game win rate, and changes no default
agent. The [PR #137 result](known-turn-dcfr-80m-result.md) supplies the
qualified research context; its positive classification applied to four
dependent known games, not to this Terminal session.

## Checks and next boundary

The first loader was exercised against the actual published archive before the
Terminal mode was added; the extension separately authenticates all eight
selected candidate/control snapshots. The capability tests cover policy probabilities,
legal-action mapping, hidden bot cards, deterministic deals, whole-hand chip
conservation, altered and missing archive rejection, and baseline-mode
compatibility. Final local and hosted results are recorded in the linked PR
and dated work log. On the measured Mac mini, first process time to prompt
was 10.5–10.7 seconds per spot because authentication remained enabled.
Issue #156 expanded the original one-spot interface to four qualified known
spots and used a separate prospective evaluation; further board/range coverage
would need its own qualification and study.

## Interview checks

1. **Why can't this policy play arbitrary boards?** Each selected snapshot covers
   only one finite turn tree with fixed ranges and legal action ordering. Outside
   those four trees there is no qualified probability distribution to sample.
2. **What does the archive hash prove?** It binds the loaded policy bytes to
   the published checkpoint. It does not establish how well humans fare
   against the policy.
3. **Why hide opponent cards at a local prompt?** The acting bot lookup must
   use the same information available to a poker player; private-card access
   would invalidate the intended decision model.
4. **Does a lower-probability sampled move mean the bot erred?** No. The
   probabilities describe how often this saved mixed strategy selects each
   supported action; they do not provide counterfactual values or optimality.
5. **Why capture the review at the decision?** The acting observation binds
   the row to that street, board and legal menu. A later state can have a
   different board or action set.
6. **Does viewing a review change the next deal?** No. Recording and printing
   the row consumes no chance or policy random numbers; the usual two RNG
   streams and seed reproduce the same play for the same human actions.
