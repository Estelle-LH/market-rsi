"""Build a reproducible, aggregate-only audit of the Round 18 Discovery work.

The audit intentionally reads only already-produced aggregate result/receipt files.
It does not open the sealed evaluation panel or emit target answers.
"""

from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path


PREFIX_WIDTHS = (1, 2, 4, 8, 16)


def load_json(path):
    return json.loads(Path(path).read_text())


def score_text(value):
    return format(Decimal(str(value)), ".2f")


def outcome_scores(result):
    return [Decimal(item["score"]["mean"]) for item in result["outcomes"]]


def prefix_best(scores, widths=PREFIX_WIDTHS):
    if not scores:
        raise ValueError("At least one score is required")
    answer = {}
    for width in widths:
        if width < 1 or width > len(scores):
            raise ValueError("Prefix width is outside the score sequence")
        answer[str(width)] = score_text(max(scores[:width]))
    return answer


def aggregate_levels(level_results):
    distributions = Counter()
    levels = []
    advances = 0
    for index, result in enumerate(level_results, 1):
        if result["children_evaluated"] != 16 or len(result["outcomes"]) != 16:
            raise ValueError(f"Level {index} is not a complete 16-child level")
        if result["evaluation_scope"] != "reused_panel_discovery":
            raise ValueError(f"Level {index} is outside the reused Discovery panel")
        scores = outcome_scores(result)
        parent_record = result.get("root") or result.get("incumbent") or result.get("parent")
        if not isinstance(parent_record, dict) or "mean" not in parent_record:
            raise ValueError(f"Level {index} lacks a parent score")
        parent = Decimal(parent_record["mean"])
        best = max(scores)
        if best > parent:
            advances += 1
        distribution = Counter(score_text(value) for value in scores)
        distributions.update(distribution)
        levels.append({
            "level": index,
            "parent_score": score_text(parent),
            "best_score": score_text(best),
            "advanced_parent": best > parent,
            "score_distribution": dict(sorted(distribution.items(), reverse=True)),
            "selected_children": len(result["selected_node_ids"]),
        })
    return {
        "complete_levels": len(levels),
        "children_per_level": 16,
        "children_evaluated": 16 * len(levels),
        "levels_advancing_parent": advances,
        "levels_not_advancing_parent": len(levels) - advances,
        "aggregate_score_distribution": dict(sorted(distributions.items(), reverse=True)),
        "levels": levels,
    }


def post_champion_cost(events, first_sequence=43):
    selected = [event for event in events if event["sequence"] >= first_sequence]
    return {
        "first_sequence": first_sequence,
        "events": len(selected),
        "provider_cost_nano_usd": sum(event["cost_nano_usd"] for event in selected),
        "provider_cost_usd": f"{sum(event['cost_nano_usd'] for event in selected) / 1_000_000_000:.7f}",
        "discovery_advances": sum(event["prediction_decision"] == "discovery_advance" for event in selected),
    }


def build_audit(level_results, no_memory, memory_guided, ablation, overall,
                fragility, selection, events):
    search = aggregate_levels(level_results)
    no_memory_scores = outcome_scores(no_memory)
    memory_scores = outcome_scores(memory_guided)
    if no_memory["children_evaluated"] != 16 or memory_guided["children_evaluated"] != 16:
        raise ValueError("Memory comparison requires two complete 16-child results")
    mechanisms = []
    for item in ablation["ablations"]:
        mechanisms.append({
            "mechanism": item["mechanism"],
            "prediction_marginal_points": item["prediction_marginal_points"],
            "strict_marginal_points": item["strict_marginal_points"],
        })
    return {
        "schema": "round18_insample_paper_audit_v1",
        "status": "COMPLETE",
        "scope": {
            "panel": "reused_25_company_125_target_discovery",
            "in_sample": True,
            "heldout_opened": False,
            "confirmation_claim": False,
        },
        "score_summary": {
            "advisor_reproduced_start": overall["advisor_reproduced_start"],
            "final_discovery": overall["final_discovery"],
            "strict_final": overall["strict_final"],
            "total_gain_from_advisor_start": overall["total_gain_from_advisor_start"],
            "exactly_attributed_segment": overall["this_session_gain"],
            "attribution_boundary": "Only the 3.70 to 3.80 segment is exactly attributed to the four accepted mechanisms.",
        },
        "search_sequence": search,
        "search_width_diagnostic": {
            "widths": list(PREFIX_WIDTHS),
            "no_prior_memory_prefix_best": prefix_best(no_memory_scores),
            "memory_guided_redesign_prefix_best": prefix_best(memory_scores),
            "interpretation": "The 16-child capacity alone did not create an advance; the winning redesigned mechanism appeared in the first Level-2 child.",
            "randomized_width_ablation": False,
        },
        "memory_pilot": {
            "no_prior_memory_best": score_text(max(no_memory_scores)),
            "memory_guided_redesign_best": score_text(max(memory_scores)),
            "observed_difference": score_text(max(memory_scores) - max(no_memory_scores)),
            "causal_memory_claim_allowed": False,
            "confound": "The memory-guided condition also redesigned the candidate family into conditional gates.",
        },
        "top3_frontier": {
            "selected_slots_over_14_levels": sum(level["selected_children"] for level in search["levels"]),
            "immediate_score_gain_attributable_to_top3": False,
            "interpretation": "Top-3 preserved mechanism diversity; the observed champion score is still determined by top-1.",
        },
        "accepted_mechanisms": {
            "count": len(mechanisms),
            "mechanisms": mechanisms,
            "sum_prediction_marginal_points": ablation["sum_prediction_marginal_points"],
            "sum_strict_marginal_points": ablation["sum_strict_marginal_points"],
            "exact_additive_attribution": ablation["exact_additive_attribution"],
            "fragility": fragility["rules"],
        },
        "selection_geometry": selection,
        "post_380_model_spend": post_champion_cost(events),
        "scientific_conclusion": {
            "supported": [
                "The reused Discovery panel improved from 3.52 to 3.80.",
                "Four local mechanisms exactly account for the final 3.70 to 3.80 segment.",
                "After 3.80, tested evidence, proof, bridge, consensus, and walk-forward recipes did not improve the champion.",
            ],
            "not_supported": [
                "Memory alone caused the observed improvement.",
                "Sixteen children are superior to a smaller search width.",
                "Top-3 frontier retention improves prediction accuracy.",
                "The 3.80 score generalizes to unseen companies or an unopened panel.",
            ],
        },
    }


