# Study provenance

`index.json` binds the paper PDF and LaTeX source hashes, the frozen development revision from which the published software was exported, and the public software commit. The software root has an independent Git history. Historical development hashes identify code that ran. Some refer to privately retained development objects. Dataset, configuration, and score hashes in this archive identify individual inputs and outputs independently of those revisions.

## Evaluator and model

- S061 Argo CD ranked evaluation used [Retrieval Arena `0015ea4`](https://github.com/DocSpectra/RetrievalArena/commit/0015ea4236a47888f177e6e34df1778f1f363c8c) and the parity-checked S047 image receipt in `configuration/experiments/ra_s061_argo_image_receipt.json`.
- The S023 evaluator for Elasticsearch and VS Code and the S062 BERTScore pass used [Retrieval Arena `58274f0`](https://github.com/DocSpectra/RetrievalArena/commit/58274f0ab67fa51b0957df8b783c93446ace1d2b). The S063 Argo CD reader used [Retrieval Arena `2f5f6b8`](https://github.com/DocSpectra/RetrievalArena/commit/2f5f6b87efb38de6c9ac486a615664b35b9702fe). S063 VS Code retained the S023 evaluator. The S063 frozen-input manifest records the reader settings, candidate Git identities and request digests by mode.
- The primary and matched authoring used seed `391960843`, `qwen3:14b`, quantization `Q4_K_M`, digest `sha256:bdbd181c33f2ed1b31c972991882db3cf4d192569092138a7d29e973cd9debe8`. S061 authoring journals recorded Ollama `0.40.18`. S063 and both S064 arms used `0.40.22`. The S061 reader logs lack the server version. Cross-run comparisons of VS Code link modes span the saved run and replay.
- S062 corpus-bound synthesis used the prompt in `configuration/prompts/exp1d_synthesis_prompt_v2.json`, SHA-256 `3c3d1e3a9df3be38c8bdd86fc97633fb62622a10a31850d474fa06463711fb0d`. The historical prompt SHA-256 was `5b68bc7e9ae8221a77ae4ff6541743663fea7716339caece964fbc90bd937afa`. The S062 implementation ran through `a908eae`. BERTScore used `FacebookAI/roberta-large` revision `722cf37b1afa9454edce342e7895e588b6ff1d59`, layer 17, float32 on CPU. `s062-comparison.json` and the relevant run entries bind corrected scores to their historical input and scorer records.
- S064 declared the prompt change at development revision `d01dd71`. Revision `637a636` repaired a unified-diff parser failure. The two affected Elasticsearch selector proposals were recovered from saved proposals with zero model calls. Use `runs/s064-*/source-manifest.json` for the source commit, candidate snapshots, config hash, and evaluator declaration of each arm.

## Source acquisition and restricted evidence

Clone a corpus and check out the pinned commit shown below. The authoring input is the committed documentation at the configured root. For VS Code, the derived authoring tree removes the root `.gitattributes` file to avoid Git LFS filter effects. `benchmarks/corpora.json` and the run manifests give both commit identities and the derivation metadata. The evaluator's FAQ exclusion is a separate setting.

```sh
git clone https://github.com/argoproj/argo-cd.git
git -C argo-cd checkout --detach f8707f822736352ae557a2a3bd6589666b88402b
git clone https://github.com/elastic/docs-content.git
git -C docs-content checkout --detach a1d4031bca59d5d5668020b56ee9db17d2a12c3e
git clone https://github.com/microsoft/vscode-docs.git
git -C vscode-docs checkout --detach 8f89278b1fbe4ee0b8a69cd6103f0668d569a9e1
```

Keep evaluator-only questions, reference answers, support labels, rankings, and scores in a separate evaluator workspace. Freeze authoring selections and candidate trees before evaluation. The explicitly labeled Argo CD support-targeting control intentionally restricts its selection frame to projected support IDs and is a diagnostic ceiling. For a replay, use the experiment declarations, authoring prompt bundle, pinned model, and evaluator commit for the specific run. Recreate the evaluator's FAQ exclusion and document ID policy before matching rankings. Starting with the source at the recorded commit, verify paths and base file identities before applying each released proposal diff to its intended snapshot. Proposal and applied-tree records carry separate identities.

The archive omits modified Elasticsearch text, generated patches and answers, prompt bodies, and free-form trace descriptions. An authorized holder of the original question/reference projection and authored snapshot can recover the source at its pin and verify the question and reference against the UTF-8 hashes in `benchmarks/elasticsearch.jsonl.gz`. To compare a recovered patch or candidate, use the patch hash and applied commit and tree in that run. The upstream report paths are archive provenance identifiers. Historical proposals and private parent Git objects require authorized access to the original records. Public corpus clones alone cannot reconstruct independently sampled model outputs or the omitted benchmark projection from hashes. The released scores, metadata and offsets are sufficient for the offline checks.

## Repair and exposure checks

The candidate screens preserve each queued entry and its linked findings, attempted/proposed/applied flags, metric inputs and thresholds where recorded, and counts of changed links and removals. The manual disposition file records the 11 original S061 inspections and the S064 dispositions retained by the two audits. The primary rubric counts a repair if an applied edit fixes an original linked finding and preserves usable content. Link text, deletions, prompts and free-form reviewer text are omitted from the compact S064 audit. The remaining VS Code deletion packets were not fully adjudicated for usefulness. A zero confirmed repair count is distinct from finding decreases, threshold crossings, or useful edits outside the rubric.

`audits/synthesis-passage-offsets.jsonl.gz` has one row per delivered S061/S062 synthesis prompt on an edited snapshot. Offsets are half-open indices into LF-normalized Markdown Unicode characters. The historical lexical provider drops heading lines from a passage body, strips other lines and joins them with spaces, and the answer composer truncates the assembled body at the declared 1,500-character cap. The archive records the raw passage span, heading offset and heading hash, normalized and visible body lengths, nonspace original-character intervals that survived truncation, added or replaced intervals from the original and edited pages, and the digest of the delivered prompt and excerpt block. `verify_study.py` recomputes overlap using these intervals. A holder of matching candidate files can use the pinned lexical provider to reconstruct the joined body, recompute the UTF-8 hashes, and verify the offset map. Counts include added or replaced wording in the heading or the excerpt body. An open in a reader trace measures page exposure.

## Historical controls

| Paper result | Archive run keys and evidence |
| --- | --- |
| VS Code targeting | `vscode-targeting` dose and per-query scores, patch action indexes and style-term flags. |
| Argo CD support targeting | `argo-support-targeting` and `argo-support-targeting-faq-free-authoring` dose and scores, under the matching FAQ exclusion. |
| Argo CD higher budgets and in-place actions | `argo-budget` and `argo-in-place` dose across retained seeds, paired scores and patch counts. |
| Separate Elasticsearch and VS Code replications | `exp2-elasticsearch` and `exp2-vscode` retained scores and corrected S062 synthesis projection. Use seed `391960843` for observed comparisons. |
| VS Code heading link experiment | `vscode-heading-repair` repair observations, reader actions and scores. `vscode-authoring-controls` has authoring repair observations only. |
| Argo CD mention links | `argo-mention-links-faq-included` and `argo-mention-links-faq-excluded` reader actions and scores. The two runs share their historical authoring evidence. |

The archive preserves missing outcomes in the score records. The offline quick check reconstructs the primary and matched-prompt results. The historical controls retain dose, score and mechanism evidence for inspection. Historical answer strings are generally omitted, so matching answers requiring text equality use the retained comparison records or authorized original artifacts.
