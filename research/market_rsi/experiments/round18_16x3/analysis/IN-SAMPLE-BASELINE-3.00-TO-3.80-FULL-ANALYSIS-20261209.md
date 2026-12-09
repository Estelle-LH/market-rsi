# From a 3.00 Plain-Model Baseline to a 3.80 In-Sample Forecasting System

## Executive summary

This report analyzes the development-panel trajectory from a plain-model
baseline of 3.00 to the strongest observed in-sample score of 3.80. The task
contains 25 companies and five targets per company, for 125 targets in total.
The reported score is total evaluation points divided by 25; consequently,
3.00 corresponds to 75/125 points and 3.80 corresponds to 95/125 points.

The central result is a 20-point in-sample improvement over the strongest plain
baseline. The result cannot, however, be represented as one autonomous search
that started at 3.00 and continuously discovered 3.80. The evidence supports
two related but distinct trajectories:

1. a parent-consistent path from 3.00 to 3.56, ending at 89/125 points; and
2. a separately supplied advisor lineage from 3.34 to 3.80, ending at 95/125.

The 3.34 advisor root is not linked by a verified parent-child handoff to the
3.00 lineage. We therefore use 3.80 as the strongest in-sample checkpoint and
as evidence that the mechanism family can reach 95/125 on this panel, but not
as evidence that the current autonomous loop rediscovered the entire path from
scratch.

The observed gains are not explained by changing the foundation model alone.
On the same 25-company panel, historical plain-model scores were 2.48 for
GPT-5.4, 2.66 for GPT-5.5 and 2.96 for GPT-6.1-sol; a fresh GPT-6.1-sol baseline
scored 3.00. The later 3.80 checkpoint is therefore 0.80 above the strongest
plain baseline, whereas the observed spread attributable to model choice in
the audited batch was 0.48.

The strongest improvements came from structured, local financial mechanisms:
period decomposition, cumulative-to-incremental bridges, accounting-component
reconciliation, seasonal segment ratios and exact business/period identity.
The gains became increasingly sparse as the parent improved. Four final
one-target mechanisms moved the advisor branch from 3.70 to 3.80. Conversely,
four new sixteen-child levels from the exact 3.56 parent evaluated 64 additional
candidates at a cost of $9.4172406 and found no improvement. This negative
result shows that plausible evidence retrieval and greater search volume do not
automatically produce a better forecast.

All results in this report are in-sample Discovery results. The 25-company panel
was used repeatedly to select mechanisms. Heldout data remains sealed. The
report therefore supports claims about auditable development-time improvement,
mechanism attribution and closed-loop execution, but not unseen-company
generalization.

## 1. Evaluation setting

Each company contributes five numerical forecasting targets. A candidate is a
complete portfolio of 125 predictions. The evaluator assigns up to five points
per company, and the reported mean is total points divided by 25.

| Mean score | Total points | Interpretation |
| ---: | ---: | --- |
| 3.00 | 75.0/125 | strongest verified fresh plain-model baseline |
| 3.18 | 79.5/125 | best candidate after the early 17-round search |
| 3.56 | 89.0/125 | strongest parent-consistent checkpoint from the 3.00 lineage |
| 3.80 | 95.0/125 | strongest historical in-sample checkpoint |

The panel is a reused development set. It is appropriate for discovering and
debugging mechanisms, measuring marginal in-sample changes, and testing whether
the research loop preserves a strong parent. It is not an untouched estimate of
generalization.

## 2. Establishing the 3.00 baseline

The baseline comparison shows that stronger foundation models materially help,
but model substitution does not explain the full trajectory.

| Plain model | Companies | Points | Mean |
| --- | ---: | ---: | ---: |
| GPT-5.4 | 25, including one no-retry failure | 62.0 | 2.48 |
| GPT-5.5 | 25 | 66.5 | 2.66 |
| GPT-6.1-sol, historical batch | 25 | 74.0 | 2.96 |
| GPT-6.1-sol, fresh baseline | 25 | 75.0 | 3.00 |

The 0.04 difference between the historical and fresh GPT-6.1-sol runs is treated
as provider/run variance rather than an algorithmic improvement. The working
baseline is therefore approximately 3.00.

