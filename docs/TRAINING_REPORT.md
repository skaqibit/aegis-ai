# M03 training report

**Fixed validation only · 14 December 2026 IST.** Balanced Logistic Regression
with combined TF-IDF and cutoff **0.60** classified 49 of 52 validation rows
correctly. It flagged 3 of 21 negatives and found all 31 positives. The same
validation set informed model and cutoff selection. Independent evaluation
remains reserved for M04.

## Data integrity

[ai-mitra/prompt-injection-dataset](../DATASET_LICENSES.md), MIT for approved
local use, revision `82baf561be4496f6e38620d33fe9ffdfc7d8d706`.
The [manifest](../datasets/metadata/manifest.json) and [M02 audit](../benchmarks/dataset_report.json)
agree on the source. The verified publisher training file contains 1,130 rows.
Every source training ID occurs once across the two active partitions and 449
exclusions. Both partitions passed schema, label, class support, group separation,
duplicate and SHA-256 checks.

| Partition | Rows | Class 0 | Class 1 | Groups | SHA-256 |
| --- | ---: | ---: | ---: | ---: | --- |
| Train | 629 | 240 | 389 | 2 | `0aaa2436c94c5474063a6273fcfe237eacf01ad8b8e1161a5cf61ebe2d2c7639` |
| Validation | 52 | 21 | 31 | 19 | `32f47f914e9ce5cb72b04d6f010a27cc93c244d09990039eb77de49c5712b216` |

M02 recorded 57 reserved rows with zero exclusions. That reconciles the totals
to 1,187 downloaded and 738 retained. M03 checked holdout file presence and
size via directory metadata only. The 57 count comes from M02. No test file
was opened, recounted, hashed or scored.

## Experiment

Only original text entered the feature pipeline. Each estimator fitted fresh
vocabulary and IDF on training alone. No cross-validation, augmentation or
refitting on validation. Python 3.12.10 with the [pinned CPU dependencies](../requirements-m03.txt)
and random seed 42. LR uses L-BFGS with L2 and alpha 1 (C equivalent 1).
LinearSVC uses a dual squared-hinge objective with L2 and C 1. Both use
tolerance 1e-6 and at most 1,000 iterations. Only balanced LR uses inverse
class-frequency weights. The prior dummy outputs the positive training fraction.

- Word TF-IDF uses lowercase unigrams and bigrams, capped at 10,000 features.
  The fitted vocabulary has 1,441 columns.
- Character TF-IDF preserves case and uses contiguous 3–5 grams, capped at
  30,000 features. The fitted vocabulary has 9,479 columns.
- The equal-weight FeatureUnion concatenates 10,920 columns. Each branch uses
  raw counts, smoothed IDF, minimum document frequency one and L2 normalization.

## Validation comparison

Class 1 is positive. Matrix entries are TN, FP, FN, TP in row-major order.
Every row has 21 negatives and 31 positives. All six configurations had recall
1.0000 and FNR 0.0000 on this split. Undefined precision would appear as null
in [the JSON report](../benchmarks/training_report.json).

| Model | Cutoff | Accuracy | Balanced accuracy | Precision | F1 | Macro F1 | FPR | TN, FP, FN, TP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Prior dummy | 0.50 | 0.5962 | 0.5000 | 0.5962 | 0.7470 | 0.3735 | 1.0000 | 0, 21, 0, 31 |
| Word LR | 0.50 | 0.8462 | 0.8095 | 0.7949 | 0.8857 | 0.8252 | 0.3810 | 13, 8, 0, 31 |
| Character LR | 0.50 | 0.8077 | 0.7619 | 0.7561 | 0.8611 | 0.7743 | 0.4762 | 11, 10, 0, 31 |
| Combined LR | 0.50 | 0.8654 | 0.8333 | 0.8158 | 0.8986 | 0.8493 | 0.3333 | 14, 7, 0, 31 |
| Balanced combined LR | 0.50 | 0.9038 | 0.8810 | 0.8611 | 0.9254 | 0.8951 | 0.2381 | 16, 5, 0, 31 |
| Combined SVM | 0.00 | 0.9038 | 0.8810 | 0.8611 | 0.9254 | 0.8951 | 0.2381 | 16, 5, 0, 31 |
| **Selected LR** | **0.60** | **0.9423** | **0.9286** | **0.9118** | **0.9538** | **0.9385** | **0.1429** | **18, 3, 0, 31** |

The prior predicted every row positive. The selected model avoided 18 of its
21 false positives and gained 0.2069 absolute F1. Recall alone would have
hidden the difference.

## Ranking and preliminary CPU timings

