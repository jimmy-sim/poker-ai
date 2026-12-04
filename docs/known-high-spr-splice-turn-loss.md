# Prospective exact-turn loss concentration diagnosis

**Issue #4; December 3, 2026 Pacific.** Publish and GitHub-byte-verify this
plan on a separate PR stacked after completed draft PR #151 before computing
any new row ranking or conditional action value. PR #151's negative splice
result is frozen; this is a read-only mechanism diagnosis, not a retry or a
new candidate. PR #144's original failed report, PR #145's separate
inconclusive recovery, PR #149's negative gamma-one policy, and PR #150's
diffuse river diagnosis remain unchanged.

## Question, inputs and scope

PR #149's complete gamma-one average slightly *reduced* dry/OOP A 80m turn
loss (`−0.000635154` chips) while worsening river loss. PR #151's gamma-one
turn/gamma-two river splice instead has `0.074160007` chips of dry turn loss
and a much worse whole score. Is the **additional dry turn loss versus the
complete gamma-one parent** concentrated in a few exact turn decisions or
spread across the 40 turn rows after the best response is recomputed? A
concentrated answer would justify examining specific turn continuation
mechanisms; a distributed answer would argue against another single-row
repair. Neither answer alone proves a causal mechanism or a stronger agent.

Use both and only the previously inspected `high_dry_oop_a` and
`high_wet_ip_b` restricted games, and both fixed 40m/80m average-policy
checkpoints. There is **no unseen evaluation input** and no seed replication:
the saved full-expected trainer is deterministic and inherited `PCG64(0)`
is metadata. Authenticate the unchanged PR #149 [report archive](../results/known-high-spr-dcfr-linear-average/report/manifest.json)
SHA-256 `e4b91147f2daa4207a4a739e0eb92c95147fefc9906e6be3668cd598a0942802`
and [gamma-one own archive](../results/known-high-spr-dcfr-linear-average/own/manifest.json)
SHA-256 `9619bee94edb232d18b90812e82a6d25f2e1afa76322752e78eb4804da0d74c2`;
PR #151 [splice own archive](../results/known-high-spr-street-splice/own/manifest.json)
SHA-256 `f43da6cce7dd2a3fd6d46212be7d9cc06e0b6c33f17f6f878efc52a3af3babf2`,
[native audit](../results/known-high-spr-street-splice/native/manifest.json)
SHA-256 `d8cbb11a8cb85470a1a8c1ddcb547a532b625564153c36492ada91e91f9ac6cb`,
and [negative report](../results/known-high-spr-street-splice/report/manifest.json)
SHA-256 `4a614d5190418b4412acc59c4285c96968488d8ed88b3bdea67394736cd56233`;
PR #144 [gamma-two own archive](../results/dcfr-high-spr-80m-new-physical/own/manifest.json)
SHA-256 `edc220e93c8809d9be7f203c71bf4bad335b5a4947baa84ea9c596cdcb789544`;
and `uv.lock` SHA-256
`db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c`.
Verify every manifest member, source ancestry, saved policy SHA, game/work
label, exact row mapping, legal-action layout and interpreter before use.
Reject missing or altered records. Do not retrain, form another policy,
select another board/range, rerun OpenSpiel, or modify historical source.

## Fixed calculations and interpretation rule

For each game/work, read all exact turn and river additive best-response
contributions from PR #149's saved gamma-one and gamma-two report, and all
exact-row contributions from PR #151's saved splice. Require the exact game
row/street masks to match and each policy's turn-plus-river row sum to
reconcile with its published exact NashConv/2 exploitability to `<1e-9`
chips; reject a row loss below `−1e-12` chips. Score units are chips;
divide by the four-chip initial pot only when reporting pot fractions.
No arithmetic difference of parent policy scores is a new candidate score.

The **primary** ranking is dry/OOP A **80m turn**
`splice_row_loss − gamma_one_row_loss` in chips, all 40 turn rows, sorted
positive delta descending then exact information-row ID ascending. Include
zero and negative deltas; ties are never resolved using cards or outcomes.
Report gross positive sum, gross improvement magnitude, net sum, positive /
negative / zero counts, top-one/top-three/top-ten shares of gross positive,
and exact reconciliation of net with the published turn subtotal delta.
Use the same rule as fixed context on dry 40m and wet 40m/80m, and report
the corresponding splice-minus-gamma-two turn deltas without changing the
primary rank. Report whole and river subtotals, each seat's published
best-response gain, game value, policy bytes, coverage and runtime/memory.

