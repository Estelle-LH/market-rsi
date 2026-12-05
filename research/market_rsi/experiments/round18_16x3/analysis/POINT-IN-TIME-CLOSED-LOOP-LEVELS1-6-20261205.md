# Point-in-time closed loop: levels 1–6

## Executive result

This run completed a fresh propose → research → freeze → score → select →
memory cycle from the reward-free **3.00** parent.  Each level generated sixteen
children without target rewards, executed their frozen mechanisms against
cutoff-bounded public filings, froze sixteen complete 125-target candidates,
and only then used the reused 25-company development scorer.

The trajectory was:

| Level | Parent | Best result | Decision | Provider cost |
| --- | ---: | ---: | --- | ---: |
| 1 | 3.00 | 3.00 | retain parent | $2.2930076 |
| 2 | 3.00 | 3.00 | retain parent | $2.2144940 |
| 3 | 3.00 | **3.02** | advance child 04 | $4.3562572 |
| 4 | 3.02 | **3.04** | advance child 06 | $3.9187811 |
| 5 | 3.04 | 3.04 | retain parent | $3.5947099 |
| 6 | 3.04 | 3.04 | retain parent | $2.6168069 |

The final frozen champion has **76.0 / 125 = 3.04** and SHA-256
`dd771d9da749dc20150c297d710a0b55e78aa05e36761f0da0e47d2a231b7a70`.
It combines the Level 3 seasonal revenue carry with the Level 4 additive
seasonal margin shift.  Levels 5 and 6 tested 32 additional children and found
no positive delta.  This is the current reproducible **local optimum under this
search policy and reused Discovery panel**, not a global optimum and not an
out-of-sample claim.

Total provider cost for all six levels, including every preserved failed
attempt, was **$18.9940567**.  The heldout evaluation was never opened.

## Closed-loop behavior

1. **Propose.** Six score-blind batches each generated sixteen auditable mechanisms.
2. **Research.** Only companies named by a mechanism were opened; siblings were
   executed independently and could abstain when their frozen gate failed.
3. **Freeze.** All sixteen full candidate portfolios were written before the
   scorer was used.
4. **Score.** Every candidate was compared with its exact parent on the same
   25-company, 125-target Discovery panel.
5. **Select.** Only a strictly positive child could replace the champion.  The
   top-three capacity was available but unused when fewer than three children
   improved.
6. **Remember.** The next level received aggregate outcomes and retained
   mechanism families, not hidden target answers.  Negative results changed
   the next search: high-evidence-burden recipes were deprioritized, while
   retained seasonal mechanisms could be refined or combined.

## What improved predictions

### Level 3: seasonal revenue carry, 3.00 → 3.02

`pit-l3-child-04` applied a bounded same-metric seasonal revenue mechanism.
It changed three targets and gained 0.5 point, producing 75.5 / 125.  This was
the first prediction improvement in the clean trajectory.

### Level 4: seasonal margin shift, 3.02 → 3.04

`pit-l4-child-06` added a bounded seasonal gross-margin adjustment on top of
the Level 3 champion.  It changed two targets and gained another 0.5 point.
Because its parent already contained the Level 3 revenue rule, the final 3.04
candidate is a real compatible composition rather than two separate champions.

## What did not improve predictions

- Level 1 was dominated by evidence-heavy mechanisms: 27 of 28 issuer-child
  decisions abstained; the only applied guidance clamp reduced the score.
- Level 2 lowered evidence burden, but its only changed forecast was
  score-neutral.
- Level 5 produced many no-ops or neutral edits.  Two broader margin/cross-line
  variants reduced the score from 3.04 to 3.02.
- Level 6 tested more targeted depreciation, capital-spending, debt, guidance,
  deficit and cross-line mechanisms.  Fourteen children tied the parent and two
  fell to 3.02.

The two consecutive complete plateau levels after the last advance are the
observed stopping evidence for this exact recipe.  Continuing the same search
without a new discriminating hypothesis would spend more budget without a
supported expectation of improvement.

## Harness work versus research work

Harness fixes were necessary to finish the loop, but they are not prediction
gains.  The run fixed and tested:

- resumable generation and execution without repeating completed paid work;
- named-issuer and universal target-scope compilation;
- restoration of the eight-turn public-evidence budget;
- low-reasoning final serialization while preserving the emergency-final
  contract;
- recovery of completed responses rejected by an older parser;
- exact removal of unchanged no-op values while continuing to reject real
  undeclared changes;
- numeric response ordering and completed-only batch recovery;
- bounded generation reasoning to prevent reasoning tokens from consuming the
  whole structured-output allowance.

The prediction gains are only the two scored mechanism changes at Levels 3 and
4.  Tests, commits, successful recovery and lower failure rates are engineering
evidence, not forecast improvement.

## Claim boundary

This is a context-isolated fresh model trajectory on a historically reused
development panel.  The model serving snapshot is not the original historical
snapshot, and prior adaptive exposure exists in the dataset.  Therefore:

- **supported:** the current harness can complete a six-level 16-child closed
  loop and, in this run, improve 3.00 to 3.04 before reaching a local plateau;
- **not supported:** rediscovery of the separate historical 3.80 checkpoint,
  global optimality, causal superiority of memory, or unseen-company
  generalization.

The independent heldout evaluation remains sealed for the final confirmatory
experiment.

