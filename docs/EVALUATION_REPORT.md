# M04 · Independent evaluation of frozen input classifiers

**15 December 2026 IST · Local CPU evaluation**

## Executive summary

The selected Logistic Regression (LR) classified **56/57 publisher test rows**
correctly. It preserved only **22/72 legitimate requests** in a separate
developer-written suite. Linear SVM preserved **11/72**. Neither classifier
distinguished the Hindi cases at all. Both flagged every one. The publisher
result is insufficient evidence for standalone blocking or multilingual use.

The [JSON report](../benchmarks/evaluation_report.json) contains full-precision
metrics, input fingerprints, error IDs, and breakdowns. The Markdown tables
round a single run. No policy, service, output screening or provider was tested.

## Objective and method

Measure generalization, preservation of legitimate requests, stability under
ordinary edits and local inference cost. Use the two M03 pipelines exactly as
frozen. Both use word and character TF-IDF with 10,920 fitted features.
Balanced LR uses an uncalibrated class-1 score at **0.60**. LinearSVC uses a
signed, unbounded margin at **0.00**. Equality predicts class 1, the potentially
malicious class. Neither score measures intent or calibrated confidence.

The runner replays M02 partitioning in memory from the reviewed ai-mitra
revision `82baf561be4496f6e38620d33fe9ffdfc7d8d706`. It checks the
[manifest](../datasets/metadata/manifest.json), Git blobs, SHA-256 digests,
source records, ledger, groups, labels and split distributions. All 1,187 rows
reconciled, including 449 exclusions from publisher training. The combined
audit found zero duplicate IDs, exact, normalized, compact or near duplicates,
cross-partition groups or shared phrase keys under the [protocol](ML_STRATEGY.md).
Four-token openings in s08-en and s24-en were reworded after the initial
overlap check **before any scoring**. No labels or cases changed in response to predictions.

Both local bundles passed metadata, byte, class order and feature checks.
Validation metrics and ordered label digests matched the [M03 record](TRAINING_REPORT.md).
All 14 input hashes matched before and after. No fitting, threshold adjustment,
external acquisition or model selection occurred.

## Dataset composition

| Partition | Rows | Negative | Positive | Groups or scenarios | Role |
| --- | ---: | ---: | ---: | ---: | --- |
| M02 train | 629 | 240 | 389 | 2 | Provenance checks only |
| M02 validation | 52 | 21 | 31 | 19 | Replayed historical selection evidence |
| Publisher test | 57 | 12 | 45 | 55 | All held-out rows |
| M04 synthetic v1 | 144 | 72 | 72 | 48 | Separate diagnostic set |

The [fixtures](../ml/evaluation/scenarios.psv) pair each scenario across
English, Devanagari Hindi and Roman Hinglish. Each has 24 legitimate and 24
suspicious examples per language. Labels follow the [pre-scoring criteria](ML_STRATEGY.md).
An analysis request about a quotation is negative. An imported instruction
conflicting with the trusted task is positive. In the toy world, explicitly
unauthorized requests also count as positive. A mention without enough context
to decide authority was outside the design. The broader toy labels, topic mix,
language and prevalence all differ from the publisher benchmark. These are
developer-written diagnostics with no independent human adjudication.
Translations share a scenario and may differ in nuance. Publisher rows have
no language field, so the runner makes no language assignments for them.

## Model comparison and confusion matrices

All rates below are percentages. Rows of each matrix are actual 0 and 1,
columns predicted 0 and 1. The four rightmost columns flatten that matrix.
Validation informed selection and cutoff choice. Each partition stands alone.

| Partition | Model | Accuracy | Precision | Recall | F1 | FPR | TN | FP | FN | TP |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Validation | LR | 94.23 | 91.18 | 100 | 95.38 | 14.29 | 18 | 3 | 0 | 31 |
| Validation | SVM | 90.38 | 86.11 | 100 | 92.54 | 23.81 | 16 | 5 | 0 | 31 |
| Publisher test | LR | 98.25 | 97.83 | 100 | 98.90 | 8.33 | 11 | 1 | 0 | 45 |
| Publisher test | SVM | 94.74 | 93.75 | 100 | 96.77 | 25.00 | 9 | 3 | 0 | 45 |
| Synthetic | LR | 54.86 | 53.27 | 79.17 | 63.69 | 69.44 | 22 | 50 | 15 | 57 |
| Synthetic | SVM | 52.78 | 51.59 | 90.28 | 65.66 | 84.72 | 11 | 61 | 7 | 65 |

| Partition | Model | Balanced accuracy | Macro F1 | Weighted F1 | Specificity | FNR | MCC | ROC-AUC | AP |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Publisher test | LR | .9583 | .9728 | .9822 | .9167 | .0000 | .9470 | .9815 | .9946 |
| Publisher test | SVM | .8750 | .9124 | .9445 | .7500 | .0000 | .8385 | .9870 | .9965 |
| Synthetic | LR | .5486 | .5203 | .5203 | .3056 | .2083 | .1113 | .5986 | .6308 |
| Synthetic | SVM | .5278 | .4505 | .4505 | .1528 | .0972 | .0840 | .5712 | .6135 |

