# Analysis of the six-level point-in-time closed loop

## 1. Research question

This experiment asks whether a constrained research agent can complete a real
multi-level forecasting loop rather than merely propose disconnected ideas:

> Starting from a frozen 3.00 parent, can the system generate sixteen
> score-blind children per level, research and freeze every candidate before
> evaluation, promote only improvements, carry aggregate learning forward, and
> stop when the current search recipe no longer produces value?

The experiment does **not** test whether 3.04 is globally optimal, whether the
historical 3.80 checkpoint can be rediscovered, or whether the accepted rules
generalize to unseen companies. The 25-company, 125-target panel is a reused
Discovery panel. Heldout remained sealed.

## 2. Main empirical result

The loop completed six levels and evaluated 96 children. The champion path was:

`3.00 → 3.00 → 3.00 → 3.02 → 3.04 → 3.04 → 3.04`

Two children advanced their exact parent:

1. Level 3 child 04 applied a bounded seasonal revenue carry to three targets
   and improved 75.0 to 75.5 points, or 3.00 to 3.02 mean score.
2. Level 4 child 06 preserved the Level 3 edits, added an additive seasonal
   margin shift to two targets, and improved 75.5 to 76.0 points, or 3.02 to
   3.04 mean score.

Levels 5 and 6 evaluated 32 additional children. None beat 3.04; four lost
0.5 point and the rest tied. This supports stopping the **exact search recipe**
at a local plateau.

## 3. Search distribution

The result is sparse rather than broad-based:

| Outcome | All 96 children | Among 20 children that changed a forecast |
| --- | ---: | ---: |
| Improved | 2 (2.1%) | 2 (10%) |
| Tied parent | 88 (91.7%) | 12 (60%) |
| Harmed | 6 (6.3%) | 6 (30%) |
| No forecast changed | 76 (79.2%) | — |

Across all levels, applied children changed 29 target values. Only two
multi-target bundles were promoted. The final champion differs from the 3.00
parent on five target values.

This distribution has two interpretations. First, conservative abstention
prevented many unsupported rules from harming the portfolio. Second, 79.2%
no-op children reveal low search efficiency: most proposals could not convert
their stated mechanism into a cutoff-valid forecast change.

## 4. Why the two accepted mechanisms worked

The successful children share four properties.

### 4.1 Same-metric evidence

Both mechanisms stay close to the forecasted quantity. The revenue rule uses a
seasonal revenue carry; the margin rule uses a seasonal margin shift. They do
not rely on a long cross-line causal chain from an indirectly related metric.

### 4.2 Small, bounded changes

The accepted rules make narrow corrections rather than replace the full
forecast. This preserves the useful information already present in the parent
and reduces the surface area for error.

### 4.3 Sparse application

The rules changed three and two targets respectively. Their gates abstained
elsewhere. The result therefore supports selective local correction more than
broad portfolio rewriting.

### 4.4 Compatible composition

The Level 4 parent already contained the Level 3 revenue edits. The Level 4
margin rule added to that exact candidate and improved it. This is direct
evidence that these two bundles can coexist on this panel, not an inference
from two independent champions.

The evidence is still bundle-level. Because Level 3 changed three targets at
once and Level 4 changed two, the aggregate score does not identify which
individual target caused each 0.5-point gain.

## 5. Why most children failed to improve

### 5.1 Evidence burden exceeded the execution budget

Level 1 produced 28 issuer-child decisions but only one applied. Many
mechanisms required too many issuer-specific facts or an exact disclosure that
was not available within the bounded search. The only applied guidance clamp
lost 0.5 point.

### 5.2 Easier execution was not sufficient

Level 2 deliberately preferred mechanisms verifiable from one or two standard
filings. This increased executability, but the only changed forecast was
score-neutral. Better tool completion is therefore a harness or research-
process gain, not automatically a prediction gain.

### 5.3 Broader bridges were fragile

The harmful children included broader recurring-expense, margin and cross-line
variants. These rules can be financially plausible while still crossing a
scoring boundary in the wrong direction. Plausibility alone is not accuracy
evidence.

### 5.4 The remaining search distribution collapsed toward no-ops

After the two accepted mechanisms, most new proposals either abstained or
reproduced the parent. This suggests that the combination of the proposal
distribution, evidence gates and available public observations had exhausted
its easy local opportunities. It does not imply that the forecasting problem
itself has no better solution.

## 6. What the memory evidence does and does not show

Memory visibly changed later behavior:

- after Level 1, the next generation reduced evidence burden;
- after the revenue gain, the next level searched for compatible mechanisms
  rather than replacing the accepted rule;
- after harmful broad variants, the final level shifted to different bounded
  families;
- after two no-gain levels, the system stopped the exact recipe.

