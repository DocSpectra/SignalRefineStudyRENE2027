"""Aggregate the saved per-question scores for the three lightweight comparisons."""

import argparse
import gzip
import hashlib
import json
import sys
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from statistics import mean


CONDITIONS = {
    "baseline": "Unchanged",
    "lightweight_only": "Standard",
    "lightweight_density": "Density-ranked",
    "no_context": "No context",
}
RETRIEVAL = (
    ("rag_lexical_topk", "evidence_recall_at_k"),
    ("rag_lexical_topk", "mrr_at_k"),
    ("rag_lexical_topk", "ndcg_at_k"),
    ("rag_graph_ranked_expand", "evidence_recall_at_k"),
    ("rag_graph_ranked_expand", "mrr_at_k"),
    ("rag_graph_ranked_expand", "ndcg_at_k"),
)
SYNTHESIS = ("synth_answer_token_f1", "synth_bertscore_f1")
CORPORA = (("argo", "Argo CD", 32), ("elasticsearch", "Elasticsearch", 47), ("vscode", "VS Code", 104))


def read_rows(path, source=None):
    data = gzip.decompress(path.read_bytes())
    if source is not None and hashlib.sha256(data).hexdigest() != source["sha256_uncompressed"]:
        raise ValueError(f"Score digest mismatch: {path}")
    return [json.loads(line) for line in data.splitlines() if line]


def measure(values, expected_questions):
    if len(values) != expected_questions:
        raise ValueError(f"Expected {expected_questions} questions, got {len(values)}")
    scored = [x for x in values.values() if x is not None]
    if not scored:
        return "unavailable"
    rounded = Decimal(str(mean(scored))).quantize(Decimal("0.00001"), rounding=ROUND_HALF_UP)
    return f"{rounded:.5f}" if len(scored) == expected_questions else f"{rounded:.5f} ({len(scored)}/{expected_questions})"


def add_scores(destination, scores):
    for r in scores:
        series = destination[r["condition"], r["retriever"], r["metric"]]
        if r["query_id"] in series:
            raise ValueError(f"Duplicate metric and query: {r['metric']} {r['query_id']}")
        series[r["query_id"]] = r["value"]


def corpus_rows(study, index, corpus, display, questions, original_synthesis):
    case = f"s061-{corpus}"
    directory = study / "runs" / case
    catalog = index["runs"][case]
    scores = read_rows(directory / "per-query-scores.v1.jsonl.gz", catalog["reports"]["per-query-scores.v1.jsonl"])
    dose = {
        r["condition"]: r
        for r in read_rows(directory / "dose.v1.jsonl.gz", catalog["reports"]["dose.v1.jsonl"])
    }
    main = defaultdict(dict)
    add_scores(main, scores)
    synthesis = main
    if not original_synthesis and "s062" in catalog:
        synthesis = defaultdict(dict)
        add_scores(synthesis, read_rows(directory / "corrected-synthesis-scores.jsonl.gz"))
    elif not original_synthesis and index["state"] == "corrected" and corpus != "argo":
        raise ValueError(f"Corrected synthesis scores missing: {case}")
    for condition, label in CONDITIONS.items():
        if condition == "no_context":
            support, rank_values, synthesis_retriever = "", [""] * len(RETRIEVAL), "none"
        else:
            record = dose[condition]
            support = f"{record['support_documents_changed']}/{record['support_documents']}"
            rank_values = [measure(main[condition, retriever, metric], questions) for retriever, metric in RETRIEVAL]
            synthesis_retriever = "rag_lexical_topk"
        synth_values = [measure(synthesis[condition, synthesis_retriever, metric], questions) for metric in SYNTHESIS]
        yield [f"{display} ({questions})", label, support, *rank_values, *synth_values]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original-synthesis", action="store_true", help="show historical synthesis scores")
    args = parser.parse_args()
    study = Path(__file__).resolve().parent
    index = json.loads((study / "index.json").read_bytes())
    print(f"Study state: {index['state']}", file=sys.stderr)
    if index["state"] == "preview_pending_s062":
        print("Preview: synthesis uses the historical prompt.", file=sys.stderr)
    headers = (
        "Corpus", "Condition", "Support", "Flat recall@5", "Flat MRR@5", "Flat nDCG@5",
        "Graph recall@5", "Graph MRR@5", "Graph nDCG@5", "Token F1", "BERTScore F1",
    )
    print("| " + " | ".join(headers) + " |")
    print("| " + " | ".join("---" for _ in headers) + " |")
    for corpus in CORPORA:
        for row in corpus_rows(study, index, *corpus, args.original_synthesis):
            print("| " + " | ".join(row) + " |")


if __name__ == "__main__":
    main()
