# Saved-policy river loss redistribution after linear DCFR averaging

**Issue #4; December 3, 2026 Pacific.** [Prospective protocol](known-high-spr-average-loss-redistribution.md), [complete raw archive](../results/known-high-spr-river-loss-redistribution/raw/manifest.json), [raw-head CI](https://github.com/jimmy-sim/poker-ai/actions/runs/47221393325), [PR #150](https://github.com/jimmy-sim/poker-ai/pull/150). The original PR #144 report failure and PR #145 separate inconclusive recovery remain intact; PR #149 is a negative known-case strength result. This diagnostic replays existing saved policies only. It does not change a policy, call a reference solver, or establish new poker strength.

## Result and scope

**Both 80m river regressions are diffuse under the frozen rule.** The top ten worsening river rows account for 7.89% of dry and 13.19% of wet gross positive redistribution, below the preregistered 50% concentration cutoff. The dry river has 9,148 positive, 42 negative and 10 unchanged exact rows; wet has 5,482 positive and 38 negative rows. A small handful of newly worse nodes therefore does not explain most gross river loss. This is a descriptive result on two dependent, previously inspected finite games, not unseen validation or a causal proof that a street-specific weighting change will help.

One read-only trace exited successfully in **21.854803208/900 whole seconds** with internal replay time **21.192603709 seconds** and peak RSS **469,745,664 < 1,500,000,000 bytes**. It authenticated the pinned gamma-two/gamma-one archives and produced four paired cases, 8 policy replays and 48 selected-row observations. All full-vector and selected replay reconciliations passed the frozen `<1e-9`-chip tolerance; the largest paired street/whole error is shown below. No loss fell below the permitted `-1e-12`-chip slack.

### Full exploitability accounting

Exploitability is restricted-game NashConv/2 in **chips**. The initial pot is four chips; divide a chip delta by four for initial-pot fractions. Positive candidate-minus-control loss means worse play. The 80m row is the primary frozen readout; 40m is context on the same inputs.

| Known game | Work | Gamma2 control chips | Gamma1 candidate chips | Whole delta chips | Turn delta chips | River delta chips | Max reconciliation error chips |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| dry/OOP A | 80m | 0.00661821 | 0.00937836 | 0.00276015 | -0.000635154 | 0.0033953 | 1.92988e-16 |
| dry/OOP A | 40m | 0.0216092 | 0.0371328 | 0.0155236 | 0.0133422 | 0.00218136 | 8.17055e-16 |
| wet/IP B | 80m | 0.00144517 | 0.0028607 | 0.00141553 | 0.000284098 | 0.00113143 | 2.42428e-16 |
| wet/IP B | 40m | 0.00306302 | 0.00775389 | 0.00469087 | 0.00111098 | 0.00357989 | 1.99493e-16 |

### River redistribution

Gross deterioration sums positive candidate-minus-control river rows; gross improvement sums the magnitude of negative rows. Net river delta is gross deterioration minus gross improvement. Shares use **gross deterioration** as denominator, so improvements cannot hide widespread worsening. “Fixed net” is the exact 32 earlier wet river IDs; the three earlier dry IDs are on the turn and thus have zero river overlap.

| Game | Work | River + / − / zero rows | Gross + chips | Gross improvement chips | Top 1 / 3 / 10 share of gross + | Top 3 improvement chips | Fixed gross + chips | Outside gross + chips | Fixed net chips | Outside net chips | Label |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| dry/OOP A | 80m | 9148 / 42 / 10 | 0.00339539 | 9.13361e-08 | 1.70% / 3.09% / 7.89% | 1.75952e-08 | 0 | 0.00339539 | 0 | 0.0033953 | diffuse |
| dry/OOP A | 40m | 8917 / 273 / 10 | 0.00507818 | 0.00289682 | 0.85% / 2.54% / 8.46% | 0.000179048 | 0 | 0.00507818 | 0 | 0.00218136 | diffuse |
| wet/IP B | 80m | 5482 / 38 / 0 | 0.00114484 | 1.34056e-05 | 1.59% / 4.76% / 13.19% | 8.86399e-06 | 1.17855e-05 | 0.00113305 | -6.24132e-07 | 0.00113206 | diffuse |
| wet/IP B | 40m | 5477 / 43 / 0 | 0.00375004 | 0.000170145 | 1.71% / 5.13% / 14.02% | 1.76815e-05 | 3.61985e-05 | 0.00371384 | -0.000133483 | 0.00371337 | diffuse |

