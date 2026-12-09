# Research progress diary

Generated from the verified append-only event log. It records observable
actions and evidence, not credentials or hidden reasoning.

## Step 1: Audit the existing search and logging contracts

- Event: `round18-foundation-001`
- Status: `COMPLETE`
- Change layer(s): `none`
- Attribution: `not_applicable`
- Cost: `$0.000000000`

**What we did**

We inspected the existing code before changing it.

**Why**

We needed to know whether the requested 16-child tree and detailed logs already existed.

**What happened**

The current code still enforces three children and the requested unified logs do not exist.

**Decision**

Prediction: `not_evaluated`. Development: `test_promising_idea`.

**What persists**

The existing source and historical results remain unchanged; the audit finding becomes the starting evidence for the new offline implementation branch.

**Next**

Add and test the append-only attribution log before implementing the wider tree.

## Step 2: Implement the progress attribution log and diary

- Event: `round18-foundation-002`
- Status: `PASS`
- Change layer(s): `execution_harness`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We added one durable machine log and one automatically generated readable diary.

**Why**

The next tree implementation needs a trustworthy record of what changed, why it changed and what the evidence actually proves.

**What happened**

All nine focused tests passed and the logger now refuses several common false-improvement and secret-leak cases.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The logger, verifier, diary renderer, event schema and focused tests remain in Source and are used for subsequent Round 18 implementation records.

**Next**

Use this logger while implementing the 16-child frontier contract and multi-parent lineage.

## Step 3: Run the first focused frontier16 test suite

- Event: `round18-foundation-003`
- Status: `FAIL`
- Change layer(s): `execution_harness`
- Attribution: `unconfirmed`
- Cost: `$0.000000000`

**What we did**

We ran the new tests and one test failed.

**Why**

The test was supposed to confirm that a plan with 17 children is rejected.

**What happened**

The test accidentally created only 16 children, so the validator correctly accepted it.

**Decision**

Prediction: `not_evaluated`. Development: `retain_followup`.

**What persists**

The failing test observation is preserved; no prediction, research or live-experiment result was produced.

**Next**

Fix the test data to add a real seventeenth child and rerun every focused test.

## Step 4: Implement and validate the frontier16 contract

- Event: `round18-foundation-004`
- Status: `PASS`
- Change layer(s): `execution_harness`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We added and tested the rules for a 16-child level and top-three selection.

**Why**

The old tree could not represent the search shape you requested or combinations with explicit parent history.

**What happened**

All 22 focused tests passed, including memory isolation, combination ablation and complete-generation selection checks.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The prospective validator and tests remain in Source; historical exact-three code and every old experiment record remain unchanged.

**Next**

Implement the branch-memory delta and controlled merge contract, then integrate these validators with a dry-run planner.

## Step 5: Attempt historical exact-three regression tests

- Event: `round18-foundation-005`
- Status: `BLOCKED`
- Change layer(s): `none`
- Attribution: `not_applicable`
- Cost: `$0.000000000`

**What we did**

We tried to run the old tree tests alongside the new tests.

**Why**

We wanted evidence that the new module did not disturb historical behavior.

**What happened**

The new tests passed, but the old tests could not find their private materialized evidence paths in this public checkout.

**Decision**

Prediction: `not_evaluated`. Development: `retain_followup`.

**What persists**

No historical code or receipt was changed. The broader regression remains pending in a materialized clean-room environment.

**Next**

Keep the old checks unchanged and rerun them after creating a verified private clean-room work tree.

## Step 6: Run the first branch-memory test suite

- Event: `round18-foundation-006`
- Status: `FAIL`
- Change layer(s): `execution_harness`
- Attribution: `unconfirmed`
- Cost: `$0.000000000`

**What we did**

We ran the memory tests and one test stopped at an earlier safety check.

**Why**

We wanted to prove that a failed child cannot contribute a memory delta.

**What happened**

The test changed the outcome but forgot to update its hash, so the stale-binding check correctly rejected it first.

**Decision**

Prediction: `not_evaluated`. Development: `retain_followup`.

**What persists**

The failed observation is retained and no memory, prediction or live state was created.

**Next**

Update the synthetic binding and rerun all logging, frontier and memory tests.

## Step 7: Implement and validate branch-memory merging

- Event: `round18-foundation-007`
- Status: `PASS`
- Change layer(s): `execution_harness, memory`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We added rules for what each child may remember and what may enter the next level's shared memory.

**Why**

Sixteen siblings must not see one another during a level, and failed or unselected children must not silently change future research.

**What happened**

All 30 focused tests passed, including rejection of unselected, failed, candidate-specific and unresolved-conflict memory contributions.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The memory validator, selected-only merge rules, conflict rules and tests remain in Source; no live memory body or experiment state was changed.

**Next**

Build a dry-run planner that creates one complete synthetic 16-child level and validates every artifact end to end.

## Step 8: Remove the outcome-to-memory-delta hash cycle

- Event: `round18-foundation-008`
- Status: `PASS`
- Change layer(s): `execution_harness, memory`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We removed a circular file reference that made real outcome and memory files impossible to create, even though synthetic tests looked valid.

**Why**

One file could not know the final hash of a second file that simultaneously required the first file's final hash.

**What happened**

The new basis hash stays stable when the real delta-file pointer is inserted, while the full outcomes hash correctly changes. All 31 focused tests pass.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The prior v1 code remains recoverable at Git checkpoint 6986555f8c; Source now uses delta schema v2 and preserves every pre-existing outcome field except the pointer deliberately removed from the basis digest.

**Next**

Materialize one complete synthetic level using real files and verify every referenced content hash.

## Step 9: Materialize and verify one complete synthetic 16-to-3 level

- Event: `round18-foundation-009`
- Status: `PASS`
- Change layer(s): `execution_harness, research_process, memory`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We ran the whole shape of one level using fake, clearly labelled data: make 16 children, close all 16, choose three, carry their memories forward and verify every file.

**Why**

Passing separate unit tests was not enough; the files also had to connect correctly when produced in real order.

**What happened**

The full offline loop produced 74 files, selected three children and passed independent verification. It made zero API calls and cost nothing.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The dry-run tool, four new tests, checked-in synthetic manifest and all generated synthetic artifacts remain reproducible; no live memory, provider state, ledger or candidate was changed.

**Next**

Add a frozen Discovery-versus-confirmation split and live-run admission adapter without changing the historical 3.24 package.

## Step 10: Freeze Discovery and sealed-confirmation evaluation semantics

- Event: `round18-foundation-010`
- Status: `PASS`
- Change layer(s): `execution_harness, evaluation`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We encoded the rule that all 25 training companies must be genuinely scored before reporting a training mean, and that a separate sealed test is needed before calling an improvement confirmed.

**Why**

A better score on reused training cases is useful for choosing what to test next, but it is not proof that the predictor generalizes.

**What happened**

The validator accepts a complete 25-company, 125-target result and rejects duplicate targets, invented zeros, partial-score claims, candidate swaps and false confirmation decisions.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The evaluation validator and tests persist in Source. The historical 3.24 reference package and all private panels remain unchanged and unopened.

**Next**

Build a formal live-run admission manifest that binds Source, the frozen candidate, this evaluation plan, budget, runtime and closure before any provider call.

## Step 11: Run the first complete live-admission test suite

- Event: `round18-foundation-011`
- Status: `FAIL`
- Change layer(s): `execution_harness`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We ran the new gate tests and one assertion failed.

**Why**

The failure had to be classified before changing either the safety rule or the test.

**What happened**

The gate did block the wrong destination. Only the test's capitalization expectation was wrong.

**Decision**

Prediction: `not_evaluated`. Development: `test_promising_idea`.

**What persists**

The failed suite result is preserved. No admission manifest, runtime, model call or financial state was created.

**Next**

Correct the test wording and rerun the complete focused suite.

## Step 12: Validate the prospective fail-closed live admission boundary

- Event: `round18-foundation-012`
- Status: `PASS`
- Change layer(s): `execution_harness, evaluation`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We created one checklist that must agree on the exact code, candidate, data plan, money, runtime, owner, privacy limits, time window and cleanup before a real call can begin.

**Why**

Many earlier interruptions happened because these pieces were checked at different times or against different configurations.

**What happened**

The test gate accepts one fully consistent package and rejects stale code review, candidate swaps, token overflow, repeated money registration, bad runtime identity, excessive concurrency, privacy omissions and expired clocks.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The admission validator and thirteen fail-closed tests persist in Source. Existing ledgers, grants, credentials, private data and historical runs remain unchanged.

**Next**

Create a truthful readiness report from current local receipts, listing which real bindings already exist and which are still missing.

## Step 13: Separate the new Round18 admission tests from the existing live-capacity tests

- Event: `round18-foundation-013`
- Status: `PASS`
- Change layer(s): `execution_harness`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We found that the new test had the same filename as an older test, so we separated them and restored the older one.

**Why**

Adding a new safety check must not erase an existing safety check.

**What happened**

Both the old live-capacity tests and the new Round18 admission tests pass in the same 78-test run.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

Commit cec38045de preserves the exact files referenced by the preceding evidence event; the working branch now restores the original admission test and adds a distinct Round18 test file.

**Next**

Record the current real readiness gaps using only privacy-safe manifest verification results.

