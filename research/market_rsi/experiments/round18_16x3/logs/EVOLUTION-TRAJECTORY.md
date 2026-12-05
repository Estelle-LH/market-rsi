# Evolution trajectory

This is the per-level record of where prediction improvement came from,
what was learned when it did not improve, and how that learning changed
the next level.

## Level 1: Global evidence-correction policy variants

- Prediction parent: `advisor330-root@3.30`
- Memory trigger: The 3.30 advisor rule had not been stress-tested across its individual policy components.
- Score: **3.30**
- Delta mean: **0.00**
- Improvement origin: `none` — No child beat the 3.30 parent.
- Decision: `retain_parent`

**Research learning:** Global shrinkage could help one score-sensitive case while harming another, so the next level needed a selective condition.

**Used next:** Selected gain, prior-buffer and cap mechanisms became the three memory parents for a conditional evidence gate.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/017-advisor330-level1-discovery.json` (`dced721c46a4c68acdb0456580bf7b63f8a0e482ff36ad810aef17495753f85c`)

## Level 2: Selective direction-disagreement and evidence-coverage gate

- Prediction parent: `advisor330-root@3.30`
- Memory trigger: Level one showed offsetting effects from applying the same correction globally.
- Score: **3.32**
- Delta mean: **0.02**
- Improvement origin: `predictor_rule` — Gain scale 0.75 was applied only when search direction disagreed with the model-family center and evidence coverage was at least 0.75.
- Decision: `advance`

**Research learning:** A generic selective gate retained the beneficial correction without the global rule's offsetting company loss.

**Used next:** The exact 3.32 candidate became the frozen prediction parent for every later level.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/018-advisor330-level2-discovery-advance.json` (`814365a82d35167d5f9f157761f8ab74f7ee207628bd27398d92e251c559ec21`)

## Level 3: Agreement-side scaling and direct branch recombination

- Prediction parent: `advisor330-l2-child-00@3.32`
- Memory trigger: Three mechanism-diverse level-two branches tied at 3.32.
- Score: **3.32**
- Delta mean: **0.00**
- Improvement origin: `none` — Eleven children tied and five fell to 3.30.
- Decision: `retain_parent`

**Research learning:** Stronger agreement-side gain or cap caused a company loss; direct recombination added no score.

**Used next:** Stopped broad agreement scaling and moved to conjunctive evidence-consistency gates.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/019-advisor330-level3-plateau.json` (`40a3cfcea2dc3e3e301941aecfe3e7d8b0ded332536d7a4cad5b647c48fbf2c8`)

## Level 4: Conjunctive evidence-consistency correction

- Prediction parent: `advisor330-l2-child-00@3.32`
- Memory trigger: Level three suggested broad gates mixed strong and weak evidence cases.
- Score: **3.32**
- Delta mean: **0.00**
- Improvement origin: `none` — Twelve children tied and four fell to 3.30.
- Decision: `retain_parent`

**Research learning:** Joint confidence conditions prevented extra damage but stronger gain/cap corrections still did not add score.

**Used next:** Stopped correction-strength tuning and changed the next predictor component to robust blending.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/020-advisor330-level4-plateau.json` (`025374853105ab9ff99e26999cbdc62ceafca6ef40375cb8c49fc31efa5923f7`)

## Level 5: Small robust blends with model center or baseline

- Prediction parent: `advisor330-l2-child-00@3.32`
- Memory trigger: Evidence-correction sizes were exhausted, leaving model-family blending untested.
- Score: **3.32**
- Delta mean: **0.00**
- Improvement origin: `none` — All sixteen children stayed at 3.32.
- Decision: `retain_parent`

**Research learning:** Small blends changed as many as 46 predictions without crossing a company-score boundary.

**Used next:** Expanded only this component once to distinguish under-scaling from a loss boundary.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/021-advisor330-level5-flat.json` (`b67746e9038b99628b97c6afc27203f988e08f05500e1d943534255d3a03f6c8`)

## Level 6: Bounded wide-range robust blending

- Prediction parent: `advisor330-l2-child-00@3.32`
- Memory trigger: Level five was score-flat across the small blend range.
- Score: **3.32**
- Delta mean: **0.00**
- Improvement origin: `none` — Six children tied and ten fell to 3.30.
- Decision: `stop_recipe`

**Research learning:** Large disagreement-center, baseline-shrink and broad-center blends each crossed a one-company loss boundary.

**Used next:** Stopped all gain, cap and center-blend recipes and tested family-distribution information instead.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/022-advisor330-level6-boundary.json` (`65eaf0018543010a9bee6ff381cea98a03e7d0502ccd4508cb60a60e3c44f927`)

## Level 7: Model-family order statistics

- Prediction parent: `advisor330-l2-child-00@3.32`
- Memory trigger: Median-based blending failed, but within-family order information remained untested.
- Score: **3.32**
- Delta mean: **0.00**
- Improvement origin: `none` — Only one child tied; fifteen fell between 3.30 and 3.20.
- Decision: `stop_recipe`

**Research learning:** Directional quantile weight monotonically increased losing-company count, strongly rejecting this information source.

**Used next:** Stopped family order statistics and moved to generic target-kind calibration.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/023-advisor330-level7-order-statistics.json` (`05c33c892e850e4195e5e592343cb288bc5acb6d7a6c9ac66b08c1a5b4a25b99`)

## Level 8: Target-kind correction calibration

- Prediction parent: `advisor330-l2-child-00@3.32`
- Memory trigger: Global rules might hide different calibration needs by target unit.
- Score: **3.32**
- Delta mean: **0.00**
- Improvement origin: `none` — Ten children tied; amount rescaling was harmful.
- Decision: `retain_parent`

**Research learning:** Amount corrections should remain unchanged; percentage and count effects were not identifiable in the first range.

**Used next:** Expanded only unresolved percentage/count ranges and retained sparse-unit controls.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/024-advisor330-level8-kind-calibration.json` (`92b32adb1764d850e0cc63ec33a6e1737db5915a7a88a63c4570c9e06bd9c5f4`)

## Level 9: Bounded target-kind upper-range calibration

- Prediction parent: `advisor330-l2-child-00@3.32`
- Memory trigger: Percentage and count calibration remained score-flat and sparse-unit loss had not been bounded.
- Score: **3.32**
- Delta mean: **0.00**
- Improvement origin: `none` — Twelve children tied; sparse-unit scaling lost one company.
- Decision: `stop_recipe`

**Research learning:** Percentage/count scaling is unidentifiable under current score resolution, while sparse-unit amplification is harmful.

