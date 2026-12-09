# Auditable Self-Evolution for Filing-Based Financial Forecasting

## Abstract

We study whether a language-model research system can iteratively improve a
fixed portfolio of company forecasts while preserving an auditable record of
what changed, why it changed and which evidence justified promotion. On a
reused Discovery panel of 25 companies and 125 targets, the baseline scores
3.00. Historical search produced an early lineage of 3.00→3.12→3.14→3.18.
Recomputing the full archived mechanism pipeline on that exact 3.18 parent
extends one parent-consistent lineage to 3.56. A separate advisor-supplied 3.34
lineage reaches 3.80 through staged filing research and four final one-target
mechanisms. The two lineages do not share a verified parent–child handoff, so we
do not present them as one autonomous 3.00→3.80 run. Two new preregistered
sixteen-child bridge levels from 3.56 evaluate 32 candidates but find no strict
gain. A target-family level and a filing-inventory-aware level also fail to
advance, establishing a broader four-level local plateau. The evidence supports
a narrower claim: bounded, mechanism-level updates can produce reproducible
Discovery gains, while autonomous rediscovery of the full 3.80 trajectory,
causal memory benefit and unseen-company generalization remain open.

## 1. Research question

The central question is not whether repeated access to a development reward can
eventually find a high score. It is whether an agent can run a closed scientific
loop:

1. freeze one parent;
2. use public, cutoff-bounded evidence and non-answer memory to propose diverse
   mechanisms;
3. freeze every candidate before reward access;
4. promote only strict improvements;
5. preserve negative evidence so the next level changes its behavior;
6. stop when the current recipe reaches an evidence-backed plateau.

We test three hypotheses. First, bounded tree search can discover sparse useful
updates. Second, memory can alter later search behavior without storing target
answers. Third, local accounting and period-reconciliation mechanisms are safer
than broad answer replacement.

## 2. Experimental setting

The Discovery panel contains 25 companies with five targets each. A company can
earn at most five points; the reported mean is total points divided by 25.
Thus 3.00 corresponds to 75/125 points and 3.80 to 95/125. The panel has been
used repeatedly for development. All scores in this paper are therefore
Discovery results, not estimates of unseen-company performance. The heldout
evaluation remains sealed.

Each search level can propose sixteen children. Children must specify a
mechanism family, issuer and target scope, public evidence gate, deterministic
forecast update, and abstention condition. Siblings are executed independently.
All full candidates are written before scoring. The parent survives ties; at
most three mechanism-diverse strict improvements may be retained, with one
prediction champion.

We separate three evidence classes:

- **parent-consistent:** the child is recomputed on the exact preceding parent;
- **imported root:** the candidate is externally supplied and verified, but its
  descent from our previous parent is not established;
- **historical replay:** hashes and stored predictions reproduce a recorded
  score without claiming a new model discovery.

## 3. Complete evidence map from 3.00 to 3.80

### 3.1 Exact same-parent lineage: 3.00 to 3.56

| Parent | Child | Change | Evidence |
| ---: | ---: | --- | --- |
| 3.00 | 3.12 | early full-candidate search, Round 1 | historical adopted candidate |
| 3.12 | 3.14 | early full-candidate search, Round 4 | historical adopted candidate |
| 3.14 | 3.18 | early full-candidate search, Round 17 | historical adopted candidate |
| 3.18 | 3.24 | archived current-opinion stage | recomputed on exact parent |
| 3.24 | 3.28 | remaining-quarter division forecast | recomputed |
| 3.28 | 3.30 | EZCORP loan/inventory direct estimate | recomputed |
| 3.30 | 3.32 | LVPAI expense/accrual reconciliation | recomputed |
| 3.32 | 3.40 | Advanced Oxygen equal-installment reconciliation | recomputed |
| 3.40 | 3.48 | eight-target integration block | recomputed batch |
| 3.48 | 3.50 | latest-increment cumulative bridge | one-target marginal gain |
| 3.50 | 3.50 | complete financing components | neutral, preserved in history |
| 3.50 | 3.54 | segment gross-profit seasonal ratio | one-target marginal gain |
| 3.54 | 3.56 | same-business latest-period cumulative bridge | one-target marginal gain |

This path is fully parent-consistent. It contains both successful and neutral
steps and ends at 89/125 points. The remaining distance to 3.80 is 6 points.

### 3.2 Separate advisor lineage: 3.34 to 3.80

| Parent | Child | Change | Evidence |
| ---: | ---: | --- | --- |
| 3.34 | 3.36 | archived current-opinion selection | imported archive stage |
| 3.36 | 3.40 | remaining-quarter division forecast | imported archive stage |
| 3.40 | 3.42 | EZCORP direct estimate | verified frozen comparison |
| 3.42 | 3.44 | LVPAI reconciliation | verified frozen comparison |
| 3.44 | 3.52 | Advanced Oxygen reconciliation | verified frozen comparison |
| 3.52 | 3.70 | eight-target integration | exact batch handoff |
| 3.70 | 3.72 | latest-increment bridge | exact one-target gain |
| 3.72 | 3.74 | financing-component reconciliation | exact one-target gain |
| 3.74 | 3.78 | seasonal segment gross-profit ratio | exact one-target gain |
| 3.78 | 3.80 | same-business latest-period bridge | exact one-target gain |