## Step 14: Audit current real readiness without opening protected data

- Event: `round18-foundation-014`
- Status: `BLOCKED`
- Change layer(s): `execution_harness, evaluation`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We checked which real pieces already exist and which are still only simulated.

**Why**

A working dry run should not be mistaken for permission or readiness to spend money.

**What happened**

The historical 3.24 package and private archive are healthy. The new Round18 release, real candidates and per-run launch receipts are not built yet, so the correct decision is BLOCKED.

**Decision**

Prediction: `not_evaluated`. Development: `retain_followup`.

**What persists**

The privacy-safe readiness report records only statuses and public hashes. It does not contain local paths, credentials, private bodies, QA or held-out contents.

**Next**

Build the local-only bridge from the verified 3.24 archive into a new Round18 root template without copying private content into Git.

## Step 15: Create and verify the private Round18 artifact bridge

- Event: `round18-foundation-015`
- Status: `PASS`
- Change layer(s): `execution_harness, data`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We connected the complete working 3.24 archive to Round18 through one private local index, without moving or publishing the underlying files.

**Why**

The new experiment needs the old candidate, panel, scorer, authorities and accounting history, but those private files must not enter Git.

**What happened**

All 40 bindings verify, the ledger is idle, the bridge is owner-only, and the public receipt contains no local paths or credential value.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The private bridge remains outside Git; only its SHA-256 and privacy-safe counts are recorded in Source. Historical artifacts and ledger contents were not modified.

**Next**

Create a candidate-independent Round18 root and evaluation template that refers to bridge artifact names and public hashes, then freeze real proposals later.

## Step 16: Freeze the candidate-independent Round18 root template

- Event: `round18-foundation-016`
- Status: `PASS`
- Change layer(s): `research_process, evaluation, memory`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We created the official starting card for the next tree: exactly which 3.24 candidate is the root, what files remain private, how 16 children and top three work, and why launch is still blocked.

**Why**

Every child must start from the same real parent and rules, or later score comparisons would not be interpretable.

**What happened**

The template rejects a changed 3.24 score, missing private alias, fabricated release, premature candidate status and premature READY claim.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The verified root template, local bridge receipt and unresolved blocker list persist in Source; private artifact bodies stay outside Git.

**Next**

Define the 16 real proposal slots with one attributable mutation and explicit support/refutation criteria, without generating or paying for candidates yet.

## Step 17: Complete the first real 16-child Discovery frontier from the advisor 3.30 root

- Event: `round18-foundation-017`
- Status: `COMPLETE`
- Change layer(s): `research_process, predictor_H, memory, evaluation`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We took the teacher's working 3.30 rule, defined sixteen small and different ways to adjust it, scored every one, kept three different diagnostic branches and saved only their reusable lessons.

**Why**

A complete real level was needed to learn whether simple tuning could beat 3.30 before spending money or adding another model loop.

**What happened**

No simple global tuning beat 3.30: eleven tied and five fell to 3.28. The score changes came from only five sensitive targets.

**Decision**

Prediction: `retain_parent`. Development: `retain_followup`.

**What persists**

The exact Source commit, pre-score lock, sixteen candidates, terminal aggregate evidence, top-three selection and selected-only memory are content-addressed locally. The public receipt preserves the result without private paths, QA bodies or truth values.

**Next**

Use the observed evidence features to predeclare sixteen generic conditional gates that shrink only sufficiently supported disagreement cases, leaving the 3.30 rule unchanged elsewhere.

## Step 18: Advance a conditional evidence-gated branch from 3.30 to 3.32 in Discovery

- Event: `round18-foundation-018`
- Status: `COMPLETE`
- Change layer(s): `research_process, predictor_H, memory, evaluation`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We used the first level's failure pattern to make the teacher's correction more selective: reduce trust only when the search disagrees with the model family and enough evidence was actually opened.

**Why**

Global shrinkage helped one case but hurt another. A generic evidence gate could keep the benefit and leave the already-working rule untouched elsewhere.

**What happened**

The best branch moved the reused-panel score from 3.30 to 3.32. It changed five targets, improved one company and harmed none under this panel's scoring.

**Decision**

Prediction: `discovery_advance`. Development: `advance_prediction_branch`.

**What persists**

The exact champion candidate, pre-score lock, sixteen terminal outcomes, three selected mechanism-diverse branches and selected-only memory are content-addressed locally. The public receipt records the 0.02 parent improvement without exposing private paths, QA or truth values.

**Next**

Freeze this exact candidate and stop tuning on the reused panel; the next scientific question is whether the rule survives a sealed independent evaluation.

## Step 19: Retain 3.32 after the third 16-child Discovery level plateaued

- Event: `round18-foundation-019`
- Status: `COMPLETE`
- Change layer(s): `research_process, predictor_H, memory, evaluation`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We continued from 3.32 with sixteen more rules instead of stopping.

**Why**

We tested whether trusting direction-agreeing evidence more, filtering by novelty, or combining the two successful branches could add another gain.

**What happened**

None beat 3.32. Eleven tied it and five fell to 3.30; stronger agreement-side moves caused the losses.

**Decision**

Prediction: `retain_parent`. Development: `retain_followup`.

**What persists**

All terminal outcomes and selected-only memory are content-addressed locally. The negative result stops agreement-side global scaling and direct recombination as exact recipes, while motivating a distinct family-consistency condition.

**Next**

Keep 3.32 unchanged and test a new question based on how consistently the model families disagree, rather than turn the same global knobs again.

## Step 20: Retain 3.32 after evidence-consistency corrections plateaued

- Event: `round18-foundation-020`
- Status: `COMPLETE`
- Change layer(s): `research_process, predictor_H, memory, evaluation`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We tested sixteen stricter rules that required several kinds of evidence confidence at once.

**Why**

The previous broad rules may have mixed strong and weak cases, so this level isolated only consistently supported corrections.

**What happened**

The stricter gates prevented extra damage but still did not exceed 3.32.

**Decision**

Prediction: `retain_parent`. Development: `retain_followup`.

**What persists**

The complete outcomes and selected-only memory persist. Repeated gain/cap scaling is stopped; the next level changes the predictor component to robust center blending.

**Next**

Stop tuning correction size and test whether combining the evidence result with the model-family center produces a better calibrated forecast.

## Step 21: Retain 3.32 after small robust blends were score-flat

- Event: `round18-foundation-021`
- Status: `COMPLETE`
- Change layer(s): `research_process, predictor_H, memory, evaluation`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We tested sixteen ways to mix the evidence-based forecast with the model-family center or the original forecast.

**Why**

A blend can improve calibration even when changing the evidence correction itself has plateaued.

**What happened**

Predictions moved, but every company score stayed exactly the same and the aggregate remained 3.32.

**Decision**

Prediction: `retain_parent`. Development: `retain_followup`.

**What persists**

The complete outcomes and selected-only memory persist. Small blend weights are recorded as score-insensitive; the next test expands only this same component over a bounded range.

**Next**

Try one wider, predeclared blend range to learn where scores actually become sensitive.

## Step 22: Retain 3.32 and stop exhausted blend recipes after finding the loss boundary

- Event: `round18-foundation-022`
- Status: `COMPLETE`
- Change layer(s): `research_process, predictor_H, memory, evaluation`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We widened the blend range once to determine whether the earlier flat scores hid a benefit or a failure boundary.

**Why**

Without this bounded test, continuing small adjustments would be directionless.

**What happened**

No candidate improved. Ten of sixteen became worse, revealing exactly where blending starts to damage one company.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

The 3.32 champion remains frozen. The complete outcomes establish a practical loss boundary and stop further gain, cap and blend parameter search on this reused panel.

**Next**

Keep 3.32. The next legitimate evolution must introduce a distinct information source or test the frozen rule on independent data, not tune these same knobs again.

## Step 23: Reject family order statistics and retain 3.32

- Event: `round18-foundation-023`
- Status: `COMPLETE`
- Change layer(s): `research_process, predictor_H, memory, evaluation`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We used the whole distribution of model-family forecasts instead of only its midpoint.

**Why**

Different parts of that distribution might have contained information missed by the median.

**What happened**

The idea was strongly negative: fifteen of sixteen candidates lost score, and stronger directional weighting caused more losses.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

All outcomes and selected-only memory persist. Family order statistics are stopped as an exact information-source recipe; the next test changes to generic target-kind calibration.

**Next**

Keep 3.32 and test whether the evidence correction needs different calibration for amount, percentage, ratio and basis-point targets.

## Step 24: Retain 3.32 after target-kind calibration

- Event: `round18-foundation-024`
- Status: `COMPLETE`
- Change layer(s): `research_process, predictor_H, memory, evaluation`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We tested whether different target units need different evidence-correction strength.

**Why**

A single scale may be appropriate for monetary amounts but not percentages or counts.

**What happened**

Changing amount corrections hurt. Percentage amplification did not yet hurt or improve, while count and sparse units were insensitive.

**Decision**

Prediction: `retain_parent`. Development: `retain_followup`.

**What persists**

Amount calibration is stopped. Percentage amplification remains a bounded unresolved direction; count and sparse-unit changes remain controls rather than claimed improvements.

**Next**

Test the percentage upper boundary once, with the insensitive kinds as controls.

