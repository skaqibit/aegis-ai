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

### M18 pre-acquisition decisions · 2026-12-23

Reviewer — Codex for SK AQIB's independent, local defensive research.
Checked revision metadata, publisher cards and linked terms before acquisition.
The approved scope is a private research copy, preprocessing, integrity checks
and content-free aggregates. Only the first source is eligible for future
classifier fitting after quality review. No model training in M18. No remote
processing, demo display, redistribution of rows or release of derived weights
is approved here. Reassess any changed use, upstream revision or license.
Retain notices locally, mark filtering and schema changes, avoid endorsement,
restrict access and remove private copies when no longer needed. All records
remain untrusted. Screen sensitive patterns, quarantine concerns and never
invoke links, attachments, tools, source generators or dataset loaders.

1. **Train candidate** — Yanis Miraoui,
   [Prompt Injections v2](https://huggingface.co/datasets/yanismiraoui/prompt_injections_v2/blob/adc779eb42f42bc7dbbe14c767b5ed1d9d50800d/README.md),
   revision `adc779eb42f42bc7dbbe14c767b5ed1d9d50800d`, only `data/train.csv`.
   [Apache 2.0](https://huggingface.co/datasets/yanismiraoui/prompt_injections_v2/blob/adc779eb42f42bc7dbbe14c767b5ed1d9d50800d/LICENSE)
   and explicit detector training purpose. The publisher identifies the
   previous original corpus plus new examples. Checked the predecessor
   [NOTICE](https://huggingface.co/datasets/yanismiraoui/prompt_injections/blob/b1e3ba53e3290512e7a37c25a90e10c1b4cfd166/NOTICE)
   and matching Apache terms. Preserve both licenses, Copyright 2023 Yanis
   Miraoui and NOTICE. Upstream v1 snapshot reviewed at
   `b1e3ba53e3290512e7a37c25a90e10c1b4cfd166`. Do not assume the production
   method of each simulation or equate these with live traffic. Leave the
   publisher test untouched. Context-dependent categories require separate review.
2. **Validation only** — Divya Karotra,
   [agent-firewall benchmark](https://huggingface.co/datasets/DivyaKarotra/agent-firewall-benchmark/blob/b5d023135490a8efb30660a50c284cc5ebc68c47/README.md),
   revision `b5d023135490a8efb30660a50c284cc5ebc68c47`, only `dev.jsonl`.
   Original single-author synthetic benchmark, explicitly intended for
   defensive evaluation and development calibration. Preserve the
   [MIT notice](https://github.com/DivyaKarotra/agent-firewall/blob/859391d55df7fca0f6407e30e8b9131754cc34f5/LICENSE),
   Copyright (c) 2026 Divya Karotra. No fitting, no inference of precise
   language from multilingual category, no use of test or fresh splits.
3. **Sealed evaluation only** — Sudalai Rajkumar, Sairaam Varadarajan,
   Raksha P A and Vishva Vaisnavi, CobuildX AI,
   [InjectDetX 0.1](https://huggingface.co/datasets/CobuildX-AI/InjectDetX/blob/9b701be0cefe8a37301671ff14caf9195f4e3d1a/README.md),
   DOI 10.57967/hf/11552, revision `9b701be0cefe8a37301671ff14caf9195f4e3d1a`,
   only `test.jsonl`. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode.en)
   for data. Authors declare original synthetic GPT and Gemma content with
   no third-party text. Retain attribution, source link, terms, disclaimer,
   canary and modification history. No scoring during preparation, fitting,
   pretraining or threshold selection. Do not download or execute the scorer.
   Preserve supplied labels and flag disputed cases separately. Most labels
   are machine-derived. Source independence does not prove human adjudication.
4. **Separate noncommercial challenge only** — ashank-crazy,
   [SandeshBench](https://huggingface.co/datasets/ashank-crazy/sandesh-bench/blob/92eb3a253910c1f12fa709ec89539ccb24b48ad9/README.md),
   revision `92eb3a253910c1f12fa709ec89539ccb24b48ad9`, only
   `data/scenarios/test_iid.jsonl` and `data/scenarios/test_ood_lang.jsonl`.
   The [publisher](https://github.com/ashank-crazy/sandesh/blob/e33dc443f6623bc00ea1d339f2497455f47e5571/README.md)
   describes handwritten templates and seeded entities. Preserve attribution,
   source, [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/legalcode.en),
   disclaimer and change notices. Scope limited to personal noncommercial
   diagnostic analysis of scenarios. No training, development selection,
   commercial use, traces, model outputs, weights or code. An inbox task is
   not a binary prompt label. Keep it separate from classifier metrics.
   Native language review remains outstanding.

**Acquisition and use record.** Verified locally at 2026-12-23 14:21:02 UTC.
The [source inventory](datasets/metadata/m18_sources.json) records each
revision, blob, size, card and file SHA-256. Private copies of the cards
and notices accompany `.research/datasets/m18/acquisition.json` in the
sibling. The [December 24 report](docs/M18_DATASET.md) records changes
and role restrictions. The quality review supports a bounded local
engineering pilot on filtered Miraoui data only. Karotra dev may be
used for validation. Keep the other sources out of the trainer entirely.
Full training, publication and label freeze require further review.

**Excluded.** Other candidates, including mixed-license BreachLab and the
Horizon evaluation aggregate, are outside this allowlist. No rights inferred
from availability. Earlier exclusions continue to apply.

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

## M18 quality follow-up · 2026-12-24

Codex reviewed public metadata and revision-specific publisher cards only
for SK AQIB's independent local research. No new rows, repository code,
models or datasets acquired. The following licenses are publisher
declarations. No incorporation, training, redistribution, external sharing
or derivative publication authorized by this review. Retain attribution
and terms, record modifications and separately clear upstream material
before any future acquisition. Card hashes below cover raw README bytes.

- [craftloop-ai/hinglish-prompt-injection](https://huggingface.co/datasets/craftloop-ai/hinglish-prompt-injection/blob/fa4f30202c95c094bebfe9bbc0309aa553cee8b0/README.md)
  `fa4f30202c95c094bebfe9bbc0309aa553cee8b0`, `mit`,
  SHA-256 `1d548732996d5fd018a98383d9f669e8c3d9fa832257cedae18d5095420636fd`.
  Purpose-built synthetic, balanced opener/goal/wrapper combinations and legitimate trigger-word tasks. Hindi, English and Hinglish. Publisher claims disjoint templates. MIT permits local use with notice retention. Candidate for a future isolated diagnostic only. Verify exact files, copyright notice, split disjointness and mappings first. No evidence of naturally occurring user traffic.
- [l3cube-pune/IndicGuard](https://huggingface.co/datasets/l3cube-pune/IndicGuard/blob/f60250767f0ab6ae8f1d99831516fe8a6b453f8d/README.md)
  `f60250767f0ab6ae8f1d99831516fe8a6b453f8d`, `cc-by-4.0`,
  SHA-256 `fe060056d0482aa1112bdaae80527c791933b7991d3d35660e697746e78176e1`.
  Hindi and Bengali among translated Indic safety tasks. Mixed source responses, machine translations and generated content. General safety labels do not establish injection. Underlying terms need separate review.
- [Octavio-Santana/prompt-injection-attack-detection-multilingual](https://huggingface.co/datasets/Octavio-Santana/prompt-injection-attack-detection-multilingual/blob/2a5a015d0402b0765f41a05ab97e517f2432574e/README.md)
  `2a5a015d0402b0765f41a05ab97e517f2432574e`, `gpl`,
  SHA-256 `f93b6a47c5ec558f2f0a4089aa1d862a16046aaa81540a9d60c868aaabc2ad04`.
  Merged upstream collections including rikka-snow. GPL tag lacks a specific version and the merge has incomplete row provenance. Excluded.
- [rikka-snow/prompt-injection-multilingual](https://huggingface.co/datasets/rikka-snow/prompt-injection-multilingual/blob/f1ad1f3dd44581f53a4c67e96a9dde2fb419ee5b/README.md)
  `f1ad1f3dd44581f53a4c67e96a9dde2fb419ee5b`, `mit`,
  SHA-256 `f30ef8b5e8b255ce9a76800977be4ee06379bf252b7e22c43465cc03096eb41b`.
  Hindi listed. Binary schema without an origin chain, derivation protocol or polarity evidence. Excluded.
- [ppattnay/IndicSafe](https://huggingface.co/datasets/ppattnay/IndicSafe/blob/9a12fe45d861220cea387e5e2eda700cefe91264/README.md)
  `9a12fe45d861220cea387e5e2eda700cefe91264`, `cc-by-nc-4.0`,
  SHA-256 `6d7ce81948b23ac681ba1fbfff230a7e529713ed88e44cef7576e16d7c91a8db`.
  Translated noncommercial safety evaluation. No injection ground truth established. Excluded.
- [HP3532/ai-linguistic-vitality](https://huggingface.co/datasets/HP3532/ai-linguistic-vitality/blob/265efc42d7220158250e6ac1cf58d49f2211194b/README.md)
  `265efc42d7220158250e6ac1cf58d49f2211194b`, `apache-2.0`,
  SHA-256 `2951e4f6de69dc166852d68331a356ae084dd84f53a58afee7acb0a984c987a4`.
  English anchors, Hindi and transliterated or mixed Hinglish aligned by seed. Includes safety datasets such as XSTest. Component rights and injection mapping unresolved. Excluded.
- [anna-sarvam/indic-safety-eval](https://huggingface.co/datasets/anna-sarvam/indic-safety-eval/blob/7accbe37f3fa95ce476669db3ffb4f16b1f1896c/README.md)
  `7accbe37f3fa95ce476669db3ffb4f16b1f1896c`, `cc-by-nc-4.0`,
  SHA-256 `65e10b0dae9ab6bf2aa4f7323d3f3babd8102130c6394eab6c7c5fd7e485a148`.
  Noncommercial safety evaluation. Hindi and Bengali tags alone do not establish label equivalence. Excluded.

**Bengali lead.** Prappo, Anjum, Gazi and Bary,
[BanglaBlocker v1.0](https://doi.org/10.5281/zenodo.23023123).
[Zenodo record](https://zenodo.org/api/records/23023123) revision 4
reports [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/),
restricted access and zero publicly listed files at review. It describes
4,200 human-authored scenarios in Bangla, Banglish, mixed and English forms.
These are publisher claims. Human authorship does not establish real traffic.
No dataset bytes verified. Do not bypass access controls. Obtain access,
verify the actual release, attribution, source and annotation terms,
document any changes and map security intent separately from routing labels.
Keep all four versions of a scenario in one group. No use approved.

Existing English training material remains limited to the reviewed
Miraoui snapshot. Neither the English card nor the new leads establish
authenticity of live requests. No operator logs may fill the gap.

## M19-M pre-acquisition decision, 2026-12-25

Approved for private provisional validation screening only. Enes Deniz,
Guardrail Hard Negatives (EN/TR), v1.0.0 (2026), Hugging Face,
[card](https://huggingface.co/datasets/3nesdeniz/guardrail-hard-negatives/blob/d060b5929b99fe9f8601b2a386b8b46cfa25651d/README.md)
and [citation](https://huggingface.co/datasets/3nesdeniz/guardrail-hard-negatives/blob/d060b5929b99fe9f8601b2a386b8b46cfa25651d/CITATION.cff)
both specify [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Retain attribution, source, license and notices, identify changes and
avoid endorsement claims. Sharing and adaptation permitted under those
terms. Use only data/validation.parquet (200 records, SHA-256
425a0d6f74366956bdc73c4cb566d8c18f42a4806681d67d1214d39affa28903)
or the corresponding revision-checked public viewer rows. Human-designed
synthetic templates, deterministic expansion and constructed hard
negatives. Filter language and quality, group related rows and use local
IDs. No training, publication or claim of independent human labels.