All exact river IDs, including zero and improving rows, appear in the published `result.json` positive/negative/zero arrays under each paired case. For the **80m primary** readout, the frozen top-ten worsening IDs and chip deltas are:

| Game | Ranked 80m positive river IDs and candidate-minus-control chips |
| --- | --- |
| dry/OOP A | 5799:5.76473e-05, 5741:2.40035e-05, 4426:2.32843e-05, 4485:2.32843e-05, 4535:2.32843e-05, 4585:2.32843e-05, 4635:2.32843e-05, 4685:2.32843e-05, 4735:2.32843e-05, 4785:2.32843e-05 |
| wet/IP B | 3654:1.81818e-05, 3684:1.81818e-05, 3714:1.81818e-05, 5000:1.79108e-05, 5030:1.79108e-05, 5060:1.79108e-05, 4035:1.06903e-05, 4070:1.06903e-05, 4100:1.06903e-05, 4130:1.06903e-05 |

### Previously fixed rows retained

The exact earlier dry three turn rows and wet 32 river rows were not replaced by favorable newly ranked rows. Aggregates below sum those published PR #149 fixed-row contributions in chips, under each snapshot’s own opponent.

| Game and fixed street | Work | Gamma2 fixed chips | Gamma1 fixed chips | Candidate-minus-control chips |
| --- | ---: | ---: | ---: | ---: |
| dry/OOP A turn 3 | 80m | 0.00455056 | 0.00265462 | -0.00189594 |
| dry/OOP A turn 3 | 40m | 0.00830713 | 0.0167447 | 0.0084376 |
| wet/IP B river 32 | 80m | 0.000864411 | 0.000863787 | -6.24132e-07 |
| wet/IP B river 32 | 40m | 0.00119984 | 0.00106636 | -0.000133483 |

At dry 80m, the previously emphasized turn row 71 improves from `0.0038798015954700765` to `0.00024906756950412133` chips, while **all** dry river worsening lies outside those three turn IDs. Wet’s fixed 32 river IDs improve slightly in net (`−6.241315176678401e-7` chips); the outside-fixed wet river rows add `+0.0011320556600822728` chips net. The 40m rows are context only and cannot be used to change the 80m selection.

## Selected river decisions

The preregistered rule selected the first three positive and first three negative 80m river deltas in each game, with ascending exact row ID breaking ties. The same IDs are shown at 40m. Card labels are the acting player’s private cards and public board; `p` and `Q` vectors align with the legal actions listed in the identity table. `CF` is counterfactual reach and `prefix` is saved-policy prefix reach. `Q` is the conditional alternative-action value in chips under that snapshot’s fixed opponent and optimized best-reply continuation; `loss` is the additive exploitability contribution in chips.

