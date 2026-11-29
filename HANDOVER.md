# Round 17 advisor handover (v3.1)

## Purpose and claim boundary

This handover supports two different tasks:

1. **Public architecture review.** The Git branch contains the reviewable source, frozen candidate programs, public-safe reproduction controls and documentation.
2. **Private execution reproduction.** A separate encrypted archive contains the fixed 25-company/125-target opened-Train snapshot, private evaluation inputs and historical closure evidence needed for a complete offline reproduction.

The encrypted archive is delivered privately and is **not** stored in this Git repository. It contains no API key and no mutable experiment ledger. A new paid run requires the recipient's own credential, ledger, Source review and reviewed runtime.

## Files and immutable identifiers

### Public Git handover

- repository: `https://github.com/Estelle-LH/market-rsi`
- branch: `codex/harness-incumbent-318-full-source`
- source snapshot embedded in the v3.1 transfer: `55f93b73afc0af972eef7dddce388939b41f144d`
- historical Source commit identity: `217b13e28cceaba628a5fe057f6860b56ecbd978`
- historical Source tree ID: `b0b18357fc541e04ac6c6b7b6012ab4326d06178`
- candidate ID: `2493840dd5316742386e4123999bb40ba8baac9cdb5251b216dbeed31fa26c74`
- R SHA-256: `75f698c2a138d6ddbc94b01c9f9eca3cd1d8043f8a3ac02ab24c1656bee06f54`
- H SHA-256: `6d80fa56d0625188f4357d791a725083a6bab75119c0736424516b3dc5681350`

### Private advisor transfer, delivered separately

- transfer file: `Round17-Advisor-Transfer-v3.1.zip`
- transfer SHA-256: `3bd85d95870256688e47f1aa3018a5aa9b2289a4ed4fdd26a05d74253fb766fd`
- encrypted archive SHA-256: `338a1a61a73aaff64613f64ad0c80e1cccdae558ec935219456f0bb56712df7f`

The passphrase must be sent through a different channel. Do not place the archive or passphrase in Git, ordinary email, shared chat history or a cloud folder without appropriate access controls.

## What has been independently exercised

The final v3.1 transfer was tested from only the transfer ZIP and passphrase in an isolated temporary directory with an empty `HOME`, a clean Python 3.12 virtual environment and no owner credential or ledger.

| check | observed result |
| --- | --- |
| package manifest | 7,912 / 7,912 private records verified |
| packaged-file checksum list | 8,715 / 8,715 files verified |
| personal absolute-path scan | zero hits |
| observed Python dependencies | 49 installed successfully |
| public Git bundle | independently cloned at `55f93b73...` |
| historical Source snapshot | independently reconstructed tree `b0b18357...` |
| offline validation | PASS |
| focused tests | 75 / 75 passed |
| aggregate | 25 companies, 125 targets, 81.0 points, mean 3.24 |
| historical aggregate | 79.5 points, mean 3.18 |
| attributed historical cost | $10.8757722 |
| API calls during clean-room test | zero |

The public Git bundle is standalone-cloneable for the public handover branch. The historical local repository was shallow, so the package does **not** claim complete parent history for `217b13e...`; instead it supplies the exact historical committed tree as a tar snapshot, raw commit metadata and recursive tree manifest. The reconstructed tree ID is verified exactly.

## Fast public-only inspection

```sh
git clone --branch codex/harness-incumbent-318-full-source --single-branch \
  https://github.com/Estelle-LH/market-rsi.git market-rsi-round17
cd market-rsi-round17
python3.12 reproduction/round17/verify.py
```

Expected output:

```text
Frozen R and H match their original SHA-256 and compile without executing candidate code.
```

This verifies the public candidate bindings. It does not contain the private fixed evaluation snapshot and therefore cannot by itself recompute the full 25-company score.

## Complete zero-cost reproduction from the private transfer

1. Verify the transfer ZIP before opening it:

   ```sh
   shasum -a 256 Round17-Advisor-Transfer-v3.1.zip
   ```

2. Unzip it, read `round17-advisor-private-reproduction-20261128-v3.1-DECRYPT.md`, decrypt the archive with the separately delivered passphrase, and extract it into a new directory.

3. From the extracted package root, use Python 3.12:

   ```sh
   python3.12 -m venv .venv
   . .venv/bin/activate
   python -m pip install -r \
     source-portable/reproduction/round17/kit/requirements-observed.txt
   python tools/verify_bundle.py
   PYTHON_BIN="$PWD/.venv/bin/python" tools/run_offline_validation.sh
   ```

