# One supported saved-policy turn spot

Issue [#154](https://github.com/jimmy-sim/poker-ai/issues/154) adds a
**restricted-spot research-policy play** option to the existing Terminal
interface. The default command still plays complete heads-up hands against a
heuristic baseline. Use `--mode saved-spot` to play only the published
`collision_medium_dry_oop_a` turn subgame against one own checkpoint.

```sh
make setup
.venv/bin/python scripts/play_heads_up.py --mode saved-spot --seed 7
```

The loader authenticates PR #137's own, report, and final-check archives and
historical source fingerprint before opening `own/study/path02/80000000-average.json.gz`.
Path 02 is the exact-turn DCFR candidate, deterministic seed 0, 80,000,000
charged work, **average** policy. The published policy SHA-256 is
`754d8fece5b8742679c591c0e0162296da4839523c647ac0686d631a77269300`.
It validates the snapshot metadata, row order, probabilities, game and action
encoding against the original exact information tree. No training or reference
solver is invoked.

The spot starts on `4c Ks 9d Ts`, pot 36, 182 chips behind per player,
button/acting seat 1/0, with the original weighted five-combo ranges and
future river chance. The human is seat 0 and the saved bot is seat 1. The
permitted betting actions are check or call, pot-size raise, and all-in when
legal. The prompt shows only actions represented in the published tree. An
invalid size can be corrected at the prompt; an observation or saved policy
row outside this exact game is rejected. No baseline strategy fills gaps.
The bot receives its own `Observation`, not the human's private cards. Bot
cards are revealed only at showdown.

The `--seed` option reproduces chance and bot sampling for the same sequence
of human actions. It is not an independent training seed: the checkpoint is
fixed and deterministic. This interactive mode is a usability demonstration
of a **known finite subgame**. It does not measure general play, performance
against people, unseen transfer, or full-game win rate, and changes no default
agent. The [PR #137 result](known-turn-dcfr-80m-result.md) supplies the
qualified research context; its positive classification applied to four
dependent known games, not to this Terminal session.

## Checks and next boundary

The loader was exercised against the actual published archive before the
Terminal mode was added. The capability tests cover policy probabilities,
legal-action mapping, hidden bot cards, deterministic deals, whole-hand chip
conservation, altered and missing archive rejection, and baseline-mode
compatibility. Final local and hosted results are recorded in the linked PR
and dated work log. A broader capability milestone would prospectively
define multiple supported spots and an independent evaluation protocol before
claiming useful full-game play; it is not part of issue #154.

## Interview checks

1. **Why can't this policy play arbitrary boards?** Its saved rows cover only
   one finite turn tree with fixed ranges and legal action ordering. Outside
   that tree there is no qualified probability distribution to sample.
2. **What does the archive hash prove?** It binds the loaded policy bytes to
   the published checkpoint. It does not establish how well humans fare
   against the policy.
3. **Why hide opponent cards at a local prompt?** The acting bot lookup must
   use the same information available to a poker player; private-card access
   would invalidate the intended decision model.
