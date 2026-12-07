# Saved high-SPR fixed-opponent exact returns: negative own gate

**Issue [#174](https://github.com/jimmy-sim/poker-ai/issues/174); [PR #175](https://github.com/jimmy-sim/poker-ai/pull/175).** Prospectively registered [protocol](high-spr-fixed-returns.md) and [contract](../configs/high-spr-fixed-returns.json). Own source is the qualified isolated evaluator at `07c710ce`; admission-head publication is `5eeac32e`; [all own raw roots](../results/high-spr-fixed-returns/own/result.json), [sealed manifest](../results/high-spr-fixed-returns/own/manifest.json) and child logs were published at `45da29f4`. All values below are from the **single own calculation**. The independent forward-ledger audit was **not run** because the frozen negative own gate prohibits it. Do not describe these roots as independently corroborated.

## Exact own result

Hero final stack minus starting 200 chips, from the original four-chip initial pot. Wet/IP hero is seat 1; dry/OOP hero is seat 0. Positive `D−S` means DCFR earned more than its matched signed control. Each opponent chooses only from its own legal menu: passive checks/calls, pressure takes the largest raise or checks/calls, uniform randomizes equally across supported legal actions. Weighted joint ranges, card removal, every legal river and the full saved action mixtures are integrated. This exact finite-tree own calculation has no deal-sampling interval; its four known games are dependent.

| Known game | Opponent | Signed chips | DCFR chips | D−S chips | D−S initial pots |
| --- | --- | ---: | ---: | ---: | ---: |
| `high_dry_oop_a` | passive | 172.710068716 | 174.050714466 | +1.340645749 | +0.335161437 |
| `high_dry_oop_a` | pressure | 172.726335207 | 172.727256993 | +0.000921786 | +0.000230447 |
| `high_dry_oop_a` | uniform | 87.369564727 | 87.858707034 | +0.489142307 | +0.122285577 |
| `high_wet_ip_a` | passive | 40.393837011 | 47.513664381 | +7.119827371 | +1.779956843 |
| `high_wet_ip_a` | pressure | 58.954997648 | 57.992354419 | -0.962643229 | -0.240660807 |
| `high_wet_ip_a` | uniform | 35.197968988 | 33.797205360 | -1.400763628 | -0.350190907 |
| `high_dry_oop_b` | passive | 2.298077241 | 2.404524648 | +0.106447407 | +0.026611852 |
| `high_dry_oop_b` | pressure | -2.013897795 | -2.002345216 | +0.011552579 | +0.002888145 |
| `high_dry_oop_b` | uniform | -1.112180714 | -1.107066894 | +0.005113820 | +0.001278455 |
| `high_wet_ip_b` | passive | 159.192067386 | 179.794276438 | +20.602209052 | +5.150552263 |
| `high_wet_ip_b` | pressure | 181.817837912 | 181.818175825 | +0.000337913 | +0.000084478 |
| `high_wet_ip_b` | uniform | 93.823711749 | 93.006950583 | -0.816761166 | -0.204190292 |

| Known game | Three-style mean D−S pots |
| --- | ---: |
| `high_dry_oop_a` | +0.152559154 |
| `high_dry_oop_b` | +0.010259484 |
| `high_wet_ip_a` | +0.396368376 |
| `high_wet_ip_b` | +1.648815483 |

Equal 12-cell mean: **+0.552000624 initial pots**, or **+2.208002497 chips**. The registered return-positive rule requires **every** cell ≥ −0.01 pot, every game mean ≥ 0, and aggregate ≥ +0.01 pot. Wet/IP A pressure (-0.240660807), wet/IP A uniform (-0.350190907), and wet/IP B uniform (-0.204190292) each cross the negative cell threshold. Classification: **return-negative** despite the positive aggregate. Dry/OOP cells were all nonnegative. The positive passive cells cannot cancel the registered safety failure.

The original published **restricted-game exploitability**, in chips, is a separate metric computed against best responses to each saved policy, not against these three fixed opponents:

| Known game | Signed | DCFR |
| --- | ---: | ---: |
| `high_dry_oop_a` | 0.000843656818796 | 2.4316122308e-05 |
| `high_wet_ip_a` | 0.0100388808037 | 0.00505125920983 |
| `high_dry_oop_b` | 0.024380541853 | 0.0117437573877 |
| `high_wet_ip_b` | 0.000461992553462 | 7.44020676546e-06 |

DCFR has lower published exploitability on all four. The own return cells show that lower exploitability does not guarantee more chips against every fixed opponent. In particular, the largest high-SPR wet/IP passive gains coexist with wet/IP uniform/pressure regressions. This is an opponent-specific known-case tradeoff, not evidence of unseen-board transfer or full-game Hold'em strength. PR #141's inconclusive exploitability acceptance result and PR #171's original failed audit remain unchanged.

## Checks and execution

The qualified source passed complete Python 3.11/3.12 base and fixed optional suites, Ruff lint/format, strict mypy, pinned all-file hooks and [five source-head hosted jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/47742663345); the full [source receipt](../results/high-spr-fixed-returns/source-checks/manifest.json) passed [five receipt-head jobs](https://github.com/jimmy-sim/poker-ai/actions/runs/47745462392). The receipt retains two pretest launcher errors and their successful narrow external correction. One fictional [proof](../results/high-spr-fixed-returns/proof/manifest.json) checked hero-seat signs and terminal mass without opening real policy. The one [profile](../results/high-spr-fixed-returns/profile/manifest.json) completed in 86.955 seconds launcher wall, and separate [admission](../results/high-spr-fixed-returns/admission/manifest.json) passed the fixed `739.7844973439933 < 900` seconds forecast.

The own launcher used 89.396708 of 900 whole seconds; internal recorded 86.499141 seconds. Peak parent RSS was 59,162,624 bytes and peak child RSS was 278,528,000 bytes, both strictly below 1,500,000,000. All eight children completed; all 24 terminal masses differed from one by at most 2.22e-16; the 12 D−S cells and means reconcile to raw roots within floating-point precision. The [launcher record](../results/high-spr-fixed-returns/own-launcher.json) names the source, command, PID and log. No independent root audit or reference solver was run after the failed own gate. Hosted report-head status is tracked separately from these scientific facts.

## Limits and next decision

These are four previously inspected, related finite subgames and deterministic saved training policies. No independent audit was permitted after the negative gate; the displayed numbers are qualified-source **own** exact-return outputs, subject to that limitation. The passive opponent can produce very large favorable chip returns from a four-chip starting pot because the remaining stacks are large; this does not rescue the uniform/pressure regressions. The next poker-quality question should ask why wet/IP fixed-opponent returns diverge while restricted exploitability falls, using the published saved decisions and clearly separating opponent exploitation from minimax defense. That would require a distinct prospective question and must not tune this failed comparison. No default or installed practice mode changes follow.

## Review questions

1. **Why is a positive mean still negative?** The frozen rule requires every paired cell to avoid a loss worse than 0.01 pot; three wet/IP cells fail.
2. **What does lower exploitability say here?** The saved DCFR average is harder to exploit in the restricted game; it does not promise better return against passive, pressure or uniform at each known input.
3. **Why no independent audit?** The registered negative own gate ends the study before that stage, preserving the unfavorable outcome and compute budget.
