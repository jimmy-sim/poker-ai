# Saved high-SPR wet decision-row recovery

**Issue [#178](https://github.com/jimmy-sim/poker-ai/issues/178), PR [#179](https://github.com/jimmy-sim/poker-ai/pull/179); December 7, 2026 Pacific.** The separately registered, data-only recovery **passed its lossless archive and stored-row arithmetic checks**. This does **not** repair [PR #177](high-spr-wet-decisions-result.md): its original compressed-archive gate failed and its result remains **inconclusive**. [PR #175](high-spr-fixed-returns-result.md) remains **return-negative and unaudited** under its frozen stop rule. No policy, tree, solver, training run, random deal, or default was changed or re-evaluated here.

## Inputs and method

The [prospective protocol](high-spr-wet-row-recovery.md) pinned the two original complete PR #177 raw files, PR #175 and PR #177 own summaries, failure record, source and receipts by SHA-256 before this reader was implemented. Exact-source base Python 3.11/3.12, fixed optional 3.11/3.12, hooks, and the two five-job hosted source checkpoints passed. The [source receipt](../results/high-spr-wet-row-recovery/source-checks/manifest.json) preserves full checks and prequalification failures. One fictional proof, one score-blind two-file hash profile, and a separate conservative 480.0159775-second forecast preceded the one admitted compression. The [published gzip copies](../results/high-spr-wet-row-recovery/compressed/manifest.json) decompress to the exact original 9,848,239 and 9,902,803 bytes and hashes. Only after those copies were committed and GitHub-byte-verified did the one [stored-row audit](../results/high-spr-wet-row-recovery/audit/manifest.json) read decision values.

The audit independently summed every saved row as `candidate reach × Σ_action [(DCFR probability − signed probability) × signed-continuation conditional action value]`, using `math.fsum`. All 2,770 rows in each of six cells were retained, including unreachable rows. Action menus, card uniqueness, finite values, probability mass, nonnegative reach, stored terminal mass and per-street/whole-root reconciliation passed the preregistered guards. Every summed difference agrees with both unchanged published own roots and the saved street totals to strict absolute error `<1e-9` chip. These are **stored-value checks**, not fresh tree/root or terminal-mass calculations. The values are seat-1 net chips from the original four-chip starting pot; positive DCFR−signed means DCFR earns more against that fixed opponent.

| Known wet/IP game | Opponent | Signed chips | DCFR chips | Difference chips | Difference initial pots | Turn chips | River chips | Reached/all rows | Top-five unfavorable concentration |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| A | Passive | 40.393837011 | 47.513664381 | +7.119827371 | +1.779956843 | +3.081751690 | +4.038075681 | 186/2770 | 0.984107, concentrated |
| A | Pressure | 58.954997648 | 57.992354419 | −0.962643229 | −0.240660807 | −0.962386476 | −0.000256753 | 96/2770 | 0.999059, concentrated |
| A | Uniform | 35.197968988 | 33.797205360 | −1.400763628 | −0.350190907 | −1.478831397 | +0.078067768 | 2770/2770 | 0.961325, concentrated |
| B | Passive | 159.192067386 | 179.794276438 | +20.602209052 | +5.150552263 | +10.463202574 | +10.139006477 | 186/2770 | no unfavorable rows |
| B | Pressure | 181.817837912 | 181.818175825 | +0.000337913 | +0.000084478 | +0.000272586 | +0.000065327 | 96/2770 | 0.625000, diffuse |
| B | Uniform | 93.823711749 | 93.006950583 | −0.816761166 | −0.204190292 | −0.885409092 | +0.068647926 | 2770/2770 | 0.999998, concentrated |

The prospective ranking uses descending absolute component with ascending information-index ties; the [raw audit JSON](../results/high-spr-wet-row-recovery/audit/result.json) includes top ten overall, top five favorable and unfavorable, their shares, every cell summary, and complete representative rows. A concentrated label means the top five unfavorable rows account for at least 80% of *absolute unfavorable* contribution, not 80% of the net difference. B/passive has no unfavorable rows, so the label does not apply.

## Representative decisions and interpretation

At A's turn board `8s 9d 6s Tc`, holding `7c Kd`, legal actions are check, raise to 4, and raise to 198 chips. The saved signed probabilities are `[0.374464, 0.107556, 0.517979]`; DCFR's are `[0.274247, 0.076956, 0.648797]`. Candidate reach is 0.5. Against **uniform**, the saved signed-continuation action values are `[72.236020, 59.897738, 46.454545]` chips; the independently recomputed node component is **−1.497565** chips. Against **pressure**, the same policy change faces values `[111.817851, 90.908264, 90.909091]` and contributes **−1.047703** chips. Against **passive**, values are `[38.744791, 59.181172, 90.909091]` and the same change contributes **+3.099338** chips. Thus the large A turn effect changes sign with the opponent, as expected for a fixed-opponent tradeoff; this record alone does not show why the policy shifted toward the large raise.

At B's turn board `Kc Js As 6c`, holding either `9h Jh` or `Kd Ah`, the legal menu is likewise check, raise to 4, raise to 198. For each hand the signed vector is `[0.0000364, 0.170477, 0.829487]`, DCFR `[0.0000148, 0.0916461, 0.908339]`, and candidate reach is 0.5. Against **uniform**, the saved conditional values are `[111.233687, 103.135934, 91.909091]`; each hand contributes **−0.442720** chips. These two reached turn rows nearly account for B/uniform's −0.885409-chip turn sum. Conversely B/passive's `9h Jh` row contributes **+5.231601** chips under that opponent's values `[60.236404, 49.121675, 181.818182]`. B/pressure's total +0.000338-chip difference is tiny and dependent on these same finite cases.

The opponent is fixed to PR #175's original passive, pressure or uniform-over-supported-legal-actions behavior. A row uses **DCFR reach and signed continuation**: its conditional action values assume signed play after that decision, while the reach includes the original weighted ranges and earlier candidate/opponent actions. Its component is one term in a valid additive decomposition. It is not the gain from changing a single action while holding the rest of the DCFR policy fixed, and it is not advice for a different hand, range, stack, opponent or full Hold'em game. The six cases are previously inspected and dependent, not unseen transfer or independent training-seed replications.

## Outcome, limits and next decision

The recovered saved rows support a **known-case, opponent-specific turn tradeoff**: larger DCFR raises at a few reached turn information sets are favorable against passive but unfavorable against uniform and, for A, pressure. This explains the *stored decomposition* of the already published own return differences. It does not independently audit full-policy roots, undo PR #175's negative acceptance, validate PR #177 retroactively, establish a broadly stronger agent, or justify tuning a policy from these hindsight examples. A future poker-quality question should prospectively test whether an opponent-aware action rule or separately designed training objective can improve fixed-opponent return **without** sacrificing the existing exploitability and safety gates; it needs its own protocol and evaluation inputs. No such experiment started here.

**Verification and provenance.** Proof launcher 4.695 s, profile 5.639 s, admission 5.127 s, compression 4.924 s and stored-row audit 3.855 s; parent RSS peaks 122,503,168 / 101,318,656 / 99,663,872 / 142,311,424 / 192,905,216 bytes, respectively, all under the registered caps. Stage PIDs, commands, deadlines, logs and outputs persist in the parent work directory's `high-spr-wet-row-recovery-stages/`. Final exact-report local/optional/hooks and hosted checks are pending at this report checkpoint. Source/receipt hosted runs: [protocol](https://github.com/jimmy-sim/poker-ai/actions/runs/47798379832), [source](https://github.com/jimmy-sim/poker-ai/actions/runs/47808887510), [receipt](https://github.com/jimmy-sim/poker-ai/actions/runs/47812223116), all five jobs passed. Intermediate evidence-head CI runs may be superseded by later pushes and are not claimed as passed. Codex assisted; no human time or personal learning was reported.

Inspect the saved summaries and representative rows from a normal clone:

```sh
python3 - <<'PY'
import json
from pathlib import Path
r = json.loads(Path('results/high-spr-wet-row-recovery/audit/result.json').read_text())
for spot, cells in r['games'].items():
    for style, cell in cells.items():
        print(spot, style, cell['difference_chips'], cell['turn_chips'], cell['river_chips'])
        for row in cell['representative_rows']:
            if row['info'] in cell['ranking']['unfavorable_top_five'][:1]:
                print('  ', row['hand'], row['board'], row['actions'], row['candidate_probabilities'], row['conditional_action_values_chips'])
PY
```

**Interview checks.** Q: Does matching a published root difference independently verify that root? A: No; this audit recomputes stored-row arithmetic from the same saved evidence. Q: Why can the same policy shift help versus passive and hurt versus uniform? A: The opponent's legal-action probabilities change conditional action values while the saved policy probabilities stay fixed. Q: Does this recovery erase PR #177's failed archive gate? A: No; its frozen gate and inconclusive classification remain unchanged.
