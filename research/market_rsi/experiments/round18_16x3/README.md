# Round 18 16-to-3 research tree

This directory records the prospective implementation of a new search policy:
16 total children per level, global retention of at most three qualified nodes,
and explicit compatible multi-parent combinations in later levels.

This is currently an **offline engineering workspace**, not a live experiment
authority. It does not register money, create a provider credential, admit a
Source, create a runtime, or authorize an API call.

## Progress records

- `logs/events.jsonl` is the append-only, hash-chained machine log.
- `logs/RESEARCH-DIARY.md` is generated from that verified log in plain language.
- `event-inputs/` preserves the reviewed bodies used to append each initial
  implementation event. Chain fields and timestamps are assigned by the logger.

Verify the machine log and regenerate the diary with:

```sh
python3.12 tools/earnings_progress_log.py verify \
  --log research/market_rsi/experiments/round18_16x3/logs/events.jsonl

python3.12 tools/earnings_progress_log.py render \
  --log research/market_rsi/experiments/round18_16x3/logs/events.jsonl \
  --diary research/market_rsi/experiments/round18_16x3/logs/RESEARCH-DIARY.md
```

The records describe observable actions, evidence and decisions. They must not
contain credentials, protected payload bodies or hidden reasoning.

## Current implementation status

Completed and focused-tested:

- append-only hash-chained event log;
- deterministic plain-language diary;
- explicit harness/research/prediction/variance claim guards;
- exactly 16 total children per level;
- explicit one-to-three-parent lineage and compatible combination policy;
- sibling-isolated memory inputs;
- complete 16-outcome requirement before selection;
- global score-and-mechanism-diversity top-three selection;
- branch-only candidate lessons and selected-only shared-memory merging;
- explicit conflict records for differing accepted lessons.
- one complete 74-file synthetic level with real content hashes, 16 terminal
  outcomes, top-three selection and selected-memory merge.
- a 25-company/125-target Discovery contract with separate sealed confirmation;
- a fail-closed prospective live-admission contract covering Source, review,
  sealed input, finance, runtime, ownership, privacy, clocks and closure.
- a verified mode-0600 local bridge to all 40 historical archive artifacts;
- a candidate-independent Round18 root template bound to the reproduced 3.24
  reference without relabelling run variance as algorithmic improvement.

Pending:

- private clean-room materialization for historical artifact-bound regressions;
- Source review and reviewed live runtime integration;
- recipient credential, ledger, Docker and formal preflight;
- any paid or predictive experiment.

Run the current zero-cost focused suite with:

```sh
PYTHONPATH=tools:tests python3.12 -m unittest \
  tests/test_earnings_progress_log.py \
  tests/test_earnings_frontier16.py \
  tests/test_earnings_branch_memory.py \
  tests/test_earnings_frontier16_dryrun.py \
  tests/test_earnings_evaluation_protocol.py \
  tests/test_earnings_round18_live_admission.py \
  tests/test_earnings_live_admission.py \
  tests/test_earnings_round18_local_bridge.py \
  tests/test_earnings_round18_root_template.py
```

Expected result: 90 tests pass.

Create and independently re-verify the zero-cost materialized dry run with:

```sh
python3.12 tools/earnings_frontier16_dryrun.py create \
  --output /tmp/round18-16x3-dryrun \
  --source-commit "$(git rev-parse HEAD)"

python3.12 tools/earnings_frontier16_dryrun.py verify \
  --output /tmp/round18-16x3-dryrun
```

The checked-in example is `dryrun-level1/manifest.json`. Its scores and memory
lessons are explicitly synthetic: it proves the wiring closes, not that the
research or predictor improved.
