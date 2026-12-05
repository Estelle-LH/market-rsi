# Continuous 3.46 Level-1 mechanism-transfer report

## Result

The frozen continuous-composition parent remained the Discovery champion at
**3.46 (86.5/125 points)**. Sixteen predeclared, distinct financial mechanisms
were transferred one target at a time from independently frozen advisor
artifacts:

- 13 children tied the 3.46 parent;
- 3 children scored 3.44 (86.0/125 points);
- 0 children improved the parent;
- the parent was retained unchanged.

This is a negative Discovery result, not a prediction improvement. The final
unseen evaluation remained sealed. There were no provider calls and no model
cost.

## Question

After frozen mechanisms composed continuously from 3.18 to 3.46, could other
previously named local mechanisms transfer to that stronger parent and explain
more of the gap to the separate 3.80 checkpoint?

## Design

The exact 3.46 candidate was frozen before scoring. The level then created 16
children. Each child:

1. used one named mechanism family;
2. changed exactly one company-target prediction;
3. obtained that changed value from an exact frozen source candidate;
4. was scored on the same 25-company, 125-target Discovery panel;
5. could advance only by strictly exceeding 3.46.

The experiment did not import the 3.80 portfolio, inspect the heldout set, or
search neighboring numeric values against reward.

## Score distribution

| Mean | Points | Children |
|---:|---:|---:|
| 3.46 | 86.5 | 13 |
| 3.44 | 86.0 | 3 |

The three losses were:

| Mechanism | Company | Target | Result |
|---|---|---|---:|
| `ga_latest_increment` | `CIK0000352991` | `T004` | 3.44 |
| `expense_share` | `CIK0000946581` | `T004` | 3.44 |
| `backlog_current_carry` | `CIK0000080420` | `T004` | 3.44 |

The temporary top-three slots were filled deterministically by the earliest
score-tied children (`terminal_exit`, `ocf_latest_increment`, `ocf_bridge`).
They are diagnostic challengers, not promoted prediction branches, because none
strictly beat the parent.

## Interpretation

The result rejects a simple additive-transfer hypothesis. A mechanism that was
financially plausible or useful relative to an older anchor is not necessarily
useful after the parent portfolio has changed. Most transferred values fell
inside the scorer's existing correctness tier; three crossed a tier in the
wrong direction.

This also means that combining the 13 disjoint score-neutral edits cannot be
claimed as new evidence of improvement. The next level should generate genuinely
new, evidence-backed mechanisms for unresolved targets, with values fixed before
scoring. It should not repeatedly tune numeric values on this panel or copy the
3.80 checkpoint.

## Claim boundary

This experiment supports a parent-dependence and non-additivity finding on the
reused Discovery panel. It does not establish unseen-company generalization,
memory causality, a width-16 benefit, or any improvement beyond 3.46.