def render_markdown(audit):
    search = audit["search_sequence"]
    score = audit["score_summary"]
    cost = audit["post_380_model_spend"]
    lines = [
        "# Round 18 in-sample paper audit",
        "",
        "> Scope: reused 25-company / 125-target Discovery panel. The sealed evaluation was not opened.",
        "",
        "## Headline results",
        "",
        "| Result | Value | Claim boundary |",
        "|---|---:|---|",
        f"| Advisor reproduced start | {score['advisor_reproduced_start']['mean']} ({score['advisor_reproduced_start']['points']} points) | Discovery only |",
        f"| Final Discovery champion | {score['final_discovery']['mean']} ({score['final_discovery']['points']} points) | Discovery only |",
        f"| Strict branch | {score['strict_final']['mean']} ({score['strict_final']['points']} points) | Same reused panel |",
        f"| Total observed gain | +{score['total_gain_from_advisor_start']['mean']} / +{score['total_gain_from_advisor_start']['points']} points | Not all mechanism-attributed |",
        f"| Exactly attributed segment | +{score['exactly_attributed_segment']['mean']} / +{score['exactly_attributed_segment']['points']} points | Four accepted mechanisms |",
        "",
        "## In-sample search diagnostics",
        "",
        f"- Complete 16-child levels: **{search['complete_levels']}**.",
        f"- Child evaluations: **{search['children_evaluated']}**.",
        f"- Levels that beat their parent: **{search['levels_advancing_parent']}**; levels that did not: **{search['levels_not_advancing_parent']}**.",
        f"- Top-3 retained branch slots: **{audit['top3_frontier']['selected_slots_over_14_levels']}**. This preserves diversity but does not establish an accuracy gain.",
        "",
        "### Search-width diagnostic (ordered prefix, not a randomized ablation)",
        "",
        "| Prefix children observed | 1 | 2 | 4 | 8 | 16 |",
        "|---|---:|---:|---:|---:|---:|",
        "| No prior memory | " + " | ".join(audit["search_width_diagnostic"]["no_prior_memory_prefix_best"][str(x)] for x in PREFIX_WIDTHS) + " |",
        "| Memory-guided redesign | " + " | ".join(audit["search_width_diagnostic"]["memory_guided_redesign_prefix_best"][str(x)] for x in PREFIX_WIDTHS) + " |",
        "",
        "The winning Level-2 mechanism appeared in child 1. Therefore this run does not show that width 16 caused the gain.",
        "",
        "### Memory pilot",
        "",
        f"No-prior-memory best: **{audit['memory_pilot']['no_prior_memory_best']}**; memory-guided redesign best: **{audit['memory_pilot']['memory_guided_redesign_best']}**. "
        "The difference is suggestive, but not causal, because the candidate family also changed.",
        "",
        "## Accepted mechanisms in the exactly attributed segment",
        "",
        "| Mechanism | Prediction points | Strict points |",
        "|---|---:|---:|",
    ]
    for item in audit["accepted_mechanisms"]["mechanisms"]:
        lines.append(f"| `{item['mechanism']}` | +{item['prediction_marginal_points']} | +{item['strict_marginal_points']} |")
    lines += [
        "",
        f"The four effects sum exactly to **+{audit['accepted_mechanisms']['sum_prediction_marginal_points']} points** in Prediction and Strict.",
        "",
        "## Cost and stopping evidence after 3.80",
        "",
        f"Logged model spend after the 3.80 research phase began: **${cost['provider_cost_usd']}**; Discovery advances: **{cost['discovery_advances']}**.",
        "The later evidence-gating, proof, bridge, consensus, and walk-forward experiments produced ties or losses. This is evidence for a stopping rule, not a prediction gain.",
        "",
        "## Claim boundary",
        "",
        "This audit supports a Discovery result and exact local attribution for the last +2.5 points. It does not support unseen-company generalization, a causal memory effect, a causal width effect, or a benefit from retaining top-3. Those require prospective matched experiments and one final unopened evaluation.",
        "",
    ]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--event-log", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-md", type=Path, required=True)
    args = parser.parse_args(argv)
    root = args.artifact_root
    levels = [load_json(root / f"round18-advisor330-level{i}-20261201" / "result.json") for i in range(1, 15)]
    audit = build_audit(
        levels,
        load_json(root / "round18-no-memory-ablation-level1-20261204" / "result.json"),
        load_json(root / "round18-advisor330-level2-20261201" / "result.json"),
        load_json(root / "round18-advisor352-champion-ablation-20261202.json"),
        load_json(root / "round18-advisor352-overall-progress-decomposition-20261202.json"),
        load_json(root / "round18-advisor352-accepted-rule-fragility-20261202.json"),
        load_json(root / "round18-advisor352-selection-pressure-20261202.json"),
        [json.loads(line) for line in args.event_log.read_text().splitlines() if line.strip()],
    )
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n")
    args.output_md.write_text(render_markdown(audit))


if __name__ == "__main__":
    main()
