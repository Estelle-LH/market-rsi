# Round 18 16-to-3 research tree

## Reproduce the score trajectory

The reproduction ladder separates the actual `3.00→3.18` early lineage, the
parallel advisor330 `3.30→3.32` tree/memory study, and the distinct advisor352
`3.52→3.80` mechanism study. It records KEEP/REJECT decisions and marks external
imports and attribution gaps explicitly:

- [`analysis/REPRODUCTION-LADDER-3.00-TO-3.80.md`](analysis/REPRODUCTION-LADDER-3.00-TO-3.80.md)
- [`analysis/REPRODUCTION-LADDER-LOCAL-REPLAY-ADDENDUM.md`](analysis/REPRODUCTION-LADDER-LOCAL-REPLAY-ADDENDUM.md)
- [`analysis/reproduction-ladder-3.00-to-3.80.json`](analysis/reproduction-ladder-3.00-to-3.80.json)
- [`analysis/reproduction-ladder-local-assets.json`](analysis/reproduction-ladder-local-assets.json)
- verifier: `tools/earnings_reproduction_ladder.py`
- local private score replay: `tools/earnings_local_score_replay.py`

Canonical clean report and one-command rerun:

- [`analysis/CLEAN-EXPERIMENT-REPORT-3.00-TO-3.80-20261204.md`](analysis/CLEAN-EXPERIMENT-REPORT-3.00-TO-3.80-20261204.md)
- [`analysis/clean-trajectory-replay-plan.json`](analysis/clean-trajectory-replay-plan.json)
- runner: `tools/earnings_clean_trajectory_replay.py`

Continuous single-parent composition analysis:

- [`analysis/CONTINUOUS-COMPOSITION-REPORT-3.00-TO-3.80-20261204.md`](analysis/CONTINUOUS-COMPOSITION-REPORT-3.00-TO-3.80-20261204.md)
- [`analysis/continuous-composition-replay-receipt-20261204.json`](analysis/continuous-composition-replay-receipt-20261204.json)
- runner: `tools/earnings_300_to_330_bridge.py`

This recomputes a mechanism-composition path through 3.46 and measures the
remaining 105-target portfolio gap to the imported 3.80 checkpoint.

This directory records the prospective implementation of a new search policy:
zero to sixteen evidence-admitted children per level, global retention of at most three qualified nodes,
and explicit compatible multi-parent combinations in later levels.

This is an **offline engineering and reused-panel Discovery workspace**, not a
live experiment authority. It does not register money, create a provider
credential, admit a Source, create a runtime, or authorize an API call.

## Progress records

- `logs/events.jsonl` is the append-only, hash-chained machine log.
- `logs/RESEARCH-DIARY.md` is generated from that verified log in plain language.
- `logs/evolution-trajectory.json` is the required per-level record of the
  prediction parent, memory trigger, changed component, score delta, exact
  improvement origin, research learning and next-round use.
- `logs/EVOLUTION-TRAJECTORY.md` is its generated readable form.
- `event-inputs/` preserves the reviewed bodies used to append each initial
  implementation event. Chain fields and timestamps are assigned by the logger.

Verify the machine log and regenerate the diary with:

```sh
python3.14 tools/earnings_progress_log.py verify \
  --log research/market_rsi/experiments/round18_16x3/logs/events.jsonl

python3.14 tools/earnings_progress_log.py render \
  --log research/market_rsi/experiments/round18_16x3/logs/events.jsonl \
  --diary research/market_rsi/experiments/round18_16x3/logs/RESEARCH-DIARY.md
```

The records describe observable actions, evidence and decisions. They must not
contain credentials, protected payload bodies or hidden reasoning.

Every completed evolution level must add one validated trajectory entry. A
positive prediction delta is rejected unless it names an improvement origin;
a flat or negative level is rejected if it falsely claims a prediction origin.

New levels after level 11 must also pass the machine-readable advisor-lessons
policy in `rules/advisor-lessons-policy.json`. It prevents historical/rerun
variance from being claimed as predictor gain, rejects parameter-only swarms
after a plateau, treats evidence quantity only as a control, and requires an
independent panel for confirmation. The readable form is
`rules/ADVISOR-LESSONS.md`.

```sh
PYTHONPATH=tools python3.14 tools/earnings_evolution_trajectory.py verify \
  --trajectory research/market_rsi/experiments/round18_16x3/logs/evolution-trajectory.json

PYTHONPATH=tools python3.14 tools/earnings_evolution_trajectory.py render \
  --trajectory research/market_rsi/experiments/round18_16x3/logs/evolution-trajectory.json \
  --output research/market_rsi/experiments/round18_16x3/logs/EVOLUTION-TRAJECTORY.md
```