## Step 25: Stop target-kind scaling and retain 3.32

- Event: `round18-foundation-025`
- Status: `COMPLETE`
- Change layer(s): `research_process, predictor_H, memory, evaluation`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We widened only the unresolved target-type ranges.

**Why**

This distinguishes a harmless but invisible effect from an actually damaging one.

**What happened**

Percentage and count changes never moved the score; sparse-unit amplification became harmful.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

The 3.32 champion remains frozen. Target-kind scaling is stopped with an explicit sparse-unit loss boundary and an unidentifiable percentage/count effect under current score resolution.

**Next**

Keep 3.32. Further evolution needs new evidence or independent data, not larger versions of these scales.

## Step 26: Require an explicit improvement origin for every evolution level

- Event: `round18-foundation-026`
- Status: `PASS`
- Change layer(s): `execution_harness, research_process, memory`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We added one clear evolution record for every level.

**Why**

A score alone does not show what improved, what failed, or how memory changed the next experiment.

**What happened**

Nine levels now show the exact parent, mechanism, score change, improvement source, lesson and next use; false improvement labels fail validation.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The validator, machine trajectory, readable trajectory, README procedure and tests remain in Source. Every future completed level must add one validated entry.

**Next**

Append and validate one new trajectory entry as part of every future level closure.

## Step 27: Stop filing-record quantity gates and retain 3.32

- Event: `round18-foundation-027`
- Status: `COMPLETE`
- Change layer(s): `research_process, predictor_H, memory, evaluation`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We tested whether a correction should be trusted only when more public filing material supports it.

**Why**

The filing packet contained quality information that the 3.32 rule had never used.

**What happened**

Stricter evidence-count rules made the score worse; the useful correction was one of the sparse cases.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

The 3.32 champion remains frozen. Filing-record quantity is stopped as a quality proxy, and the negative boundary is carried into future selection memory.

**Next**

Keep 3.32 and do not confuse more records with better evidence. The next branch needs a different signal or new data.

## Step 28: Stop search-concentration gates and retain 3.32

- Event: `round18-foundation-028`
- Status: `COMPLETE`
- Change layer(s): `research_process, predictor_H, memory, evaluation`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We tested whether the correction was safer when several independent search rows supported it rather than one dominant row.

**Why**

This is different from simply counting how many filing records exist.

**What happened**

Deleting one to three corrections usually did not move the score; deleting all five lost one company. No rule improved 3.32.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

The 3.32 champion remains frozen. Concentration gating is stopped on the reused panel, and future ranking of tied alternatives requires independent data.

**Next**

Keep 3.32 and stop tuning evidence concentration on this already reused panel.

## Step 29: Adopt machine-enforced advisor research lessons

- Event: `round18-foundation-029`
- Status: `PASS`
- Change layer(s): `execution_harness, research_process, memory`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We turned the lessons from the advisor comparison into rules the experiment runner can check.

**Why**

A written lesson is easy to forget; a validator stops the same mistake before scoring starts.

**What happened**

The new checks block false attribution and repetitive parameter searches and accept a genuinely diverse information-search level.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The machine-readable policy, plain-language rules, validator, tests and README integration apply prospectively after level 11; historical results remain unchanged.

**Next**

Use this admission rule for the next sixteen-child proposal and evaluate any selected candidate on independent data.

## Step 30: Complete policy-admitted diverse evidence level and retain 3.32

- Event: `round18-foundation-030`
- Status: `COMPLETE`
- Change layer(s): `research_process, predictor_H, memory, evaluation`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We stopped changing nearby thresholds and tested four genuinely different ways to choose filing evidence and decide whether to trust the search revision.

**Why**

The previous panel could no longer distinguish many small rule changes, so the next experiment needed new information mechanisms.

**What happened**

Keeping periodic or any positive-new evidence could preserve 3.32, but recent-only, event-only and stricter novelty filters lost company points. Nothing exceeded 3.32.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

The 3.32 champion remains frozen. The policy-compliant proposal, complete sixteen-child outcome, selected-only memory and stopped recipe families persist; no confirmation claim is made.

**Next**

Keep the 3.32 predictor and compare the surviving evidence policies on an independent panel instead of selecting again on these same companies.

## Step 31: Locate sealed independent panel and stop before opening

- Event: `round18-foundation-031`
- Status: `BLOCKED`
- Change layer(s): `research_process, data, evaluation`
- Attribution: `unconfirmed`
- Cost: `$0.000000000`

**What we did**

We found the separate 25-company final panel and stopped before reading its questions or answers.

**Why**

The same 25 training companies can no longer tell us whether 3.32 is real or overfit.

**What happened**

The final panel is available, but its sealed contract requires a fresh explicit go-ahead before it is opened and scored.

**Decision**

Prediction: `not_evaluated`. Development: `not_yet_decided`.

**What persists**

The primary and secondary comparison roles, local metadata hashes, panel limitation and unopened status are recorded. The 3.32 incumbent remains frozen.

**Next**

With that go-ahead, run the frozen 3.32 rule against the 3.30 control once; use the other tied rules only as diagnostics.

## Step 32: Open confirmation authorization and reject an undefined heldout predictor

- Event: `round18-foundation-032`
- Status: `BLOCKED`
- Change layer(s): `research_process, data, evaluation`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We checked whether the teacher's 3.30/3.32 recipe actually contains everything needed to make predictions for the separate 25 companies.

**Why**

A fair final score is possible only if exactly the same frozen predictor can run on every heldout company without inventing missing inputs after seeing the final panel.

**What happened**

The public filings exist, but the five files that define the predictor cover only the training 25. None of the heldout 25 has the frozen baseline, family inputs, filing packet, manifest and evidence-exposure record needed by the recipe.

**Decision**

Prediction: `inconclusive`. Development: `adopt_capability`.

**What persists**

The exact advisor archive, split and plan hashes, per-file missing-company lists, tested gate implementation and zero-cost blocked receipt are content-addressed. The 3.32 Discovery champion remains frozen and unconfirmed.

**Next**

Obtain or reconstruct those five heldout input groups using the original QA-blind construction process, freeze and review them, rerun this gate, then make the 75 planned search calls and score the fixed 3.30 control versus fixed 3.32 candidate once.

## Step 33: Complete forecast-family anchor level and retain 3.32

- Event: `round18-foundation-033`
- Status: `COMPLETE`
- Change layer(s): `research_process, predictor_H, memory, evaluation`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We tested sixteen ways to pull the 3.32 forecast toward existing model-family estimates, including original, public, document-view, GCP, research and robust combined anchors.

**Why**

These forecasts contained genuinely different information and offered a more meaningful branch than changing another filing threshold.

**What happened**

Moving many predictions toward any family center was consistently harmful. Even the safest combined center changed 99 targets and fell to 3.28.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

The 3.32 champion remains frozen. The complete family-anchor boundary, selected-only diagnostic memory and explicit warning against broad family blending persist; no confirmation claim is made.

**Next**

Keep 3.32. Use family forecasts only as sparse agreement signals that decide when a filing-search correction is trustworthy, never as broad replacement centers.

## Step 34: Complete sparse family-search agreement level and retain 3.32

- Event: `round18-foundation-034`
- Status: `COMPLETE`
- Change layer(s): `research_process, predictor_H, memory, evaluation`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We limited every candidate to one possible change per company and used family forecasts only to decide which filing-search correction to trust.

**Why**

The prior round showed that changing many targets was the concrete reason scores fell.

**What happened**

Sparse research-family agreement could preserve 3.32 with five to eight changes, but every other family or reversion rule lost points. Nothing exceeded 3.32.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

The 3.32 champion remains frozen. Sparse research-variant agreement persists as non-harmful diagnostic memory; original, public and document nudges plus all disagreement reverts are stopped.

**Next**

Keep 3.32 and carry forward only the research-family agreement lesson; stop the harmful family routes rather than tuning them further.

## Step 35: Append public score-distribution transcription correction

- Event: `round18-foundation-035`
- Status: `COMPLETE`
- Change layer(s): `evaluation`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We checked the public score tables against the frozen result files and added a correction for two counting typos.

**Why**

Every one of the sixteen children must be represented in the public summary even when the best-score conclusion is unchanged.

**What happened**

The underlying experiments were correct; only the hand-written distribution summaries were incomplete. The champion is still 3.32.

**Decision**

Prediction: `retain_parent`. Development: `adopt_capability`.

**What persists**

Both original receipts remain immutable, the correction binds their hashes and frozen result hashes, and the prediction conclusions remain unchanged.

**Next**

Use the corrected distributions for reporting and continue from the unchanged 3.32 parent.

## Step 36: Import the frozen advisor352 3.80 and 3.72 continuation with complete attribution

- Event: `round18-foundation-036`
- Status: `COMPLETE`
- Change layer(s): `mixed`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We connected the current 3.80 research result back into the existing tamper-evident trajectory instead of leaving it in a separate pile of receipts.

**Why**

A score is not reproducible unless the exact parent, each change, its evidence, its individual gain, the rejected follow-ups and the final frozen hashes stay linked.

**What happened**

The complete trajectory validates with twenty-one levels. The four new mechanisms add exactly 2.5 points to both the full Discovery and conservative branches; no gain is attributed across the earlier, different advisor330 root.

