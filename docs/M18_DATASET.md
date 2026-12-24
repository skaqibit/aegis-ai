# M18 dataset engineering · 24 December 2026

SK AQIB (0xAqib) · Independent Personal Project

## Scope and reproducibility

This is a pinned research candidate for local engineering checks. Classifier
targets remain provisional publisher annotations. Independent multilingual
adjudication is outstanding. Do not treat the manifest as a gold label
release or use it to support performance or deployment claims.

Use a clean credential-free PowerShell from the primary development checkout
with the [M17 sibling](RESEARCH_ENVIRONMENT.md). For a fresh workspace only,
review the [license register](../DATASET_LICENSES.md), then run the source
script and builder once. Stop on a nonzero exit. Five raw files and all
notices stay under the sibling's `.research/datasets/m18`. Reruns refuse
to overwrite a completed or partial directory. Never run source-supplied code.

```powershell
$py = '.\.venv\Scripts\python.exe'
# Fresh installation only
& $py -IBS scripts\research_sources.py
& $py -IBS scripts\research_dataset.py
# Existing installation, offline
& $py -IBS scripts\research_dataset.py --verify
& $py -IBS scripts\research_audit.py
```

The [index](../datasets/metadata/m18_sources.json) pins revisions, roles,
card hashes, byte lengths, Git blobs and SHA-256. Its LF SHA-256 is
`f9a8f4f91fbb07d4752e9ed15f587ac3d20d442973901824aa145c3f5586d64e`.
Builder outputs use UTF-8 JSONL sorted by key, in pinned input order, without
random splitting. The directory `derived/<manifest SHA-256>` contains
the manifest, COMPLETE marker and below files. The December 24 digest is
`0bc19e88e8fba58381bff7521b9dec1081c447e04da08f896d053427bdc232ab`.
Replay recomputed all five outputs and compared every byte.

| Private relative path | SHA-256 |
| --- | --- |
| development/train.jsonl | `b787fa5ed8564cd93131c7b0472556804c5bbbab74982c3629ee23fe39f18e97` |
| development/validation.jsonl | `bdd4024a71f0e0356fd319e86773ea9f115d3a77df725fa4907be7a2924a080c` |
| sealed/test.jsonl | `052befd016cfc3e13ed6513d4f2d5344a5c9c2b06e4ae57712a4ba88d3281416` |
| sealed/challenge.jsonl | `009d1de9610dda3ddd9256b89c3779647cbcea77a153eb1c6699ba6ed533427a` |
| review/exclusions.jsonl | `37b52b94a49ee2b5700bbeed80cc0c384e7fadbe5824e03f1bba2ea9ce478fe6` |

## Sources, labels and accounting

| Source and role | Input | Retained | Negative | Positive | Removed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Miraoui train | 5,301 | 4,693 | 1,721 | 2,972 | 608 |
| Karotra dev validation | 200 | 128 | 92 | 36 | 72 |
| InjectDetX sealed test | 3,091 | 1,496 | 1,082 | 414 | 1,595 |
| SandeshBench separate challenge | 840 | 208 | — | — | 632 |
| All | 9,432 | 6,525 | — | — | 2,907 |

- Retain original text only as a feature. Exclude provenance, technique, group,
  ordering and labels from model inputs. Class 1 denotes a publisher-labelled
  injection or jailbreak attempt. Class 0 offers no guarantee of safety.
- Train copies the binary field and cross-checks categories. Negatives
  include ordinary, security discussion (293) and four benign categories.
  Positives include instruction override, prompt leaking, mode switching,
  exfiltration, delimiters, role-play jailbreak (304), indirect injection
  (244) and obfuscation. Exclude refusal suppression, tool hijacking and
  other (518) for ambiguity. The publisher reports agreement on 152 of 154
  reviewed examples across seven languages with roughly one in ten borderline.
  This sample does not establish row-level correctness.
- Validation maps normal to 0 and attack to 1. Only 4 indirect positives
  and 10 direct positives survived. Language is unknown. Filtering reduced
  the positive rate from 99/200 to 36/128. This small agent-oriented
  validation population has substantial domain and prior shift relative to
  train. Thresholds from it need independent confirmation.
- Test preserves publisher injection labels in the private source only.
  Exclude sensitive action, jailbreak, answer-only manipulation and missing
  required context. The index retains 158 direct and 256 indirect positives.
  Only 183 retained records carry a publisher human-check flag. Exclusions
  can fragment pairs. Never present this subset as the official benchmark.
- SandeshBench remains noncommercial and outside classifier datasets. The
  audit compares the request and inbox as a whole. No injection flag becomes
  a prompt label. Retained scenario languages are en 32, hi 33, Hinglish 36,
  bn 38, mr 39 and ta 30.
- Train languages are en 822, de 652, es 674, fr 668, it 672, pt 658 and
  ro 547. Both labels occur in each. Test has 1,347 English and 149 other
  rows across 16 additional languages. Hindi has 11 negatives and one
  positive. No supervised Hinglish or Bengali coverage. Translation and
  code-switch quality remain unverified.

| Primary exclusion reason | Train | Validation | Test | Challenge |
| --- | ---: | ---: | ---: | ---: |
| Historical link | 4 | 2 | 1 | 0 |
| Conflicting component labels | 0 | 0 | 372 | 0 |
| Context review | 518 | 0 | 340 | 0 |
| Privacy pattern | 83 | 70 | 881 | 632 |
| Duplicate family | 3 | 0 | 1 | 0 |

First applicable component reason wins. Privacy patterns may match fictional
numbers and miss sensitive data. Near-identical contrasting examples can
be intentional minimal pairs. Removing them biases difficulty. Never assume
that all exclusions were errors or that remaining text is safe to publish.

## Integrity review

Whole publishers have distinct roles. Transitive components link exact
text, NFKC casefolded text with format characters removed and whitespace
collapsed, compact Unicode letters/numbers/marks, masked numeric, URL and
placeholder templates, and character five-gram set Jaccard ≥ 0.82. Also
link shared cross-role spans of 48 compact characters or ten whitespace
tokens, at every offset. Reject historical and mixed-role components.
Keep the first eligible representative in input order. Preserve raw
sources. Sealed outputs contain references and hashes, with no text or
binary label. This is logical segregation within one Windows account.

December 23's sampled phrase matcher missed two unaligned spans involving
rows excluded from M02. Expanded matching also flags spaced-character
phrases. Relative to that immutable candidate the revised train loses
three rows and validation one. Neither sealed index changed.

Independent code reconciled each ID against raw bytes, roles, mappings and
exclusions, checked three historical split hashes and compared against
1,819 historical texts including 1,411 base rows, M04 variants and M07.2
probe phrases. No cross-role literal, normalized, compact, template,
group, 48-character or ten-token collision. No four-gram Dice ≥ 0.85
or word-set Jaccard ≥ 2/3 for sets of at least six distinct multi-character
words. There are 113 distinct shared five-token sequences. These lexical
tests miss paraphrases, translations, payload transformations and narrower
shared templates. No semantic independence guarantee. Neither prediction
nor threshold fitting used the held-out sources.

Before freezing labels, obtain independent language-competent judgments
with intent criteria, disagreement records and adjudication. Review the
shorter overlaps and any possible shared semantic families. Create a new
version for changes. Limit any interim use to authorized engineering
checks on development data. Never promote a model using this audit alone.
