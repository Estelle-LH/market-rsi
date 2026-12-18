# Continuous trajectory checkpoint: 3.00 → 3.64

## Result

The longest verified single-parent lineage now reaches **91/125 points = 3.64/5** on the reused 25-company development panel. This extends the previously verified 3.00→3.56 lineage without importing advisor prediction values and without opening heldout data.

The newly executed segment is:

> **3.56 → 3.58 → 3.60 → 3.64**

Every arrow is a real parent-child transition. At each level, 16 mechanisms were written and frozen before the scorer was opened. Only a child that equaled or improved its exact parent could survive.

## What happened at each level

| level | what we tried | outcome | lesson |
| ---: | --- | --- | --- |
| 11 | Exact accounting identities for residual targets | 16/16 made no change; retained 3.56 | A target-period identity is not a forecast when the target quarter has not been reported. |
| 12 | Historical point-in-time forecasting rules | LifeVantage regional YoY forecast reached 3.58 | Turn identities into forecasts using only information available at the cutoff. |
| 13 | Sparse-history fallbacks | Flexsteel two-observation margin mean reached 3.60 | Missing an intervening quarter need not force abstention if the fallback is explicit and bounded. |
| 14 | Combination of independently evaluated mechanisms | Cavco completion + Clorox sparse margin reached 3.64 | Independently positive local mechanisms can compose, but the combined candidate must be rescored rather than assumed additive. |

## Exact closed-loop logic

1. Start from one frozen parent candidate.
2. Propose exactly 16 child mechanisms without scorer access.
3. Freeze child text, target scope, public evidence requirements, and update rules.
4. Execute each child against point-in-time public filings.
5. Freeze the resulting 25-company candidates.
6. Score all candidates on the same development panel.
7. Promote only a top child that does not reduce the parent score.
8. Use the public success/failure pattern to design the next level.

Level 11 is important: it demonstrates that the loop retains and learns from a complete negative level. The redesign from accounting identities to forecasting rules caused the subsequent progress; the score did not improve merely because another batch was sampled.

## Cost and privacy

The four new levels cost **$4.2047016** in total under the existing $5/90-minute cap. Heldout data remained sealed throughout. The scorer was used only after each level's 16 children were frozen. The public evidence file records aggregate scores, costs, mechanisms, candidate hashes, and result hashes; private per-target predictions, scorer inputs, credentials, ledgers, and raw model content remain local.

## What this does and does not prove

This is direct evidence that the closed loop can recover from a bad mechanism class, promote local improvements, and combine independently useful mechanisms on its development panel. It is **not** yet evidence of unseen-company generalization, and it does not turn the separate advisor 3.80 portfolio into a child of this lineage. The honest current boundary is one autonomous trajectory to 3.64 and one separate advisor lineage to 3.80.