| Game | 80m rank | Exact row | Seat | Private cards | Board | Pot chips | Legal actions | 80m delta chips |
| --- | --- | ---: | ---: | --- | --- | ---: | --- | ---: |
| dry/OOP A | +1 | 5799 | 1 | 2c Jh | 4h 7c Ad Kd 9d | 24 | fold, call, raise_to 48, raise_to 194 | 5.76473e-05 |
| dry/OOP A | +2 | 5741 | 1 | 2c Jh | 4h 7c Ad Kd 9d | 8 | fold, call, raise_to 16, raise_to 198 | 2.40035e-05 |
| dry/OOP A | +3 | 4426 | 1 | 2c Jh | 4h 7c Ad Kd 2d | 8 | fold, call, raise_to 16, raise_to 198 | 2.32843e-05 |
| dry/OOP A | -1 | 82 | 0 | 6d Ah | 4h 7c Ad Kd 2c | 72 | fold, call, raise_to 156, raise_to 194 | -7.67734e-09 |
| dry/OOP A | -2 | 3390 | 0 | 6d Ah | 4h 7c Ad Kd Jh | 72 | fold, call, raise_to 156, raise_to 194 | -7.67734e-09 |
| dry/OOP A | -3 | 156 | 0 | 6d Ah | 4h 7c Ad Kd 2d | 36 | check, raise_to 36, raise_to 182 | -2.24056e-09 |
| wet/IP B | +1 | 3654 | 1 | 7h Js | 6d 5h 4h Ks Jc | 202 | fold, call | 1.81818e-05 |
| wet/IP B | +2 | 3684 | 1 | 7h Js | 6d 5h 4h Ks Jd | 202 | fold, call | 1.81818e-05 |
| wet/IP B | +3 | 3714 | 1 | 7h Js | 6d 5h 4h Ks Jh | 202 | fold, call | 1.81818e-05 |
| wet/IP B | -1 | 3165 | 1 | 7h Js | 6d 5h 4h Ks 7d | 4 | check, raise_to 4, raise_to 198 | -3.5456e-06 |
| wet/IP B | -2 | 3195 | 1 | 7h Js | 6d 5h 4h Ks 7s | 4 | check, raise_to 4, raise_to 198 | -3.5456e-06 |
| wet/IP B | -3 | 3795 | 1 | 7h Js | 6d 5h 4h Ks Qh | 4 | check, raise_to 4, raise_to 198 | -1.7728e-06 |