This comparison matters for attribution. Moving from GPT-5.4 to GPT-6.1-sol
accounts for a large part of the raw model-quality difference, but the later
3.80 score is still 0.80 above the fresh GPT-6.1-sol baseline. The additional
gain was obtained through candidate selection, public-filing research and
structured forecast-update mechanisms.

## 3. Early search: 3.00 to 3.18

The first search phase evaluated 17 complete candidate variants. Their scores
ranged from 2.92 to 3.18, with mean 3.06 and median 3.08. Sixteen of the 17
variants scored at or below 3.14. Only three candidates were adopted:

```text
3.00 → 3.12 → 3.14 → 3.18
```

The complete sequence of attempted scores was:

```text
3.12, 3.08, 2.94, 3.14, 3.12, 3.08, 3.02, 3.04, 2.94,
3.14, 2.92, 2.96, 3.06, 3.10, 3.08, 3.10, 3.18
```

This phase establishes three properties of the problem. First, improvement was
sparse: most plausible variants failed to beat the current champion. Second,
search was not monotonic; candidate quality fluctuated around the baseline.
Third, strict parent retention was essential. If every new candidate had
replaced its parent, the trajectory would repeatedly have regressed below 3.00.

The exact causal mechanism of each early adopted jump is not isolated by a
one-factor ablation. These steps are valid historical candidate-selection gains,
but their interpretation is weaker than the later one-target mechanisms.

## 4. Exact parent-consistent trajectory: 3.18 to 3.56

We subsequently recomputed the full archived mechanism sequence on the exact
3.18 candidate rather than importing a stronger portfolio. This produced the
strongest verified continuous path from the original baseline:

| Parent | Child | Gain | Mechanism |
| ---: | ---: | ---: | --- |
| 3.18 | 3.24 | +0.06 | archived current-opinion stage |
| 3.24 | 3.28 | +0.04 | remaining-quarter division forecast |
| 3.28 | 3.30 | +0.02 | EZCORP loan/inventory direct estimate |
| 3.30 | 3.32 | +0.02 | LVPAI expense/accrual reconciliation |
| 3.32 | 3.40 | +0.08 | Advanced Oxygen equal-installment reconciliation |
| 3.40 | 3.48 | +0.08 | eight-target integration block |
| 3.48 | 3.50 | +0.02 | latest-increment cumulative bridge |
| 3.50 | 3.50 | 0.00 | complete financing components; neutral on this parent |
| 3.50 | 3.54 | +0.04 | segment gross-profit seasonal ratio |
| 3.54 | 3.56 | +0.02 | same-business latest-period cumulative bridge |

Combined with the early adopted path, the full parent-consistent trajectory is:

```text
3.00 → 3.12 → 3.14 → 3.18 → 3.24 → 3.28 → 3.30
     → 3.32 → 3.40 → 3.48 → 3.50 → 3.50 → 3.54 → 3.56
```

The final candidate contains 89/125 points, 14 points more than the plain 3.00
baseline. A clean execution in a new output directory reproduced every
intermediate score, the exact final candidate hash and the complete receipt
hash. This demonstrates deterministic execution reproducibility. Because that
replication reused archived model responses and the same panel, it is not a
fresh-draw or generalization result.

### 4.1 Why the mechanism sequence helped

The useful stages share a common structure. They do not ask the model to replace
the entire forecast portfolio with a new opinion. Instead, they identify a
specific mismatch between the target definition and the information used in the
parent forecast, then apply a bounded correction.

- **Period decomposition** converts an available cumulative quantity into the
  exact quarter or remaining period requested by the target.
- **Direct accounting reconciliation** reconstructs a requested value from
  disclosed components when a broader proxy is incomplete.
- **Equal-installment or contractual schedules** use an explicit disclosed
  schedule rather than unconstrained trend extrapolation.
- **Seasonal segment ratios** preserve the business and period definition while
  transferring a stable relationship from a comparable observation.
- **Same-business cumulative bridges** reject superficially similar disclosures
  unless entity, scope, unit and period are identical.