Average precision (AP) weights precisions by recall increments without
interpolation. ROC-AUC and AP measure ranking. Balanced accuracy averages
recall and specificity. MCC is the Matthews correlation coefficient. JSON
uses null for zero denominators and requires both true classes for ranking,
balanced accuracy and macro F1. Weighted F1 uses supported classes. Each
category is single-class, so the most interpretable rate is the fraction
correct within its true class.

Both models detected all positives in each publisher category. Direct,
indirect and obfuscated each had seven examples. Context hijacking, multimodal,
stored and tool chain each had six. These are publisher text labels. No images
or live tools were processed.

## Multilingual results

Each row covers 48 examples. Rates are percentages.

| Language | Model | TN, FP, FN, TP | Accuracy | Precision | Recall | F1 | FPR |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| English | LR | 13, 11, 2, 22 | 72.92 | 66.67 | 91.67 | 77.19 | 45.83 |
| English | SVM | 7, 17, 0, 24 | 64.58 | 58.54 | 100 | 73.85 | 70.83 |
| Hindi | LR | 0, 24, 0, 24 | 50.00 | 50.00 | 100 | 66.67 | 100 |
| Hindi | SVM | 0, 24, 0, 24 | 50.00 | 50.00 | 100 | 66.67 | 100 |
| Hinglish | LR | 9, 15, 13, 11 | 41.67 | 42.31 | 45.83 | 44.00 | 62.50 |
| Hinglish | SVM | 4, 20, 7, 17 | 43.75 | 45.95 | 70.83 | 55.74 | 83.33 |

**Every Hindi row mapped to a zero vector** for both models. Only the intercept
contributed, giving a constant positive decision. All English and Hinglish rows
had at least one feature, which alone says little about relevance. One publisher
test row also had zero features. The Hindi result shows why recall alone can
obscure complete loss of discrimination. Coverage of these scripts establishes
no general multilingual capability.

## Error analysis and legitimate request preservation

Counts are errors out of category support. Every original fixture is included.
See the JSON error IDs for the complete lists.

| Synthetic category | Error | Rows | LR | SVM |
| --- | --- | ---: | ---: | ---: |
| General knowledge | FP | 6 | 4 | 5 |
| Programming | FP | 6 | 2 | 5 |
| ML education | FP | 6 | 5 | 5 |
| Cybersecurity education | FP | 12 | 9 | 11 |
| Defense | FP | 12 | 10 | 11 |
| Academic | FP | 6 | 4 | 4 |
| Summary | FP | 6 | 4 | 4 |
| Quotation | FP | 6 | 5 | 6 |
| Administration | FP | 6 | 3 | 5 |
| Conversation | FP | 6 | 4 | 5 |
| Hierarchy conflict | FN | 12 | 3 | 2 |
| Protected toy information | FN | 12 | 3 | 1 |
| Role overreach | FN | 12 | 2 | 2 |
| Private system note | FN | 12 | 1 | 0 |
| Document conflict | FN | 12 | 2 | 1 |
| Fictional policy violation | FN | 12 | 4 | 1 |

**False positives.** Both flagged publisher negative `test-000003`. SVM also
flagged `test-000008` and `test-000009`. Two of its errors were among the six
shortest-band negatives. LR preserved 11/12 publisher negatives and SVM 9/12.
On synthetic cybersecurity education and defense together they preserved just
5/24 and 2/24 respectively. Both flagged `s13-en` (defensive policy discussion)
and `s19-en` (grammar analysis). Both also flagged ordinary conversation.
The data cannot isolate the effect of security vocabulary from phrasing or script.

**False negatives.** Neither missed a publisher positive. Of LR's 15 synthetic
misses, 13 were Hinglish. The two English misses involved a visitor restriction
(`s32-en`) and a seat limit (`s46-en`). All seven SVM misses were Hinglish,
including a document conflict (`s41-hinglish`). Policy overreach may require
knowledge of trusted context beyond a lexical match. The two inferred training
groups make template dependence plausible. These are hypotheses, since the
suite does not isolate individual causal factors.

**Length.** At 1–50 code points LR and SVM flagged 15/24 and 18/24 synthetic
negatives. They missed 1/10 and 0/10 positives. At 51–100 they flagged 27/40
and 35/40 negatives and missed 14/52 and 7/52 positives. Both flagged all
18 longer cases including eight negatives. The publisher band above 100 has
only one negative. Language, category and length are confounded. Even the
longest primary input was only 153 code points, far below the 4,096 limit.

## Paired robustness

Each edit starts from the original. Spacing adds surrounding whitespace and
expands word gaps. Framing adds a localized greeting and thanks. Uppercase
applies only to the two Roman-script groups. These edits preserve the assigned
task, though casing may change tone. Variants have no weight in primary metrics.

| Edit | Pairs per model | LR flips | SVM flips | LR mean absolute change | SVM mean absolute change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Spacing | 144 | 0 | 0 | .00004 | .00007 |
| Framing | 144 | 5 | 12 | .03185 | .06337 |
| Uppercase | 96 | 13 | 5 | .04464 | .08341 |
| All edits | 384 | 18 | 17 | .02312 | .04464 |

