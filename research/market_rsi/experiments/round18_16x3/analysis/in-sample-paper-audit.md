# Round 18 in-sample paper audit

> Scope: reused 25-company / 125-target Discovery panel. The sealed evaluation was not opened.

## Headline results

| Result | Value | Claim boundary |
|---|---:|---|
| Advisor reproduced start | 3.52 (88.0 points) | Discovery only |
| Final Discovery champion | 3.80 (95.0 points) | Discovery only |
| Strict branch | 3.72 (93.0 points) | Same reused panel |
| Total observed gain | +0.28 / +7.0 points | Not all mechanism-attributed |
| Exactly attributed segment | +0.10 / +2.5 points | Four accepted mechanisms |

## In-sample search diagnostics

- Complete 16-child levels: **14**.
- Child evaluations: **224**.
- Levels that beat their parent: **1**; levels that did not: **13**.
- Top-3 retained branch slots: **42**. This preserves diversity but does not establish an accuracy gain.

### Search-width diagnostic (ordered prefix, not a randomized ablation)

| Prefix children observed | 1 | 2 | 4 | 8 | 16 |
|---|---:|---:|---:|---:|---:|
| No prior memory | 3.28 | 3.30 | 3.30 | 3.30 | 3.30 |
| Memory-guided redesign | 3.32 | 3.32 | 3.32 | 3.32 | 3.32 |

The winning Level-2 mechanism appeared in child 1. Therefore this run does not show that width 16 caused the gain.

### Memory pilot

No-prior-memory best: **3.30**; memory-guided redesign best: **3.32**. The difference is suggestive, but not causal, because the candidate family also changed.

## Accepted mechanisms in the exactly attributed segment

| Mechanism | Prediction points | Strict points |
|---|---:|---:|
| `latest_increment_cumulative_bridge` | +0.5 | +0.5 |
| `complete_cash_financing_cost_components` | +0.5 | +0.5 |
| `segment_gross_profit_seasonal_ratio` | +1.0 | +1.0 |
| `same_business_latest_period_cumulative_bridge` | +0.5 | +0.5 |

The four effects sum exactly to **+2.5 points** in Prediction and Strict.

## Cost and stopping evidence after 3.80

Logged model spend after the 3.80 research phase began: **$17.3130025**; Discovery advances: **0**.
The later evidence-gating, proof, bridge, consensus, and walk-forward experiments produced ties or losses. This is evidence for a stopping rule, not a prediction gain.

## Claim boundary

This audit supports a Discovery result and exact local attribution for the last +2.5 points. It does not support unseen-company generalization, a causal memory effect, a causal width effect, or a benefit from retaining top-3. Those require prospective matched experiments and one final unopened evaluation.