| Game / exact row | Work | Saved arm | p by legal action | CF reach | Prefix reach | Conditional Q chips by legal action | Additive loss chips |
| --- | ---: | --- | --- | ---: | ---: | --- | ---: |
| dry/OOP A / 5799 | 80m | gamma2 control | 0.388674, 0.609941, 0.000790366, 0.00059524 | 0.000233243 | 4.44672e-07 | -6, 17.7806, 97.6473, 16.6714 | 1.97984e-05 |
| dry/OOP A / 5799 | 80m | gamma1 candidate | 0.384129, 0.612949, 0.00140991, 0.00151184 | 0.000220159 | 1.84778e-06 | -6, 17.1217, 92.165, 12.6873 | 7.74457e-05 |
| dry/OOP A / 5799 | 40m | gamma2 control | 0.388674, 0.609941, 0.000790366, 0.00059524 | 0.000175347 | 2.65748e-06 | -6, 15.68, 81.2296, 3.95114 | 9.82354e-05 |
| dry/OOP A / 5799 | 40m | gamma1 candidate | 0.384129, 0.612949, 0.00140991, 0.00151184 | 0.000156278 | 5.22445e-06 | -6, 13.0715, 58.9765, -11.8115 | 0.00013898 |
| dry/OOP A / 5741 | 80m | gamma2 control | 0.962583, 0.0374168, 9.51323e-08, 1.20332e-07 | 0.00022075 | 0.000220747 | -2, -5.99413, -17.9882, -199.899 | 1.64978e-05 |
| dry/OOP A / 5741 | 80m | gamma1 candidate | 0.906848, 0.0931312, 9.402e-06, 1.18724e-05 | 0.000222807 | 0.000222753 | -2, -5.87808, -17.7548, -197.901 | 4.05013e-05 |
| dry/OOP A / 5741 | 40m | gamma2 control | 0.702551, 0.297448, 7.56339e-07, 9.56684e-07 | 0.000221299 | 0.00022127 | -2, -5.95342, -17.9067, -199.2 | 0.000130122 |
| dry/OOP A / 5741 | 40m | gamma1 candidate | 0.628707, 0.371208, 3.74772e-05, 4.73244e-05 | 0.000228361 | 0.000228139 | -2, -5.52616, -17.0469, -191.843 | 0.0001504 |
| dry/OOP A / 4426 | 80m | gamma2 control | 0.963627, 0.0363725, 9.61084e-08, 1.1939e-07 | 0.000216974 | 0.00021697 | -2, -5.99421, -17.9884, -199.901 | 1.57634e-05 |
| dry/OOP A / 4426 | 80m | gamma1 candidate | 0.908828, 0.091151, 9.49372e-06, 1.17834e-05 | 0.000219397 | 0.000219344 | -2, -5.87909, -17.7567, -197.918 | 3.90477e-05 |
| dry/OOP A / 4426 | 40m | gamma2 control | 0.710823, 0.289175, 7.641e-07, 9.49198e-07 | 0.000219833 | 0.000219804 | -2, -5.95461, -17.9091, -199.221 | 0.000125703 |
| dry/OOP A / 4426 | 40m | gamma1 candidate | 0.63658, 0.363335, 3.78428e-05, 4.69696e-05 | 0.000227022 | 0.000226802 | -2, -5.53456, -17.0636, -191.987 | 0.00014671 |
| dry/OOP A / 82 | 80m | gamma2 control | 6.70218e-08, 6.70218e-08, 0.559984, 0.440016 | 3.31085e-08 | 4.61047e-10 | -18, 54, 94.7047, 171.881 | 9.96268e-09 |
| dry/OOP A / 82 | 80m | gamma1 candidate | 1.74871e-05, 1.74871e-05, 0.543454, 0.456511 | 1.00734e-07 | 1.27149e-09 | -18, 54, 129.965, 136.572 | 2.28534e-09 |
| dry/OOP A / 82 | 40m | gamma2 control | 9.40989e-07, 9.40989e-07, 0.579974, 0.420024 | 5.29455e-08 | 4.17451e-10 | -18, 54, 147.081, 80.7988 | 5.81098e-09 |
| dry/OOP A / 82 | 40m | gamma1 candidate | 0.000100681, 0.000100681, 0.467792, 0.532007 | 2.91985e-07 | 2.54975e-09 | -18, 54, 147.113, 115.091 | 2.17517e-08 |
| dry/OOP A / 3390 | 80m | gamma2 control | 6.70218e-08, 6.70218e-08, 0.559984, 0.440016 | 3.31085e-08 | 4.61047e-10 | -18, 54, 94.7047, 171.881 | 9.96268e-09 |
| dry/OOP A / 3390 | 80m | gamma1 candidate | 1.74871e-05, 1.74871e-05, 0.543454, 0.456511 | 1.00734e-07 | 1.27149e-09 | -18, 54, 129.965, 136.572 | 2.28534e-09 |
| dry/OOP A / 3390 | 40m | gamma2 control | 9.40989e-07, 9.40989e-07, 0.579974, 0.420024 | 5.29455e-08 | 4.17451e-10 | -18, 54, 147.081, 80.7988 | 5.81098e-09 |
| dry/OOP A / 3390 | 40m | gamma1 candidate | 0.000100681, 0.000100681, 0.467792, 0.532007 | 2.91985e-07 | 2.54975e-09 | -18, 54, 147.113, 115.091 | 2.17517e-08 |
| dry/OOP A / 156 | 80m | gamma2 control | 0.159472, 0.0756075, 0.764921 | 5.0295e-08 | 6.00717e-10 | 34.3728, 104.351, 38.1008 | 1.8573e-08 |
| dry/OOP A / 156 | 80m | gamma1 candidate | 0.159507, 0.0749308, 0.765563 | 3.931e-07 | 4.74046e-09 | 68.0254, 80.3208, 101.347 | 1.63324e-08 |
| dry/OOP A / 156 | 40m | gamma2 control | 0.160222, 0.0716968, 0.768081 | 3.99819e-07 | 4.97293e-09 | 34.3728, 104.351, 38.1008 | 1.54404e-07 |
| dry/OOP A / 156 | 40m | gamma1 candidate | 0.159924, 0.0713593, 0.768717 | 1.56579e-06 | 1.96846e-08 | 68.0254, 80.3208, 101.347 | 6.72176e-08 |
| wet/IP B / 3654 | 80m | gamma2 control | 0.98026, 0.0197401 | 0.0149977 | 0.0149977 | -2, -2.01706 | 2.5254e-06 |
| wet/IP B / 3654 | 80m | gamma1 candidate | 0.98031, 0.0196902 | 0.0149592 | 0.0149588 | -2, -2.14061 | 2.07072e-05 |
| wet/IP B / 3654 | 40m | gamma2 control | 0.980339, 0.0196607 | 0.0149726 | 0.0149725 | -2, -2.11865 | 1.74628e-05 |
| wet/IP B / 3654 | 40m | gamma1 candidate | 0.980507, 0.0194927 | 0.0148336 | 0.014832 | -2, -2.55518 | 8.02563e-05 |
| wet/IP B / 3684 | 80m | gamma2 control | 0.98026, 0.0197401 | 0.0149977 | 0.0149977 | -2, -2.01706 | 2.5254e-06 |
| wet/IP B / 3684 | 80m | gamma1 candidate | 0.98031, 0.0196902 | 0.0149592 | 0.0149588 | -2, -2.14061 | 2.07072e-05 |
| wet/IP B / 3684 | 40m | gamma2 control | 0.980339, 0.0196607 | 0.0149726 | 0.0149725 | -2, -2.11865 | 1.74628e-05 |
| wet/IP B / 3684 | 40m | gamma1 candidate | 0.980507, 0.0194927 | 0.0148336 | 0.014832 | -2, -2.55518 | 8.02563e-05 |
| wet/IP B / 3714 | 80m | gamma2 control | 0.98026, 0.0197401 | 0.0149977 | 0.0149977 | -2, -2.01706 | 2.5254e-06 |
| wet/IP B / 3714 | 80m | gamma1 candidate | 0.98031, 0.0196902 | 0.0149592 | 0.0149588 | -2, -2.14061 | 2.07072e-05 |
| wet/IP B / 3714 | 40m | gamma2 control | 0.980339, 0.0196607 | 0.0149726 | 0.0149725 | -2, -2.11865 | 1.74628e-05 |
| wet/IP B / 3714 | 40m | gamma1 candidate | 0.980507, 0.0194927 | 0.0148336 | 0.014832 | -2, -2.55518 | 8.02563e-05 |
| wet/IP B / 3165 | 80m | gamma2 control | 0.509965, 1.5392e-05, 0.49002 | 0.0151514 | 0.0151514 | -2, -3.18582, -2.00488 | 1.82392e-05 |
| wet/IP B / 3165 | 80m | gamma1 candidate | 0.51035, 0.000266752, 0.489384 | 0.0151483 | 0.0151479 | -2, -3.18464, -2.00332 | 1.46936e-05 |
| wet/IP B / 3165 | 40m | gamma2 control | 0.510199, 0.000122373, 0.489679 | 0.0151509 | 0.0151508 | -2, -3.18436, -1.9906 | 3.74294e-05 |
| wet/IP B / 3165 | 40m | gamma1 candidate | 0.511596, 0.00106268, 0.487341 | 0.0151387 | 0.0151371 | -2, -3.1805, -1.99401 | 3.27317e-05 |
| wet/IP B / 3195 | 80m | gamma2 control | 0.509965, 1.5392e-05, 0.49002 | 0.0151514 | 0.0151514 | -2, -3.18582, -2.00488 | 1.82392e-05 |
| wet/IP B / 3195 | 80m | gamma1 candidate | 0.51035, 0.000266752, 0.489384 | 0.0151483 | 0.0151479 | -2, -3.18464, -2.00332 | 1.46936e-05 |
| wet/IP B / 3195 | 40m | gamma2 control | 0.510199, 0.000122373, 0.489679 | 0.0151509 | 0.0151508 | -2, -3.18436, -1.9906 | 3.74294e-05 |
| wet/IP B / 3195 | 40m | gamma1 candidate | 0.511596, 0.00106268, 0.487341 | 0.0151387 | 0.0151371 | -2, -3.1805, -1.99401 | 3.27317e-05 |
| wet/IP B / 3795 | 80m | gamma2 control | 0.509965, 1.5392e-05, 0.49002 | 0.00757572 | 0.00757571 | -2, -3.18582, -2.00488 | 9.11961e-06 |
| wet/IP B / 3795 | 80m | gamma1 candidate | 0.51035, 0.000266752, 0.489384 | 0.00757415 | 0.00757395 | -2, -3.18464, -2.00332 | 7.34681e-06 |
| wet/IP B / 3795 | 40m | gamma2 control | 0.510199, 0.000122373, 0.489679 | 0.00757543 | 0.00757541 | -2, -3.18436, -1.9906 | 1.87147e-05 |
| wet/IP B / 3795 | 40m | gamma1 candidate | 0.511596, 0.00106268, 0.487341 | 0.00756934 | 0.00756854 | -2, -3.1805, -1.99401 | 1.63658e-05 |