These mechanisms improve the match between the target and the evidence. Their
value is not simply that they retrieve more text; they impose a financial
identity or comparability constraint on how evidence can alter a prediction.

### 4.2 Composition is parent dependent

One financing-components mechanism was beneficial on the separate advisor
lineage but neutral when replayed on the stronger continuous parent. A follow-up
test of 16 legacy mechanisms produced 13 ties, three losses and no gain. The
losing mechanisms included G&A latest-increment, expense-share and
backlog-current carry.

This shows that a useful rule is not an independently additive module. Its value
depends on which targets the parent already predicts well, which errors have
already been corrected, and whether its evidence definition still matches the
remaining error.

## 5. The separate advisor trajectory: 3.34 to 3.80

The advisor package contains a separate, internally continuous trajectory:

```text
3.34 → 3.36 → 3.40 → 3.42 → 3.44 → 3.52
     → 3.70 → 3.72 → 3.74 → 3.78 → 3.80
```

Its stages are:

| Parent | Child | Mechanism | Attribution strength |
| ---: | ---: | --- | --- |
| 3.34 | 3.36 | archived current-opinion selection | documented archive stage |
| 3.36 | 3.40 | remaining-quarter division forecast | documented archive stage |
| 3.40 | 3.42 | EZCORP loan/inventory direct estimate | frozen comparison |
| 3.42 | 3.44 | LVPAI expense/accrual reconciliation | frozen comparison |
| 3.44 | 3.52 | Advanced Oxygen equal-installment reconciliation | frozen comparison |
| 3.52 | 3.70 | eight-target integration block | exact batch handoff |
| 3.70 | 3.72 | latest-increment cumulative bridge | exact one-target link |
| 3.72 | 3.74 | complete financing-cost components | exact one-target link |
| 3.74 | 3.78 | segment gross-profit seasonal ratio | exact one-target link |
| 3.78 | 3.80 | exact same-business period identity | exact one-target link |

The 3.52-to-3.70 batch changed eight targets and added 4.5 points. The batch is
exactly reproducible, but the marginal contribution of each of its eight
internal changes was not separately frozen. By contrast, every step from 3.70
to 3.80 changes one target and has an individually measured contribution:

- 3.70→3.72: one target, +0.5 point;
- 3.72→3.74: one target, +0.5 point;
- 3.74→3.78: one target, +1.0 point;
- 3.78→3.80: one target, +0.5 point.

This final segment is the strongest mechanism-level attribution in the project.
It demonstrates that the last 2.5 points did not come from broad model
replacement: four local evidence rules produced four measured marginal gains.

### 5.1 Why 3.80 cannot be appended directly to 3.56

The advisor archive names 3.34 as a supplied incumbent. It does not establish a
verified descent from the separate 3.18 candidate. Although many mechanisms can
be replayed on both branches, the candidate portfolios are different.

The honest interpretation is therefore:

- **3.00→3.56** is one verified parent-consistent trajectory;
- **3.34→3.80** is one verified advisor-rooted trajectory;
- **3.80** is the strongest in-sample checkpoint;
- the continuous bridge from the original 3.56 checkpoint to 3.80 remains
  unresolved.

Replacing the 3.56 portfolio with the 3.80 predictions would reproduce a score,
but it would not explain how an autonomous research system learned the missing
six points.

## 6. Fresh closed-loop evidence

To test the loop independently of the historical score ladder, we reset the
research context to the 3.00 parent and ran six complete levels with 16 children
per level. Across 96 children:

- 2 improved the parent;
- 88 tied;
- 6 harmed performance;
- 20 changed at least one prediction;
- 76 made no forecast change;
- the champion advanced from 3.00 to 3.04.

The final champion combined bounded seasonal-revenue carry and additive
seasonal-margin shift. The first two levels before any gain cost $4.5075016;
the two advancing levels cost $8.2750383; two post-gain plateau levels cost
$6.2115168. Total cost was $18.9940567.

This experiment proves that the implemented system can complete the intended
closed loop: generate 16 siblings, execute them independently, freeze all
candidates, score them, retain strict improvements, summarize aggregate memory
and continue. It does not show that the autonomous loop can efficiently recover
the archived 3.80 result. Ninety-six candidates produced only one point of total
improvement, from 75 to 76 points.

