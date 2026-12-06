# Dry B against uniform: saved-decision diagnosis

December 5, 2026 Pacific. Prospective exploratory plan for [issue #158](https://github.com/jimmy-sim/poker-ai/issues/158), following merged PR #157. This does not change the parent's inconclusive result.

## Fixed scope before execution

Read the existing 6,144 published pair rows, verify their pinned SHA-256 and complete grid using the original summarizer, and reproduce its published report. Analyze every one of the 512 dry-B/uniform pairs, including zero and favorable differences. No new deals, training, reference solver, policy changes or threshold changes are permitted.

Load the original authenticated own DCFR and signed-control snapshots for dry B. Reconstruct each stored chance world and both stored legal action paths. Require terminal returns and the generated original seeded pair to match the archived row exactly. At the first differing action record acting seat, street, board, acting private cards, legal actions, and both saved probability vectors when the policy acts. Group chip differences by first-divergence street/action, block, and private hand. Retain all positive/negative/zero totals and show the five largest losses and gains with deterministic block/deal tie breaks. Do not assign downstream losses to the first action as a causal estimate: policies and subsequent random-stream consumption can diverge after that action.

This is a descriptive finite-sample diagnosis, not an exact expected-value or policy-improvement experiment. A bad sampled outcome does not prove an action is bad against the fixed opponent. No new confidence claim or multiple-comparison correction is inferred from ranking the already observed regression.

## Budget and acceptance

Use the existing Python 3.11.17/NumPy 2.4.6 runtime. One bounded diagnostic execution has a 180-second whole-process deadline enforced by its launcher and a 1.5GB resident-memory ceiling. Authentication/tree load previously took about 11 seconds per spot and 512 paired hands less than a second; the conservative 180-second ceiling accommodates audit work. Retain failure logs rather than extending the cap. This is replay of already published evidence, not another scientific evaluation.

Acceptance requires exact reconciliation of raw/report totals, every selected saved path and original seeded pair; corruption and illegal/truncated/extra-path failure tests; focused and applicable full software checks and hosted CI before merge. Use isolated new code without modifying historical scientific source. Update the work log and explanatory learning journal. Publish a result with limitations and a next decision, then stop without another experiment.

## Result: a small number of changed big-pot decisions

The [retained replay](../results/dry-b-uniform-diagnosis/diagnosis.json) reproduced all 6,144 published rows' report aggregates, and every stored action path and original seeded outcome for all 512 dry-B/uniform pairs. The successful replay took **11.485 seconds** including authentication, below the unchanged 180-second cap. Source `283f4bc5` is preserved in history; later import packaging fixes do not modify its result. No new poker outcome or training was generated.

DCFR returned 2,782 chips versus the signed control's 5,292, a difference of **−2,510 chips /512 deals = −4.90234375 chips per deal = −0.1361762 root pots**. The two strategies had identical paths in 467 deals. Forty-five paths differed; seven of those still paid the same. Across all deals, 12 favored DCFR, 26 favored control and 474 tied. Gains sum to +1,812 chips and losses to −4,322. The independent simple raw sum and replay totals agree exactly.

| First divergence | Deals | DCFR-minus-control chips |
|---|---:|---:|
| Turn: fold versus call | 10 | −1,562 |
| Turn: check/call versus fold | 16 | −292 |
| Turn: check/call versus pot raise | 2 | +108 |
| Turn: pot raise versus check/call | 1 | 0 |
| Turn: larger raise versus pot raise | 7 | +108 |
| River: fold versus call | 4 | −506 |
| River: check/call versus fold | 1 | −182 |
| River: check/call versus pot raise | 2 | −38 |
| River: pot raise versus check/call | 1 | +36 |
| River: larger raise versus fold | 1 | −182 |
| Identical path | 467 | 0 |

These labels follow each node's exact supported menu, retained alongside probabilities. First divergence on the turn accounts descriptively for −1,638 chips; first divergence on the river for −872. These are partitions of observed paired returns, **not causal action-value estimates**. Subsequent policy decisions and random-stream consumption may differ after the paths separate.

### Representative unfavorable and favorable decisions

The bot's **K♥5♦** hand contributes −1,814 chips across its 41 sampled deals, about 72% of the cell's net loss. On `5c 8s Jh 9c`, facing the opponent's immediate all-in, DCFR folds **30.0059%** of the time while the signed control folds **0.00110%**. Three of the five largest retained losses are this node: DCFR folds for −18 chips while control calls and happens to finish at +200, a −218-chip paired difference. The raw board/card/action examples, block and deal IDs are retained without dropping unfavorable runouts.

The largest loss (seed 20261251, deal 79) also holds K♥5♦, after check / bot pot raise / opponent all-in. DCFR's fold probability is 31.9921% versus control's 26.1076%. Its sampled fold returns −54 while the control's call returns +200: −254 chips. A river example (seed 20261254, deal 20) holds K♣7♥ on `5c 8s Jh 9c 5s`; a fold/call divergence likewise loses 254 chips in this paired outcome.

Favorable cases are retained too. For example, seed 20261251/deal 49 holds Q♣7♦ facing an immediate turn all-in: DCFR calls with 14.9122% probability versus control's 0.03523%. The sampled DCFR call wins +200 against a −18 control fold, gaining 218 chips. The five largest gains all equal +218. Thus this is **not** simply “DCFR always folds too much”: it folds more with one hand and calls more with others, with both helpful and harmful sampled outcomes.

All four original blocks have negative paired sums (−872, −836, −400, −402 chips). This avoids attributing everything to a single block, but four blocks and a postselected cell remain limited evidence. No new significance claim is made.

## Interpretation and next decision

The saved replay found no illegal-action, archive mismatch, payoff mismatch or seeded-reproduction defect in this cell. The measurable difference is which hands defend big bets and how frequently. Lower vulnerability to a best response does not guarantee greater winnings against a uniformly random opponent: equilibrium-oriented defense and exploiting a fixed opponent answer different questions. This diagnosis locates a plausible mechanism without establishing its exact expected cost.

The next bounded question should be **exact fixed-opponent action values at the leading K♥5♦ turn defense**, integrating its legal opponent range and future rivers with correct reach weights. That can distinguish genuine opponent-specific value loss from action/deal sampling variation before choosing any training change. Define that separate analysis prospectively; do not tune these probabilities from their favorable hindsight outcomes or promote a default. It has not been started.

**Checks and retained failures:** the first diagnostic exited in 0.132 seconds before hand replay because report seed keys were compared as integers versus JSON strings; the original failure is retained, and a complete-report regression test verifies JSON-equivalent equality. The initial full check stopped during typing because imports reached the same historical module under two namespace names; the diagnostic's imports were aligned with the repository convention, without changing historical source. Focused tests before that packaging-only change passed 39 tests, followed by four diagnostic tests after the JSON correction. Final complete checks are recorded in the [local receipt](../results/dry-b-uniform-diagnosis/checks/receipt.md); final hosted/review status is tracked on PR #159.

**Questions to explain the result.** Why can identical returns hide different choices? Some changed paths still lead to the same winner and stack. Why is the first differing fold not automatically a mistake? Its value depends on all possible opponent hands and runouts, not the realized winner. What does this diagnosis enable? A narrowly targeted exact-value investigation instead of another unmotivated increase in training budget. Codex assisted; human time and personal learning were not reported.

A subsequent full check was stopped after source-location guards rejected the non-editable test installation. All **357** packaged Python source files were verified byte-for-byte equal to the checkout before switching this diagnostic environment to an editable source installation. This preserves the replay's byte provenance while allowing the historical path guards to remain unchanged. The aborted check is retained and is not a pass; the corrected clean-head full check passed 6,046 tests, lint, formatting and strict typing. The separate non-editable practice environment is unaffected.

## Reproduce or inspect

From a locked Python 3.11.17 /NumPy 2.4.6 development setup, run `python -m scripts.diagnose_dry_b_uniform --output /tmp/dry-b-diagnosis.json` from the repository root (the output must not already exist). This only authenticates and replays existing saved pairs; allow a 180-second process deadline. Inspect the published JSON instead to avoid rerunning any work: its `largest_losses`, `largest_gains`, `first_divergence_groups` and complete `audited_pairs` retain the decision menus and saved probabilities.