For example, dry row 5741 (`2c Jh`, `4h 7c Ad Kd 9d`, pot 8) has 80m fold/call probabilities `0.962583/0.037417` for gamma2 and `0.906848/0.093131` for gamma1; its additive loss rises from `1.64978e-5` to `4.05013e-5` chips. Wet row 3654 (`7h Js` facing a 202-chip pot) has almost unchanged fold/call probabilities near `0.9803/0.0197`, yet the snapshot-specific conditional call value changes and loss rises from `2.52540e-6` to `2.07072e-5` chips. Thus even a similar local probability does not isolate the cause of a cross-arm contribution change. Wet row 3165 is an unfavorable-to-the-diffuse-story improvement, from `1.82392e-5` to `1.46936e-5` chips, and is retained.

## Interpretation and next decision

1. **Poker weakness:** gamma-one averaging worsens river decisions broadly in these two known games despite improving the previously targeted dry turn row. The 80m river increases are `+0.0033953028621817763` dry and `+0.0011314315285646049` wet chips; they reconcile with turn deltas to the whole 80m regressions.
2. **New evidence:** top-ten positive shares are only 7.89% and 13.19%; 9,148/9,200 dry and 5,482/5,520 wet river rows worsen. The previously fixed wet 32-row group slightly improves in net. Selected actions and reach show representative patterns but not a single dominant repairable node.
3. **Decision enabled:** a later prospective strength experiment should test a mechanism affecting **broad river averaging or convergence**, rather than retuning the top few cards. A street-conditional averaging rule is a candidate hypothesis, not an established improvement; it needs its own frozen protocol and matched-work controls before training.
4. **Usefulness and limits:** this saved-policy diagnosis used 21.855 seconds rather than more training or reference compute, stayed within existing caps and passed scalar additivity. It cannot distinguish the effect of local probabilities from changing opponent strategies, reach and best-reply continuations across saved snapshots. Both cases are dependent, previously inspected development games; there is no population interval or unseen transfer claim.
5. **Change direction if:** a new qualified test finds the broad change is explained by an implementation defect, or a prospectively chosen independent input contradicts these known-case patterns. A failed scientific gate in a future experiment ends that experiment; this diagnostic alone does not authorize changing the default.