The origin of the supplied 3.34 parent is not linked to our 3.18 candidate.
Consequently, this is a complete 3.34→3.80 Discovery lineage, not the missing
continuation of the 3.00 lineage.

### 3.3 New bridge attempts from 3.56

We preregistered four fresh levels from the exact 3.56 parent. Proposal models
saw the parent predictions, public question documents and aggregate memory, but
not the parent score, per-target rewards, historical 3.80 values or heldout.

| Level | Children | Changed forecasts | Improved | Tied | Harmed | Cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 7 | 16 | 4 | 0 | 16 | 0 | $1.5579898 |
| 8 | 16 | 3 | 0 | 16 | 0 | $1.5357491 |
| 9, target-family axes | 16 | 1 | 0 | 16 | 0 | $3.1155885 |
| 10, public filing inventory | 16 | 0 | 0 | 16 | 0 | $3.2079132 |
| **Total** | **64** | **8** | **0** | **64** | **0** | **$9.4172406** |

The first level learned to avoid three previously harmful legacy transfers. The
second level attempted stronger contractual, financing, margin and accounting
bridges. Level 9 then organized proposals by target family, but only one child
completed its evidence gate and its edit was neutral. Level 10 exposed bounded
public filing metadata before proposal generation. All sixteen children mapped
to real issuer-target scopes, but all 44 issuer-child decisions abstained after
reading the actual public evidence. None of the four levels crossed a scoring
threshold. This is a reproducible local plateau for these search recipes, not
evidence that 3.56 is globally optimal.

## 4. What worked

The clearest improvements share four properties. They are local rather than
portfolio-wide; they bind one accounting or period relationship before seeing
the reward; they require exact entity, unit and horizon agreement; and they
abstain when the evidence gate cannot be completed. The final 3.70→3.80 segment
is especially interpretable because each step changes one declared target and
has its own marginal score.

Tree search also succeeds sparsely. In the early 17-candidate run, only three
candidates became champions. In a separate 3.30-root tree, 32 children produced
one 0.02 gain. In the clean six-level point-in-time pilot, 96 children produced
two 0.02 gains. These observations support exploration breadth as an
opportunity generator, but not yet as a cost-efficient or causally superior
policy.

## 5. What did not work

Broad forecast replacement often damages a strong parent. Heavy evidence gates
produce many abstentions. Conservative micro-adjustments can change values
without crossing the scoring intervals. Mechanism families that worked on a
weaker parent often become neutral or harmful after composition. Finally,
engineering success—reliable resumption, complete logging, valid JSON, lower
failure rates—is necessary but is not prediction improvement.

The failed 3.56 bridge is scientifically important because it exposes the
difference between retrieving plausible evidence and producing a discriminant
forecast change. Future search must target that distinction rather than merely
increase retrieval or proposal volume.

## 6. Memory, RAG and reward hacking

Memory stores aggregate outcomes and mechanism lessons, not correct target
values. RAG supplies cutoff-bounded public filings needed to execute a frozen
mechanism; it is evidence acquisition, not a direct answer store. A scorer is
opened only after candidate freeze. These controls reduce direct reward
hacking, but they do not eliminate development-panel adaptation: every accepted
mechanism was selected using the same panel.

The current evidence shows that memory changes behavior—for example, later
levels avoid high-burden or harmful recipes—but does not identify a causal
accuracy benefit. A matched memory/no-memory experiment with identical parent,
generator, budget and randomization is still required.

## 7. Claims and limitations

Supported claims are: the harness completes a multilevel sixteen-child loop;
strict parent retention prevents regression; mechanism-level filing research
can produce reproducible Discovery gains; negative results alter subsequent
search; and the tested 3.56 bridge recipes reach a four-level, 64-child local
plateau. Proposal-time filing metadata improves scope mapping but does not by
itself improve evidence sufficiency or prediction accuracy.

Unsupported claims are: one autonomous 3.00→3.80 discovery run; causal
superiority of memory, RAG, width sixteen or top-three retention; global
optimality; and unseen-company generalization.

## 8. Next experiments

The next phase should not repeat Levels 7–10. Target-family proposal generation
and proposal-time filing inventories are now measured negative results. The
remaining paper-critical experiments are matched comparisons: memory versus no
memory; width 1/3/16 at equal provider cost; and one-champion versus top-three
retention. Each condition needs multiple independent runs, paired target-level
differences, confidence intervals, complete cost disclosure and a separate
development slice. Only after methods and thresholds are frozen should the
heldout panel be opened once.

## 9. Conclusion

The project has a complete auditable **evidence map** from a 3.00 baseline to a
historical 3.80 Discovery champion, but not yet one autonomous parent-consistent
chain across the entire interval. The exact chain now reaches 3.56. The separate
advisor lineage reaches 3.80. Four honest bridge levels and 64 fresh children
did not close the gap. This negative result sharpens the paper: the contribution
is an auditable
self-evolution protocol and a mechanism-level account of when forecast updates
work, not a claim that repeated reward access inevitably rediscovers the best
development score.
