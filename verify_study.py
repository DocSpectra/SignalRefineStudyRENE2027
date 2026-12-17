"""Verify the release inventory and reconstruct the main study results offline."""

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import compare_s064
import summarize_table as table


ROOT = Path(__file__).resolve().parent
SELECTORS = ("lightweight_only", "lightweight_density")
MODES = ("links", "nolinks")
CORPORA = {"argo": 32, "elasticsearch": 47, "vscode": 104}


def rows(path, manifest=None):
    return table.read_rows(ROOT / path, manifest)


def verified_report(index, case, report):
    return rows(f"runs/{case}/{report}.gz", index["runs"][case]["reports"][report])


def inventory():
    entries = {}
    for line in (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, path = line.split("  ", 1)
        file = ROOT / path
        assert file.resolve().is_relative_to(ROOT) and not file.is_symlink() and path not in entries, path
        assert hashlib.sha256(file.read_bytes()).hexdigest() == digest, path
        entries[path] = digest
    actual = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*")
              if p.is_file() and ".git" not in p.relative_to(ROOT).parts and "__pycache__" not in p.relative_to(ROOT).parts}
    assert actual == set(entries) | {"SHA256SUMS"}, actual.symmetric_difference(set(entries) | {"SHA256SUMS"})
    return len(entries)


def density_pairs(scores):
    cases = defaultdict(dict)
    fields = ("seed", "stage", "retriever", "metric", "query_id")
    for row in scores:
        if row["condition"] in SELECTORS:
            key = tuple(row[field] for field in fields)
            assert row["condition"] not in cases[key]
            cases[key][row["condition"]] = row
    for key, group in sorted(cases.items()):
        left, right = (group.get(cond, {}) for cond in SELECTORS)
        lv, rv = left.get("value"), right.get("value")
        lk, rk = left.get("value_kind", "missing"), right.get("value_kind", "missing")
        yield dict(zip(fields, key), historical_value=lv, density_value=rv, historical_kind=lk,
                   density_kind=rk, delta=rv - lv if lk == rk == "score" else None)


def primary_results(index, target):
    checks = {"table_i": [], "figure_4": {}, "paired_rows": {}}
    search = Counter()
    for row in rows("runs/s063/paired-search.jsonl.gz"):
        for arm, metrics in row["arms"].items():
            search[row["corpus"], row["mode"], arm] += metrics["success"]
    queue = defaultdict(set)
    for row in rows("audits/primary-candidate-screen.jsonl.gz"):
        queue[row["corpus"], row["condition"]].add(row["candidate_id"])
    for corpus, display, count in table.CORPORA:
        case = f"s061-{corpus}"
        scores = verified_report(index, case, "per-query-scores.v1.jsonl")
        if corpus in ("elasticsearch", "vscode"):
            for row in scores:
                reader = row["retriever"]
                if row["condition"] not in ("baseline", *SELECTORS) or row["metric"] != "snav_success_at_n":
                    continue
                if reader == "rag_repo_search_agent":
                    search[corpus, "links", row["condition"]] += row["value"] or 0
                elif reader == "rag_repo_search_agent_nolinks" and corpus == "elasticsearch":
                    search[corpus, "nolinks", row["condition"]] += row["value"] or 0
        paired = list(density_pairs(scores))
        relative = f"runs/{case}/lightweight-density-paired.v1.jsonl.gz"
        assert paired == rows(relative), case
        checks["paired_rows"][corpus] = len(paired)
        if target is not None:
            directory = target / corpus
            directory.mkdir(parents=True, exist_ok=True)
            with (directory / "lightweight-density-paired.v1.jsonl").open("w", encoding="utf-8", newline="\n") as out:
                out.writelines(json.dumps(r, sort_keys=True, allow_nan=False) + "\n" for r in paired)
        table_rows = list(table.corpus_rows(ROOT, index, corpus, display, count, False))
        assert all(len(queue[corpus, arm]) == 60 for arm in SELECTORS)
        hits = [round(5 * sum(row["delta"] for row in paired if row["retriever"] == provider and
                             row["metric"] == "evidence_recall_at_k" and row["delta"] is not None))
                for provider in ("rag_lexical_topk", "rag_graph_ranked_expand")]
        checks["figure_4"][corpus] = {"candidates_replaced_of_60": len(queue[corpus, SELECTORS[1]] - queue[corpus, SELECTORS[0]]),
                                      "labeled_pages_edited": [int(row[2].split("/")[0]) for row in table_rows[1:3]],
                                      "net_top_five_hits_flat_graph": hits}
        for arm, row in zip(("baseline", *SELECTORS, "no_context"), table_rows):
            counts = [search[corpus, mode, arm] for mode in MODES] if arm != "no_context" else []
            checks["table_i"].append(row + counts)
    return checks