**Used next:** Stopped target-kind scaling; the next branch must use new evidence or independent data.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/025-advisor330-level9-kind-boundary.json` (`270efbf30ae3f5f755a21eb5ff5fb656a38f15d298eff46445e8f41dea2066cd`)

## Level 10: Filing-record quantity quality gates

- Prediction parent: `advisor330-l2-child-00@3.32`
- Memory trigger: Level nine stopped parameter scaling and required a genuinely new public evidence signal.
- Score: **3.32**
- Delta mean: **0.00**
- Improvement origin: `none` — Three children preserved 3.32 and thirteen fell to 3.30; no child beat the parent.
- Decision: `stop_recipe`

**Research learning:** More filing events, distinct filings, historical observations or total records did not identify better corrections; each stricter gate removed the correction responsible for one company's Discovery gain.

**Used next:** Retain 3.32 and stop using evidence quantity as quality; a later branch must test a different signal or independent data.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/027-advisor330-level10-filing-quality-boundary.json` (`42761cd11bd91292a69b248a93d80b0fdb8c28f99696e8cac24b3da354ae5b72`)

## Level 11: Search-evidence concentration gates

- Prediction parent: `advisor330-l2-child-00@3.32`
- Memory trigger: Level ten showed that total filing-material quantity was misleading, leaving within-search support concentration untested.
- Score: **3.32**
- Delta mean: **0.00**
- Improvement origin: `none` — Fifteen children tied 3.32 and one fell to 3.30; no child beat the parent.
- Decision: `stop_recipe`

**Research learning:** Removing one to three corrections was below the reused panel's score resolution, while removing all five lost one company; concentration metadata did not rank a better rule.

**Used next:** Retain 3.32 and stop selecting concentration gates on this panel; tied alternatives require independent data.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/028-advisor330-level11-concentration-resolution.json` (`0ad1f9356c863981d72600182bb753df2d5d3b3ea927e22518594c508502f36f`)

## Level 12: Filing-form, recency, novelty and direction-reference information policies

- Prediction parent: `advisor330-l2-child-00@3.32`
- Memory trigger: Nine non-advancing levels and the advisor-lessons policy required method-diverse information selection instead of another threshold swarm.
- Score: **3.32**
- Delta mean: **0.00**
- Improvement origin: `none` — Seven children tied 3.32 and nine fell between 3.30 and 3.24; no child beat the parent.
- Decision: `stop_recipe`

**Research learning:** Periodic and positive-novelty evidence preserved the parent, while current-report-only, aggressive recency and stricter novelty selection removed useful corrections. The surviving variants remain indistinguishable on the reused panel.

**Used next:** Retain 3.32, stop further selection on this panel and use independent data to compare the surviving evidence policies.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/030-advisor330-level12-diverse-evidence-boundary.json` (`7976919af662c4e1db74637e3971e79304b3cec876d82b051a861b4ff12d5942`)

## Level 13: Bounded forecast-family anchor integration

- Prediction parent: `advisor330-l2-child-00@3.32`
- Memory trigger: The user chose continued Discovery on the original 25 companies, while level twelve showed that further filing-evidence pruning could not improve the parent.
- Score: **3.32**
- Delta mean: **0.00**
- Improvement origin: `none` — All sixteen anchor children fell below the parent; the best scored 3.28.
- Decision: `stop_recipe`

**Research learning:** Broad movement toward individual model families or robust family aggregates is harmful. Even the all-family median changed 99 targets and lost two companies, so family predictions should be used only as selective signals rather than replacement centers.

**Used next:** Retain 3.32 and test only sparse family-search agreement gates with explicit changed-target control; do not continue global family blending.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/033-advisor330-level13-family-anchor-boundary.json` (`c7fe093ace783cc4e988e5d38f5baecdb3ea53d4efc1696a0c32fef3c8962177`)

## Level 14: Sparse forecast-family and filing-search agreement gates

- Prediction parent: `advisor330-l2-child-00@3.32`
- Memory trigger: Level thirteen showed that broad family anchoring changed 99-122 targets and was uniformly harmful, requiring explicit sparsity and family-search agreement.
- Score: **3.32**
- Delta mean: **0.00**
- Improvement origin: `none` — Two research-variant agreement children tied the parent; fourteen children fell between 3.30 and 3.26.
- Decision: `retain_parent`

**Research learning:** Sparsity controlled the broad-anchor failure, but only research-variant-median agreement was non-harmful. Original, public and document anchors lost points, and reverting any incumbent disagreement removed its existing gain.

**Used next:** Retain 3.32, preserve research-variant agreement only as diagnostic memory, and stop other family nudges and disagreement reverts.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/034-advisor330-level14-sparse-family-search.json` (`2a680cc3877f80c89677f866aebd41eaddd620543b62fb9ea640c0617ceac5e6`)

## Level 15: Import distinct advisor352 frozen parent

- Prediction parent: `advisor352-frozen-parent@full-discovery-3.70+mechanism-conservative-3.62`
- Memory trigger: The advisor352 reproduction established a distinct, fully auditable parent after the earlier advisor330 trajectory. The scores are not treated as a delta from level fourteen because the root and predictor differ.
- Score: **3.70**
- Delta mean: **0.00**
- Improvement origin: `none` — Root import only; no gain is attributed across incomparable advisor330 and advisor352 parents.
- Decision: `retain_parent`

**Research learning:** A trajectory may continue from a distinct reproducible root only when the boundary and non-comparability are explicit.

**Used next:** Use 3.70 full Discovery and 3.62 mechanism-conservative as the exact parents for single-mechanism attribution.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/036-advisor352-380-continuation-root.json` (`f115173b4fb190372add80e4449c1db38339cd9abd652c56020256d7a0438543`)

## Level 16: Latest-increment cumulative bridge for CIK0000352991/T005

- Prediction parent: `advisor352-full-discovery@3.70+mechanism-conservative@3.62`
- Memory trigger: A stable cumulative disclosure exposed a latest same-definition increment that could be replayed against a trailing-median baseline.
- Score: **3.72**
- Delta mean: **0.02**
- Improvement origin: `predictor_rule` — One predeclared target changed and added exactly 0.5 point on both branches.
- Decision: `advance`

**Research learning:** The rule improved locally, but only one of two rolling windows won; it remains a target-local Discovery mechanism.

**Used next:** Carry the result in both branches but require a new observation before transferring the family.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/036-advisor352-380-continuation-root.json` (`f115173b4fb190372add80e4449c1db38339cd9abd652c56020256d7a0438543`)

## Level 17: Complete cash financing-cost components for CIK0000003545/T003