**Decision**

Prediction: `discovery_advance`. Development: `advance_prediction_branch`.

**What persists**

The older advisor330 history remains unchanged; the distinct-root boundary prevents a false 3.32-to-3.70 attribution; future work must use the frozen 3.80 and 3.72 candidate hashes and append proposal, evidence, result, decision and memory use.

**Next**

Use these frozen hashes as the only parent and log every future hypothesis before scoring, then append the result and memory consequence without rewriting history.

## Step 37: Adopt a fail-closed zero-reward transfer gate for unseen companies

- Event: `round18-foundation-037`
- Status: `PASS`
- Change layer(s): `research_process, evaluation`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We turned the no-reward rule into code: the system either admits one frozen mechanism from information available before the target or explicitly abstains.

**Why**

Without a hard gate, repeatedly looking at the new company's score and editing the answer could masquerade as generalization.

**What happened**

The gate passes exact identities and fully reconciled component arithmetic, rejects reward exposure and semantic mismatches, and refuses short-history rules with fewer than three genuine prior trials.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The frozen JSON policy, deterministic evaluator and tests remain in Source. A future unseen-company batch must pass this gate before candidate materialization and must reveal rewards only after the whole batch is frozen.

**Next**

Run any genuinely unseen batch once through this gate, freeze all outputs, and disclose reward only after the complete batch is sealed.

## Step 38: Run the full zero-cost regression suite after trajectory and transfer-gate integration

- Event: `round18-foundation-038`
- Status: `PASS`
- Change layer(s): `execution_harness`
- Attribution: `not_applicable`
- Cost: `$0.000000000`

**What we did**

We ran the whole local harness test set after connecting the 3.80 trajectory and adding the no-reward gate.

**Why**

A new safety rule is useful only if it does not silently break the existing tree, memory, evaluation or admission wiring.

**What happened**

All 150 tests passed. The only output needing follow-up is an older resource-cleanup warning from synthetic SQLite fixtures.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The full-suite receipt, explicit warning classification and 150-test expectation remain in Source. Future changes must preserve this suite or explain an intentional count change.

**Next**

Keep the warning as engineering debt and allow only a preregistered public mechanism to create the next prediction child.

## Step 39: Close the current post-3.80 admission scan at zero eligible children

- Event: `round18-foundation-039`
- Status: `COMPLETE`
- Change layer(s): `research_process`
- Attribution: `not_applicable`
- Cost: `$0.000000000`

**What we did**

We checked every remaining score gap against the evidence rules instead of generating more nearby guesses.

**Why**

A half or zero score says where points remain, but it does not explain what the correct prediction should be.

**What happened**

All thirty-six gaps are accounted for and none currently supplies a new admissible mechanism, so the honest next layer contains zero children.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

The zero-child decision, complete disposition bindings and external trigger for reopening remain in the append-only record. Sixteen remains a maximum rather than a quota.

**Next**

Reopen only when new public evidence or a separately frozen unseen batch creates a concrete hypothesis; preregister it before any score is visible.

## Step 40: Replace the exactly-sixteen quota with zero-to-sixteen admitted frontier capacity

- Event: `round18-foundation-040`
- Status: `PASS`
- Change layer(s): `execution_harness, research_process`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We changed the actual tree code so it can stop branching when there is no good new idea instead of being forced to invent sixteen children.

**Why**

The tree should explore broadly when evidence supports alternatives and then collapse when the alternatives are resolved.

**What happened**

A zero-child layer now closes cleanly, keeps the current champion and creates no side branch; all 151 regression tests pass.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

Sixteen is now executable maximum capacity, not a quota. Future plans may contain zero to sixteen distinct admitted hypotheses, and all declared children still require terminal closure before selection.

**Next**

Keep at most three temporary research alternatives only while they answer genuinely different unresolved questions, then archive the losing branches and continue from one evidence-gated canonical predictor.

## Step 41: Separate one canonical prediction champion from zero-to-two temporary research challengers

- Event: `round18-foundation-041`
- Status: `PASS`
- Change layer(s): `execution_harness, research_process`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We changed the tree so only one model is the official predictor. Up to two other branches may stay briefly as research questions, but they are not parallel answers.

**Why**

Exploring several ideas is useful; carrying several official predictors after the evidence has resolved them is not. The tree needs a clear way to narrow again.

**What happened**

Weak branches now disappear from the live frontier instead of filling seats. Their completed lessons stay in memory, and the old historical tree still verifies exactly as recorded.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The prospective executable contract, legacy compatibility, exact champion-first parent order, bounded challenger rule, explicit archive and terminal memory requirements persist in Source and the evolution trajectory.

**Next**

Use 3.80 as the sole active development champion. Open a challenger only for a concrete new mechanism, compare it once under the frozen protocol, then either promote it or archive it.

## Step 42: Preserve terminal learning when resolved challenger branches are pruned

- Event: `round18-foundation-042`
- Status: `PASS`
- Change layer(s): `execution_harness, memory`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We made pruning safe: a losing branch disappears as an active option, but the useful thing it taught us stays in memory.

**Why**

Otherwise the tree would either keep too many branches forever or forget failures and repeat them after cutting the branches.

**What happened**

In the end-to-end synthetic layer, all sixteen alternatives lost and were removed, yet all sixteen completed lessons survived in shared memory and the single old champion remained.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

Prospective memory merge v2, all-terminal reusable learning, live-branch-only retention, exact archive binding, legacy verification and the 154-test receipt persist in Source.

**Next**

Use this convergent memory path for the next real evidence-admitted mechanism; do not create a branch merely to exercise capacity.

## Step 43: Replace the stale 3.32 top-three next-experiment entry with a frozen post-3.80 proposal

- Event: `round18-foundation-043`
- Status: `PASS`
- Change layer(s): `execution_harness, research_process`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We replaced the outdated next-run instructions with a sealed experiment that starts from the actual 3.80 champion and changes only how new public filing evidence is collected.

**Why**

Using the old 3.32 instructions would mix two tree generations and make any later score impossible to attribute cleanly.

**What happened**

The new plan passes every check, while old parents, old top-three behavior, reward exposure, heldout opening, excessive children and Source or memory drift all fail before a model can be called.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The frozen Level 23 proposal, exact validator, six drift-rejection tests, Discovery-only claim boundary and 160-test receipt persist in Source; historical Level 15 remains immutable evidence of the earlier plan.

**Next**

Complete current runtime, input, financial, privacy and fixed-window admission for this exact frozen proposal, then run the fresh-evidence batch once.

## Step 44: Bind the actual fresh-evidence runner to the 3.80 champion and frozen Level 23 proposal

- Event: `round18-foundation-044`
- Status: `PASS`
- Change layer(s): `execution_harness, research_process`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We fixed the program that will actually run the next experiment so it can no longer start from the old 3.32 model while the plan says 3.80.

**Why**

A reviewed plan is meaningless if the launch program quietly uses a different parent. That mismatch makes scores look random and destroys attribution.

**What happened**

The real 3.80 candidate fits all 25 companies and 125 targets expected by the public package, and the runner now refuses any other candidate or proposal before sending a request.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

Live-plan v2, exact 3.80 parent identity, frozen-proposal binding, drift rejection, baseline-shape verification and the 183-test receipt persist in Source.

**Next**

Commit this exact runner Source, then build a fresh local preparation package and inspect the remaining current admission blockers without launching paid work.

## Step 45: Materialize and preflight the exact post-3.80 fresh-evidence live plan

- Event: `round18-foundation-045`
- Status: `PASS`
- Change layer(s): `execution_harness, research_process`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We assembled the real next experiment from the 3.80 model and checked the exact files, ledger and safety limits that the launch will use.

**Why**

Tests alone can pass while the real launch combines mismatched files. A frozen launch plan catches that before money is spent.

**What happened**

The 25-company plan now passes every local preflight check, has no unfinished request and has spent nothing. This does not yet prove the remote key works or that the predictions improve.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The immutable plan hash, exact Source commit, parent and proposal bindings, zero-call status and preflight boundary persist as the launch checkpoint.

**Next**

Use this exact plan for the one paid evidence batch only after the current run boundary is confirmed; do not rebuild it with different inputs after observing results.

## Step 46: Complete and score the post-3.80 fresh-public-evidence experiment

- Event: `round18-foundation-046`
- Status: `COMPLETE`
- Change layer(s): `execution_harness, data, evaluation`
- Attribution: `mixed`
- Cost: `$6.090942500`

**What we did**

We finished the full experiment that asks whether fresh public filing research should replace the current 3.80 answers.

**Why**

Fresh information sounds helpful, but only a complete frozen candidate and one consistent score can tell us whether it actually improves predictions.

**What happened**

The new research changed 43 answers but helped no company and hurt three. The run itself completed correctly after one timeout and one provider error, so the negative score is a research result rather than an unfinished harness artifact.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

The 3.80 candidate remains the sole canonical champion. The 3.74 candidate, exact plan chain, costs, failure reconciliations and negative result remain immutable evidence. Exact carry-forward and successor reconciliation remain adopted harness capabilities.

**Next**

Keep 3.80, archive 3.74, and test only a small predeclared evidence-quality or abstention gate. Do not use the three revealed losses as answer-specific repair instructions.