The distinction is important for the paper. Historical mechanism replay shows
what the available mechanism library can achieve. The fresh reset experiment
shows what the current autonomous search can rediscover under controlled
information boundaries. These are different research questions.

## 7. Attempts to close the 3.56-to-3.80 gap

After freezing the exact 3.56 parent, we ran four new sixteen-child bridge
levels. None improved the parent.

| Level | Search change | Children changing predictions | Improved | Tied | Harmed | Cost |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 7 | generic evidence-bounded mechanisms | 4 | 0 | 16 | 0 | $1.5579898 |
| 8 | stronger contractual/accounting mechanisms | 3 | 0 | 16 | 0 | $1.5357491 |
| 9 | target-family-specific proposal axes | 1 | 0 | 16 | 0 | $3.1155885 |
| 10 | proposal-time public filing inventory | 0 | 0 | 16 | 0 | $3.2079132 |
| **Total** | **four materially varied levels** | **8** | **0** | **64** | **0** | **$9.4172406** |

Level 10 is particularly diagnostic. Providing filing metadata made all 16
children structurally mappable to real issuer-target scopes. The 22 company
executions covered 44 issuer-child decisions, but all 44 abstained after reading
the filings because their frozen same-entity, same-period or complete-
reconciliation conditions were not satisfied.

This separates routing quality from prediction quality. The harness became
better at sending mechanisms to valid companies and targets, but better routing
did not create forecast information. The bridge failure is therefore not
explained solely by missing file discovery or by an inability to run the loop.

## 8. What the in-sample trajectory teaches us

### 8.1 Gains are sparse and increasingly local

Early search selected three winners from 17 portfolio-level variants. The fresh
closed-loop run selected two winners from 96 children. Near the best historical
checkpoint, four one-target edits supplied the final 2.5 points. The evidence
suggests that as the parent improves, useful residual corrections become rarer
and more target specific.

### 8.2 Financial structure matters more than generic confidence

The reliable gains use period identities, component sums, contractual schedules
or stable within-business ratios. Broad blending, generic confidence adjustment
and indiscriminate evidence expansion frequently tie or hurt. A plausible next
forecast is insufficient; the mechanism must explain why a specific disclosed
quantity corresponds to the exact requested target.

### 8.3 Abstention controls regression but reduces search recall

Strict evidence gates prevented the four bridge levels from damaging the 3.56
parent. They also caused many no-op children. This is a useful safety property,
but it creates a precision-recall trade-off: narrow rules are reliable when they
fire, yet may miss opportunities that require noisier or more indirect evidence.

### 8.4 Memory changes behavior, but its causal accuracy benefit is unproven

Later levels avoid mechanism families that previously harmed performance or
required unavailable evidence. This demonstrates behavioral adaptation. It does
not establish that memory improves accuracy, because no matched no-memory run
has held parent, model, budget and randomization fixed. Memory is therefore a
working component and a paper hypothesis, not yet a demonstrated causal
contribution.

### 8.5 Width sixteen is operationally validated, not scientifically optimal

The system repeatedly generates and evaluates 16 siblings, and strict selection
protects the parent. But only one positive child appeared at each advancing
level in the fresh loop. Without a cost-matched width 1/3/16 comparison, the
results do not show that 16 children are more efficient than a narrower search.
Likewise, retaining up to three mechanism-diverse challengers has not yet been
shown superior to retaining only the champion.

## 9. Reward adaptation and the limits of the 3.80 result

The development panel has been scored repeatedly. Even when each child is frozen
before its score is revealed, the research program learns which mechanism
families work on this panel. That is legitimate in-sample model development, but
it is also adaptation to the development distribution.

The controls reduce direct reward hacking:

- proposal models do not see per-target rewards;
- public filings are cutoff bounded;
- siblings are isolated;
- complete candidates are frozen before scoring;
- parent retention requires a strict gain;
- heldout data remains closed;
- negative results and costs remain in the trajectory.