- Prediction parent: `advisor352-full-discovery@3.72+mechanism-conservative@3.64`
- Memory trigger: Debt principal times coupon omitted a disclosed unused-commitment fee and required a complete same-scope financing-cost reconciliation.
- Score: **3.74**
- Delta mean: **0.02**
- Improvement origin: `predictor_rule` — One predeclared target changed and added exactly 0.5 point on both branches.
- Decision: `advance`

**Research learning:** Component arithmetic is reusable only when the public components reconcile to the historical same-scope total.

**Used next:** Promote complete component enumeration as a Tier-A candidate generator; reject incomplete reconciliations before scoring.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/036-advisor352-380-continuation-root.json` (`f115173b4fb190372add80e4449c1db38339cd9abd652c56020256d7a0438543`)

## Level 18: Same-segment seasonal gross-profit ratio for CIK0000724004/T005

- Prediction parent: `advisor352-full-discovery@3.74+mechanism-conservative@3.66`
- Memory trigger: Mesa Calibration Solutions had a same-segment seasonal gross-profit relation with two genuine rolling comparisons.
- Score: **3.78**
- Delta mean: **0.04**
- Improvement origin: `predictor_rule` — One predeclared target changed and added exactly 1.0 point on both branches.
- Decision: `advance`

**Research learning:** Two of two rolling wins support local use, while leave-one- and leave-two-out ranges remain too wide for global transfer.

**Used next:** Retain locally and require at least three genuine rolling observations before unseen-company activation.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/036-advisor352-380-continuation-root.json` (`f115173b4fb190372add80e4449c1db38339cd9abd652c56020256d7a0438543`)

## Level 19: Exact same-business period identity for CIK0000880807/T003

- Prediction parent: `advisor352-full-discovery@3.78+mechanism-conservative@3.70`
- Memory trigger: The filing disclosed two same-business, same-definition periods that exactly tiled the target horizon.
- Score: **3.80**
- Delta mean: **0.02**
- Improvement origin: `predictor_rule` — One predeclared target changed and added exactly 0.5 point on both branches.
- Decision: `advance`

**Research learning:** Exact non-overlapping period identities can transfer as a procedure when metric, entity, unit and horizon all match.

**Used next:** Prefer exact identities over estimated seasonality and reject any cross-definition addition.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/036-advisor352-380-continuation-root.json` (`f115173b4fb190372add80e4449c1db38339cd9abd652c56020256d7a0438543`)

## Level 20: Complete headroom disposition and bounded post-champion search

- Prediction parent: `advisor352-full-discovery@3.80+mechanism-conservative@3.72`
- Memory trigger: All remaining 12 half-award and 24 zero-award targets required an explicit disposition before another child could be admitted.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Five locked half-target candidates lost 0.5 point, one tied, and no new mechanism advanced.
- Decision: `retain_parent`

**Research learning:** A scoring gap is not a mechanism; neighboring values and weak duplicates must not be generated to fill child capacity.

**Used next:** Open zero to sixteen children only after a new public component, exact event or longer same-definition history appears.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/036-advisor352-380-continuation-root.json` (`f115173b4fb190372add80e4449c1db38339cd9abd652c56020256d7a0438543`)

## Level 21: Candidate, evidence, score and test reproducibility seal

- Prediction parent: `advisor352-frozen-champions@3.80+3.72`
- Memory trigger: The final branch required separation of prediction gain from file drift, cache state, score variance and harness invocation errors.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Verification only; the seal does not create prediction gain.
- Decision: `retain_parent`

**Research learning:** The four changes are exactly additive and reproducible, while 3.80 remains a reused-panel Discovery score rather than independent confirmation.

**Used next:** Use the frozen hashes as the sole parent of future steps and log proposal, lock, execution, decision and memory delta before any later score claim.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/036-advisor352-380-continuation-root.json` (`f115173b4fb190372add80e4449c1db38339cd9abd652c56020256d7a0438543`)

## Level 22: One canonical champion plus zero-to-two bounded temporary challengers

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: The old executable selector retained three scored nodes even when only one was the prediction champion, so losing side branches could continue as formal parents.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Tree-governance change only; no prediction was run and no score gain is claimed.
- Decision: `retain_parent`

**Research learning:** Exploration breadth and production prediction are different roles: exactly one canonical predictor moves forward, while only unresolved non-losing and mechanism-distinct alternatives remain temporary challengers.

**Used next:** Start every future level from the active champion, admit zero to sixteen evidence-backed children, keep at most two qualifying temporary challengers, and archive every resolved loser after its memory delta is recorded.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/041-canonical-champion-bounded-challengers.json` (`a07214184d63a76fa45b64adba125d57aebd420beceb53b712c1fa7027bf58da`)

## Level 23: Freeze one attributable fresh-public-evidence experiment from the canonical 3.80 parent

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: The only frozen next-experiment proposal still referenced the obsolete 3.32 parent and legacy keep-top-three selector.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Proposal and fail-closed validation only; no model call or prediction evaluation occurred.
- Decision: `retain_parent`

**Research learning:** A valid next experiment must bind the actual champion and current memory before results exist; otherwise an old research plan can silently reintroduce a superseded tree policy.

**Used next:** Use only the frozen Level 23 proposal for future fresh-evidence admission; reject the old 3.32/top-three plan before provider access.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/043-post380-fresh-evidence-proposal-freeze.json` (`694a31576719b069cbff4d6324523b8d3600d121b6c31b2423dd79f15137d720`)

## Level 24: Bind live preparation and execution to the exact 3.80 candidate and Level 23 proposal

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: The actual live fresh-evidence runner still hard-coded the obsolete 3.32 candidate even after the next experiment proposal moved to 3.80.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Runner identity and admission repair only; no provider call or prediction evaluation occurred.
- Decision: `retain_parent`

**Research learning:** A correct proposal is insufficient when the execution program independently hard-codes an older parent; parent identity must be shared and verified across proposal, prepare, preflight and run.

**Used next:** Prepare only live-plan v2 with the exact 3.80 candidate hash and frozen Level 23 proposal; reject any drift before provider access.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/044-live-runner-post380-parent-binding.json` (`bb2b26be7ad5209208660f0096d465e602a8795c4419feeb2bfe1cfd89aa4da8`)

## Level 25: Materialize and preflight the exact post-3.80 fresh-evidence launch plan

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: The committed post-3.80 proposal and runner needed one real immutable plan proving that the exact Source, candidate, proposal, ledger and ownership checks agree before provider access.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Zero-call launch preparation only; no provider request or prediction evaluation occurred.
- Decision: `retain_parent`

**Research learning:** A reproducible experiment needs an immutable launch artifact in addition to tests; readiness must state exactly what was and was not exercised.

