#!/usr/bin/env python3
"""Score three frozen public-history walk-forward children."""

from __future__ import annotations

import argparse
from decimal import Decimal
import hashlib
import importlib
import json
from pathlib import Path
import sys

from earnings_forecast_bridge_discovery import _score_summary
from earnings_public_walkforward_candidates import build_walkforward_candidates


PARENT_SHA256 = "b6dbb70ac59b4eeac36935de0b990ed0b3e69f2c49036ae22e28f257e3309286"
CHILDREN = {
    "level38-linear-trend": "walkforward_linear_trend",
    "level38-last-growth": "walkforward_last_growth",
    "level38-median-growth": "walkforward_median_growth",
}


def _sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _write(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(value, indent=2, sort_keys=True).encode() + b"\n"; path.write_bytes(raw)
    return {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest()}


def _values(record):
    return {row["target_id"]: str(row["predicted_value"]) for row in record["predictions"]}


def apply_method(packets, parent, mechanism):
    if mechanism not in CHILDREN.values(): raise ValueError("Frozen method required")
    result, audit = {}, {}
    for cik, record in parent.items():
        values = _values(record); rows=[]; ca={}
        for target in sorted(values):
            candidates = build_walkforward_candidates(
                question=packets[cik][target]["standard"], packet=packets[cik][target])
            chosen = next((row for row in candidates if row["mechanism"] == mechanism), None)
            value = chosen["value"] if chosen else values[target]
            rows.append({"target_id": target, "predicted_value": value})
            ca[target] = {"parent": values[target], "selected_value": value,
                          "mechanism": mechanism if chosen else None,
                          "changed": value != values[target]}
        result[cik]={"predictions":rows}; audit[cik]=ca
    return result,audit


def run(package,bundle,parent_path,proposal_path,output,source_commit):
    package,bundle,parent_path,proposal_path,output=map(lambda x:Path(x).resolve(),(package,bundle,parent_path,proposal_path,output))
    if output.exists() and any(output.iterdir()): raise ValueError("Output must be empty")
    if _sha(parent_path)!=PARENT_SHA256: raise ValueError("Exact parent required")
    proposal=json.loads(proposal_path.read_text())
    expected=[{"node_id":n,"mechanism":m} for n,m in CHILDREN.items()]
    if proposal.get("children")!=expected or proposal.get("status")!="FROZEN_BEFORE_DISCOVERY_SCORE": raise ValueError("Exact frozen proposal required")
    parent=json.loads(parent_path.read_text()); packets=json.loads((package/"filing-packets.json").read_text())
    output.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(package))
    try:
        coauthor=importlib.import_module("coauthor"); ps=coauthor.scores(bundle,parent); outcomes=[]
        for node,method in CHILDREN.items():
            candidate,audit=apply_method(packets,parent,method)
            changed=sum(r["changed"] for c in audit.values() for r in c.values())
            if changed!=1: raise ValueError("Each frozen method must change one target")
            cb=_write(output/"candidates"/f"{node}.json",candidate); ab=_write(output/"audits"/f"{node}.json",audit)
            outcomes.append({"node_id":node,"mechanism":method,"candidate":cb,"audit":ab,"score":_score_summary(ps,coauthor.scores(bundle,candidate),parent,candidate)})
    finally:
        if sys.path and sys.path[0]==str(package): sys.path.pop(0)
    best=min(outcomes,key=lambda r:(-Decimal(r["score"]["mean"]),r["node_id"])); advance=Decimal(best["score"]["mean"])>Decimal("3.80")
    result={"schema":"round18_walkforward_discovery_v1","stage":"discovery_complete","source_commit":source_commit,"proposal":{"path":str(proposal_path),"sha256":_sha(proposal_path)},"parent":{"id":"advisor352-full-discovery@3.80","mean":"3.80","candidate_sha256":PARENT_SHA256},"outcomes":outcomes,"best_node_id":best["node_id"],"best_score":best["score"],"prediction_champion_id":best["node_id"] if advance else "advisor352-full-discovery@3.80","decision":"advance_discovery" if advance else "retain_parent_and_archive_methods","evaluation_scope":"reused_25_company_125_target_discovery","heldout_opened":False,"provider_calls":0,"cost_nano_usd":0}
    _write(output/"result.json",result); return result


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("package","bundle","parent","proposal","output","source_commit"): p.add_argument("--"+n.replace("_","-"),required=True)
    a=p.parse_args(argv); r=run(a.package,a.bundle,a.parent,a.proposal,a.output,a.source_commit)
    print(json.dumps({k:r[k] for k in ("best_node_id","best_score","prediction_champion_id","decision","provider_calls","cost_nano_usd")},sort_keys=True))


if __name__=="__main__": main()
