# Prospective amendment 1: audit-clock attribution

**Issue #4; December 3, 2026 Pacific; before any composite policy or score.**
The [original published protocol](known-high-spr-street-splice.md), SHA-256
`7b80cf1f2d1e99b4f3e48e6366c6a57c34acabd37b870bd78f6370dc7d50c0d3`,
incorrectly calls `124.245165667` seconds the PR #149 eight-scalar audit
runtime. That value is the rounded-down displayed time of the **earlier PR
#144 32-case audit** in
[`results/dcfr-high-spr-80m-new-physical/native/audit-exit.json`](../results/dcfr-high-spr-80m-new-physical/native/audit-exit.json),
whose exact `elapsed_seconds` is `124.24516566700186`. PR #149's actual
eight-scalar audit took `28.45419724995736` seconds. The [PR #149 audit
admission](../results/known-high-spr-dcfr-linear-average/audit-admission/decision.json)
already used the prior **32-case** clock for its conservative forecast.

For PR #151's one four-scalar comparison-only audit, retain the original
protocol's **unchanged** bound `302.124 < 900` whole seconds and strict
900-second/1.5-billion-byte caps. Recompute the conservative bound from the
authenticated PR #144 32-case exit record using the previously declared
eight-case allowance: `2 × (ceil_millis(124.24516566700186 × 8/32)
+ 120) = 302.124`. This deliberately budgets eight scalar equivalents for
four fixed new scalars. The data-only audit admission must verify the exact
record and arithmetic; reject a changed clock or bound. No input, policy,
selection rule, metric, threshold, publication boundary, retry or cap changes.
Preserve the original protocol bytes and this amendment as separate
prospective history.
