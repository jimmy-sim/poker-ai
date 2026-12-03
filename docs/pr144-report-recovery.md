# PR #144 saved-policy report recovery — prospective protocol

**Published before recovery execution, 2026-12-02.** This separate, data-only
analysis uses PR #144's already published policies and comparison-only audit.
PR #144 stopped inconclusive at its one permitted report attempt; its failed
gate, stop archive, thresholds, and final-check absence remain unchanged.
Recovery cannot retroactively qualify PR #144 or promote a default.

## Fixed question and inputs

Can the originally specified 32-case and turn/river decision report be reproduced
from exact saved records after correcting the report's archive path? Use only the
four selected physical inputs and eight matched-work paths in the frozen
[PR #144 protocol](dcfr-high-spr-80m-new-physical.md), with its 40m/80m snapshots,
readouts, metrics, signs, tolerances, thresholds, and ranking. These are dependent
known-template cases, not unseen validation. No training, new selection, or
reference solver invocation is allowed.

Immutable source is commit `7357ab541a875667a61b29ff3ee51e72833fdb69`,
fingerprint `6a28a881ea54f0b7adcd0b6e7b423e32e715ca5bbcbef9b47a17285da4ec42c7`.
Pinned SHA-256: original protocol `515920b1bdf0ac25f54a87cc9d134646b73416defa36a2eb2e00c20d9144d05c`;
original report `83ae7e7c37707227ea36635d784019c445631f2dad4566f71da2739cf969ed79`;
own manifest `edc220e93c8809d9be7f203c71bf4bad335b5a4947baa84ea9c596cdcb789544`;
native manifest `427c7310890dfa1697d105856a4f9eceafef2ef13338670f89f4c3fc571979d8`;
stop manifest `e0de027b372371c8bd5d088c89042a45c7707ce86dd74ba227c929ba480a2e93`;
`own/raw/started.json` `25a53709dae5bf9e85c6c63386315ad0b5fc697c9be825092418c7b54b438409`.
Authenticate all archive members and introducing Git commits with existing guards,
including predecessor source, selection, proof, profile, admission, own,
audit-admission, native, and stop. Reject missing, changed, extra, uncommitted,
or unpublished evidence. Preserve original archive and receipt bytes.

## Isolated change and acceptance

Copy the frozen report into a new isolated recovery module and change only its two
own-archive reads from `own/study` and `own/started.json` to `own/raw/study` and
`own/raw/started.json`. A source-equivalence regression must prove those are the
only differences. New tests must cover the published layout and rejection of
missing/altered archive records. Original source globs and all historical files
remain untouched.

One recovery report must reproduce 32 fixed case scores, eight final policies,
additive turn/river contributions (reconciliation below `1e-9` chips; negative
numerical slack at most `1e-12`), and top-three turn and river control-ranked
decision rows per game, including saved probabilities, reach weights, and
alternative-action values. Apply the original decision function unchanged.
Report its data-only classification separately from the **original inconclusive
qualification outcome**. Include all case gains, threshold outcomes, hashes,
uncertainty, scope, runtime and peak RSS. Recovery does not erase the failure.

## Gates, budget, stopping

1. Publish this protocol on a separate branch/PR linked to issue #4 and PR #144;
   byte-verify before recovery outcomes.
2. Implement and test isolated source; run focused regression and full exact-source
   Python 3.11/3.12 base and optional suites, lint/format, strict typing, hooks,
   and five hosted CI jobs. Publish a source/check receipt and verify hosted
   success before report execution. Focused tests never substitute for full suites.
3. Authenticate evidence and source before **one** report attempt. Whole cap
   `3600` seconds with `120` seconds reserved inside; peak RSS strictly below
   `1,500,000,000` bytes. The failed report reached its final read in `118.917`
   seconds, so conservative planning `2 × (118.917 + 120) = 477.834 < 3600`.
   This admits saved-policy replay only. Persist command, revision, interpreter,
   lock, hardware, PID, start/deadline, logs and exit outside temporary storage.
   Never silently restart an interrupted attempt.
4. Publish raw recovery report and hashes, then complete report-head local,
   optional, hooks and hosted checks. PR #144 gates remain failed.

Any missing/altered record, guard failure, qualification failure, timeout, memory
overrun, incomplete grid, additive mismatch, or other required gate stops this
recovery. Retain partial/failing results. Do not repair evidence, relax guards,
select favorable cases, extend caps or retry for acceptance. Reference remains
comparison-only. Use PR/repository status routes; the rejected issue-comment
endpoint remains prohibited.

**Direction review:** High-SPR transfer remains uncertain despite four directional
own gains. This task decides whether the saved decisions support the frozen
classification and identifies the largest turn/river contributors. It is the
smallest permitted data-only step. Missing or unverifiable archives, or failed
qualification, ends it.
