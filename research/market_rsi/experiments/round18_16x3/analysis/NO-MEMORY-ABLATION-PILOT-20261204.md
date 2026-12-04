# No-memory ablation pilot

## Question

Does a 16-child research level improve the frozen 3.30 Discovery root when it receives no prior research memory?

## Frozen condition

The run reused the same 25-company, 125-target Discovery panel and the same advisor 3.30 root. It evaluated the existing score-blind Level 1 proposal containing 16 single-field policy variants. The pre-score input contains no prior-memory field or binding. The run writes terminal lessons only after all children are scored; that post-run output cannot influence this level.

The sealed confirmation panel remained unopened. The run made no provider calls and incurred no model cost.

## Result

| Condition | Root | Children | Child-score distribution | Best score | Delta |
|---|---:|---:|---|---:|---:|
| No prior memory | 3.30 | 16 | 11 at 3.30; 5 at 3.28 | 3.30 | 0.00 |
| Memory-guided follow-up | 3.30 | 16 | 12 at 3.32; 4 at 3.30 | 3.32 | +0.02 |

The no-memory run did not improve its parent. Its best child changed 31 targets, improved one company, harmed one company and tied 23, leaving the total score unchanged.

The memory-guided follow-up used the first level's observed failure pattern to construct conditional evidence gates. Its best child improved one company, harmed none and tied 24.

## Interpretation boundary

This is a useful **quasi-experimental pilot**, not a clean causal memory ablation. The memory-guided condition used a different child proposal because the prior level's result changed the research question. That difference is the intended behavioral pathway through which memory may help, but it also means the two conditions do not share an identical candidate generator.

The evidence currently supports this statement:

> Without prior research memory, the frozen first 16-child search failed to improve 3.30. After the previous failures were summarized and used to redesign the next search, a later 16-child level reached 3.32.

It does not yet support this stronger statement:

> Memory alone caused the 0.02 improvement.

## Required strict follow-up

A paper-quality causal ablation should freeze the same researcher prompt, model, public inputs, tools, budget, candidate capacity, selection rule and randomization schedule, then vary only whether the prior trajectory memory is supplied. It should be repeated across multiple independent tasks or seeds and should measure:

- best Discovery score;
- valid and distinct hypotheses proposed;
- repeated failed mechanisms;
- human interventions;
- model calls, tokens, cost and elapsed time;
- improvement on a separately frozen unseen evaluation.

## Reproduction

Environment: CPython 3.14.8 on arm64.

```sh
python3.14 tools/earnings_advisor330_discovery.py \
  --package <ROUND17_COAUTHOR_HARNESS_330> \
  --bundle <PRIVATE_DISCOVERY_SCORING_BUNDLE> \
  --output <EMPTY_OUTPUT_DIRECTORY> \
  --source-commit 3f07f8cb7dfc8f7d1aaadadd64c004c90f54ef84
```

Public aggregate artifact bindings:

- result: `6b778e691535180026d43f20f199d1cce096d22ff53b3d3490489c0eb1281ac5`
- manifest: `5d1fa22055ebcf658d37f18aac7b0ba1d20a7e796354fed2874c9416b6571ed9`
- pre-score lock: `45f77b737f960a9fa2d1ccaed4d805fac3da86297a19417f64b1d2aa112c13f0`

Private scoring inputs and target answers remain outside the repository.