## Step 47: Freeze a reward-independent selective gate before scoring

- Event: `round18-foundation-047`
- Status: `PASS`
- Change layer(s): `research_process, data`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We built a strict filter that keeps almost all 3.80 answers and allows only three fresh answers with direct, varied and highly novel public evidence.

**Why**

The last experiment showed that more fresh information is not automatically better. The next question is whether only the strongest-supported revisions deserve to change the champion.

**What happened**

The filter reduced the broad child to three accepted target changes out of 125. It has not been scored yet, so this is a frozen hypothesis rather than an improvement claim.

**Decision**

Prediction: `not_evaluated`. Development: `test_promising_idea`.

**What persists**

The exact gate Source, tests, parent and fresh-child hashes, three threshold values, frozen 25-company candidate hash and no-reward claim boundary persist before evaluation.

**Next**

Commit the exact filter and candidate, then score that frozen candidate once on the reused Discovery panel and keep 3.80 unless the result genuinely improves.

## Step 48: Score the frozen selective fresh-evidence gate once

- Event: `round18-foundation-048`
- Status: `COMPLETE`
- Change layer(s): `research_process, data, evaluation`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We scored the strict three-change filter that was frozen before evaluation.

**Why**

The filter first had to prove it could avoid the broad experiment's damage without using revealed answers to choose what to keep.

**What happened**

It recovered from 3.74 to 3.80 and no company lost points, but no company gained either. That makes it a useful safety idea, not a better model.

**Decision**

Prediction: `retain_parent`. Development: `retain_followup`.

**What persists**

The 3.80 parent remains the sole canonical champion. The exact tied gate remains one temporary mechanism-distinct challenger, while the no-threshold-tuning conclusion and reused-panel boundary persist in memory.

**Next**

Keep 3.80 as champion, keep this tied mechanism only temporarily, and move to a different small hypothesis instead of tuning the same thresholds on a tie.

## Step 49: Freeze the distinct amount-consistency experiment proposal

- Event: `round18-foundation-049`
- Status: `PASS`
- Change layer(s): `execution_harness, research_process`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We prepared a new experiment that asks the model to change a number only after matching exactly what the question measures and when it measures it.

**Why**

The previous fresh search found evidence, but evidence can still describe the wrong period, unit or business scope. That is a different failure from weak novelty.

**What happened**

The new experiment is frozen and all focused checks pass. Nothing has been sent to the model yet, so there is no score or improvement claim.

**Decision**

Prediction: `not_evaluated`. Development: `test_promising_idea`.

**What persists**

The Level 28 proposal, exact 3.80 parent, current memory head, amount-consistency prompt, no-reward controls and strict champion policy persist as the only next paid research question.

**Next**

Commit this exact Source, build one immutable live plan from it, pass zero-call preflight, then run the complete candidate without changing the prompt after results begin.

## Step 50: Complete and score the amount-consistency experiment

- Event: `round18-foundation-050`
- Status: `COMPLETE`
- Change layer(s): `research_process, data, evaluation`
- Attribution: `attributed`
- Cost: `$4.142582500`

**What we did**

We ran the full new experiment that told the model to reconcile the exact measure, period, unit and business scope before changing 3.80.

**Why**

This tested whether the prior failure came from using relevant evidence for the wrong numerical question.

**What happened**

The model produced many different numbers, but the panel still fell from 3.80 to 3.74 in the same three-company pattern. The run was technically complete, so this is a real negative research result.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

The 3.80 parent remains the sole champion. The complete Level 28 candidate, cost, score and negative comparison remain evidence; the prompt-only amount-consistency recipe is stopped. Future fresh revisions require deterministic proof fields and verification.

**Next**

Keep 3.80 and stop rewriting the prompt. The next mechanism must return structured proof that code can verify before any fresh value is accepted.

## Step 51: Implement the fail-closed machine-verifiable amount proof contract

- Event: `round18-foundation-051`
- Status: `PASS`
- Change layer(s): `execution_harness, research_process`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We replaced a verbal request to be careful with a code rule that demands checkable evidence and arithmetic for every changed number.

**Why**

The last experiment proved that the model can say it checked period and units while still producing a losing candidate. Code must verify the claim instead of trusting the wording.

**What happened**

The verifier accepts a correct public calculation and rejects wrong units, missing evidence, absent numbers and bad arithmetic, always falling back to 3.80 on failure.

**Decision**

Prediction: `not_evaluated`. Development: `test_promising_idea`.

**What persists**

The exact proof schema, five allowed arithmetic operations, public evidence checks, fail-closed parent fallback and four-test receipt persist as the required boundary for a future verified-revision profile.

**Next**

Connect this exact verifier to a new structured model output, test the full abstention path, freeze a new proposal and only then decide whether another paid run is justified.

## Step 52: Freeze the machine-verified public amount-proof profile

- Event: `round18-foundation-052`
- Status: `PASS`
- Change layer(s): `execution_harness, research_process`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We connected the model to a strict checkpoint: it may suggest a new number, but code independently checks the cited public numbers and arithmetic before the number is allowed into the candidate.

**Why**

The previous model-only instruction sounded careful but still lost. The research loop needs to distinguish a plausible sentence from a calculation that can actually be reproduced.

**What happened**

The complete offline path accepts a correct 10 minus 3 proof, rejects an incorrect result and preserves 3.80 whenever a decision is missing, duplicated or malformed.

**Decision**

Prediction: `not_evaluated`. Development: `test_promising_idea`.

**What persists**

The exact Level 29 proposal, prompt hash, typed proof profile, deterministic verifier, fail-closed audit fields, 3.80 parent and heldout-sealed controls persist as the only next machine-verified amount experiment.

**Next**

Commit the frozen profile, rerun the full regression suite, then create a zero-call immutable live plan. Only after that preflight passes should the full 25-company candidate be considered.

## Step 53: Complete and score the machine-verified amount-proof experiment

- Event: `round18-foundation-053`
- Status: `COMPLETE`
- Change layer(s): `research_process, data, evaluation`
- Attribution: `attributed`
- Cost: `$3.527510000`

**What we did**

We ran the full formal experiment. The system did not break: every company completed, every call settled and the candidate was scored once.

**Why**

We needed to learn whether a strict, checkable calculation rule could safely improve 3.80 instead of trusting another careful-sounding prompt.

**What happened**

The rule was safe but too conservative. The model retained all 125 parent values, so the score stayed exactly 3.80 and no prediction improvement occurred.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

The 3.80 parent remains the sole champion. The complete Level 29 candidate, exact cost, zero-change score and over-conservative abstention finding remain evidence; this exact proof-generation recipe is resolved and stopped.

**Next**

Keep 3.80 and stop this exact recipe. The next small mechanism should build arithmetic candidates deterministically from already opened public spans and then use the same verifier; do not weaken the verifier after seeing this tie.

## Step 54: Build bounded direct candidates from already opened public evidence

- Event: `round18-foundation-054`
- Status: `PASS`
- Change layer(s): `research_process, data`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We made the program do the mechanical part first: find public numbers that already match the year, metric words and unit, then package them as checkable options.

**Why**

The previous model saw the evidence but had to invent the entire proof format itself, so it chose not to change anything 125 times.

**What happened**

The program found checkable options for 94 targets, and all 707 options passed the existing verifier. This is an extraction capability, not a score improvement.

**Decision**

Prediction: `not_evaluated`. Development: `test_promising_idea`.

**What persists**

The bounded extraction rules, same-scale restriction, 8-candidate maximum, 94-target coverage and zero-reward offline audit persist as the sole input to a possible later selection experiment.

**Next**

Freeze a model-selection profile that can choose only parent or one of these options. Keep extraction and verification unchanged during the complete evaluation.

## Step 55: Freeze the parent-or-bounded-candidate selection profile

- Event: `round18-foundation-055`
- Status: `PASS`
- Change layer(s): `execution_harness, research_process`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We converted the extracted public numbers into a controlled menu. The model cannot invent a new number; it can only keep 3.80's value or choose one listed option.

**Why**

This directly applies the previous lesson: help the model construct a proof, but do not weaken the final safety check.

**What happened**

Offline tests accept a valid listed value, reject an unknown choice and preserve the parent whenever the selection is malformed.

**Decision**

Prediction: `not_evaluated`. Development: `test_promising_idea`.

**What persists**

The exact Level 32 proposal, prompt, 8-candidate limit, parent-or-candidate output space, deterministic proof construction, unchanged verifier and 3.80 parent persist as the next live research question.

**Next**

Commit the frozen profile, pass the complete regression suite, create an immutable zero-call plan and then run the full panel without changing the menu builder or verifier.

## Step 56: Complete and score the bounded direct-candidate selection experiment

- Event: `round18-foundation-056`
- Status: `COMPLETE`
- Change layer(s): `research_process, data, evaluation`
- Attribution: `attributed`
- Cost: `$3.551967500`

**What we did**

We ran the full controlled-menu experiment. It completed cleanly, but the model rejected every listed public number and kept all parent values.

**Why**

This isolated whether proof formatting was the reason for universal abstention. The model no longer had to invent a number or proof.

**What happened**

Even with 668 checkable options, the score remained 3.80 because current or historical public values were not direct answers to future forecast targets.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