**Used next:** Use only plan 513efcfd0e4a446e2305eb813128e81bfe9b16e4bc667843826e7d9d878473df for the next paid fresh-evidence batch and preserve its zero-call boundary until launch.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/045-post380-live-plan-preflight.json` (`cd9d661aae9187179516393a2d3baef801b63716fa1187b17457ede34abcddd7`)

## Level 26: Fresh public filing evidence acquisition across the full 25-company panel

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: The frozen Level 23 proposal asked whether fresh public filing evidence could improve the exact 3.80 champion without target reward or heldout access.
- Score: **3.74**
- Delta mean: **-0.06**
- Improvement origin: `none` — The candidate changed 43 targets, lowered three companies by 0.5 points each and improved none.
- Decision: `stop_recipe`

**Research learning:** Broadly replacing the champion with newly researched filing answers is harmful even when every company receives fresh public evidence. New evidence needs a predeclared acceptance or abstention gate; the three observed losses must not be hand-repaired after reward exposure.

**Used next:** Keep 3.80 as the sole canonical champion, archive the 3.74 child, and admit a later child only if it tests one small reward-independent evidence-quality gate rather than another broad answer replacement.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/046-fresh-public-evidence-negative-result.json` (`ec39b40cf64c56858f4b5e26d612635a52e3496f0f3edd9d4adf097c4a0fd53f`)

## Level 27: Selective multi-filing high-novelty acceptance gate

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: Level 26 showed that broad fresh-evidence replacement was harmful, motivating a frozen reward-independent gate for only direct, multi-filing and highly novel evidence.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — The frozen gate produced two score-effective target changes; all 25 companies tied and no prediction gain occurred.
- Decision: `retain_parent`

**Research learning:** The provenance gate removed all three broad-child losses, but its surviving revisions were below company-score resolution. This supports selective abstention as a safety mechanism, not a higher-scoring predictor, and rejects threshold tuning on the same tie.

**Used next:** Keep 3.80 as the sole champion and retain the tied gate only as one temporary mechanism-distinct challenger; test a different small mechanism or pre-target validation rather than adjusting novelty thresholds against reward.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/048-selective-fresh-evidence-discovery-tie.json` (`24f2dc241a95dc8eb6796681815134fd50b644a89fcca02fe6a67390325a547e`)

## Level 28: Amount-consistency final-turn model contract

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: Level 27 showed that structural novelty gating prevented damage but did not improve, leaving semantic amount consistency as a distinct untested mechanism.
- Score: **3.74**
- Delta mean: **-0.06**
- Improvement origin: `none` — The complete candidate lowered three companies, tied 22 and improved none despite changing 42 numeric targets versus the broad Level 26 child.
- Decision: `stop_recipe`

**Research learning:** Prompting for entity, metric, period, unit and family-direction consistency changed many outputs but reproduced the same negative company-level result. Natural-language discipline is not a machine-verifiable transfer gate and should not be tuned further on this panel.

**Used next:** Keep 3.80 as sole champion, archive the 3.74 child, and require deterministic proof fields plus fail-closed verification before any later fresh value can replace the parent.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/050-amount-consistency-negative-result.json` (`a0e1cfc212c532ffb6e5c4fe379a1e01710c6df84eae28df4d7230a375aa7c43`)

## Level 29: Machine-verified public amount-proof profile

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: Level 28 showed that a natural-language amount-consistency instruction can change many outputs while reproducing the same 3.74 loss, so a later revision must be executable rather than merely plausible.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Profile, proposal, deterministic verifier and admission binding only; no provider call or prediction evaluation occurred.
- Decision: `retain_parent`

**Research learning:** The harness can now distinguish a model's proposed number from an accepted prediction: only exact identity, unit, period, visible public operands and reproducible arithmetic can cross the gate; every other path preserves the parent.

**Used next:** Keep 3.80 as the sole champion, commit this exact profile and use only its frozen Level 29 proposal for a zero-call immutable plan before any complete paid evaluation.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/052-verified-amount-profile-freeze.json` (`62e3a1b64dc849e4367474033ee8b6522727073a9ed4a6f8694377aa023f1502`)

## Level 30: Complete machine-verified public amount-proof Discovery run

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: Level 29 froze a deterministic amount-proof profile after prompt-only amount consistency lost, but its real proof proposal and abstention rates were unknown.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — All 125 model decisions retained the parent, so the candidate changed zero targets and all 25 companies tied.
- Decision: `stop_recipe`

**Research learning:** The formal experiment loop now runs continuously and cleanly, but the exact proof-generation prompt is over-conservative. A safe no-op is not prediction progress; proposal construction must improve before verification can create useful selectivity.

**Used next:** Keep 3.80 as the sole champion, archive the resolved Level 29 child, and test a separate deterministic proof-builder over already opened public spans while preserving the same fail-closed verifier and sealed heldout boundary.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/053-verified-amount-proof-discovery-tie.json` (`ab0c0c5f38c8066f57336eb4e55ec07f2209968da0bff72df4fcdaa8f9491325`)

## Level 31: Bounded direct-candidate builder over opened public spans

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: The complete Level 29 proof run abstained on all 125 targets despite 118 targets having opened public text with the requested year and numbers.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Offline candidate construction only; no provider call, candidate prediction or score evaluation occurred.
- Decision: `retain_parent`

**Research learning:** Proof extraction and prediction selection should be separate. Deterministic same-year, same-metric and same-unit extraction can produce verifier-compatible options for 94 targets without making a prediction claim or weakening the final gate.

**Used next:** Keep 3.80 as champion and freeze a profile that may choose only parent or one bounded candidate, with the builder and verifier fixed before the complete Discovery evaluation.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/054-public-direct-candidate-builder.json` (`62edb68ff19718fece9c96662bcce67417eeb10b87d26c287b4243f96dd58725`)

## Level 32: Parent-or-bounded-direct-candidate selection profile

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: Level 31 built verifier-compatible public candidates for 94 targets, leaving model selection as the next unresolved step.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Profile, proposal and live admission only; no provider call or prediction evaluation occurred.
- Decision: `retain_parent`

**Research learning:** The model's useful role can be narrowed to semantic selection while deterministic code handles extraction and proof construction. This preserves a closed output space and the unchanged fail-closed verifier.

**Used next:** Keep 3.80 as champion and use only the frozen Level 32 proposal for an immutable zero-call plan and complete Discovery test.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/055-bounded-direct-selection-profile-freeze.json` (`3e8e367d775da7a7b095c593e5ee111e13150b0b1d332989bdc1ae55bd8162d7`)

## Level 33: Complete bounded direct-candidate selection Discovery run

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: Level 32 froze a bounded menu after Level 29 universal abstention, testing whether proof-construction burden rather than forecast relevance prevented movement.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — The model selected parent for all 125 targets despite 668 bounded candidates, so all 25 companies tied.
- Decision: `stop_recipe`

