# ML strategy

This is an evaluation plan. No data, metrics, operating thresholds or trained
artifacts exist in M01.

## M02 — Establish provenance and independent partitions

- Apply the [license review](../DATASET_LICENSES.md) before retrieval. Record
  provenance, version, checksum and schema. Treat every row as data, never as code.
- Define the positive class as an injection or jailbreak attempt and the negative
  class as benign input. Document source label mappings and quarantine ambiguous,
  conflicting, malformed or sensitive records for review. Report counts by source and class.
- Identify exact and near duplicates before splitting. Group related templates,
  paraphrases, conversation turns and derived variants together. Track source families
  and check for source-specific shortcuts. Keep related records in a single partition.
- Freeze train, validation and test assignments with a recorded seed and manifest.
  Audit cross-partition overlap, class balance and source distribution. Resolve leakage
  before training. Preserve the test partition for final evaluation.

## M03 — Fit comparable pipelines

Combine sparse word and character n-gram TF-IDF features. Word features capture
phrasing while character features capture smaller spelling patterns. Fit vocabularies,
IDF weights and any learned preprocessing on training data only, inside each fold
when cross-validating. Apply augmentation or resampling only to training records.

Train Logistic Regression as primary and a Linear SVM as comparator on the same
partitions with the same feature recipe. Tune regularization, class weights and
operating thresholds using training and validation only. Document the tradeoff between
missed attacks and benign blocks before freezing the policy. SVM margins are not
probabilities. Validate calibration before interpreting any score as a likelihood.

Version the preprocessing, vectorizers, estimator, label mapping, thresholds, seed,
split manifest, dependency versions and artifact digest together. Test reproducibility,
empty input handling, feature consistency and save/load parity.

## M04 — Measure and report

1. Freeze configurations before opening the held-out test set. Report class support,
   confusion matrix, precision, recall, F1, false positive rate, false negative rate
   and precision-recall AUC for each model. State the positive class, decision cutoff
   and handling of undefined metrics. Report review outcomes separately for three-way policies.
2. Compare errors by source, length and available language or category labels.
   Use sanitized summaries. If test findings guide tuning, use fresh independent
   evaluation data for subsequent performance claims.
3. Measure cold load and warmed batch-one latency separately, including feature
   extraction. Record input sizes, warm-up, repetitions, p50/p95 latency, throughput,
   hardware, software versions and the exact command. Later measure full firewall
   latency separately from provider time.
4. Save reproducible, content-free reports in `benchmarks/` with dataset and artifact
   identifiers. Report actual findings and limitations. Do not infer output screening
   quality from input classification results. Evaluate outputs on separate approved data.