The 3.80 parent remains the sole champion. The complete Level 32 candidate, cost, 668-candidate audit and universal parent-selection result persist; direct-value selection is resolved and stopped.

**Next**

Stop direct-value menus. The next small experiment must freeze an explicit forecast bridge from parent plus public growth or guidance to a future estimate, while keeping heldout sealed and reward unavailable during design.

## Step 57: Build exact future-period candidates from frozen public filing packets

- Event: `round18-foundation-057`
- Status: `PASS`
- Change layer(s): `research_process, predictor_H`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We kept only public numbers that explain how to move from known information into the exact future period being forecast.

**Why**

The last experiment found many correct numbers, but they were mostly about the past and therefore could not improve a future prediction.

**What happened**

Only ten targets have a real forecast bridge. That is much smaller than the old 94-target direct-number menu, but these candidates have the right temporal meaning.

**Decision**

Prediction: `not_evaluated`. Development: `test_promising_idea`.

**What persists**

The exact period/unit/arithmetic gates, 10-target coverage and 16 bounded forecast candidates persist as inputs to a frozen multi-branch Discovery comparison.

**Next**

Freeze guidance, seasonal and growth branches before reading any score, then evaluate all branches once on the same Discovery panel.

## Step 58: Evaluate five frozen public forecast-bridge branches

- Event: `round18-foundation-058`
- Status: `COMPLETE`
- Change layer(s): `predictor_H, evaluation, memory`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We compared five fixed ways of using the new public forecast bridges, changing only the small set of targets each rule covered.

**Why**

This isolates whether guidance, seasonality or growth is responsible instead of mixing them into one opaque change.

**What happened**

Guidance and seasonality made the score worse. Growth changed four forecasts safely but did not add points. The parent stays at 3.80.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

The 3.80 parent remains sole champion. Guidance, seasonal and combination recipes are stopped. Growth adjustment remains a non-promoted tie and cannot be called an improvement.

**Next**

Use the existing forecast-family distribution as an independent support check. Do not tune these five branches against the score that was just observed.

## Step 59: Evaluate frozen-family consensus support for public forecast bridges

- Event: `round18-foundation-059`
- Status: `COMPLETE`
- Change layer(s): `predictor_H, evaluation, memory`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We kept only two public bridge values that also moved toward the middle of 15 existing model forecasts.

**Why**

Agreement from two separate-looking sources seemed safer than trusting a public bridge alone.

**What happened**

The rule still lost half a point on Broadwind and improved nothing. Model-family agreement was not truly independent evidence.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

The 3.80 parent remains champion. The exact family-consensus bridge rule is archived and must not be retuned on this observed loss.

**Next**

Look for genuine historical walk-forward validation using earlier public periods. Do not hand-fix Broadwind from this reward result.

## Step 60: Build candidates only after two strict public walk-forward wins

- Event: `round18-foundation-060`
- Status: `PASS`
- Change layer(s): `research_process, predictor_H`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We made each forecasting rule prove itself on two earlier years before allowing it to predict 2025.

**Why**

A plausible formula or agreement among models did not predict accuracy; earlier real outcomes are a stronger test.

**What happened**

The test is very selective: only one target passed, with three different trend methods. No current answer or score was used to choose it.

**Decision**

Prediction: `not_evaluated`. Development: `test_promising_idea`.

**What persists**

The same-measure, same-period, unit-normalized all-windows gate and its one-target three-candidate output persist for a frozen comparison.

**Next**

Freeze and score the three methods once. If they fail, treat the company as structurally changed instead of tuning it.

## Step 61: Evaluate three frozen public historical walk-forward methods

- Event: `round18-foundation-061`
- Status: `COMPLETE`
- Change layer(s): `predictor_H, evaluation, memory`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We tried three trend rules that had each won on two earlier historical simulations.

**Why**

This was the strongest reward-independent evidence available after guidance and model consensus failed.

**What happened**

All three lost on the current Broadwind target. The past growth regime did not continue into 2025.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

The 3.80 parent remains champion. All three walk-forward methods are archived for this target, and a future trend method must explicitly test regime stability.

**Next**

Add a public structural-break check before future trend extrapolation and search for a new mechanism on other unresolved targets.

## Step 62: Complete the 125-target mechanism map and freeze a joint review checkpoint

- Event: `round18-foundation-062`
- Status: `COMPLETE`
- Change layer(s): `research_process, memory`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We made one complete map of every target, its current points, what was already tried and what evidence would be needed to reopen it.

**Why**

Without this map, another branch could look active while merely repeating a resolved idea or tuning against the same score.

**What happened**

Every one of the 36 targets with score headroom has already been resolved or rejected. There is no honest same-panel child to run immediately.

**Decision**

Prediction: `retain_parent`. Development: `adopt_capability`.

**What persists**

The 3.80 candidate remains the sole prediction champion. The complete target map, 39-level trajectory and joint review agenda persist as the gate for any next research phase.

**Next**

Review the four accepted mechanisms together and freeze a prospective protocol before looking at any new outcome.

## Step 63: Run a no-prior-memory 16-child Discovery ablation pilot

- Event: `round18-foundation-063`
- Status: `COMPLETE`
- Change layer(s): `research_process, evaluation`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We reran the first 16-child search without giving it any lessons from an earlier research round.

**Why**

The paper needs to distinguish improvement from memory from improvement that merely comes from trying another search recipe.

**What happened**

Without prior memory, no child beat 3.30. A later memory-guided level reached 3.32, but it also used a redesigned conditional search, so the comparison is suggestive rather than causal.

**Decision**

Prediction: `retain_parent`. Development: `retain_followup`.

**What persists**

The current 3.80 champion is unchanged. The no-memory aggregate result and its confound persist as a paper pilot and define the stricter matched ablation that must follow.

**Next**

Freeze one common researcher and candidate-generation protocol, then repeat matched runs that differ only in whether prior trajectory memory is visible.

## Step 64: Complete the paper-style experiment report and reproducible in-sample audit

- Event: `round18-foundation-064`
- Status: `COMPLETE`
- Change layer(s): `research_process, evaluation, memory`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We turned the complete experiment history into one readable report and one machine-checkable in-sample audit.

**Why**

A paper must separate real prediction gains from search capacity, memory hypotheses, engineering fixes and negative experiments.

**What happened**

Only one of 14 main search levels advanced its parent; four mechanisms exactly explain the last 2.5 points; later paid experiments did not improve 3.80. The memory comparison is promising but still confounded.

**Decision**

Prediction: `retain_parent`. Development: `adopt_capability`.

**What persists**

The 3.80 Discovery champion remains frozen. The report, machine-readable audit, focused tests and explicit supported/unsupported claim list persist as the paper checkpoint.

**Next**

Freeze the pilot checkpoint and pre-register matched memory, search-width and top-3 ablations before one final unseen evaluation.

## Step 65: Rewrite the paper narrative from the verified 3.00 baseline

- Event: `round18-foundation-065`
- Status: `COMPLETE`
- Change layer(s): `research_process, memory`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We rewrote the paper from the original 3.00 baseline instead of starting at the later 3.52 teacher candidate.

**Why**

Readers need to see that most early variants stayed around 3.0 and that only a few changes were actually worth keeping.

**What happened**

Across seventeen early candidates, scores ranged from 2.92 to 3.18 and sixteen stayed at or below 3.14. The paper now separates real adopted gains from rejected candidates and run variance.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The full paper draft, baseline trajectory audit and explicit foundation-model claim boundary persist. The 3.80 Discovery champion and sealed evaluation remain unchanged.

**Next**

Audit any historical named-model comparisons before assigning separate scores to foundation-model names, then pre-register the matched ablation matrix.

## Step 66: Recover and audit the historical named-model baselines

- Event: `round18-foundation-066`
- Status: `COMPLETE`
- Change layer(s): `research_process, evaluation, memory`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We found the older three-model experiment and recomputed it on exactly the same 25 companies used by the later evolution work.

**Why**

Without this comparison, the paper could not tell whether improvement came from using a stronger model or from the research system changing its prediction mechanisms.

**What happened**

The three plain models scored 2.48, 2.66 and 2.96. A later repeat of the strongest model scored 3.00, so the remembered result that the baselines were around 3.0 is supported.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The paper now contains the named-model baseline table, a machine-readable audit binds both the 50-company source batch and exact 25-company subset, and the 3.80 Discovery champion remains unchanged.

**Next**

Use these named-model scores as the fixed baseline table and keep later mechanism, memory, retrieval and search ablations separate.

## Step 67: Restructure the paper around three separate evidence stages

- Event: `round18-foundation-067`
- Status: `COMPLETE`
- Change layer(s): `research_process, memory`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We rewrote the paper so the reader sees three separate experiments instead of a stream of unexplained scores.

**Why**

The two teacher-provided candidates were independent starting materials, not steps produced by the system, and introducing them late made the story misleading.

**What happened**

Each section now states its fixed starting point, the question being tested, the action taken and the conclusion it supports. Exact mechanism attribution is limited to 3.70 through 3.80.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The underlying scores, candidate files, model audit and 3.80 Discovery champion are unchanged. Only the research narrative and claim boundaries were clarified.

**Next**