## Current implementation status

Completed and focused-tested:

- append-only hash-chained event log;
- deterministic plain-language diary;
- explicit harness/research/prediction/variance claim guards;
- zero to sixteen evidence-admitted children per level; sixteen is capacity,
  not a quota;
- explicit one-to-three-parent lineage and compatible combination policy;
- sibling-isolated memory inputs;
- one terminal outcome for every declared child before selection, including a
  valid zero-child convergence level;
- historical score-and-mechanism-diversity top-three selections remain
  verifiable, while all prospective levels use one active canonical champion
  plus zero to two temporary research challengers;
- prospective challengers must at least tie the incoming champion and add a
  different mechanism family; losing children are archived after their
  terminal memory delta, never retained merely to fill three seats;
- branch-only candidate lessons plus shared-memory learning from every fully
  evaluated terminal child; only the active champion and unresolved temporary
  challengers retain live branch memory;
- explicit conflict records for differing accepted lessons.
- one complete 74-file synthetic level with real content hashes, 16 terminal
  outcomes, top-three selection and selected-memory merge.
- a 25-company/125-target Discovery contract with separate sealed confirmation;
- a fail-closed prospective live-admission contract covering Source, review,
  sealed input, finance, runtime, ownership, privacy, clocks and closure.
- a verified mode-0600 local bridge to all 40 historical archive artifacts;
- a candidate-independent Round18 root template bound to the reproduced 3.24
  reference without relabelling run variance as algorithmic improvement.
- an exact CPython 3.14.8 replay of the advisor 3.30 parent;
- a first real 16-child Discovery level in which 11 children tied 3.30 and
  five scored 3.28, followed by a global top-three selection;
- a memory-guided second 16-child Discovery level with conditional evidence
  gates and compatible combinations: 12 children scored 3.32 and four tied
  3.30, with the top three again selected globally;
- an exact frozen 3.32 champion binding. The champion applies gain scale 0.75
  only when search direction disagrees with the model-family center and
  evidence coverage is at least 0.75; otherwise it preserves the 3.30 rule.
- ten subsequent 16-child levels (160 additional complete candidates) that
  tested agreement-side scaling, evidence-consistency gates, robust blending,
  family order statistics, target-kind calibration and filing-record quantity
  gates, search-concentration gates and a policy-admitted diverse evidence
  level. None exceeded 3.32; the later levels exposed one-company loss
  boundaries and stopped those exact recipe families. Across all twelve
  levels, 192 children were fully evaluated.
- two additional boundary levels brought the total to fourteen complete
  16-child levels. Level 13 showed that broad forecast-family anchors were
  harmful; Level 14 showed that sparse family-agreement nudges could tie 3.32
  but did not improve it.
- a tested, fail-closed fresh-evidence bridge now binds the advisor's
  three-call-per-company search routine to the existing sole ledger, the
  frozen 3.32 parent, fixed owner windows and resumable per-company receipts.
  This capability is engineering readiness only until an admitted live batch
  actually completes and is scored.
- the distinct advisor352 continuation is now part of the same validated
  evolution trajectory.  Level 15 records the non-comparable root boundary;
  levels 16-19 record four exactly attributed changes from full Discovery
  3.70 to 3.80 and mechanism-conservative 3.62 to 3.72; levels 20-21 record
  the negative headroom result and reproducibility seal.  This import does not
  relabel the older advisor330 3.32 result as the parent of 3.70.
- a tested zero-reward transfer gate now separates legitimate use of
  pre-target public history from reward hacking.  Exact period identities and
  fully reconciled component arithmetic may pass exact semantic checks;
  latest-increment and seasonal-ratio rules additionally require at least
  three pre-target rolling trials, majority wins and lower MAE than baseline.
  Any current-target answer or reward exposure forces `ABSTAIN`.

The 3.32 result is a **Discovery result on the reused 25-company panel**, not a
sealed confirmation claim. The candidate is frozen and further selection on
that panel stops here.

Latest completed experiment:

- the paid post-3.80 fresh-public-evidence batch completed all 25 companies,
  125 targets and 75 logical calls;
- two uncertain provider failures were conservatively charged and closed, then
  settled companies were carried byte-for-byte into immutable successor plans;