def intersects(left, right):
    return any(a < d and c < b for a, b in left for c, d in right)


def audit_counts():
    cohort = Counter()
    applied = rows("audits/primary-candidate-screen.jsonl.gz")
    dispositions = rows("audits/manual-dispositions.jsonl.gz")
    primary_dispositions = [r for r in dispositions if r["cohort"] == "S061"]
    for file in ("s064-argo-elasticsearch-candidate-screen", "s064-vscode-candidate-screen"):
        for row in rows(f"audits/{file}.jsonl.gz"):
            arm = row["arm"]
            cohort[arm, "queued"] += 1
            cohort[arm, "applied"] += row["applied"]
            cohort[arm, "section_replacements"] += row["applied"] and row["action"] == "replace_section_v1"
    exposure = {}
    for report in rows("audits/synthesis-passage-offsets.jsonl.gz"):
        corpus, cond, query = (report[k] for k in ("corpus", "condition", "query_id"))
        key = (corpus, cond, query)
        assert key not in exposure and cond in SELECTORS
        position = 0
        body_changed = heading_changed = edited_page = False
        for passage in report["passages"]:
            changes = passage["added_or_replaced_raw_spans"]
            assert not changes or passage["edited_page"]
            body = intersects(changes, passage["delivered_nonspace_raw_spans"])
            heading = intersects(changes, passage["heading_visible_nonspace_raw_spans"])
            assert body == passage["body_change_delivered"] and heading == passage["heading_change_delivered"]
            available = max(0, report["delivered_body_characters"] - position)
            assert passage["delivered_characters"] == min(passage["normalized_characters"], available)
            position += passage["normalized_characters"] + 1
            body_changed |= body
            heading_changed |= heading
            edited_page |= passage["edited_page"]
        assert report["delivered_body_characters"] <= report["max_body_characters"] == 1500
        exposure[key] = (edited_page, body_changed or heading_changed)
    for corpus, count in CORPORA.items():
        for condition in SELECTORS:
            assert sum(key[:2] == (corpus, condition) for key in exposure) == count
    return {"primary": {"queued": len(applied), "applied": sum(r["applied"] for r in applied),
                        "distinct_applied_findings": len({(r["corpus"], f["finding_id"]) for r in applied if r["applied"] for f in r["findings"]}),
                        "manually_reviewed": len(primary_dispositions), "confirmed_repairs": sum(r["confirmed_repair"] for r in primary_dispositions),
                        "synthesis_prompts": len(exposure), "prompts_from_edited_pages": sum(e for e, _ in exposure.values()),
                        "prompts_with_changed_wording": sum(c for _, c in exposure.values())},
            "matched_prompt": {arm: {kind: cohort[arm, kind] for kind in ("queued", "applied", "section_replacements")}
                               for arm in ("control", "imperative")}}


def matched_prompt_results():
    return [row for corpus, count in CORPORA.items() for row in compare_s064.compare(
        compare_s064.load_report(ROOT / "runs" / f"s064-{corpus}-control"),
        compare_s064.load_report(ROOT / "runs" / f"s064-{corpus}-imperative"), corpus, count)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-paired", type=Path, help="write reconstructed paired JSONL outside the archive checkout")
    args = parser.parse_args()
    if args.write_paired and args.write_paired.resolve().is_relative_to(ROOT):
        parser.error("Choose a paired-report output directory outside the archive checkout.")
    files = inventory()
    index = json.loads((ROOT / "index.json").read_bytes())
    checks = primary_results(index, args.write_paired)
    checks.update(audit_counts())
    assert checks["primary"] == {"queued": 360, "applied": 271, "distinct_applied_findings": 276,
                                 "manually_reviewed": 11, "confirmed_repairs": 0, "synthesis_prompts": 366,
                                 "prompts_from_edited_pages": 75, "prompts_with_changed_wording": 1}, checks["primary"]
    assert list(checks["matched_prompt"].values()) == [{"queued": 360, "applied": 270, "section_replacements": 12},
                                                     {"queued": 360, "applied": 253, "section_replacements": 50}]
    checks["s064"] = matched_prompt_results()
    checks["inventoried_files"] = files
    print(json.dumps(checks, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