Expected results:

- `tools/verify_bundle.py` reports `pass: true`, 7,912 verified records, no credential, no ledger and zero personal absolute-path hits;
- the public Git bundle clones and the historical snapshot reconstructs the expected tree ID;
- materialization succeeds but truthfully reports `live_admission: false`;
- the clean-room doctor reports `offline_ready: true` and `materialized_ready: true`;
- 75 focused tests pass;
- the aggregate reports 25 companies, 125 targets, 81.0 points, mean 3.24, historical mean 3.18 and cost $10.8757722.

The offline workflow makes no provider request and incurs no new cost.

## Scientific interpretation

The frozen historical candidate recorded 3.18. A later full-panel reproduction produced 3.24 using the same candidate, fixed panel and scorer. The `+0.06` is evidence of run/provider variance, **not** evidence of an algorithmic improvement. It should not be promoted as a new model result without controlled repeated evaluation on untouched evidence.

## Starting a new live reproduction

The package deliberately cannot authorize a paid run. The recipient must create four local items:

1. `runtime-state/provider-keys.env`, mode `0600`, containing the recipient's own authorized `OPENAI_API_KEY`;
2. `runtime-state/api-budget.sqlite3`, created and authorized through the recipient's supported control-plane process;
3. `runtime-state/PORTABLE-SOURCE-REVIEW.json`, a genuine independent review receipt for the exact materialized Source commit;
4. `runtime-state/runtime-reviewed.json`, a new reviewed runtime with a never-used run ID and a fresh full clock.

Example files are documentation only and must not be renamed to simulate approval. The original owner's ledger must not be copied.

After those items exist:

```sh
python tools/cleanroom_doctor.py --strict-live
```

The strict doctor should fail until all four recipient-created items and local runtime prerequisites are genuine. A doctor pass is still only an integrity check; formal admission requires the recipient's supported review/control-plane process.

Then run formal preflight against the exact runtime that would be launched:

```sh
SOURCE="$PWD/work/source"
PYTHONPATH="$SOURCE/tools:$SOURCE/tests:$SOURCE/research/market_rsi" \
  "$PWD/.venv/bin/python" -B "$SOURCE/tools/earnings_population_run.py" \
  --runtime "$PWD/runtime-state/runtime-reviewed.json" --preflight-only
```

Continue only after the exact preflight reports `PASS`. Run the same command without `--preflight-only`, formally close each window, settle all owned requests, require zero pending requests, and aggregate only verified closure rows.

Historical runtimes 242, 243 and 244 are closed evidence templates. Never relaunch them or reuse their clocks, IDs or mutable state.

## Contents of the private supplement

- complete portable source export and reproduction tools;
- frozen candidate descriptor and exact R/H programs;
- fixed opened-Train 25-company/125-target task snapshot;
- visible filing inputs, benchmark documents, opaque QA files, scorer and forecast adapter;
- historical comparison, formal closure evidence and reviewed runtime/input templates;
- all 14 runtime-referenced plans and authorities;
- adopted predecessor episode, benchmark manifest, pilot plan and runtime configuration;
- standalone public Git bundle and exact historical Source tree snapshot;
- relative artifact manifest, checksums, materializer, clean-room doctor and one-command offline validation.

## Security and research boundaries

The transfer excludes:

- all credentials and credential-store contents;
- the mutable authoritative ledger and active locks;
- private reasoning and unrelated experiment history;
- protected Dev/Final or heldout material outside the fixed opened-Train snapshot.

The evaluation snapshot is private research material. Keep it encrypted at rest, do not upload it to the public repository, and do not use it as an untouched holdout after inspection.

## Advisor acceptance checklist

- [ ] Transfer ZIP hash equals `3bd85d95870256688e47f1aa3018a5aa9b2289a4ed4fdd26a05d74253fb766fd`.
- [ ] Passphrase arrived through a separate channel.
- [ ] `tools/verify_bundle.py` passes with 7,912 records.
- [ ] `tools/run_offline_validation.sh` completes with 75 tests passing.
- [ ] Aggregate is 25 companies / 125 targets / 3.24, with historical 3.18.
- [ ] No API call is made during offline validation.
- [ ] Any future live run uses the advisor's own key, fresh ledger, new Source review and new reviewed runtime.
- [ ] The historical 3.18 and reproduced 3.24 are described as reproduction evidence, not a claimed model improvement.