- total new charge was `$6.090942500`, with zero pending ledger rows;
- the resulting candidate scored **3.74**, below the canonical **3.80** parent;
  43 targets changed, three companies lost 0.5 points, and none improved;
- decision: `REVERT`, archive the 3.74 child, keep 3.80 as the sole champion;
- heldout remains sealed. This is a reused-panel Discovery result, not an
  independent confirmation claim.

The scientific lesson is that fresh filing evidence is not automatically
better evidence. A later child must test a small, predeclared and
reward-independent acceptance or abstention gate. It must not hand-repair the
three losing answers after seeing their scores. The engineering lesson is
separate: exact cross-window carry-forward and conservative failure
reconciliation now work and were used to complete the batch.

Pending:

- one small reward-independent evidence-quality or abstention hypothesis;
- sealed independent confirmation only after the Discovery champion is ready.

The selective Discovery child implements the first pending item. It accepts a
fresh value only when the sealed public audit contains at least two opened rows
from at least two distinct SEC filings and weighted novelty is at least 0.75;
otherwise it keeps the exact 3.80 parent value. The gate admitted 3 of 125
targets and was frozen before scoring. It subsequently scored **3.80**, tying
the parent across all 25 companies with two score-effective target changes.
The parent remains the sole champion. The gate is retained only as one
temporary, non-losing and mechanism-distinct challenger; it is a safety result,
not a prediction improvement.

Level 28 changed only
the final model contract: a material move from 3.80 requires matching entity,
metric, period and unit plus direction agreement with the public cross-family
median. Search, passage selection, parent, scoring and heldout boundary remain
fixed. The full 25-company run completed 75 calls for `$4.142582500` with no
provider failure and no pending request. It scored **3.74**, lowering three
companies and improving none. Although it differed numerically from the broad
Level 26 child on 42 targets across 22 companies, its score and company outcome
counts were identical. Decision: `REVERT` and stop prompt-only amount
consistency. A later child must carry deterministic proof fields and pass a
machine verifier before replacing a parent value.

The deterministic proof contract is now connected to the frozen Level 29 live
profile. A revision
must cite opened public evidence, reproduce each operand from the cited text,
match the exact issuer/title/unit, mention the requested period year and pass
exact arithmetic for a bounded operation. Any malformed or unverifiable proof
falls back to the exact parent. The proposal, prompt, verifier and live-runner
binding are frozen before results. No provider call, candidate or score exists
for Level 29 yet, so this is research-design readiness rather than prediction
improvement.

The complete Level 29 experiment then ran the frozen profile across all 25
companies and 125 targets. All 75 logical calls settled for `$3.527510000`
with no provider failure, retry or pending ledger row. Every target had one
well-formed model decision, but all 125 decisions retained the parent; the
verifier therefore accepted zero revisions. The candidate changed zero
targets and scored **3.80**, tying all 25 companies. Decision: retain the 3.80
champion and stop this exact proof-generation recipe. This is evidence that
the formal loop can now run continuously, but it is not prediction gain. A
later experiment should improve proof construction from already opened public
spans while preserving the same fail-closed verifier; it must not weaken the
gate after seeing this tie.

The next zero-cost step separates proof construction from prediction. A
deterministic builder now extracts at most eight direct candidates per target
from the already opened public spans, requiring the requested year, metric
term overlap, an explicit unit and the same source/target scale. On the sealed
Level 29 public audits it found 707 verifier-compatible candidates across 94
of 125 targets; 31 targets safely had none. This is only an offline extraction
capability. It has not selected a candidate or changed the 3.80 score.

The frozen Level 32 profile adds only the missing selection step. For each
target the model may return `parent` or one numbered deterministic candidate;
it cannot write a free numeric value. Code converts a valid selection into a
direct proof and the unchanged verifier remains authoritative. Forty-four
focused tests pass. No provider request or prediction evaluation has occurred
for this profile yet.

The complete Level 32 run supplied 668 bounded candidates across the 25-company
panel. All 75 calls settled for `$3.551967500` with no provider failure, retry
or pending row. The model nevertheless selected `parent` for all 125 targets;
zero revisions were admitted and the candidate scored **3.80**, tying all 25
companies. This resolves the proof-format question: the missing mechanism is
not extraction or validation, but a forecast bridge from current facts and
public guidance to future-period estimates. Direct-value selection is stopped.

Run the current zero-cost focused suite with:

```sh
PYTHONPATH=tools:tests python3.14 -m unittest \
  tests/test_earnings_progress_log.py \
  tests/test_earnings_frontier16.py \
  tests/test_earnings_branch_memory.py \
  tests/test_earnings_frontier16_dryrun.py \
  tests/test_earnings_evaluation_protocol.py \
  tests/test_earnings_round18_live_admission.py \
  tests/test_earnings_round18_fresh_live.py \
  tests/test_earnings_live_admission.py \
  tests/test_earnings_round18_local_bridge.py \
  tests/test_earnings_round18_root_template.py \
  tests/test_earnings_advisor330_discovery.py \
  tests/test_earnings_advisor330_level2.py \
  tests/test_earnings_advisor330_level3.py \
  tests/test_earnings_advisor330_level4.py \
  tests/test_earnings_advisor330_level5.py \
  tests/test_earnings_advisor330_level6.py \
  tests/test_earnings_advisor330_level7.py \
  tests/test_earnings_advisor330_level8.py \
  tests/test_earnings_advisor330_level9.py \
  tests/test_earnings_advisor330_level10.py \
  tests/test_earnings_advisor330_level11.py \
  tests/test_earnings_advisor330_level12.py \
  tests/test_earnings_research_policy.py \
  tests/test_earnings_evolution_trajectory.py \
  tests/test_earnings_advisor352_transfer_gate.py \
  tests/test_earnings_next_experiment_proposal.py \
  tests/test_earnings_fresh_evidence_gate.py \
  tests/test_earnings_amount_consistency_proposal.py \
  tests/test_earnings_verified_amount_proof.py \
  tests/test_earnings_verified_amount_company.py \
  tests/test_earnings_verified_amount_proposal.py \
  tests/test_earnings_public_amount_candidates.py \
  tests/test_earnings_bounded_direct_company.py \
  tests/test_earnings_bounded_direct_proposal.py
```

Expected result: 216 tests pass.  The current Python 3.14 run also emits known
`ResourceWarning` messages from legacy test fixtures that leave synthetic
SQLite connections open; these warnings are tracked separately and are not
prediction or research failures.

Run the advisor352 continuation log and zero-reward transfer checks with:

```sh
PYTHONPATH=tools python3.14 -m unittest \
  tests.test_earnings_progress_log \
  tests.test_earnings_evolution_trajectory \
  tests.test_earnings_advisor352_transfer_gate

python3.14 tools/earnings_progress_log.py verify \
  --log research/market_rsi/experiments/round18_16x3/logs/events.jsonl

PYTHONPATH=tools python3.14 tools/earnings_evolution_trajectory.py verify \
  --trajectory research/market_rsi/experiments/round18_16x3/logs/evolution-trajectory.json
```

Evaluate the checked-in synthetic no-reward example with:

```sh
python3.14 tools/earnings_advisor352_transfer_gate.py \
  --policy research/market_rsi/experiments/round18_16x3/rules/advisor352-zero-reward-transfer-policy.json \
  --candidate research/market_rsi/experiments/round18_16x3/fixtures/advisor352-zero-reward-exact-identity.json
```

The expected decision is `ELIGIBLE_ZERO_REWARD`.  This fixture proves only the
gate behavior; it is not a real-company forecast or a prediction result.

Validate the frozen next-experiment proposal with:

```sh
PYTHONPATH=tools python3.14 tools/earnings_next_experiment_proposal.py \
  --proposal research/market_rsi/experiments/round18_16x3/proposals/level23-fresh-public-evidence-v2.json
```

This proposal supersedes the stale Level 15 plan prospectively without
rewriting it. It binds the sole 3.80 development champion, keeps heldout data
sealed, makes reward unavailable during proposal generation, and uses the
canonical one-champion/zero-to-two-challenger rule. Validation is preparation
only: it sends no provider request and creates no prediction result.

Create and independently re-verify the zero-cost materialized dry run with:

```sh
python3.14 tools/earnings_frontier16_dryrun.py create \
  --output /tmp/round18-16x3-dryrun \
  --source-commit "$(git rev-parse HEAD)"

python3.14 tools/earnings_frontier16_dryrun.py verify \
  --output /tmp/round18-16x3-dryrun
```

The checked-in `dryrun-level1/manifest.json` preserves the historical v1
top-three example. A newly created dry run uses the prospective v2 contract:
all sixteen deliberately losing synthetic children are archived, the existing
champion remains active, zero challengers survive, and all sixteen reusable
terminal lessons reach shared memory. Both examples are explicitly synthetic:
they prove the wiring closes, not that the research or predictor improved.
