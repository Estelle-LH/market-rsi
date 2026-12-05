# Point-in-time reset R1

## What was reset

The reset was materialized from the exact Source commit and input bindings of
the 2026-10-19 plain-model baseline. The new workspace contains:

- the 15 Source files cryptographically bound by the original baseline;
- the 25-company, 125-target parent predictions with every score and reward
  removed;
- empty research memory;
- a fixed 16-child, retain-top-3 tree policy;
- an explicit denylist covering all later candidates, advisor packages,
  mechanisms, logs, QA and heldout contents.

No later research artifact was loaded. No provider was called, no fee was
incurred and heldout remained unopened.

## Why this is not labelled a true historical point-in-time experiment

Project-level memory can be removed from a fresh request, but model weights
cannot be selectively untrained. More importantly, the original frozen split
states that historical isolation was not certified, at least three training
companies had earlier adaptive exposure, and the exact serving snapshot was
unknown.

The completed artifact is therefore an auditable **context-isolated
counterfactual**. It is the appropriate clean starting point for testing
whether the system can rediscover useful mechanisms without seeing its later
trajectory, but it cannot establish pristine historical generalization.

## Requirements for the stronger experiment

A genuine prospective claim requires all four conditions below:

1. a company/question panel with no prior adaptive exposure;
2. a pinned model serving snapshot with known provenance;
3. fresh model draws receiving only the sealed context;
4. all 16 children frozen before any reward is revealed.

Until those conditions exist, a run on the old 25-company panel must be called
rediscovery on a reused development set, not a true unseen point-in-time test.
