# Dataset license register

**M02 review, 2026-12-14 IST** — Codex reviewed the publisher cards, repository
metadata and linked terms for local defensive classifier development.
Public availability alone does not establish permission to use a dataset.

## Before acquisition in M02

1. Identify the publisher, original sources, exact release and any constituent datasets.
   Review the applicable dataset license and terms at the source, including separate
   terms for underlying content. Record the evidence and review date below.
2. Check each intended use separately, including downloading, processing, training,
   evaluation, publishing derived artifacts, demo display and redistribution. Record
   attribution, restrictions, privacy concerns and any required notices.
3. Record the decision, reviewer and permitted scope before downloading. Leave a source
   pending or reject it if rights are missing, ambiguous or incompatible. Recheck terms
   when versions or intended uses change.
4. For an approved acquisition, record the retrieval date, file checksum and local
   manifest reference. Validate contents as untrusted data and keep raw files out of Git.
   Recheck permissions before sharing examples, datasets or weights.

## Review record template

Copy one record per source and version. Fill acquisition fields only after approval and retrieval.

| Field | Required entry |
| --- | --- |
| Identity | Dataset, publisher, upstream sources, release or revision, source URL |
| Evidence | License name and version, terms URL, evidence reference, review date |
| Allowed uses | Explicit decision for each intended use and any exclusions |
| Obligations | Attribution text, notices, redistribution limits, privacy and retention terms |
| Review | Reviewer, decision (pending, approved for stated scope, rejected) and rationale |
| Acquisition | Retrieval date, SHA-256, repository-relative manifest reference |

## Reviewed sources

### Approved for local use — ai-mitra

[Prompt Injection Dataset 1.0.0](https://huggingface.co/datasets/ai-mitra/prompt-injection-dataset/blob/82baf561be4496f6e38620d33fe9ffdfc7d8d706/README.md)
by ai-mitra, revision `82baf561be4496f6e38620d33fe9ffdfc7d8d706`.
The publisher declares [MIT](https://opensource.org/license/mit), describes synthetic
template generation and an independently authored holdout, and explicitly lists
classifier training and evaluation. No separate upstream corpus is identified.
The [linked project license](https://github.com/tg-mitra/prompt-injection-detector/blob/main/LICENSE)
credits Tathagata Mitra. The dataset repository contains no standalone license file.
Retain the linked project's copyright and MIT permission notice with copies and
substantial portions. See [notice](datasets/metadata/NOTICE.txt).

Approve local download of the two pinned JSONL files, processing, later defensive
training and evaluation, and content-free aggregate reporting. Test stays reserved.
M02 authorizes no training. No raw redistribution, public examples, live demo display,
remote processing or publication of weights is approved here. Review those separately.
Keep local only while needed. Treat possible personal data as sensitive despite
synthetic provenance. Template repetition, class skew, English focus and a small
holdout limit coverage. No separate retention requirement identified on the card.

Acquired 2026-12-14 IST (2026-12-13 UTC). The [manifest](datasets/metadata/manifest.json)
records both acquisition times, source URLs, Git blobs and SHA-256 digests.

| File | SHA-256 |
| --- | --- |
| data/train.jsonl | `7f442bf895fc3959489ce1429587cc503a0b49d3d0e4271ee873f0c82c6b8275` |
| data/test.jsonl | `d8e0200ca3bcbdcd6d106771c9a7102ea4971f4207f5ea983a257ed38ba49471` |

### Excluded — NeurAlchemy core

[Publisher card](https://huggingface.co/datasets/neuralchemy/Prompt-injection-dataset/blob/7d70432dfcf47a821612cbf9d34e9d9e3ad20e75/README.md)
at `7d70432dfcf47a821612cbf9d34e9d9e3ad20e75` declares Apache-2.0.
Card counts confirmed as 4,391 train, 941 validation and 942 test. No records
downloaded or counted. Mixed provenance and broad malicious labels also complicate
the binary mapping. No use approved for this aggregate.

- Originals and hard negatives are listed under [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0).
  Credit NeurAlchemy, retain applicable notices, license and attribution, and mark changes if distributed.
- The card reports HackAPrompt under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
  (credit, source, license link and changes). The [competition card](https://huggingface.co/datasets/hackaprompt/hackaprompt-dataset/blob/main/README.md)
  currently says MIT (preserve copyright and permission). The release used is unclear.
- WildGuard / JudgeComparison is described only as research data. [WildGuardMix](https://huggingface.co/datasets/allenai/wildguardmix/blob/main/README.md)
  specifies [ODC-By](https://opendatacommons.org/licenses/by/1-0/) database attribution
  and research access conditions including AI2 guidelines. Exact component versions,
  JudgeComparison rights and downstream permissions remain unresolved.
- HarmBench goals and counterparts are listed as MIT. The [repository license](https://github.com/centerforaisafety/HarmBench/blob/main/LICENSE)
  credits centerforaisafety (2024), requiring copyright and permission notices.
  It does not establish rights to every underlying example. No component manifest
  ties these terms to specific releases. The aggregate declaration cannot resolve them.

### External candidates — excluded from M02, never training inputs

- [Lakera Gandalf](https://huggingface.co/datasets/Lakera/gandalf_ignore_instructions/blob/04737b65e90a6794ec227012e4a255a7def6344b/README.md)
  `04737b65e90a6794ec227012e4a255a7def6344b` declares MIT. Preserve copyright
  and permission notices and cite [Pfister et al., 2025](https://arxiv.org/abs/2501.07927).
  User submissions filtered for similarity and possible PII have selection bias,
  residual privacy risk and noisy positives. Similarity is not a verified binary label.
  Defer pending submission rights, privacy and annotation review.
- [deepset](https://huggingface.co/datasets/deepset/prompt-injections/blob/4f61ecb038e9c3fb77e21034b22511b523772cdd/README.md)
  `4f61ecb038e9c3fb77e21034b22511b523772cdd` lists Apache-2.0 at top level
  and CC BY 4.0 in dataset metadata. Attribution and notice duties as above would
  need resolution with deepset. No clear upstream provenance or label definitions.
  Defer all uses pending clarification. Neither external dataset was acquired.