**Research learning:** Direct public values are usually current, historical or comparative facts, not future forecast answers. Candidate extraction and verification now work; the unresolved mechanism is an explicit, reward-independent bridge from public guidance or growth to the future target.

**Used next:** Keep 3.80 as sole champion, archive the resolved Level 32 child and design one small forecast-bridge mechanism without repeating direct-value menus or weakening the verifier.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/056-bounded-direct-selection-discovery-tie.json` (`087f17ddc50191b8359c8e744b75386e7e8053a27bf20e5118e4c71299349943`)

## Level 34: Exact public future-period bridge construction

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: Level 33 showed that valid direct public values usually did not answer the future-period target, so candidate extraction needed an explicit forecast bridge.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Offline candidate construction only; no provider call or candidate prediction was scored.
- Decision: `retain_parent`

**Research learning:** Exact management ranges and reproducible seasonal or growth arithmetic produced a narrow future-period bridge for 10 of 125 targets, while the other 115 correctly received no candidate.

**Used next:** Freeze a score-blind comparison that isolates guidance, seasonal and growth mechanisms before reading another Discovery score.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/057-public-forecast-bridge-builder.json` (`b7c323dbee563ab3e2e5cb7319543413fb8db2616433c644c98b3221a41f7b3e`)

## Level 35: Frozen public forecast-bridge mechanism comparison

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: Level 34 created 16 exact future-period candidates but did not establish which bridge mechanism, if any, should replace the parent.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Management guidance scored 3.76, seasonal bridge 3.78, growth-adjusted bridge 3.80, and the two guidance combinations scored 3.74 and 3.76.
- Decision: `retain_parent`

**Research learning:** Exact public guidance and seasonality are not automatically superior to the ensemble parent. A company-score tie is safety evidence, not prediction improvement.

**Used next:** Stop direct guidance and combination recipes; require an independent pre-target validation signal before another bridge may replace the parent.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/058-public-forecast-bridge-discovery-result.json` (`c80a50e4b0ddff2b004d024a351d777a9eb5b6b9a61a82d4ddb237fc810aae48`)

## Level 36: Frozen-family consensus gate for public forecast bridges

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: Level 35 showed that bridge type alone did not distinguish a useful replacement, motivating an agreement check against the frozen forecast families.
- Score: **3.78**
- Delta mean: **-0.02**
- Improvement origin: `none` — The gate changed two targets, harmed one company by 0.5 point, improved none and tied the other 24.
- Decision: `retain_parent`

**Research learning:** Forecast-family consensus is not independent accuracy evidence when the families share information and inductive biases.

**Used next:** Archive this exact consensus rule and require genuine public walk-forward validation before another bridge enters a prediction child.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/059-family-consensus-bridge-negative-result.json` (`db0bbab225f75088f15d25033c0e8978f32d6ee94bb3a5197b18eaa47fa7b6f3`)

## Level 37: Public historical walk-forward candidate construction

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: Bridge plausibility and family consensus both failed, requiring a validation signal with real earlier outcomes but no current target reward.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Offline public-history validation only; no candidate prediction was scored.
- Decision: `retain_parent`

**Research learning:** The two-window all-wins gate was highly selective: only one of 125 targets supported any tested method, producing three distinct candidates.

**Used next:** Freeze linear trend, last growth and median growth as three children; if all fail, record structural nonstationarity instead of tuning the target.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/060-public-walkforward-candidate-builder.json` (`27058690889d1a4e5e0961eb2a8cbb103f0ca94f46758bf7c5528c1e18718413`)

## Level 38: Three frozen public walk-forward extrapolators

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: Level 37 found one target with two strict historical walk-forward wins and three method-distinct next-period candidates.
- Score: **3.78**
- Delta mean: **-0.02**
- Improvement origin: `none` — Linear trend scored 3.76; last-growth and median-growth each scored 3.78; every method harmed the same company and improved none.
- Decision: `retain_parent`

**Research learning:** Two historical walk-forward wins did not protect against a 2025 structural break. Historical success is not current regime stability.

**Used next:** Archive all three methods for this target and require an explicit public regime-stability check before any later trend extrapolator.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/061-public-walkforward-negative-result.json` (`f01838e01eed9560410aec229223d2885e8aff134d477f3d5e006b8d14152201`)

## Level 39: Complete 125-target mechanism map and Discovery review freeze

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: Levels 20 through 38 disposed every known point of score headroom and later mechanism tests produced ties or losses rather than a new advance.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Research-process consolidation only; no new prediction or score evaluation occurred.
- Decision: `retain_parent`

**Research learning:** All 36 headroom targets now have explicit dispositions, so another same-panel mutation without new evidence would be reward tuning rather than a new scientific test.

**Used next:** Pause same-panel mutation, jointly review the four accepted mechanisms and freeze a prospective protocol before observing any new outcome.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/062-complete-target-map-review-checkpoint.json` (`e27cbbf7489905a4d08abbb0b53bff0e4c454a2f2a1a7525cdee449ccb0c9731`)

## Level 40: No-prior-memory 16-child Discovery baseline

- Prediction parent: `advisor330-root@3.30 (distinct ablation root; current 3.80 champion unchanged)`
- Memory trigger: The paper review identified memory benefit as an untested causal claim, requiring an explicit no-prior-memory baseline before any stronger statement.
- Score: **3.30**
- Delta mean: **0.00**
- Improvement origin: `none` — Eleven children tied 3.30 and five scored 3.28; no prediction gain occurred.
- Decision: `retain_parent`

**Research learning:** The no-memory search did not improve its parent. The later 3.32 memory-guided result is suggestive, but candidate generation changed and therefore prevents a memory-only causal attribution.

**Used next:** Use this as a pilot baseline and run repeated matched trials with the same researcher and candidate generator, changing only prior-memory visibility.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/063-no-memory-ablation-pilot.json` (`57e83a1d934b6f581e8c27ec97590e11feb3c0d8a2c14a58732668ba6f9c5ad2`)

## Level 41: Paper-style experiment report and reproducible in-sample audit

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: The joint review found that the complete receipts still mixed prediction gains, search diagnostics, memory hypotheses, engineering work and negative experiments in separate files.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Research synthesis and aggregate-only audit; no new prediction was evaluated.
- Decision: `retain_parent`

**Research learning:** Fourteen complete 16-child levels produced 224 child evaluations but only one parent advance. The final 3.70 to 3.80 segment is exactly explained by four mechanisms; the no-memory comparison is suggestive but confounded, and later model experiments produced no further Discovery advance.

