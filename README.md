# SignalRefine study archive

This archive accompanies *SignalRefine* in the ICPC 2027 Replications and Negative Results track. The study traces documentation edits on Argo CD, Elasticsearch, and VS Code from candidate selection through ranked retrieval, answer synthesis, and reader navigation. See the [immutable SignalRefine 0.1.0 source](https://github.com/docspectra/signalrefine/tree/58416b2e5fa24b20423fa039bc8a9f69064190f9) and the [study provenance and reconstruction notes](PROVENANCE.md).

## Reproduce the results offline

From a fresh checkout or extracted study archive, run with Python 3.11 or later. The commands use only the standard library.

```sh
python -B verify_study.py --write-paired ../signalrefine-paired
python -B summarize_table.py
python -B compare_s064.py
```

The first command checks the complete file inventory in `SHA256SUMS`. It then reconstructs Table I with the reader counts, the values plotted in Figure 4, each corpus's original `lightweight-density-paired.v1.jsonl`, the repair and synthesis exposure counts, and the matched S064 contrast. The second command prints the ranked and synthesis portion of Table I. `summarize_table.py --original-synthesis` displays the superseded Elasticsearch and VS Code synthesis scores for audit. The third command prints the fresh original-prompt versus imperative comparison as CSV. Reproducing these numbers uses retained scores and evidence. SignalRefine's installation example exercises the authoring interface with a deterministic stub.

## Archive contents

| Location | Evidence |
| --- | --- |
| `index.json` and `runs/*/source-manifest.json` | Run inventory, channel and question denominators, report hashes, historical source pins, and available snapshot commits and trees. |
| `configuration/` | Experiment declarations, authoring and synthesis prompt bundles, and evaluator image receipts. |
| `benchmarks/` and `licenses/` | Corpus locations and licenses, evaluator-only support labels, question and reference hashes, and redistributable benchmark text. |
| `runs/` | Ranked, synthesis, and navigation scores and dose records where available. Reader actions preserve opens, routes, visits, and citations. Each suite has its own evidence files and manifest entries. |
| `audits/` | Queued candidate IDs and finding links, repair screens and manual dispositions, traces of how edited pages were selected for synthesis, and the text-free passage offset evidence. |

S061 supplies the six primary edited snapshots, their support labels, and ranked results. Table I uses the original synthesis for Argo CD and corrected S062 synthesis for Elasticsearch and VS Code. The S061 search records supply both Elasticsearch modes and VS Code links on. The S063 replay supplies both Argo CD modes and VS Code links off, on the frozen S061 snapshots. The fresh original-prompt and imperative S064 arms remain separate from S061 and each other. Their 270 and 253 applied patches use the original-prompt S064 baseline. The primary repair screen has 271 applied patches.

The historical controls have separate run folders for budget, action space, labeled-page targeting, replication, and link edits. The VS Code metric-family trial stopped after authoring. Its mechanism records do not support downstream evaluation claims. See [the control index and coverage limits](PROVENANCE.md#historical-controls).

Source rights and attribution follow each corpus's original notice. The archive represents modified Elasticsearch Markdown and passages with hashes and structural metadata under the corpus's CC BY-NC-ND 4.0 terms. See [source acquisition and restricted evidence](PROVENANCE.md#source-acquisition-and-restricted-evidence).