Use the three-stage structure for the advisor review and keep appendices for file hashes, detailed logs and implementation history.

## Step 68: Build a verifiable reproduction ladder from the 3.00 baseline to the 3.80 development champion

- Event: `round18-foundation-068`
- Status: `COMPLETE`
- Change layer(s): `research_process, memory, evaluation`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We turned the scattered history into one replayable ladder that says what each step tried, its score and whether it was kept.

**Why**

A single list of scores hid the fact that two roots came from the advisor and that several gains were not isolated experiments.

**What happened**

The historical records and packages are intact. We can replay the evidence now, but a third party still cannot recompute the entire 3.70 to 3.80 segment from a public clone alone.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The 3.80 development champion, every failed candidate, the unopened heldout boundary and both external-root boundaries are unchanged.

**Next**

Package the 3.70 frozen parent, four target-local inputs and scorer receipts with relative paths; either reconstruct 3.52 to 3.70 checkpoints or mark that integration gap permanently.

## Step 69: Recover and replay the complete local advisor352 score chain

- Event: `round18-foundation-069`
- Status: `COMPLETE`
- Change layer(s): `research_process, evaluation`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We found the supposedly missing 3.80 assets in the local artifact directory and actually reran every final score step.

**Why**

The files lived next to the Git checkout rather than inside it, so a checkout-only search confused packaging with data loss.

**What happened**

The exact score chain 3.72, 3.74, 3.78 and 3.80 reproduced, as did strict 3.72. The assets are intact.

**Decision**

Prediction: `retain_parent`. Development: `adopt_capability`.

**What persists**

No candidate changed, no provider was called, no heldout was opened and the 3.80 development champion remains unchanged.

**Next**

Build a separate encrypted advisor archive if third-party replay is needed, and keep the unresolved 3.52-to-3.70 attribution gap explicit.

## Step 70: Write a clean hypothesis-led experiment report and rerun the full observable trajectory

- Event: `round18-foundation-070`
- Status: `COMPLETE`
- Change layer(s): `research_process, evaluation, memory`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We rewrote the project as one clean experiment and reran every stage that can be deterministically replayed.

**Why**

The earlier record proved file integrity but did not make the research hypotheses and evidence chain easy to follow.

**What happened**

One command now reproduces the main observable trajectory and explicitly reports which parts are historical replay, external imports or score recomputation.

**Decision**

Prediction: `retain_parent`. Development: `adopt_capability`.

**What persists**

The 3.80 champion, every failed child, both external-root labels, the sealed heldout and the Discovery-only claim boundary remain unchanged.

**Next**

Use the report for advisor review, then pre-register a matched memory/no-memory and width ablation before any one-time unseen evaluation.

## Step 71: Run a continuous single-parent composition from the 3.00 lineage toward the 3.80 checkpoint

- Event: `round18-foundation-071`
- Status: `COMPLETE`
- Change layer(s): `predictor_R, evaluation, research_process`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We started from the actual early champion and applied every later reusable rule to the same forecasts instead of jumping between unrelated roots.

**Why**

A list of high scores did not prove that the improvements could be combined into one evolving predictor.

**What happened**

The transferable mechanisms raised 3.18 to 3.46. The last jump to 3.80 would replace 105 predictions and is therefore an imported portfolio, not a learned bridge.

**Decision**

Prediction: `discovery_advance`. Development: `advance_prediction_branch`.

**What persists**

The historical 3.00-to-3.18 KEEP decisions, all external checkpoints, every failed or neutral transfer, the private scorer boundary and unopened heldout remain unchanged.

**Next**

Freeze 3.46 as the continuous composition checkpoint and study the residual portfolio with predeclared mechanism families rather than copying the 3.80 answers.

## Step 72: Test sixteen frozen single-target mechanisms on the continuous 3.46 parent

- Event: `round18-foundation-072`
- Status: `COMPLETE`
- Change layer(s): `predictor_R, evaluation`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We took sixteen financial rules that had looked useful or plausible elsewhere and applied each one to exactly one forecast in the same strong 3.46 parent.

**Why**

Before inventing another broad model prompt, we needed to learn whether the remaining gap could be closed by safely reusing known mechanisms.

**What happened**

None improved the score. Thirteen made no scoring difference and three made one company worse, so old local fixes are not simple building blocks that can always be stacked.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

The continuous 3.46 parent, all sixteen child outcomes, the three explicit losses, every frozen source binding and the unopened heldout evaluation persist unchanged.

**Next**

Keep 3.46 and generate new evidence-backed mechanisms for unresolved targets. Do not combine neutral edits, copy the 3.80 answers, or search numeric neighbors using reward.

## Step 73: Link the advisor's nested 3.34-to-3.52 archive to the local 3.52-to-3.80 candidate chain

- Event: `round18-foundation-073`
- Status: `COMPLETE`
- Change layer(s): `research_process, evaluation`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We connected the advisor's folders and our later candidates into one checked chain, then verified how many predictions changed at every handoff.

**Why**

A list of scores was easy to misread as either all advisor work or all our work. The actual parent-child links are needed for honest attribution.

**What happened**

The advisor archive carries a supplied 3.34 portfolio through 3.52, and our later frozen chain continues exactly from 3.52 to 3.80. The archive does not say where 3.34 originally came from.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

Every historical candidate, score receipt and attribution boundary remains unchanged; the new verifier and report add linkage only and do not relabel Discovery as confirmation.

**Next**

Use the linked 3.34-to-3.80 chain as the canonical Discovery trajectory while keeping the independent 3.00-to-3.18 and continuous 3.18-to-3.46 experiments separate.

## Step 74: Recompute the complete archived mechanism trajectory on the exact early 3.18 parent

- Event: `round18-foundation-074`
- Status: `COMPLETE`
- Change layer(s): `predictor_R, evaluation, research_process`
- Attribution: `mixed`
- Cost: `$0.000000000`

**What we did**

We restarted from the real early 3.18 forecasts and ran every archived advisor stage plus every later audited mechanism in order on the same evolving portfolio.

**Why**

The previous reconstruction skipped some nested advisor stages, while simply attaching the advisor's 3.34 portfolio would not demonstrate evolution from our baseline.

**What happened**

The complete transferable sequence reaches 3.56. It improves the earlier continuous result by 0.10, but it still does not reproduce 3.80; another sixteen old mechanisms added nothing.

**Decision**

Prediction: `discovery_advance`. Development: `advance_prediction_branch`.

**What persists**

The frozen 3.56 candidate, complete stage receipts, every neutral and losing child, historical 3.80 checkpoint, separate supplied-3.34 lineage, private scorer boundary and unopened heldout evaluation remain unchanged.

**Next**

Freeze 3.56 as the continuous Discovery checkpoint and investigate the remaining six prediction points using new public-evidence mechanisms, not portfolio import or neighboring-value reward search.

## Step 75: Run a preregistered fresh execution replication of the complete 3.00-to-3.56 trajectory

- Event: `round18-foundation-075`
- Status: `COMPLETE`
- Change layer(s): `execution_harness, research_process, evaluation`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We started with an empty output location and a new temporary workspace, then rebuilt the whole trajectory without feeding the previous final candidate back into the program.

**Why**

A trajectory is more credible if a second clean execution produces the same intermediate scores and the same final bytes.

**What happened**

The second execution matched exactly and ended at 3.56 again. This proves the pipeline is reproducible, but not that a new model draw or unseen company would obtain the same score.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

The preregistered plan, isolated run receipt, exact candidate match, archived-response limitation, 3.56 continuous checkpoint, historical 3.80 portfolio and sealed heldout evaluation all persist.

**Next**

Treat deterministic replay as resolved. The next distinct test should preregister either a genuinely fresh model draw on the same panel or a new panel, with no reuse of this replication as prediction evidence.

## Step 76: Materialize a pre-evolution context reset from the exact 3.00 baseline bindings

- Event: `round18-foundation-076`
- Status: `COMPLETE`
- Change layer(s): `execution_harness, research_process, memory`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We made a separate clean room containing only the old code, the original forecasts with their grades removed, and an empty notebook.

**Why**

A new model run should not be handed the answers, mechanisms or score history it is supposed to rediscover.

**What happened**

The clean room is reproducible, but the old 25-company dataset itself was not historically untouched and the exact old model version is unknown.

**Decision**

Prediction: `not_evaluated`. Development: `adopt_capability`.

**What persists**

All prior candidates, scores and logs remain immutable outside the new workspace; the reset does not delete history or modify the 3.56 and 3.80 checkpoints.

**Next**

Use this package for a rediscovery run, or build a new untouched panel with a pinned model snapshot before making a true prospective claim.

## Step 77: Generate and execute a fresh reward-blind sixteen-child level from the 3.00 reset

- Event: `round18-foundation-077`
- Status: `COMPLETE`
- Change layer(s): `execution_harness, research_process, predictor_H, memory, evaluation`
- Attribution: `mixed`
- Cost: `$2.293007600`

**What we did**

We started with the old 3.00 forecasts and an empty notebook, asked the model for sixteen new ideas, checked the public filings needed by each idea, froze sixteen complete answer sets, and graded them together.

**Why**

This tests the actual closed loop instead of replaying mechanisms we already knew worked.

**What happened**