**Used next:** Freeze 3.80 as the paper pilot checkpoint and pre-register matched memory, width and top-3 ablations before one final unopened evaluation.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/064-insample-paper-audit.json` (`0e65d0971d124f26c3aaae8a96fe505eb42d749cd5d197ac22b398741c5cb7de`)

## Level 42: Full paper narrative from the verified 3.00 baseline

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: The first paper report began at the strong 3.52 advisor candidate and omitted the original 3.00 baseline, the mostly unsuccessful early candidates and the reproduction-variance boundary.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Research synthesis only; no new prediction was evaluated.
- Decision: `retain_parent`

**Research learning:** The complete plain baseline is 3.00. Seventeen early model and policy candidates ranged from 2.92 to 3.18, with mean 3.06 and median 3.08; sixteen did not exceed 3.14. Only 3.12, 3.14 and 3.18 were retained. The later 3.24 reproduction is run variance, not an algorithmic gain. Available public receipts do not yet justify assigning these scores to separate named foundation models.

**Used next:** Freeze the baseline-first paper narrative, audit any historical named-model receipts before adding model names, and pre-register the matched memory, RAG, width and frontier ablations.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/065-paper-from-baseline.json` (`041ba1bfe0d6ef0b47c60906d7836e71c58801c2992a4fb5085b82be46ef6e95`)

## Level 43: Historical named-model baseline recovery and paper correction

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: Level 42 identified the absence of a verified named-model table as a paper claim boundary and required an audit of the older standardized benchmark.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Historical evaluation audit and paper correction only; no new prediction was evaluated.
- Decision: `retain_parent`

**Research learning:** On the exact later 25-company panel, gpt-5.4 scored 2.48, gpt-5.5 scored 2.66 and historical gpt-6.1-sol scored 2.96. A fresh gpt-6.1-sol baseline scored 3.00. Model choice mattered, but the strongest plain baselines remained near 3.0 and therefore do not explain 3.80 by model substitution alone.

**Used next:** Freeze the named-model table as the paper baseline and keep later mechanism, memory, retrieval and search ablations causally separate.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/066-historical-named-model-baselines.json` (`13adad7ac3dd8bbbe96d2320cb261da1aea058d9ce2d75b0ab2be289493f312c`)

## Level 44: Three-stage paper narrative and external-root boundary

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: The advisor-facing review found that artifact-order narration made two independent external starting points look like unexplained steps in one autonomous trajectory.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Research narrative and claim-boundary correction only; no new prediction was evaluated.
- Decision: `retain_parent`

**Research learning:** The evidence is clearer and more accurate when separated into baseline and early evolution, a parallel tree and memory pilot from 3.30, and a prediction-mechanism study from 3.52. The external roots are starting materials, not system-generated gains, and exact mechanism attribution begins only at 3.70.

**Used next:** Use the three-stage structure for advisor review and move implementation chronology and detailed hashes to appendices.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/067-paper-three-stage-narrative.json` (`476318b60cf35d680349073c3eef6c662f82d8cc1d6592658d23aa82f3e5b47b`)

## Level 45: Hash-bound 3.00-to-3.80 reproduction ladder and verifier

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: The advisor requested a reproducible baseline-to-champion path that records every attempt, KEEP/REJECT outcome and the difference between external imports and system-generated advances.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Research-process and reproducibility work only; no new prediction was evaluated.
- Decision: `retain_parent`

**Research learning:** The evidence supports a 3.00-to-3.18 early lineage, a separate 3.30-to-3.32 tree/memory pilot and a distinct 3.52-to-3.80 mechanism study. Exact one-change attribution begins at 3.70, while 3.52-to-3.70 remains an integration gap.

**Used next:** Use the ladder as the canonical experiment index, package the missing 3.70 parent and four target-local deltas, and never describe external roots as autonomous gains.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/068-reproduction-ladder-ready.json` (`484b5dcba3d1cc37926220357cd3871441565e494137b167659c91e706fcca36`)

## Level 46: Recovered local advisor352 asset map and complete score-chain replay

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: Level 45 separated evidence replay from full recomputation but its checkout-only asset search did not cover the sibling local artifact root.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Exact replay of already frozen predictions; no candidate was changed.
- Decision: `retain_parent`

**Research learning:** All final advisor352 assets are intact locally and independently reproduce 3.72, 3.74, 3.78, 3.80 and strict 3.72. The remaining distinction is packaging: local replay is ready, public-clone replay is not, and 3.52-to-3.70 attribution remains incomplete.

**Used next:** Use the local asset manifest for exact replay and create a separate encrypted advisor archive rather than adding private scorer inputs to the public repository.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/069-local-score-chain-replayed.json` (`025c933d2e4855bc83d270a9daa08f7edd6d74d3e8708a33691133b5a5d14218`)

## Level 47: Hypothesis-led clean experiment report and isolated one-command trajectory rerun

- Prediction parent: `advisor352-full-discovery@3.80`
- Memory trigger: The verified ladder still presented the work as a sequence of artifacts rather than a clean test of bounded search, memory and auditable prediction mechanisms.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Recomputed and replayed frozen results only; no prediction was changed.
- Decision: `retain_parent`

**Research learning:** Bounded tree search is partially supported, memory-only causality remains confounded, and small auditable financial mechanisms outperform broad replacement on the reused development panel. The full observable path now reruns cleanly while preserving both external-root and heldout boundaries.

**Used next:** Use the clean report as the canonical advisor-facing narrative and pre-register matched memory, width and top-k ablations before one unopened evaluation.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/070-clean-trajectory-rerun-report.json` (`d74b187bfc67040d8bb264801037bb49d93fb59e65a59f340a1316e229e4d295`)

## Level 48: Continuous advisor-rule and audited-mechanism composition on one frozen parent

- Prediction parent: `historical-round17@3.18`
- Memory trigger: The clean trajectory exposed that advisor330 and advisor352 were independent roots; their mechanisms had never been composed on the exact early champion.
- Score: **3.46**
- Delta mean: **0.28**
- Improvement origin: `predictor_rule` — A selective evidence gate, the advisor installment rule, one integration block and three score-positive audited local mechanisms were recomputed in sequence on the same 3.18 parent; one additional mechanism was score-neutral.
- Decision: `advance`

**Research learning:** The later rules are partially composable and parent-dependent: the advisor root rule is neutral on 3.00, while the selective variant and local accounting mechanisms advance the 3.18 parent to 3.46. The remaining 3.80 checkpoint differs on 105 targets and cannot be called continuous evolution.

**Used next:** Freeze 3.46 as the continuous Discovery checkpoint and analyze residual mechanism families without copying the 3.80 checkpoint or opening heldout.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/071-continuous-composition-replay.json` (`f541e81289abf4c3adcd5b9e7e1b55b974356cdcd7f03b775a0a57733798ceb4`)

