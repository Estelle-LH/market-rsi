# Linked Discovery trajectory: 3.34 to 3.80

## Result

The advisor's nested archive and our later candidate chain form one verified
Discovery trajectory:

```text
Supplied incumbent
3.34
  → 3.36  archived current-opinion selection
  → 3.40  remaining-quarter division forecast
  → 3.42  EZCORP loan/inventory direct estimate
  → 3.44  LVPAI expense/accrual reconciliation
  → 3.52  Advanced Oxygen equal-installment reconciliation
  → 3.70  eight-target integration block
  → 3.72  latest-increment cumulative bridge
  → 3.74  complete cash-financing cost components
  → 3.78  segment gross-profit seasonal ratio
  → 3.80  same-business latest-period cumulative bridge
```

The earlier 3.00→3.18 lineage is **not** inserted before 3.34. The advisor
archive calls 3.34 a supplied incumbent but does not establish that it descended
from our 3.18 candidate. That origin remains unresolved.

## Verified connections

| Parent | Child | Mechanism | Link status |
|---:|---:|---|---|
| 3.34 | 3.36 | Archived current-opinion selection | Documented by the nested archive |
| 3.36 | 3.40 | Remaining-quarter division forecast | Documented by the nested archive |
| 3.40 | 3.42 | EZCORP loan/inventory direct estimate | Frozen score receipt verified |
| 3.42 | 3.44 | LVPAI expense/accrual reconciliation | Frozen score receipt verified |
| 3.44 | 3.52 | Advanced Oxygen equal-installment reconciliation | Frozen score receipt verified |
| 3.52 | 3.70 | Eight-target integration block | Exact candidate handoff; batch attribution only |
| 3.70 | 3.72 | Latest-increment cumulative bridge | Exact one-target parent-child link |
| 3.72 | 3.74 | Complete cash-financing cost components | Exact one-target parent-child link |
| 3.74 | 3.78 | Segment gross-profit seasonal ratio | Exact one-target parent-child link |
| 3.78 | 3.80 | Same-business latest-period cumulative bridge | Exact one-target parent-child link |

## Attribution boundary

The chain is continuous at the candidate level, but its scientific attribution
is not uniform:

- **3.34→3.40:** documented archived model stages;
- **3.40→3.52:** frozen company-specific comparisons with score receipts;
- **3.52→3.70:** one eight-target integration batch, so the batch gain is real
  but the contribution of each internal target is not separately identified;
- **3.70→3.80:** four exact one-target mechanisms with separately measured
  marginal gains.

Several advisor arms were selected after evaluation on the same development
panel. The complete chain is therefore a Discovery trajectory, not an untouched
confirmation result.

## Reproduction check

Run the linker against the local advisor package, candidate-chain manifest and
artifact root:

```bash
PYTHONPATH=tools python3.14 tools/earnings_linked_334_to_380.py \
  --package /path/to/Round17-Coauthor-Harness-3.52 \
  --chain /path/to/round18-advisor352-candidate-chain-20261202.json \
  --artifact-root /path/to/artifacts
```

The verifier checks the archived score receipts, content hashes, exact
eight-target 3.52→3.70 handoff and all four later one-target links. It does not
open heldout data or call a provider.

