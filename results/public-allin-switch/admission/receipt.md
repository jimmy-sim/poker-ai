# Conservative own-compute admission

Applied once to the frozen [score-blind profile](../profile/profile.json), SHA-256 `c4ce3620d3523375672f85beb66c055860444780ff19d4d2556f6cb14a3cfe93`, under the prospectively published formula. The [job](job.txt), [decision](decision.json), [log](admission.log) and [exit 0](admission.exit) are retained. Largest per-spot load/switch/validate time `L = 10.761632709065452` seconds. Conservative bound `2 × (4L + 36×2 + 4×60) + 120 = 830.0930616725236` seconds, **strictly below 900 seconds**. Profile runtime `42.65475216705818 < 180` seconds and peak RSS `553156608 < 1500000000` bytes. Decision **admitted**. Decision SHA-256 `a2ff108a09c04a5343d0352fb3f20a51bc8f8bbdc44f8a726dd57e536b6b35ed`.

This admission is a forecast, not a poker-strength result. It does not authorize raising the whole-run or memory caps, restarting a scientific process after interruption, or changing the frozen assessment criteria.