## Level 49: Sixteen predeclared single-target legacy-mechanism transfers

- Prediction parent: `continuous-composition@3.46`
- Memory trigger: Level 48 showed that frozen mechanisms compose only to 3.46 and left a 105-target portfolio gap to the separate 3.80 checkpoint.
- Score: **3.46**
- Delta mean: **0.00**
- Improvement origin: `none` — No child strictly beat the parent: thirteen tied and three lost 0.5 prediction point.
- Decision: `stop_recipe`

**Research learning:** Named financial mechanisms are parent-dependent rather than additive. Score-neutral transfers do not justify promotion, while G&A latest-increment, expense-share and backlog-current carry each crossed one scoring tier in the wrong direction.

**Used next:** Retain 3.46 and generate new public-evidence mechanisms for unresolved targets with formulas and values frozen before scoring; do not combine neutral legacy edits or tune numeric neighbors against reward.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/072-continuous346-level1-transfer.json` (`7bcac9b0cb7610f30197557aaaac095b85808e8b4ac9db0312a332ace2909274`)

## Level 50: Machine-verified advisor-to-local trajectory linkage

- Prediction parent: `advisor-supplied-incumbent@3.34`
- Memory trigger: The advisor's 3.52 checkpoint and the later 3.80 chain were documented separately, obscuring their exact parent-child continuity and contribution boundary.
- Score: **3.80**
- Delta mean: **0.00**
- Improvement origin: `none` — Historical candidates and scores were linked and verified without changing or rescoring a prediction.
- Decision: `retain_parent`

**Research learning:** The advisor archive forms a continuous 3.34-to-3.52 chain and the later local work continues exactly from 3.52 to 3.80. The 3.52-to-3.70 transition is an eight-target batch, the four later transitions are exact one-target mechanisms, and the origin of the supplied 3.34 incumbent remains unresolved.

**Used next:** Use 3.34-to-3.80 as the canonical linked Discovery trajectory, but keep the separate 3.00-to-3.18 lineage and 3.18-to-3.46 composition experiment outside it unless new provenance proves a connection.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/073-linked-advisor-local-trajectory.json` (`8a8b7a691ab48f98b51e34bc8fc07f964322cab60e3230298e6b557248c6839e`)

## Level 51: Complete advisor-archive and later-mechanism composition on one early parent

- Prediction parent: `historical-round17@3.18`
- Memory trigger: The linked 3.34-to-3.80 history showed complete advisor stages that the first 3.18-to-3.46 composition had not executed on the exact early parent.
- Score: **3.56**
- Delta mean: **0.10**
- Improvement origin: `predictor_rule` — Executing all nested advisor stages before the later integration block and audited mechanisms added 2.5 points over the prior continuous 3.46 checkpoint.
- Decision: `advance`

**Research learning:** The missing nested current-opinion, division, EZCORP, LVPAI and Advanced Oxygen stages were materially transferable. Their full composition reaches 3.56, but a parent-bound sixteen-child follow-up produces only thirteen ties and three losses, leaving six points to the separate historical 3.80 portfolio.

**Used next:** Freeze 3.56 as the continuous Discovery parent and search only genuinely new public-evidence mechanisms for the remaining six points; do not import the 3.80 portfolio or repeat the resolved legacy-transfer level.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/074-full-continuous-300-to-356.json` (`d0b7edaced3be281b81eadf150f83d8f51335d81cfe6eece7b559b88d98d5456`)

## Level 52: Preregistered isolated fresh execution replication

- Prediction parent: `continuous-composition@3.56`
- Memory trigger: Level 51 produced the first complete single-parent 3.56 trajectory, but only one execution existed.
- Score: **3.56**
- Delta mean: **0.00**
- Improvement origin: `none` — Exact deterministic reproduction only; no candidate or score changed.
- Decision: `retain_parent`

**Research learning:** A clean output directory and isolated temporary workspace reproduce every intermediate score plus byte-identical candidate and receipt hashes. Because archived model responses and the same Discovery panel are reused, this establishes execution reproducibility rather than new-draw or unseen-panel robustness.

**Used next:** Treat deterministic replay as resolved; a distinct next test requires a preregistered fresh model draw or genuinely new panel and must not count this replay as another prediction gain.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/075-fresh-execution-replication-356.json` (`46eecfacdb2a592e7ae4cd23518940337f93f68c0a8d933e0f5d14a8c373d5a3`)

## Level 53: Point-in-time context reset with reward-free parent and empty memory

- Prediction parent: `historical-plain-baseline@3.00`
- Memory trigger: Level 52 showed deterministic replay but still reused archived responses and later mechanisms, so it did not test rediscovery from an information-clean context.
- Score: **3.00**
- Delta mean: **0.00**
- Improvement origin: `none` — No model or scorer ran; this level changes experiment isolation, not predictions.
- Decision: `retain_parent`

**Research learning:** The project-level trajectory can be excluded reproducibly, but the old dataset cannot support a pristine historical point-in-time claim because its isolation was uncertified, at least three training companies had adaptive exposure and the model serving snapshot is unknown.

**Used next:** Use the reset only for context-isolated rediscovery, or create an untouched panel plus pinned serving snapshot before making a true prospective claim.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/076-point-in-time-reset.json` (`b4bc19dd4f182df3a65bd2d7d988d3310f43dce6d050bb03ec41479ec0ac35a1`)

## Level 54: Fresh reward-blind sixteen-child generation and issuer-scoped public-filing execution

- Prediction parent: `point-in-time-reset-parent@3.00`
- Memory trigger: Level 53 created a reward-free context but had not tested whether a fresh model could complete one propose-execute-score-select loop without later research knowledge.
- Score: **3.00**
- Delta mean: **0.00**
- Improvement origin: `none` — No child beat the parent. Fifteen children were complete no-ops after gated abstention; the only changed child scored 2.98.
- Decision: `retain_parent`

**Research learning:** The first fresh mechanisms were too evidence-hungry for bounded execution: 27 of 28 issuer-child decisions abstained. Exact-quarter guidance was executable, but its one clamp lost half a point. The tree correctly retained the 3.00 parent and selected no challenger.

**Used next:** Generate a second fresh level from the 3.00 parent using only aggregate memory that evidence burden was too high. Prefer mechanisms verifiable from one or two standard filings; do not use the hidden value, target-level reward tuning or heldout.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/077-point-in-time-level1-rediscovery.json` (`6f85cd2e64bc5693699e1a0fd82215f7b672ddbfc24e8d6b89ca9776c7db5969`)

## Level 55: Fresh sixteen-child generation with one- or two-filing evidence requirements