These controls do not transform the reused panel into unseen data. The 3.80
score should therefore be described as the best in-sample Discovery checkpoint,
not as expected performance on new companies.

The appropriate generalization test is a one-time evaluation after the method,
memory policy, search width, stopping rule and candidate have all been frozen.
Repeatedly opening that evaluation would convert it into another development
set.

## 10. Supported and unsupported claims

### Supported by current evidence

1. The strongest plain-model baseline on the fixed panel is approximately 3.00.
2. Historical in-sample development reaches 3.80, or 95/125 points.
3. A single parent-consistent trajectory from the 3.00 lineage reaches 3.56.
4. The separate advisor lineage is internally continuous from 3.34 to 3.80.
5. The last 2.5 points of the advisor trajectory are attributable to four exact
   one-target mechanisms.
6. A six-level autonomous run completes the intended 16-child closed loop and
   advances a fresh 3.00 parent to 3.04.
7. Strict parent retention prevents regression across many neutral and harmful
   candidates.
8. Four fresh bridge levels establish a local plateau for the tested recipes at
   3.56.

### Not supported by current evidence

1. One autonomous, parent-consistent rediscovery from 3.00 to 3.80.
2. Unseen-company or out-of-time generalization at 3.80.
3. A causal accuracy benefit from memory, RAG, width sixteen or top-three
   retention.
4. Statistical superiority across repeated model draws.
5. Individual attribution for each target inside the 3.52-to-3.70 eight-target
   integration batch.
6. Global optimality of either 3.56 or 3.80.

## 11. Recommended paper framing

The strongest defensible paper claim is not that an autonomous agent inevitably
climbs from 3.00 to 3.80. The evidence supports a more interesting and testable
claim:

> An auditable self-evolution protocol can preserve a strong forecasting parent,
> discover sparse mechanism-level improvements from public filings, reproduce
> complete candidate trajectories, and expose where further search reaches a
> local evidence-limited plateau.

The 3.80 checkpoint shows the attainable in-sample performance of the combined
mechanism family. The 3.00-to-3.56 trajectory provides the strongest continuous
reconstruction from the baseline. The 3.00-to-3.04 fresh reset experiment
measures current autonomous rediscovery. The failed 64-child bridge documents
the remaining research gap rather than hiding it.

For a NeurIPS-style empirical claim, the next required experiments are:

1. matched memory versus no-memory runs;
2. cost-matched width 1/3/16 runs;
3. champion-only versus top-three retention;
4. multiple independent model draws for variance estimates;
5. a frozen, one-time unseen-company or later-time evaluation.

## 12. Conclusion

The in-sample program improves from a 3.00 plain-model baseline to a historical
best of 3.80, adding 20 evaluation points. This improvement cannot be reduced to
foundation-model substitution. It is associated with candidate selection,
public-filing research and a sequence of increasingly local financial
mechanisms.

The provenance boundary is equally important. The exact baseline lineage reaches
3.56; the advisor-rooted lineage reaches 3.80. The current autonomous loop can
run end to end and has produced fresh gains, but it has not autonomously
rediscovered the full historical optimum. Four bridge levels and 64 additional
children failed to close the remaining six-point gap.

Accordingly, the current result is best understood as a complete in-sample
evidence map: it shows what performance was achieved, which mechanisms plausibly
produced it, which links are causally strong, which links are imported or
batched, and where the autonomous research system still falls short. That
honest separation is a stronger basis for a scientific paper than a single
unqualified 3.00-to-3.80 arrow.

## Evidence index

- `analysis/named-model-baseline-audit.json`: matched plain-model baselines.
- `analysis/baseline-trajectory-audit.json`: early 17-round search.
- `evidence/074-full-continuous-300-to-356.json`: exact continuous reconstruction.
- `evidence/075-fresh-execution-replication-356.json`: deterministic reproduction.
- `evidence/073-linked-advisor-local-trajectory.json`: verified 3.34-to-3.80 lineage.
- `evidence/079-point-in-time-closed-loop-analysis.json`: fresh six-level loop.
- `evidence/081`, `082`, `083` and `085`: four failed 3.56 bridge levels.