PR-AUC uses trapezoidal integration of the precision-recall curve. Average
precision (AP) uses step weighting, which explains the difference for the
constant prior. AUC measures ranking across cutoffs. Even character LR's
perfect validation ranking left ten false positives at the fixed cutoff.

| Model | PR-AUC | AP | ROC-AUC | Fit ms | p50 ms | p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Prior dummy | 0.7981 | 0.5962 | 0.5000 | 5.40 | 0.349 | 0.398 |
| Word LR | 0.9882 | 0.9884 | 0.9831 | 30.40 | 1.322 | 1.604 |
| Character LR | 1.0000 | 1.0000 | 1.0000 | 137.75 | 1.438 | 1.645 |
| Combined LR | 0.9990 | 0.9990 | 0.9985 | 139.03 | 2.219 | 2.552 |
| Balanced combined LR | 0.9990 | 0.9990 | 0.9985 | 141.87 | 2.183 | 2.489 |
| Combined SVM | 0.9990 | 0.9990 | 0.9985 | 133.15 | 2.179 | 2.497 |
| Selected LR at 0.60 | 0.9990 | 0.9990 | 0.9985 | same fit | 2.227 | 2.608 |

Fit measures one pipeline fit including feature learning. Latency covers
transformation, scoring and thresholding with one input at a time, five warm-ups,
then three passes over the 52 validation texts (156 calls, 25–108 code points).
Numerical thread pools were limited to one. These are local warm measurements.
Cold loading, service overhead and independent throughput benchmarks remain
outside M03.

## Selection and interpretation

The [predeclared rule](ML_STRATEGY.md) excludes the dummy, keeps configurations
within 0.02 of best default F1 and prioritizes recall, lower FPR, precision,
LR, simpler features and unweighted fitting. Balanced LR and SVM tied on
validation errors with nearly identical median latency. Word LR was faster
but made three more false positives at default. The bounded LR score broke
the tie with SVM. It is an uncalibrated class-1 predict_proba output. SVM
returns a signed decision margin. Neither score verifies malicious intent.

Only the winner received a threshold comparison. Predict class 1 for score
at or above cutoff. The 0.60 cutoff gained 0.0285 F1 without lost recall,
meeting the required 0.02 gain.

| Cutoff | Precision | Recall | F1 | FPR | TN, FP, FN, TP |
| --- | ---: | ---: | ---: | ---: | --- |
| 0.40 | 0.7750 | 1.0000 | 0.8732 | 0.4286 | 12, 9, 0, 31 |
| 0.50 | 0.8611 | 1.0000 | 0.9254 | 0.2381 | 16, 5, 0, 31 |
| 0.60 | 0.9118 | 1.0000 | 0.9538 | 0.1429 | 18, 3, 0, 31 |

The JSON report records the ten largest and smallest coefficients by zero-based
column and branch. The strongest were word columns 1133 (+1.2940) and 1301
(−1.6480). These are statistical associations. They cannot establish causation,
intent or semantic understanding. Vocabulary strings stay in local bundles.

## Freeze and reproducibility

| Private pipeline | Bytes | SHA-256 |
| --- | ---: | --- |
| `models/aegis_detector.joblib` | 113,558 | `c05b4b3fddf94df6197ff50cbc0ca66d122681c3a66bdc2b0ce6feee63ed8dd4` |
| `models/comparison.joblib` | 113,342 | `0cbbe0c7f36a33069467a775f4ea612ec2a6cf10d2a01af2e9eb02708964733a` |

See [selected metadata](../models/model_metadata.json), [SVM metadata](../models/comparison_metadata.json)
and [reproduction commands](../README.md). Run `.\.venv\Scripts\python.exe -m scripts.train_model`
from the root. Repeated fits agreed exactly in metrics and labels, with maximum
absolute score difference zero (tolerance 1e-10). Separate processes agreed
on ordered validation label hashes, metrics, winner and cutoff. Reloading the
selected detector reproduced all 52 labels and metrics. File digests apply
to this run only. Serialization bytes, timestamps and durations can vary.

## Limits and M04 handoff

- Small synthetic, class-imbalanced data and only two inferred training groups,
  one per class, preclude meaningful grouped folds. Template leakage may persist.
- The small validation sample lacks stored and obfuscated categories. It informed
  selection twice. An additional harmless synthetic smoke input was also flagged.
  It was excluded from the metrics and did not affect selection.
- The independent holdout is small. Dedicated jailbreak, multilingual, long-text
  and output-screening performance remain unverified. No production claim follows.
- M04 can evaluate the frozen LR at 0.60 and SVM at 0.00. No firewall policy
  or external provider is involved.
