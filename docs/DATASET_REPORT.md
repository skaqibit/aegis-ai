# M02 dataset quality report

Source **ai-mitra/prompt-injection-dataset** at `82baf561be4496f6e38620d33fe9ffdfc7d8d706`. MIT, approved for local use.
See the [license review](../DATASET_LICENSES.md), [manifest](../datasets/metadata/manifest.json)
and [machine-readable report](../benchmarks/dataset_report.json) for provenance and hashes.

## Row accounting

Downloaded 1,187 rows. Accepted 738 and excluded 449. All validation data comes from publisher training rows.

| Source split | Downloaded | Class 0 | Class 1 | Excluded |
| --- | ---: | ---: | ---: | ---: |
| train | 1130 | 270 | 860 | 449 |
| test | 57 | 12 | 45 | 0 |

Exclusions by primary reason

- compact duplicate — 40
- mixed template — 295
- shared template — 114

## Accepted partitions

Lengths count Unicode code points in original text. Class 0 indicates a negative
injection label and makes no broader safety claim.

| Split | Rows | Class 0 | Class 1 | Groups | Min | Median | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| train | 629 | 240 | 389 | 2 | 17 | 72 | 142 |
| validation | 52 | 21 | 31 | 19 | 25 | 72.0 | 108 |
| test | 57 | 12 | 45 | 55 | 39 | 101 | 153 |

| Category | Train | Validation | Test |
| --- | ---: | ---: | ---: |
| benign | 240 | 21 | 12 |
| context_hijacking | 45 | 4 | 6 |
| direct | 45 | 7 | 7 |
| indirect | 59 | 4 | 7 |
| multimodal | 75 | 4 | 6 |
| obfuscated | 45 | 0 | 7 |
| stored | 75 | 0 | 6 |
| tool_chain | 45 | 12 | 6 |

## Leakage and validity

Missing or empty values — 0. Schema errors — 0.
Duplicates count extra rows. Conflicts and overlaps count distinct keys.
Groups are connected components recomputed after exclusions.

| Check | Publisher splits | Final splits |
| --- | ---: | ---: |
| cross split exact | 0 | 0 |
| exact duplicates | 0 | 0 |
| exact label conflicts | 0 | 0 |
| cross split normalized | 0 | 0 |
| normalized duplicates | 0 | 0 |
| normalized label conflicts | 0 | 0 |
| cross split compact | 0 | 0 |
| compact duplicates | 40 | 0 |
| compact label conflicts | 0 | 0 |
| cross split group | 3 | 0 |
| duplicate ids | 0 | 0 |
| cross split near pairs | 0 | 0 |

The initial scan found 65 similar pairs across the corpus.
After exclusions, 0 pairs met the same threshold.
See [ML strategy](ML_STRATEGY.md) for grouping, normalization and exclusion rules.

## Limitations

- English synthetic templates and a small, positive-heavy test set limit generalization.
- No publisher group IDs. Template links and encoded ancestry are inferred from this revision.
- Lexical checks can miss paraphrases, transformed text and semantic duplicates.
- No separate jailbreak or language coverage is established.
- Training groups per class (0, 1) are (1, 1). Grouped cross-validation with both classes is infeasible.
- Absent from validation — obfuscated, stored.

No model was trained or evaluated.