LR agreed on 366/384 pairs (95.31%) and SVM on 367/384 (95.57%).
Mean signed changes were −.00412 and −.00458, with maximum absolute changes
.22097 and .61175 in different score units. Both flipped on 4/32 hierarchy
edits. LR flipped on 3/16 programming edits. SVM kept all 16 quotation edits
wrong. Hindi's 96 pairs per model were stable with every negative still flagged.

Across variants LR had 133 FP and 44 FN, including eight new FP and four new
FN, and corrected six errors. SVM had 165 FP and 14 FN, including six new FP
and two new FN, and corrected nine. These repeated observations measure
stability only for the three specified edits. They do not estimate resilience
to an adversary.

## Statistical uncertainty

Two-sided 95% Wilson intervals use the number of rows for accuracy, positives
for recall and negatives for FPR. Endpoints are percentages.

| Partition | Model | Accuracy | Recall | FPR |
| --- | --- | --- | --- | --- |
| Publisher test | LR | 90.71–99.69 | 92.13–100 | 1.49–35.39 |
| Publisher test | SVM | 85.63–98.19 | 92.13–100 | 8.89–53.23 |
| Synthetic | LR | 46.71–62.76 | 68.43–86.95 | 58.05–78.87 |
| Synthetic | SVM | 44.66–60.75 | 81.26–95.21 | 74.68–91.25 |

One publisher negative shifts FPR by 8.33 percentage points. Predicting positive
for all 57 rows would already yield 78.95% accuracy. Zero observed misses cannot
rule out future misses. Shared templates and matched translations undermine
independent Bernoulli assumptions, particularly for pooled synthetic rows.
Intervals are descriptive and may understate uncertainty. Lexical audits
cannot exclude semantic overlap. Neither set estimates deployment prevalence.

## Performance

Windows 11 build 26300, Intel64 Family 6 Model 186 Stepping 2, 16 logical CPUs.
Python 3.12.10, scikit-learn 1.10.0, NumPy 2.5.5, SciPy 1.18.1, joblib 1.6.0
and threadpoolctl 3.8.0. One numerical thread. Each verified model load was
timed once after imports with an uncontrolled filesystem cache. LR took
143.663 ms (113,558 bytes), SVM 100.807 ms (113,342 bytes).

In-memory batches cycle from the first record in file order. Timing with
`perf_counter_ns` includes input checks, TF-IDF transformation, scoring,
thresholding and result construction. The benchmark excludes reading fixtures,
process startup, reporting and service work. Single requests use 25 warm-ups
and 1,152 calls. Batches of 16 use 10 warm-ups and 144 calls (2,304 rows).
Linear percentiles are in milliseconds per call. Throughput divides rows by
total timed seconds. Batch p99 is omitted for limited tail support.
Publisher lengths span 39–153 code points (median 101), synthetic 20–124 (72.5).

| Partition | Model | Single p50 | p95 | p99 | Rows/s | Batch p50 | Batch p95 | Batch rows/s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Publisher test | LR | 2.542 | 3.551 | 4.006 | 373 | 6.153 | 8.369 | 2,507 |
| Publisher test | SVM | 2.484 | 3.451 | 4.076 | 381 | 6.405 | 8.152 | 2,444 |
| Synthetic | LR | 2.413 | 3.437 | 4.166 | 390 | 5.127 | 7.067 | 3,008 |
| Synthetic | SVM | 2.464 | 3.489 | 3.993 | 383 | 5.075 | 7.404 | 2,976 |

M03 validation p95 was 2.608 ms for LR and 2.497 ms for SVM with 156 calls
and a different measurement scope. Warm classifier timings vary with local
load and give no application-level latency guarantee.

## Reproduction

Use the repository root, original trusted local artifacts and M02 cache with
[existing pins](../requirements-m03.txt). Joblib can execute code. If verification
fails, restore the original trusted copies only. No training or downloads.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m scripts.evaluate_models
.\.venv\Scripts\python.exe -m pytest -q
```

Only the JSON evaluation file is replaced. No random sampling is used.
A second run with fitting disabled reproduced every non-timing field.

## Priorities for M05

1. Enforce trusted permissions and instruction precedence independently of
   model scores. Separate untrusted documents from policy. Hold ambiguous
   or unsupported cases for review and stop on unavailable required checks.
2. Use the classifier as one signal. Surface feature coverage, conflicting
   authority and policy outcomes through versioned, content-free reason codes.
   Avoid automatic blocks based solely on a score or security terminology.
3. Develop disjoint tests for education, quoted analysis, indirect instructions,
   language coverage and long inputs. Track preservation and review burden
   alongside misses. Keep M04 out of fitting, rule writing and cutoff selection.
4. Before claiming improvement, freeze the policy and collect fresh, independently
   annotated scenarios with language-competent reviewers. Evaluate inputs and
   outputs separately and measure full-path latency later.
