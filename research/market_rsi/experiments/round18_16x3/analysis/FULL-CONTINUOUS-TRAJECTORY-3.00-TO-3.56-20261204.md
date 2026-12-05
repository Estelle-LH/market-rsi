# Full continuous trajectory experiment: 3.00 to 3.56

## Conclusion

We reran the complete archived advisor mechanism pipeline and our later audited
mechanisms on the exact early 3.18 candidate. Combined with the historically
adopted 3.00→3.18 path, the strongest verified continuous trajectory is now:

```text
Historical adopted path
3.00 → 3.12 → 3.14 → 3.18

Recomputed on the exact same 3.18 parent
3.18 → 3.24  archived current-opinion stage
     → 3.28  remaining-quarter division forecast
     → 3.30  EZCORP loan/inventory direct estimate
     → 3.32  LVPAI expense/accrual reconciliation
     → 3.40  Advanced Oxygen equal-installment reconciliation
     → 3.48  eight-target integration block
     → 3.50  latest-increment cumulative bridge
     → 3.50  complete financing components (neutral)
     → 3.54  segment gross-profit seasonal ratio
     → 3.56  same-business latest-period cumulative bridge
```

This is a real improvement over the previous continuous checkpoint of 3.46,
but it does not reach the separate historical 3.80 portfolio. The remaining
continuous gap is **0.24 mean points, or 6 prediction points**.

## What changed relative to the earlier 3.46 reconstruction

The earlier reconstruction transferred the advisor package's final four-target
root adjustment and later mechanisms. It did not execute every nested stage in
the advisor archive.

This experiment executed the complete packaged sequence:

1. archived current-opinion selection;
2. remaining-quarter division forecasts;
3. EZCORP direct estimates;
4. LVPAI reconciliation;
5. Advanced Oxygen equal-installment reconciliation;
6. the later eight-target integration block;
7. the four audited one-target mechanisms.

The Advanced Oxygen stage was especially important on this parent: it increased
the portfolio from 83 to 85 points, or 3.32 to 3.40. The integration block then
added another 2 points, reaching 3.48.

## Follow-up 16-child search

After freezing the 3.56 candidate, we reran the sixteen predeclared legacy
mechanism families under a new exact parent hash:

- 13 children tied 3.56;
- 3 children scored 3.54;
- 0 children improved;
- 3.56 remained the champion.

The losing mechanisms were again G&A latest-increment, expense-share and
backlog-current carry. This repeated result strengthens the conclusion that
these legacy adjustments are not additive on a stronger parent.

## What this proves—and what it does not

The experiment proves that the documented mechanisms can be composed from the
actual early candidate to 3.56 without adopting the advisor's supplied 3.34
portfolio or importing the historical 3.80 answers.

It does not prove an autonomous 3.00→3.80 trajectory. The historical 3.80
checkpoint remains a different portfolio, reached from the advisor's supplied
3.34 lineage. Replacing the remaining forecasts with that checkpoint would hide
the research gap rather than solve it.

All measurements use the repeatedly evaluated 25-company Discovery panel. No
heldout data was opened, no provider was called and no new cost was incurred.

## Reproduce

```bash
PYTHONPATH=tools python3.14 tools/earnings_full_continuous_trajectory.py \
  --baseline-source /path/to/TRAIN25-BASELINE-COMPLETE.json \
  --round17-source /path/to/TRAIN25-CLEAN-ROUND17-FINAL-COMPARISON.json \
  --historical-audit research/market_rsi/experiments/round18_16x3/analysis/baseline-trajectory-audit.json \
  --advisor-package /path/to/Round17-Coauthor-Harness-3.52 \
  --scorer-package /path/to/Round17-Coauthor-Harness-3.30 \
  --bundle /path/to/private-v3.1 \
  --chain /path/to/round18-advisor352-candidate-chain-20261202.json \
  --artifact-root /path/to/artifacts \
  --continuous-output /new/path/candidate.json \
  --output /new/path/receipt.json
```

