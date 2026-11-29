# Test a bounded one-game-at-a-time reader for saved turn policies

**Issue #4; November 28, 2026 (PST). Prospective resource protocol.**
Publish this document and its [machine contract](../configs/known-turn-streaming-preflight.json)
before running any new real-input preflight, deriving a new policy, or
measuring its memory. This is a **distinct resource and correctness
question**, not a retry or reinterpretation of [PR #123's failed
strength study](known-turn-late-window-readout-result.md). PR #123's
1.5-billion-byte RSS gate remains failed and its unpersisted first
score remains unseen. This milestone will produce **no new candidate
poker-strength score or reference comparison**.

## Question, fixed inputs and mechanism

Can the exact four already known PR #116 signed exact-turn 10m-to-40m
mass suffixes be constructed and receipt checked **serially, one game
per child process**, under the unchanged 1,500,000,000-byte per-child
RSS and 900-second whole-process limits? PR #123's single process
retained four scoring contexts and suffix arrays together, then sampled
at least 1,608,187,904 bytes RSS and stopped. Retention is a plausible
cause, not a measured attribution. The control is that published failed
run, reported descriptively; no matched rerun of it is allowed.

The [parent contract](../configs/known-turn-late-window-readout.json)
fixes dry A, wet A, dry B, wet B, path indices `01,03,05,07`, signed
exact-turn PCG64(0) source trajectories, first complete-iteration
10m/40m crossings at actual work 10,117,956/40,205,562, all file
hashes, 36-chip initial pot and the candidate math. Use it unchanged:
`normalize(M_40m - M_10m)` with original linear iteration weights,
strict nonnegative mass and the existing uniform legal-row fallback
only for zero suffix mass. No training, new seed, alternative cutoff,
mixture, clipping, representation or action change. These inputs were
already trained and inspected; they are **known**, dependent games.

For each fixed path in published order, a fresh child must verify the
parent protocol/config hashes, every path file receipt, source summary
and event inventory, recall=0, control snapshot, 10m/40m mass/schema,
nonnegative subtraction and legal normalization. It may replay the
archived source scores to prove unchanged inputs. It must **never call
the own scorer on a newly derived suffix**. Save the suffix policy bytes,
receipt, support, rows, work identity, elapsed time and peak child RSS
before releasing that child. The parent must run no two children
together and must retain each completed case and any failure. It must
not inspect action probabilities, rank cases, or use the partial PR
#123 policy for tuning or selection. Future strength work may use all
four published policies only under a separate prospective protocol;
no favorable subset may be selected from this preflight.

## Fixed metrics, decision and budgets

Primary resource metrics are the **maximum child peak RSS in bytes**
and **whole parent wall seconds**. Record every child's actual RSS and
time, complete-case count, policy hash, mass/summary receipts, legal
row check, recall violations, positive suffix-mass coverage overall
and on the river, and zero-mass fallback fraction. Coverage is a
construction diagnostic, not a strength outcome or selection rule.
Record environment, hardware, source revision/dirty status and
`uv.lock` hash. Compare the new resource observations with PR #123's
one sampled 1,608,187,904-byte RSS lower bound and 101.611-second
failed wall clock **descriptively**, not as a matched speedup or memory
effect estimate.

The bounded resource result is **pass** only if all four fixed children
complete once with valid, pinned, legal policies, zero recall,
no newly derived candidate score, each child peak RSS **strictly below
1,500,000,000 bytes**, and whole-process wall time **strictly below
900 seconds**. Any missing input, mismatch, memory/time violation,
partial grid or software failure is **inconclusive for resource
feasibility** and stops this milestone with retained evidence. No
poker-strength positive/negative classification is possible here.
The strict 900 seconds includes a 120-second failure-save reserve;
internal work must stop by 780 seconds. No retry, added worker, budget
extension or threshold change is allowed to obtain a pass.

Before the one real preflight, complete isolated source and focused
synthetic process/inventory tests, Ruff, format, strict mypy, full base
Python 3.11/3.12 local fast suites, optional 3.11/3.12 validation,
pinned all-file hooks, source guards and hosted 3.11 shards/aggregate
plus 3.12. Publish and GitHub byte verify the qualified source receipt.
Then pass and publish a **fictional-only proof under 180 whole seconds**
of serial child ownership, mass subtraction, receipt preservation and
zero-row fallback, without opening these real masses.

The separate **data-only compute admission under 180 seconds** must
check every frozen input digest, PR #123's published failed whole clock
`101.610671709` seconds, round it **up** to `101.611`, and require the
prospective conservative bound `4*101.611+120=526.444<900` seconds.
This bound allows four independent child startups/preflights plus an
inside-cap failure reserve. It is a planning forecast, not a guaranteed
runtime or permission to exceed either cap. Publish and GitHub byte
verify admission before any real child starts. If it rejects, stop.

After the one admitted read-only preflight, publish complete and partial
raw policies/resource records before any later study. Write one fixed
resource report, complete appropriate local/optional/hooks/hosted checks,
source-bound receipt, attributed solo review and history-preserving
merge if eligible. Keep PR #123's memory failure, PR #121's negative
strength result and PR #122's inconclusive diagnosis unchanged.
Reference strategies remain comparison-only and unused here. This
milestone does not promote a default or claim improvement in poker play.
