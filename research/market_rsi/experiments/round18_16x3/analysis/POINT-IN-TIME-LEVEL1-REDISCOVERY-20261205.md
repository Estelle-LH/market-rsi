# Point-in-time Level 1 rediscovery

## Result

Starting from the reward-free 3.00 parent and empty research memory, a fresh
`gpt-6.1-sol` generation produced sixteen mechanisms.  All sixteen candidates
were then executed against cutoff-bounded public filings, frozen, and scored
together on the reused 25-company / 125-target development panel.

- parent: **75.0 / 125 = 3.00**;
- best child: **75.0 / 125 = 3.00** (no changed predictions);
- only non-no-op child: `pit-l1-child-08`, **74.5 / 125 = 2.98**;
- selected children: **none**;
- prediction champion: the unchanged point-in-time parent;
- heldout evaluation opened: **no**.

This level did not rediscover a prediction gain.  The result is negative
research evidence, not an execution failure and not a claim that the later
3.80 trajectory cannot be reproduced with better mechanisms.

## Exact sequence

1. A context-isolated reset materialized the old Source, 125 parent
   predictions without rewards, and empty memory.
2. Generation R1 used one 8,000-output-token request.  All output was reasoning;
   the response ended incomplete and cost `$0.1358100`.
3. Generation R2 restored the original 25,000-output-token ceiling.  The JSON
   answer was truncated after the reasoning trace and cost `$0.2522396`.
4. Generation R3 split one 16-child level into four score-blind batches of four.
   All four completed, producing sixteen distinct frozen mechanisms for
   `$0.9843175`.
5. Execution R1 failed locally before any request because its per-company
   receipt directory was not created.  The failure is preserved and cost `$0`.
6. Execution R2 researched the 13 affected issuers once each.  It completed 52
   model turns for `$0.9206405`.  The 28 issuer-by-child decisions were kept
   independent.  All candidates were frozen before the scorer was imported.
7. Twenty-seven issuer-by-child decisions abstained under their own frozen
   gates.  One applied: exact-quarter Take-Two Net Bookings guidance clamped
   `T005` from `1685` to `1600`.  That one change lost half a point.

Total fresh provider cost, including the two preserved generation failures,
was **`$2.2930076`**.

## What was learned

The first fresh search over-optimized for accounting rigor and
under-optimized for executability.  Most mechanisms demanded several years of
perfectly aligned disclosures, exact scope reconciliation, and multiple
historical periods.  Four bounded research turns were insufficient to verify
those gates, so the safe result was a no-op.  This is a research-design lesson:
an elegant mechanism that rarely reaches an executable decision cannot improve
the forecast tree.

The one low-burden mechanism that did execute—same-quarter guidance
clamping—moved in the wrong direction on this reused development case.  The
correct response is to retain the parent, not to inspect the hidden answer and
tune the clamp.

A next level may use this post-score memory only in aggregate: prefer mechanisms
whose required evidence is available in one or two standard filings, keep
deterministic abstention, and test whether they actually change predictions.
It must not use target answers, heldout data, or retrospective value tuning.

## Claim boundary

This is a context-isolated counterfactual rediscovery on a reused development
panel.  At least part of the panel had historical adaptive exposure and the old
serving snapshot is unknown.  It is not a pristine historical replay and not an
out-of-sample generalization result.

