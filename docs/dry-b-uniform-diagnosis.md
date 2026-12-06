# Dry B against uniform: saved-decision diagnosis

December 5, 2026 Pacific. Prospective exploratory plan for [issue #158](https://github.com/jimmy-sim/poker-ai/issues/158), following merged PR #157. This does not change the parent's inconclusive result.

## Fixed scope before execution

Read the existing 6,144 published pair rows, verify their pinned SHA-256 and complete grid using the original summarizer, and reproduce its published report. Analyze every one of the 512 dry-B/uniform pairs, including zero and favorable differences. No new deals, training, reference solver, policy changes or threshold changes are permitted.

Load the original authenticated own DCFR and signed-control snapshots for dry B. Reconstruct each stored chance world and both stored legal action paths. Require terminal returns and the generated original seeded pair to match the archived row exactly. At the first differing action record acting seat, street, board, acting private cards, legal actions, and both saved probability vectors when the policy acts. Group chip differences by first-divergence street/action, block, and private hand. Retain all positive/negative/zero totals and show the five largest losses and gains with deterministic block/deal tie breaks. Do not assign downstream losses to the first action as a causal estimate: policies and subsequent random-stream consumption can diverge after that action.

This is a descriptive finite-sample diagnosis, not an exact expected-value or policy-improvement experiment. A bad sampled outcome does not prove an action is bad against the fixed opponent. No new confidence claim or multiple-comparison correction is inferred from ranking the already observed regression.

## Budget and acceptance

Use the existing Python 3.11.17/NumPy 2.4.6 runtime. One bounded diagnostic execution has a 180-second whole-process deadline enforced by its launcher and a 1.5GB resident-memory ceiling. Authentication/tree load previously took about 11 seconds per spot and 512 paired hands less than a second; the conservative 180-second ceiling accommodates audit work. Retain failure logs rather than extending the cap. This is replay of already published evidence, not another scientific evaluation.

Acceptance requires exact reconciliation of raw/report totals, every selected saved path and original seeded pair; corruption and illegal/truncated/extra-path failure tests; focused and applicable full software checks and hosted CI before merge. Use isolated new code without modifying historical scientific source. Update the work log and explanatory learning journal. Publish a result with limitations and a next decision, then stop without another experiment.