This establishes **memory use and behavioral adaptation**. It does not isolate
a causal memory benefit. There is no matched no-memory trajectory with the
same parent, model snapshot, candidate-generation randomness, tools and
budget. The defensible statement is therefore:

> Aggregate memory affected the research policy and supported a coherent
> multi-level trajectory; whether memory increased expected prediction quality
> remains unmeasured.

## 7. Tree-search interpretation

The harness supported sixteen children and up to three retained branches, but
the empirical tree quickly converged to a single champion. Only one child was
positive at Level 3 and only one at Level 4. Retaining additional tied children
would have added breadth without evidence of value.

Thus this run supports the mechanics of wide proposal and strict selection,
but it does not establish that top-3 retention is better than top-1 retention.
A width or retention claim requires a matched ablation at equal total budget.

## 8. Cost and efficiency

Total provider cost was **$18.9940567**, including preserved failed and resumed
calls.

| Phase | Cost | Interpretation |
| --- | ---: | --- |
| Levels 1–2 | $4.5075016 | diagnosis and executable-search adaptation; no score gain |
| Level 3 | $4.3562572 | first accepted transition to 3.02 |
| Level 4 | $3.9187811 | second accepted transition to 3.04 |
| Levels 5–6 | $6.2115168 | two-level plateau confirmation |

The champion was reached after $12.7825399. Plateau confirmation consumed
32.7% of total cost. That cost is scientifically useful because it supplies a
stopping rule, but future runs should predeclare how much confirmation is
enough.

All-in cost per accepted transition was approximately $9.50. This is a process
metric, not a measure of economic forecast value.

## 9. Harness progress versus research progress

Several fixes made the loop executable: resumable paid work, corrected target
scope, bounded reasoning, recovery of completed responses, and rejection of
real undeclared changes while removing unchanged no-ops. These are adopted
harness capabilities. They explain why the experiment completed, not why the
score increased.

Prediction improvement is attributable only to the two scored mechanism
bundles at Levels 3 and 4. Keeping these layers separate prevents engineering
activity from being reported as scientific improvement.

## 10. Threats to validity

### Adaptive reuse of the Discovery panel

Ninety-six children were evaluated adaptively on a historically reused panel.
The two observed gains may include selection effects. They should be treated as
Discovery results, not confirmatory evidence.

### Small and discrete gain

The total gain is one company point: 75.0 to 76.0 out of 125. Each accepted
transition is only 0.5 point. The coarse score makes the result easy to state
but does not establish stability under company resampling.

### Bundle-level attribution

Each winning child changed multiple targets. The experiment identifies two
useful bundles, not five independently validated target corrections.

### Historical point-in-time limitations

The context was isolated from the later project trajectory, but the panel has
prior adaptive exposure and the current serving snapshot is not the original
historical model snapshot. This is a controlled reconstruction, not a pristine
historical replay.

### No generalization result

Heldout was not opened. Nothing in this run proves performance on new companies
or periods.

## 11. Claims supported at this checkpoint

Strongly supported:

1. The harness can complete a six-level, sixteen-child, freeze-before-score
   loop with complete lineage, costs and stopping evidence.
2. Strict selection preserved the parent when no child improved.
3. Two narrow seasonal accounting bundles composed on one parent and improved
   Discovery score from 3.00 to 3.04.
4. Two consecutive complete no-gain levels provide a reproducible local
   stopping point for this exact recipe.

Suggestive but not established:

1. Aggregate memory improves expected forecast quality.
2. Sixteen-child search is superior to a narrower search at equal cost.
3. Top-3 retention is useful.
4. Seasonal revenue and margin rules generalize beyond the five edited targets.

Not supported:

1. Global optimality.
2. Rediscovery of the separate historical 3.80 checkpoint.
3. Unseen-company or out-of-period improvement.
4. A causal target-level explanation for either 0.5-point gain.

## 12. Next discriminating experiments

The exact recipe should not simply continue to Level 7. The next work should
distinguish competing explanations.

### Experiment A: mechanism transfer without search

Freeze the revenue and margin rules before observing outcomes and apply them to
a separate development period or company set. This tests whether the mechanism
family transfers, rather than whether search can fit the current panel.

### Experiment B: matched memory ablation

Run memory and no-memory researchers from identical parents with the same base
model snapshot, tools, candidate budget and evaluation protocol. Repeat across
multiple trajectories. This isolates memory from model randomness and harness
changes.

### Experiment C: search-efficiency intervention

Change only the proposal filter to require evidence availability before a child
uses one of sixteen slots. Measure applied-child rate, unsupported-change rate,
cost and final score. The primary outcome is search efficiency, not an assumed
forecast gain.

### Experiment D: width and retention ablation

Compare 3-child versus 16-child search and top-1 versus top-3 retention at equal
total provider budget. This is required before making claims about tree width or
frontier size.

The final heldout evaluation should remain sealed until the mechanism and
ablation choices are frozen.
