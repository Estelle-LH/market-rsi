"""Create a mode-0600 local bridge from the verified Round17 archive.

The bridge contains local paths and therefore must stay outside Git.  The
returned receipt contains counts and hashes but no paths, credentials or private
artifact bodies.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import subprocess
import tempfile


SCHEMA = "round18_local_artifact_bridge_v1"
MANIFEST_SCHEMA = "round17_local_artifact_manifest_v1"
REQUIRED_ARTIFACTS = {
    "frozen_candidate", "fresh_comparison", "candidate_R", "candidate_H",
    "clean_slate_authority", "parent_basis", "round0_comparator", "frozen_split",
    "sealed_researcher_copy", "sealed_harness_copy", "sealed_scorer_copy",
    "sealed_qa_copy", "sealed_forecaster_copy", "closure_v4", "fresh_finalizer",
    "public_environment", "public_summary", "budget_amendment",
    "model_budget_amendment", "additional_budget_amendment",
}
CLASSIFICATIONS = {"public", "local_private", "local_control"}


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _regular(path):
    path = Path(path)
    return path.is_absolute() and path.resolve() == path and path.is_file() and not path.is_symlink()


def _executable(path):
    path = Path(path)
    resolved = path.resolve()
    return path.is_absolute() and path.is_file() and resolved.is_file() and not resolved.is_symlink()


def _read_manifest(path):
    path = Path(path).resolve()
    if not path.is_file() or path.is_symlink():
        raise ValueError("Local manifest must be a regular file")
    try:
        manifest = json.loads(path.read_text())
    except json.JSONDecodeError:
        raise ValueError("Local manifest must be valid JSON") from None
    if manifest.get("schema") != MANIFEST_SCHEMA:
        raise ValueError("Unsupported local manifest schema")
    return path, manifest


def verify_manifest(path):
    manifest_path, manifest = _read_manifest(path)
    source = Path(manifest["source"]["path"])
    if not source.is_absolute() or not source.is_dir():
        raise ValueError("Historical Source directory is unavailable")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=source, check=True,
                          capture_output=True, text=True).stdout.strip()
    if head != manifest["source"]["commit"]:
        raise ValueError("Historical Source commit differs")
    if (subprocess.run(["git", "diff", "--quiet"], cwd=source).returncode != 0
            or subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=source).returncode != 0):
        raise ValueError("Historical Source tracked files are dirty")
    python = Path(manifest["python"]["path"])
    if not _executable(python) or _sha(python) != manifest["python"]["sha256"]:
        raise ValueError("Pinned Python binding differs")
    credential = Path(manifest["credential"]["path"])
    if not _regular(credential):
        raise ValueError("Credential file is not a safe regular file")
    info = credential.stat()
    if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o600:
        raise ValueError("Credential file must be owner-only mode 0600")
    entries = [line.split("=", 1)[1].strip() for line in credential.read_text().splitlines()
               if line.startswith("OPENAI_API_KEY=")]
    if len(entries) != 1 or not entries[0] or any(character.isspace() for character in entries[0]):
        raise ValueError("Credential file shape differs")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, list) or not artifacts:
        raise ValueError("Local artifact list required")
    names = [item.get("name") for item in artifacts if isinstance(item, dict)]
    if len(names) != len(artifacts) or len(set(names)) != len(names):
        raise ValueError("Local artifact names must be complete and unique")
    if not REQUIRED_ARTIFACTS <= set(names):
        raise ValueError("Local archive is missing a required Round18 bridge artifact")
    for item in artifacts:
        if (set(item) != {"name", "path", "sha256", "classification"}
                or item["classification"] not in CLASSIFICATIONS
                or not _regular(item["path"]) or _sha(item["path"]) != item["sha256"]):
            raise ValueError(f"Artifact binding differs for {item.get('name', 'unknown')}")
    ledger = Path(manifest["ledger"]["path"])
    if not _regular(ledger):
        raise ValueError("Sole ledger is not a safe regular file")
    with sqlite3.connect(ledger.as_uri() + "?mode=ro", uri=True) as database:
        tables = {row[0] for row in database.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"config", "requests", "concurrent_request_owners"} <= tables:
            raise ValueError("Sole ledger schema differs")
        pending = database.execute(
            "SELECT COUNT(*) FROM requests WHERE status NOT IN ('settled','settled_upper_bound')"
        ).fetchone()[0]
    if pending != 0:
        raise ValueError("Sole ledger has pending requests")
    return manifest_path, manifest


def _atomic_private_write(path, value):
    path = Path(path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    try:
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(json.dumps(value, sort_keys=True, separators=(",", ":")).encode() + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        os.chmod(path, 0o600)
    except BaseException:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def create_bridge(manifest_path, output_path):
    manifest_path, manifest = verify_manifest(manifest_path)
    output = Path(output_path).resolve()
    source = Path(manifest["source"]["path"]).resolve()
    try:
        output.relative_to(source)
    except ValueError:
        pass
    else:
        raise ValueError("Round18 bridge must remain outside the historical Source checkout")
    bridge = {
        "schema": SCHEMA,
        "status": "VERIFIED_IDLE",
        "origin_manifest_sha256": _sha(manifest_path),
        "source": manifest["source"],
        "python": manifest["python"],
        "credential": manifest["credential"],
        "ledger": manifest["ledger"],
        "artifacts": sorted(manifest["artifacts"], key=lambda item: item["name"]),
        "history_preserved": True,
        "copies_created": False,
        "heldout_opened": False,
    }
    _atomic_private_write(output, bridge)
    counts = {classification: sum(item["classification"] == classification
                                  for item in bridge["artifacts"])
              for classification in sorted(CLASSIFICATIONS)}
    return {"schema": "round18_local_bridge_public_receipt_v1",
            "status": bridge["status"], "bridge_sha256": _sha(output),
            "source_commit": bridge["source"]["commit"],
            "artifacts_bound": len(bridge["artifacts"]),
            "classification_counts": counts, "pending_requests": 0,
            "credential_shape_verified": True, "paths_emitted": False,
            "copies_created": False, "heldout_opened": False}


def verify_bridge(path):
    path = Path(path).resolve()
    if not _regular(path) or stat.S_IMODE(path.stat().st_mode) != 0o600:
        raise ValueError("Round18 bridge must be a regular mode-0600 file")
    bridge = json.loads(path.read_text())
    fields = {"schema", "status", "origin_manifest_sha256", "source", "python",
              "credential", "ledger", "artifacts", "history_preserved",
              "copies_created", "heldout_opened"}
    if (set(bridge) != fields or bridge["schema"] != SCHEMA
            or bridge["status"] != "VERIFIED_IDLE"
            or bridge["history_preserved"] is not True
            or bridge["copies_created"] is not False
            or bridge["heldout_opened"] is not False):
        raise ValueError("Exact verified local bridge required")
    # Reuse the same checks through an in-memory-equivalent temporary manifest.
    manifest = {"schema": MANIFEST_SCHEMA, "source": bridge["source"],
                "python": bridge["python"], "credential": bridge["credential"],
                "ledger": bridge["ledger"], "artifacts": bridge["artifacts"]}
    descriptor, temporary = tempfile.mkstemp(prefix="round18-bridge-verify-", suffix=".json")
    try:
        with os.fdopen(descriptor, "w") as stream:
            json.dump(manifest, stream)
        verify_manifest(temporary)
    finally:
        os.unlink(temporary)
    counts = {classification: sum(item["classification"] == classification
                                  for item in bridge["artifacts"])
              for classification in sorted(CLASSIFICATIONS)}
    return {"schema": "round18_local_bridge_public_receipt_v1",
            "status": bridge["status"], "bridge_sha256": _sha(path),
            "source_commit": bridge["source"]["commit"],
            "artifacts_bound": len(bridge["artifacts"]),
            "classification_counts": counts, "pending_requests": 0,
            "credential_shape_verified": True, "paths_emitted": False,
            "copies_created": False, "heldout_opened": False}


def _main(argv=None):
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    create = sub.add_parser("create")
    create.add_argument("--manifest", required=True)
    create.add_argument("--output", required=True)
    check = sub.add_parser("verify")
    check.add_argument("--bridge", required=True)
    args = parser.parse_args(argv)
    result = (create_bridge(args.manifest, args.output) if args.action == "create"
              else verify_bridge(args.bridge))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    _main()
