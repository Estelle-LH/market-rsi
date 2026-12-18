# Beyond Best-of-N: TRACE — paper reproduction guide

This document explains how to reproduce the paper evidence from a clean machine, from data layout through code execution and paper compilation.

## 1. What “reproduce” means here

The project has three distinct reproducibility levels. Do not collapse them into one claim.

| Level | What it verifies | Model calls | Private assets | Current status |
|---|---|---:|---:|---|
| Evidence audit | Recorded hashes, decisions, scores, imported roots, and lineage boundaries | 0 | Early-round archive and two advisor ZIPs | Tested and passing |
| Frozen score replay | Recomputes the 3.72, 3.74, 3.78, and 3.80 scores with the original scorer | 0 | Encrypted advisor archive | Tested and passing |
| Fresh rediscovery | Generates new hypotheses, evidence, and children from a frozen parent | Yes | Point-in-time data, scorer, ledger, provider access | A new experiment, not deterministic historical reproduction |

The archive does **not** prove one autonomous 3.00→3.80 chain. It now contains a parent-consistent 3.00→3.64 lineage and a separately supplied 3.34→3.80 advisor lineage. The 3.52→3.70 advisor segment remains an integration batch without one-factor attribution.

## 2. Required data and privacy boundary

### Public Git checkout

The checkout contains:

- research code and tests under `tools/` and `tests/`;
- checked-in trajectory evidence under `research/market_rsi/experiments/round18_16x3/evidence/`;
- public audit manifests under `research/market_rsi/experiments/round18_16x3/analysis/`;
- the manuscript source and analysis documents;
- no API keys, raw private scorer inputs, private QA, ledger, or heldout answers.

### Private advisor archive

The encrypted archive supplied separately must unpack into one directory containing:

- the historical early-round comparison archive;
- `Round17-Coauthor-Harness-3.30.zip`;
- `Round17-Coauthor-Harness-3.52.zip`;
- `round17-advisor-private-reproduction-20261128-v3.1/`;
- the five source receipts bound by `reproduction-ladder-local-assets.json`;
- the frozen 3.72, 3.74, 3.78, 3.80, and strict-3.72 candidate files at the manifest-relative paths.

The archive must not contain provider credentials. A fresh experimenter supplies their own API key and fresh ledger.

### Live-only inputs

A genuinely fresh model experiment additionally requires point-in-time public SEC/search evidence, a newly reviewed runtime configuration, a fresh run ID and clock, the original evaluation contract, and a provider credential. These are not needed for the zero-cost historical replay.

The sealed heldout evaluation is not part of Discovery reproduction and must remain unopened until the method and analysis are frozen.

## 3. Clean-machine setup

Tested research-replay environment: Python 3.14.8 on macOS. The historical Round 17 live harness used pinned Python 3.12; do not silently substitute one environment for the other.

```bash
git clone --branch codex/trace-paper-reproduction --single-branch \
  https://github.com/Estelle-LH/market-rsi.git trace-forecasting
cd trace-forecasting

python3.14 --version
```

The replay tools use the standard library. Paper compilation additionally needs Tectonic; PDF inspection uses Poppler.

```bash
tectonic --version
pdfinfo -v
```

Set machine-local paths without committing them:

```bash
export TRACE_PRIVATE_ROOT="/absolute/path/to/decrypted-advisor-archive"
export TRACE_LEGACY_ARCHIVE="$TRACE_PRIVATE_ROOT/edgar-population-20261016"
export TRACE_ADVISOR_330_ZIP="$TRACE_PRIVATE_ROOT/Round17-Coauthor-Harness-3.30.zip"
export TRACE_ADVISOR_352_ZIP="$TRACE_PRIVATE_ROOT/Round17-Coauthor-Harness-3.52.zip"
```

## 4. Verify the public evidence and historical bindings

Run from the repository root:

```bash
PYTHONPATH=tools python3.14 tools/earnings_reproduction_ladder.py verify \
  --manifest research/market_rsi/experiments/round18_16x3/analysis/reproduction-ladder-3.00-to-3.80.json \
  --legacy-archive "$TRACE_LEGACY_ARCHIVE" \
  --external-package "$TRACE_ADVISOR_330_ZIP" \
  --external-package "$TRACE_ADVISOR_352_ZIP"
```

Expected invariants:

- `checked_in_evidence_ok: true`;
- `legacy_rounds_ok: true` for all 17 early rounds;
- `external_packages_ok: true`;
- `evidence_replay_ready: true`;
- `scientific_claim: development-panel reproduction only; heldout remains unopened`;
- `full_source_recompute_ready: false`, because imported roots and the 3.52→3.70 attribution gap remain explicit.

## 5. Replay the frozen 3.72→3.80 scoring chain

The private root must contain the exact relative paths listed in:

`research/market_rsi/experiments/round18_16x3/analysis/reproduction-ladder-local-assets.json`

Run:

```bash
PYTHONPATH=tools python3.14 tools/earnings_local_score_replay.py \
  --manifest research/market_rsi/experiments/round18_16x3/analysis/reproduction-ladder-local-assets.json \
  --artifact-root "$TRACE_PRIVATE_ROOT"
```

