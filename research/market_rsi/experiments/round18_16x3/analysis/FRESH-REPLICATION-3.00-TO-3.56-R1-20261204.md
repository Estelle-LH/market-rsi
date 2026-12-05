# Fresh execution replication R1: 3.00 to 3.56

## Outcome

A new isolated execution reproduced the complete frozen trajectory exactly:

```text
3.00 → 3.12 → 3.14 → 3.18
     → 3.24 → 3.28 → 3.30 → 3.32 → 3.40
     → 3.48 → 3.50 → 3.50 → 3.54 → 3.56
```

The output candidate and complete receipt are byte-identical to the first full
continuous run:

- candidate SHA-256: `1ead8774e3a997beef3789fb13e3bac541759444789946b79bd3645bf7ac1aca`;
- receipt SHA-256: `af354932ea0916b9522c7d7f7cb420dd5743635c773066ae77bf4e4c5787242e`;
- final score: **89/125 = 3.56**.

## Freshness controls

Before execution, the plan fixed the source commit, all input hashes, stage
order, expected intermediate path and final hash. The run then used:

- a new output directory;
- a new isolated temporary workspace;
- no previous candidate as an input;
- no provider calls;
- no heldout access;
- no post-run mechanism or threshold change.

## Honest claim boundary

This is a fresh **execution** but not a fresh statistical sample. It reuses:

- the archived model responses;
- the same 25 companies and 125 questions;
- the same Discovery scorer;
- the same frozen financial mechanisms.

Therefore the result supports deterministic reproducibility of the harness and
trajectory. It does not provide a second independent prediction improvement,
new-draw robustness, unseen-company generalization or confirmation of 3.56.

The next stronger experiment would require a separately preregistered fresh
model draw or a genuinely new company/question panel. Those should not be
described as equivalent to this deterministic replication.

