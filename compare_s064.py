"""Pair the six finished S064 reports by corpus, selector, reader, and question."""

import csv
import gzip
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path


CORPORA = {"argo": 32, "elasticsearch": 47, "vscode": 104}
SELECTORS = ("lightweight_only", "lightweight_density")
SEED = 391960843
FLAT = "rag_lexical_topk"
GRAPH = "rag_graph_ranked_expand"
SEARCH = ("rag_repo_search_agent", "rag_repo_search_agent_nolinks")
RANKED_METRICS = ("evidence_recall_at_k", "complete_support_at_k", "mrr_at_k",
                  "ndcg_at_k", "answer_token_f1", "bertscore_f1")
SEARCH_METRICS = ("snav_success_at_n", "snav_answer_token_f1", "snav_bertscore_f1")
SYNTHESIS_METRICS = ("synth_answer_token_f1", "synth_bertscore_f1")
MEASURES = (
    [("retrieval", reader, metric) for reader in (FLAT, GRAPH) for metric in RANKED_METRICS]
    + [("search_navigation", reader, metric) for reader in SEARCH for metric in SEARCH_METRICS]
    + [("synthesis", FLAT, metric) for metric in SYNTHESIS_METRICS]
)
FIELDS = ("corpus", "selector", "stage", "reader", "metric", "questions", "scored_pairs",
          "missing_control", "missing_directive", "baseline_scored_on_pairs", "baseline_mean",
          "control_mean", "directive_mean", "directive_minus_control", "wins", "ties", "losses",
          "unique_changed_query_ids")


def load_report(directory):
    path = directory / "per-query-scores.v1.jsonl.gz"
    payload = gzip.decompress(path.read_bytes())
    index = json.loads((directory.parents[1] / "index.json").read_bytes())
    digest = index["runs"][directory.name]["reports"]["per-query-scores.v1.jsonl"]["sha256_uncompressed"]
    if hashlib.sha256(payload).hexdigest() != digest:
        raise ValueError(f"Score digest mismatch in {path}")

    groups = {}
    for line in payload.splitlines():
        row = json.loads(line)
        measure = (row["stage"], row["retriever"], row["metric"])
        if measure not in MEASURES or row["condition"] not in ("baseline", *SELECTORS):
            continue
        if row["schema_version"] != "docspectra.per_query_scores.v1" or row["seed"] != SEED:
            raise ValueError(f"Unexpected score schema or seed in {path}")
        group = groups.setdefault((row["condition"], *measure), {})
        query = row["query_id"]
        if query in group:
            raise ValueError(f"Duplicate query {query} in {path}")
        value = row["value"]
        if row["value_kind"] == "score":
            if not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f"Invalid score for {query} in {path}")
        elif row["value_kind"] != "missing" or value is not None:
            raise ValueError(f"Unexpected missing-score representation for {query} in {path}")
        group[query] = (row["document_id_policy"], value)
    return groups


def compare(control, directive, corpus, question_count):
    expected = set(control[("baseline", "retrieval", FLAT, "evidence_recall_at_k")])
    if len(expected) != question_count:
        raise ValueError(f"Expected {question_count} questions for {corpus}, found {len(expected)}")
    for selector in SELECTORS:
        for stage, reader, metric in MEASURES:
            key = (stage, reader, metric)
            baseline = control.get(("baseline", *key), {})
            original = control.get((selector, *key), {})
            treatment = directive.get((selector, *key), {})
            for group in (baseline, original, treatment):
                if group and set(group) != expected:
                    raise ValueError(f"Questions differ for {corpus}/{selector}/{key}")

            values = []
            missing_original = missing_treatment = 0
            for query in sorted(expected):
                rows = [group.get(query) for group in (baseline, original, treatment)]
                if len({row[0] for row in rows if row is not None}) > 1:
                    raise ValueError(f"Document ID policy differs for {corpus}/{query}/{key}")
                reference, left, right = (row[1] if row is not None else None for row in rows)
                missing_original += left is None
                missing_treatment += right is None
                if left is not None and right is not None:
                    values.append((query, reference, left, right))

            deltas = [(query, right - left) for query, _, left, right in values]
            wins = sum(delta > 1e-12 for _, delta in deltas)
            losses = sum(delta < -1e-12 for _, delta in deltas)
            baseline_scores = [reference for _, reference, _, _ in values if reference is not None]
            yield {
                "corpus": corpus, "selector": selector, "stage": stage, "reader": reader, "metric": metric,
                "questions": question_count, "scored_pairs": len(values), "missing_control": missing_original,
                "missing_directive": missing_treatment, "baseline_scored_on_pairs": len(baseline_scores),
                "baseline_mean": statistics.mean(baseline_scores) if baseline_scores else None,
                "control_mean": statistics.mean(left for _, _, left, _ in values) if values else None,
                "directive_mean": statistics.mean(right for _, _, _, right in values) if values else None,
                "directive_minus_control": statistics.mean(delta for _, delta in deltas) if deltas else None,
                "wins": wins, "ties": len(values) - wins - losses, "losses": losses,
                "unique_changed_query_ids": " ".join(query for query, delta in deltas if abs(delta) > 1e-12),
            }


def main():
    root = Path(__file__).resolve().parent
    comparison = []
    for corpus, count in CORPORA.items():
        control = load_report(root / "runs" / f"s064-{corpus}-control")
        directive = load_report(root / "runs" / f"s064-{corpus}-imperative")
        comparison.extend(compare(control, directive, corpus, count))
    writer = csv.DictWriter(sys.stdout, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(comparison)


if __name__ == "__main__":
    main()