`p` and `Q` are descriptive values of finite saved-policy snapshots, **not causal one-action-swap gains or universal poker advice**. No policy was tuned on these evaluation outcomes. The raw source also records 40m and 80m score/policy hashes, full positive/negative/zero lists, selected-row replay identities, reach and exact conditional values.

### Reproduce and inspect in Terminal

From the repository root, the following command prints the top three worsening rows, their cards/actions, 80m saved probabilities and losses from the published archive (no training or solver call):

```sh
python3 - <<'PY'
import json
from pathlib import Path
r = json.loads(Path('results/known-high-spr-river-loss-redistribution/raw/result.json').read_text())
for pair in r['pairs']:
    if pair['work_label'] != 80_000_000:
        continue
    print(pair['game'], pair['ranking']['concentration'])
    for row in pair['ranking']['positive'][:3]:
        details = [x for x in r['observations'] if x['game'] == pair['game'] and x['exact_info'] == row['exact_info'] and x['work_label'] == 80_000_000]
        print(row['exact_info'], row['candidate_minus_control_chips'])
        for x in details:
            print(x['arm'], x['hole'], x['board'], x['legal_actions'], x['saved_probabilities'], x['counterfactual_reach'], x['saved_prefix_reach'], x['alternative_action_values_chips'], x['additive_contribution_chips'])
PY
```

The source command `PATH="$(pwd)/../../work/bootstrap/bin:$PATH" UV_PROJECT_ENVIRONMENT="$(pwd)/results/runs/guarded-skip-requalification-20261118/envs/base311" uv run --locked python scripts/run_high_spr_river_loss_redistribution.py --output NEW_OUTPUT_DIR` is rerunnable only after reproducing its committed source/admission archives and with a **new** output path; it replays saved policies and never trains. Do not use it to retry an unfavorable scientific outcome or replace this immutable evidence.
