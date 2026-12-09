# Continuous bridge plan: 3.56 toward 3.80

## What is already continuous

The exact parent-consistent path currently ends at **3.56**:

`3.00 → 3.12 → 3.14 → 3.18 → 3.24 → 3.28 → 3.30 → 3.32 → 3.40 → 3.48 → 3.50 → 3.50 → 3.54 → 3.56`.

Every transition in that path was recomputed on its immediately preceding
candidate. The frozen 3.56 candidate has SHA-256
`1ead8774e3a997beef3789fb13e3bac541759444789946b79bd3645bf7ac1aca`.

The historical 3.80 portfolio remains useful evidence that better forecasts
exist, but it is not the child of this 3.56 candidate. Copying its target values
would close the numerical gap while destroying the scientific claim.

## The missing bridge

The remaining difference is **6.0 / 125 points**, or **0.24 mean score**. A
first level of sixteen exact legacy transfers produced thirteen ties, three
losses and no gain. That result rules out repeating those exact recipes; it does
not rule out new mechanism families.

## Frozen next experiment

The next experiment starts from exactly one parent: the bound 3.56 candidate.
The proposal model receives:

- all 125 parent predictions;
- the original cutoff-bounded public question documents;
- aggregate memory that sixteen prior recipes produced zero gains, three losses
  and thirteen ties;
- the names and outcome classes of those recipe families so it does not repeat
  them.

It does **not** receive the parent score, target rewards, the historical 3.80
target values, QA answers, heldout data, or later trajectory artifacts.

The model proposes sixteen new mechanisms in four batches. Each mechanism must
name its issuer and target scope, specify a deterministic evidence gate and
update rule, and abstain when the necessary public evidence cannot be verified.
All sixteen complete candidate portfolios are frozen before the Discovery
scorer is opened. Only a strict improvement may replace the parent; at most
three mechanism-diverse positive children may survive.

## Interpretation

- A positive child is a **Discovery improvement**, not a generalization result.
- A completed run with no gain is useful negative research evidence and leaves
  3.56 unchanged.
- Engineering fixes, successful API calls and generated ideas do not count as
  score improvement.
- Reaching 3.80 is an experimental objective, not a guaranteed outcome.

## Paper use

The paper will show two lines separately:

1. the historical evidence ladder, including external advisor checkpoints;
2. the exact same-parent continuous chain, currently ending at 3.56 and extended
   only by preregistered bridge levels such as this one.

The lines may be compared, but they will not be spliced into a fictitious
single autonomous trajectory.