The machinery completed, but the fresh ideas were mostly too demanding to verify. The one idea that changed a forecast made the score slightly worse, so the system correctly kept the 3.00 parent.

**Decision**

Prediction: `retain_parent`. Development: `adopt_capability`.

**What persists**

The 3.00 parent remains champion; all sixteen candidates, every abstention, the losing guidance update, two generation failures, one local execution failure, all fees, the context-reset boundary, prior 3.56/3.80 history and unopened heldout evaluation remain recorded.

**Next**

Use the aggregate failure memory to propose a second level of lower-burden mechanisms that can be verified from one or two standard filings; do not tune against the hidden value or open heldout.

## Step 78: Complete levels 2 through 6 of the fresh reward-blind sixteen-child trajectory

- Event: `round18-foundation-078`
- Status: `COMPLETE`
- Change layer(s): `execution_harness, research_process, predictor_H, memory, evaluation`
- Attribution: `mixed`
- Cost: `$16.701049100`

**What we did**

We repeatedly proposed sixteen new ideas, researched only the public filings each idea required, froze all answer sets, scored them together, kept only real improvements, and fed the observed lesson into the next level.

**Why**

A closed loop is only meaningful if later rounds use earlier evidence, successful mechanisms can combine, losing ideas are not promoted, and the process knows when the current recipe has plateaued.

**What happened**

The clean run improved from 3.00 to 3.02 and then 3.04. Two later full levels found no further gain, so 3.04 is the current reproducible local optimum for this search policy on the reused development panel.

**Decision**

Prediction: `discovery_advance`. Development: `adopt_capability`.

**What persists**

The frozen 3.04 champion, all 96 children, every tie and loss, all failed and resumed calls, $18.9940567 total provider cost, harness fixes, aggregate memory transitions, historical 3.56/3.80 artifacts and the unopened heldout evaluation remain recorded.

**Next**

Freeze this trajectory for review. A materially new next experiment should change the hypothesis family or use a preregistered independent panel; repeating the same recipe is not justified, and heldout remains sealed.

## Step 79: Analyze the six-level point-in-time closed loop

- Event: `round18-foundation-079`
- Status: `COMPLETE`
- Change layer(s): `research_process, evaluation, memory`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We examined every child, not just the winner, and separated what improved predictions from what merely made the system run reliably.

**Why**

A paper needs to explain why the score changed, how often search produced useful edits, what memory actually demonstrated and where the evidence stops.

**What happened**

The search was sparse: 76 children changed nothing, 12 changed forecasts without changing score, 6 hurt and 2 improved. Narrow seasonal revenue and margin bundles worked together; two later full levels found no further gain.

**Decision**

Prediction: `retain_parent`. Development: `adopt_capability`.

**What persists**

The analysis, machine-readable summary, six-level source evidence, frozen 3.04 champion, historical 3.56/3.80 boundaries and sealed heldout state remain recorded.

**Next**

Do not repeat the same recipe. Test the two mechanisms on a separate development slice, run a matched memory ablation, and compare search width and retention at equal budget before opening heldout.

## Step 80: Align the analysis and next experiments with NeurIPS standards

- Event: `round18-foundation-080`
- Status: `COMPLETE`
- Change layer(s): `research_process, evaluation`
- Attribution: `attributed`
- Cost: `$0.000000000`

**What we did**

We compared our current paper evidence with the official NeurIPS rubric and recent accepted papers, then rewrote the next work as a concrete experiment matrix.

**Why**

A complete demo is not enough for a top conference; reviewers need repeated evidence, fair baselines, isolated ablations, uncertainty and reproducibility.

**What happened**

Our strongest contribution is the auditable improvement loop, not the small 3.04 score by itself. The current run is a strong pilot, while the main missing evidence is evaluation breadth and causal isolation.

**Decision**

Prediction: `retain_parent`. Development: `adopt_capability`.

**What persists**

The NeurIPS-aligned analysis plan, machine-readable readiness assessment, frozen 3.04 pilot, all earlier evidence and sealed heldout state persist.

**Next**

Freeze the pilot, create separate development slices, run mechanism transfer and matched ablations, report uncertainty and costs, and open heldout only after every decision is fixed.

## Step 81: Generate and execute a preregistered sixteen-child bridge level from the exact continuous 3.56 parent

- Event: `round18-foundation-081`
- Status: `COMPLETE`
- Change layer(s): `research_process, predictor_H, memory, evaluation`
- Attribution: `mixed`
- Cost: `$1.557989800`

**What we did**

We started from the one honest 3.56 parent, asked for sixteen new ideas without showing the score or answers, checked public filings for ten companies, froze all sixteen answer sets and graded them together.

**Why**

The paper needs a real child of 3.56, not a copied 3.80 answer set from a different branch.

**What happened**

Four ideas really changed forecasts but none changed the score; the other twelve abstained or preserved the parent. The search became safer but not more accurate.

**Decision**

Prediction: `retain_parent`. Development: `adopt_capability`.

**What persists**

The frozen 3.56 parent, all sixteen child definitions, ten company research traces, eighteen issuer-child decisions, sixteen candidate files, every tie, all fees, the historical 3.80 boundary and unopened heldout evaluation remain recorded.

**Next**

Keep the evidence gates, hide the parent score from memory, and test a fresh level whose mechanisms have stronger predeclared economic implications instead of conservative micro-adjustments.

## Step 82: Complete the second continuous bridge level, stop the plateaued recipe and write the 3.00-to-3.80 paper evidence map

- Event: `round18-foundation-082`
- Status: `COMPLETE`
- Change layer(s): `research_process, predictor_H, memory, evaluation`
- Attribution: `mixed`
- Cost: `$1.535749100`

**What we did**

We ran a second full batch of sixteen new ideas from the same 3.56 parent, then wrote the paper around the complete evidence rather than pretending the two historical branches were one chain.

**Why**

One failed level could be bad luck; two complete levels with 32 children are enough to stop this exact search recipe and change the next hypothesis.

**What happened**

Three more ideas changed forecasts, but again none changed the score. The honest continuous chain remains 3.56, while the separate advisor branch still explains how 3.80 was reached.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

Both bridge levels, 32 frozen children, 160 execution calls, every neutral edit and abstention, $3.0937389 total bridge cost, the 3.56 champion, the historical 3.80 champion, the paper evidence map and unopened heldout evaluation remain recorded.

**Next**

Do not run the same axes again. Pre-register target-family-specific search and matched memory, width and retention ablations on separate development slices before the one final heldout evaluation.

## Step 83: Test target-family-specific proposal generation from the frozen 3.56 parent

- Event: `round18-foundation-083`
- Status: `COMPLETE`
- Change layer(s): `predictor_H, research_process, evaluation`
- Attribution: `attributed`
- Cost: `$3.115588500`

**What we did**

We organized sixteen new ideas around the actual kinds of targets being forecast instead of broad generic financial mechanisms.

**Why**

The prior search might have failed because its ideas were too broad for amount, percentage, per-share and cash-flow targets with different evidence needs.

**What happened**

The new categories did not improve the score. More importantly, fifteen ideas could not be executed because the evidence they assumed was not available under their frozen rules.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

The exact 3.56 champion, all sixteen Level 9 children, the one neutral edit, fifteen abstentions, every provider charge, historical 3.80 checkpoint and sealed heldout evaluation remain recorded.

**Next**

Show the proposal stage a bounded list of which public filings actually exist, without showing filing contents, answers or scores, then run one evidence-aware level.

## Step 84: Correct the Level 9 completion-event timestamp metadata

- Event: `round18-foundation-084`
- Status: `COMPLETE`
- Change layer(s): `research_process`
- Attribution: `not_applicable`
- Cost: `$0.000000000`

**What we did**

We added a correction instead of silently editing the log.

**Why**

An append-only trajectory must preserve mistakes and correct them transparently.

**What happened**

The experiment facts were right, but the recorded event time used a placeholder.

**Decision**

Prediction: `not_evaluated`. Development: `not_applicable`.

**What persists**

Event 083 remains byte-for-byte unchanged, including its placeholder timestamp, and this correction records the discrepancy explicitly.

**Next**

Continue with the preregistered evidence-aware Level 10 experiment.

## Step 85: Test proposal-time public filing availability on the frozen 3.56 parent

- Event: `round18-foundation-085`
- Status: `COMPLETE`
- Change layer(s): `data, predictor_H, execution_harness, evaluation`
- Attribution: `attributed`
- Cost: `$3.207913200`

**What we did**

We told the idea generator which public filings existed for each company, without showing filing contents or scores, then researched and scored all sixteen frozen ideas.

**Why**

The previous level often assumed evidence that was not present, so we needed to separate bad routing from bad forecasting ideas.

**What happened**

Routing became clean: every idea had a real company and target. But after reading the filings, every strict evidence check still abstained, so nothing changed and the score stayed 3.56.

**Decision**

Prediction: `retain_parent`. Development: `stop_recipe`.

**What persists**

The 3.56 parent, sixteen frozen children, 44 abstentions, all 180 calls and charges, four-level 64-child plateau, historical 3.80 checkpoint and sealed heldout evaluation remain recorded.

**Next**

Stop adding prompt and filing-list variants on this panel. Preserve 3.56 and move to a different preregistered scientific comparison such as memory versus no memory.
