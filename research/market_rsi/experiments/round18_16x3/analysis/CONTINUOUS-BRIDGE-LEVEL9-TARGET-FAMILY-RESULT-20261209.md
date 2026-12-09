# Continuous bridge Level 9 target-family result

Level 9 changed the proposal axes from generic mechanism classes to amount,
percentage, per-share and cash-flow/financing target families. It still produced
no strict gain:

`3.56 → 3.56`.

Sixteen score-blind children were frozen before evaluation. Their scopes covered
23 companies and 43 issuer–child decisions. Only one child completed its public
evidence gate and changed one forecast; that edit was score-neutral. The other
15 children abstained because the required public evidence was unavailable or
insufficient under the frozen rule. No child improved or harmed the parent.

Generation cost **$0.4572375** and execution cost **$2.6583510**, for a total of
**$3.1155885** across 188 provider calls. Heldout remained sealed.

This rules out target-family labels alone as the missing bridge. It also exposes
a more specific design defect: the proposal model saw the public questions but
not a bounded inventory of which cutoff-eligible public filings existed for each
issuer. It therefore proposed many mechanisms that were financially plausible
but not executable on the available evidence.

The next discriminating experiment adds only public filing-availability metadata
(form counts and recent financial-report filenames, never contents, answers or
scores) at proposal time. If that evidence-aware level also fails to increase
effective edits or score, the immediate same-panel bridge should stop rather than
continue prompt variants.