Classify the primary 80m dry pattern **top-three concentrated** if at least
50% of gross positive turn deterioration comes from its three largest
positive rows; otherwise **not top-three concentrated**. If there is no
positive gross deterioration, required mapping/accounting fails, or any
input is absent, classify **inconclusive/stopped**. This threshold describes
where *this known-case loss* sits; it is not a poker-strength acceptance
gate and cannot turn PR #151 positive. Report top-ten share and full row
distribution even if the top-three rule is met.

After the deterministic primary ranking, replay fixed details for dry 80m
top three positive rows, top three improving rows, and previously published
dry turn IDs `[71,0,6730]`; for wet 80m show top three positive and top
three improving turn IDs. Carry those selected IDs into 40m and include
zero-reach rows rather than replacing them. Show acting seat, hole cards,
board, legal actions, each saved gamma-two/gamma-one/splice probability
vector, counterfactual and saved-prefix reach, conditional action values,
and additive contribution under each policy's own fixed opponent and
optimized best-response continuation. State that cross-policy differences
in these local values are descriptive, **not causal action-swap gains** or
universal poker advice. Do not present dependent checkpoints as independent
statistical samples or infer population generalization. If the archives
cannot support a Q/reach comparison, retain the missing-field evidence and
say so rather than substituting a selected row.

## Bounds, gates and stopping

The prior complete 16-case PR #149 report took `128.00564970896812`
whole seconds, and the four-policy PR #151 own score/trace took
`23.910597542009782` whole seconds. Use the slower complete 16-case
clock for the fixed four-case read-only replay and require a separate
data-only admission of the conservative bound
`2 × (128.00564970896812 + 120) = 496.01129941793624 < 900`
seconds. The one diagnostic has a **900-second whole-process cap**,
including the fixed 120-second failure-save reserve, and strict peak RSS
`<1,500,000,000` bytes. Proof and admission each have a 180-second cap.
Persist one-shot command, source revision, owner/PID, environment, start,
deadline, logs and partial outputs outside temporary-only storage; do not
silently restart an interrupted run. Do not extend any cap or retry an
unfavorable concentration result.

Publish/verify this prospective protocol and pass its five hosted jobs
before any ranking. Implement isolated diagnostic code and synthetic tests
that prove row alignment, sign/additivity, deterministic ties, zero-gross
handling and missing/altered archive rejection. Complete Ruff, format,
strict mypy, both complete base Python 3.11/3.12 fast suites, both fixed
optional suites, all-file hooks, source/environment/license guards and five
hosted exact-source jobs. Publish/verify their complete receipt and pass its
hosted head. Then run/publish/qualify one fictional-only proof, followed by
the separate data-only admission and its hosted head. Only then perform
one capped read-only replay, publish/verify all raw rows **before** the
interpretive report, pass its hosted head, and produce one fixed report.
Complete exact-report local/optional/hooks/five hosted checks, final receipt
and attributed solo review. No reference solver call is planned; the
existing licensed OpenSpiel audit remains comparison-only historical
evidence and never enters this diagnosis or policy training.

An authentication, mapping, accounting, proof, compute, resource,
publication or required source check failure ends this diagnosis with its
partial/failing evidence retained. A concrete software defect may be
corrected only with the failure retained and full requalification under
the same frozen plan. Do not loosen tolerances, timeouts, thresholds, test
scope, source pins or publication order. No default promotion, paid compute,
real-money service or playable-game environment change.

**Direction review.** Poker weakness: residual high-SPR turn/river
exploitability. New evidence: a globally gamma-one average slightly helped
dry turn loss, while the fixed street splice greatly worsened it despite an
independently correct scalar. This read-only question decides whether a
few exact turn decisions or a broad turn distribution drive that mismatch,
which could inform a genuinely distinct later strength mechanism. This is
the smallest useful next step within existing permissions/caps because it
uses complete saved row evidence and no training. Stop on a failed gate,
missing row detail, or completed concentration classification; a later
algorithmic change needs its own prospective protocol and new inputs for
transfer claims.