- Prediction parent: `point-in-time-level1-parent@3.00`
- Memory trigger: Level 54 showed that mechanisms requiring many issuer-specific facts mostly abstained, so the next level reduced evidence burden without using target reward.
- Score: **3.00**
- Delta mean: **0.00**
- Improvement origin: `none` — One child changed a prediction but tied the parent; the other children were no-ops or abstentions.
- Decision: `retain_parent`

**Research learning:** Lowering evidence burden improved executability but did not improve score. The parent remained the only justified selection.

**Used next:** Retain the 3.00 parent and use the executable but neutral mechanisms only as evidence about where bounded public-data rules can operate.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/078-point-in-time-levels2-6-closed-loop.json` (`7f31dcb0e951c1c1aee7718d8fa147a3e262b3b5254dd75e4c3d6cdab0b3f7a4`)

## Level 56: Bounded seasonal revenue carry for three preregistered targets

- Prediction parent: `point-in-time-level2-parent@3.00`
- Memory trigger: Two complete levels showed that broad evidence-heavy rules and merely easier rules were insufficient, motivating a narrow seasonal accounting bridge.
- Score: **3.02**
- Delta mean: **0.02**
- Improvement origin: `predictor_rule` — Child 04 changed three target forecasts with a fixed seasonal revenue carry and gained 0.5 company point.
- Decision: `advance`

**Research learning:** A small seasonal revenue rule can improve the reused development panel when it is applied narrowly and selected against fifteen contemporaneous alternatives.

**Used next:** Promote child 04 as the sole parent and test only compatible mechanisms that leave the accepted revenue edits intact.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/078-point-in-time-levels2-6-closed-loop.json` (`7f31dcb0e951c1c1aee7718d8fa147a3e262b3b5254dd75e4c3d6cdab0b3f7a4`)

## Level 57: Additive seasonal margin shift composed with the accepted revenue carry

- Prediction parent: `point-in-time-level3-child04@3.02`
- Memory trigger: Level 56 established a revenue mechanism, leaving margin as a compatible but distinct accounting component for the next bounded search.
- Score: **3.04**
- Delta mean: **0.02**
- Improvement origin: `predictor_rule` — Child 06 preserved the Level 3 revenue edits, changed two margin targets and gained another 0.5 company point.
- Decision: `advance`

**Research learning:** The revenue and margin mechanisms compose on one parent: the second gain is not a replacement checkpoint or an incompatible branch.

**Used next:** Promote child 06 and search from the combined 3.04 parent without reopening either accepted mechanism.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/078-point-in-time-levels2-6-closed-loop.json` (`7f31dcb0e951c1c1aee7718d8fa147a3e262b3b5254dd75e4c3d6cdab0b3f7a4`)

## Level 58: Sixteen fresh compatible mechanisms from the combined 3.04 parent

- Prediction parent: `point-in-time-level4-child06@3.04`
- Memory trigger: After two successive gains, the next level tested whether a third independent public-data mechanism could add value to the combined parent.
- Score: **3.04**
- Delta mean: **0.00**
- Improvement origin: `none` — No child beat the parent; two children fell to 3.02 and the remaining children tied 3.04.
- Decision: `retain_parent`

**Research learning:** The first post-gain search found no additional benefit and identified two mechanism families that should not be repeated on this parent.

**Used next:** Keep the 3.04 parent, exclude the two harmful recipes and require one independent final level before declaring a plateau.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/078-point-in-time-levels2-6-closed-loop.json` (`7f31dcb0e951c1c1aee7718d8fa147a3e262b3b5254dd75e4c3d6cdab0b3f7a4`)

## Level 59: Second independent sixteen-child plateau check

- Prediction parent: `point-in-time-level5-parent@3.04`
- Memory trigger: Level 58 was one complete no-gain level, so a second independently generated sixteen-child level tested whether the plateau was repeatable.
- Score: **3.04**
- Delta mean: **0.00**
- Improvement origin: `none` — Fourteen children tied 3.04 and children 01 and 09 fell to 3.02; none improved the parent.
- Decision: `stop_recipe`

**Research learning:** Two consecutive complete levels, 32 children in total, produced no gain after the last advance. This is a reproducible local plateau for the fixed search recipe, not proof of a global optimum or heldout generalization.

**Used next:** Freeze the 3.04 candidate and stop this exact recipe. A new experiment needs a genuinely different hypothesis or a preregistered evaluation; heldout remains unopened.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/078-point-in-time-levels2-6-closed-loop.json` (`7f31dcb0e951c1c1aee7718d8fa147a3e262b3b5254dd75e4c3d6cdab0b3f7a4`)

## Level 60: Paper-style closed-loop outcome, cost and validity analysis

- Prediction parent: `point-in-time-level6-parent@3.04`
- Memory trigger: The six-level run reached a local plateau, but its raw result did not quantify search sparsity or separate observed memory use from causal memory benefit.
- Score: **3.04**
- Delta mean: **0.00**
- Improvement origin: `none` — Analysis only; no prediction was changed or rescored.
- Decision: `retain_parent`

**Research learning:** Only 20 of 96 children changed a forecast, and only two improved. The run supports closed-loop feasibility and two composable Discovery gains, while memory causality, width superiority, top-three value and generalization remain unmeasured.

**Used next:** Freeze 3.04, stop the exact recipe, and preregister mechanism transfer, matched memory and equal-budget search ablations before opening heldout.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/079-point-in-time-closed-loop-analysis.json` (`b4d4d2d4f1f3524e1d540a0f802455531c5fe84c3266271e872ee111eaf0ddef`)

## Level 61: NeurIPS-aligned claim, evaluation matrix and reproducibility plan

- Prediction parent: `point-in-time-level6-parent@3.04`
- Memory trigger: The closed-loop analysis identified an honest pilot result but had not yet been calibrated against current venue requirements and recent accepted-paper evaluation practice.
- Score: **3.04**
- Delta mean: **0.00**
- Improvement origin: `none` — Research design and paper alignment only; no prediction was changed or rescored.
- Decision: `retain_parent`

**Research learning:** The auditable loop is the strongest prospective contribution, while the present score is insufficient as a main-conference result without repeated runs, strong baselines, isolated memory and retrieval ablations, multiple development slices and paired uncertainty.

**Used next:** Freeze the pilot and execute a preregistered mechanism-transfer test before any new same-panel search; keep heldout sealed until the full matrix is fixed.

Evidence: `research/market_rsi/experiments/round18_16x3/evidence/080-neurips-2026-readiness.json` (`26cc55b16e6fa44d0626fc14e854eed41ac88191e6ea48f22f279d7263a9aa7d`)