Expected results:

| Frozen step | Points | Mean |
|---|---:|---:|
| latest-increment bridge | 93.0 / 125 | 3.72 |
| financing components | 93.5 / 125 | 3.74 |
| segment seasonality | 94.5 / 125 | 3.78 |
| exact period identity | 95.0 / 125 | 3.80 |
| conservative strict final | 93.0 / 125 | 3.72 |

Require `assets_ok`, `scores_ok`, `local_score_replay_ready`, and every hash/mean/points match to be true. This command makes no provider calls and does not open heldout data.

## 6. Run the focused regression tests

```bash
PYTHONPATH=tools python3.14 -m unittest \
  tests.test_earnings_reproduction_ladder \
  tests.test_earnings_local_score_replay \
  tests.test_earnings_progress_log \
  tests.test_earnings_evolution_trajectory \
  tests.test_earnings_advisor330_discovery \
  tests.test_earnings_advisor330_level2 \
  tests.test_earnings_advisor352_transfer_gate \
  tests.test_earnings_linked_334_to_380
```

These tests verify code contracts. Passing tests are engineering evidence, not prediction improvement.

## 7. Code-to-claim map

| Paper claim or artifact | Code / manifest |
|---|---|
| Baseline and historical decisions | `tools/earnings_reproduction_ladder.py` and `analysis/reproduction-ladder-3.00-to-3.80.json` |
| 3.30 width-16 tree | `tools/earnings_advisor330_discovery.py`, `tools/earnings_advisor330_level2.py` |
| Parent-consistent 3.34→3.80 chain | `tools/earnings_linked_334_to_380.py` |
| Frozen 3.72→3.80 score replay | `tools/earnings_local_score_replay.py` and `analysis/reproduction-ladder-local-assets.json` |
| Fresh point-in-time six-level loop | `tools/earnings_point_in_time_level1.py`, execution helpers, and preserved level receipts |
| Target/mechanism attribution | `analysis/target-mechanism-map.json` |
| Claim and limitation audit | `analysis/in-sample-paper-audit.json` |
| Paper source | `analysis/ADVISOR-NOVELTY-ANALYSIS-20261217.tex` |

## 8. Compile the paper

```bash
mkdir -p output/pdf
tectonic -X compile \
  research/market_rsi/experiments/round18_16x3/analysis/ADVISOR-NOVELTY-ANALYSIS-20261217.tex \
  --outdir output/pdf

pdfinfo output/pdf/ADVISOR-NOVELTY-ANALYSIS-20261217.pdf
```

Render all pages before release and inspect diagrams, tables, references, page numbers, and clipping:

```bash
mkdir -p tmp/paper-render
pdftoppm -png -r 140 \
  output/pdf/ADVISOR-NOVELTY-ANALYSIS-20261217.pdf \
  tmp/paper-render/page
```

## 9. What a new experiment must freeze before scoring

A fresh TRACE experiment is valid only if it freezes the following before consulting Discovery rewards:

1. exact parent hash and lineage status;
2. model and inference settings;
3. public-evidence cutoff and allowed sources;
4. proposal budget and tree policy;
5. memory visibility condition;
6. all child mechanisms, applicability gates, and abstention rules;
7. complete 125-target candidate portfolios;
8. scorer, aggregation, tie, and failure treatment;
9. budget, runtime, and stopping rule.

After scoring, preserve every child, including ties, harms, no-ops, abstentions, invalid runs, and costs. Report both best score and effective mechanism diversity. Re-score all earlier gains after composition to detect forgetting.

## 10. Paper claims that are and are not reproducible

### Supported now

- Historical scores and decisions are hash-bound and replayable.
- The private scorer reproduces 3.72→3.80 with zero model calls.
- A fresh six-level width-16 loop can execute from 3.00 and reached 3.04 in the recorded run.
- An earlier 3.56 bridge evaluated 64 children and found no improvement. A later residual-focused continuation froze and evaluated four additional 16-child levels: an accounting-identity level produced no changes, then point-in-time forecasting, sparse-history fallback, and validated mechanism combination advanced the same parent chain from 3.56 to 3.64.
- The 3.80 result is a reused 25-company, 125-target Discovery result.

### Not supported now

- One autonomous 3.00→3.80 parent-child chain. The longest verified autonomous chain currently ends at 3.64.
- One-factor attribution of the 3.52→3.70 integration gain.
- Causal superiority of memory, width 16, or top-three retention.
- Generalization to unseen companies or periods.
- Deterministic rediscovery of 3.80 from fresh provider sampling.

## 11. Release checklist

- [ ] Git commit and branch are recorded.
- [ ] Public manifests pass.
- [ ] Private archive hashes pass.
- [ ] Frozen score replay returns 3.72, 3.74, 3.78, and 3.80.
- [ ] Focused tests pass.
- [ ] No key, ledger, QA, raw private scorer input, or heldout answer is tracked.
- [ ] Paper PDF is rendered and visually inspected.
- [ ] The paper labels imported roots, Discovery results, and unsupported claims correctly.

If any invariant fails, stop and report the mismatch. Do not repair a historical artifact in place or substitute a new asset while retaining the old claim.
