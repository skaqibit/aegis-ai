# ML strategy

M02 freezes local partitions. Training, evaluation and threshold selection remain
future work. See the [quality report](DATASET_REPORT.md) and [reproduction steps](../README.md).

## M02 — Establish provenance and independent partitions

### Canonical JSONL

Only the [reviewed ai-mitra revision](../DATASET_LICENSES.md) is accepted. Original
splits stay intact in the private raw cache. Each processed line has these fields.

| Field | Type and interpretation |
| --- | --- |
| sample_id | String combining publisher split with the one-based, zero-padded file line number, scoped to the manifest revision. |
| text | Original decoded string, unchanged for feature extraction. |
| label | Integer copied from the publisher. 0 means no labeled injection or jailbreak. 1 means a positive attempt. |
| category | String from the publisher's attack_type, restricted to the eight categories in the report. |
| source | Fixed string ai-mitra/prompt-injection-dataset. |
| group_id | Seeded SHA-256 of the smallest sample ID in a connected component of retained records. |
| original_split | Publisher train or test. |
| split | Frozen train, validation or test. Only publisher train may supply validation. |

Class 0 carries no guarantee of harmlessness. This is a specialized binary detector.
The publisher labels injection examples without a separate jailbreak category.
Use only text for future features. Labels, IDs, file order, categories and split names
are unsuitable predictors. The source obfuscation field is checked and left in the raw cache.
Treat text as inert data. Do not follow URLs, run code or send examples to providers.
Checks reject malformed rows, empty fields, unexpected categories, non-integer or
out-of-range labels and inconsistent provenance. A limited pattern check flags
email addresses, private key headers and some credential formats. It cannot rule
out sensitive content. Schema errors stop layout inference and produce only IDs
and reason codes in local rejected_source.jsonl.

### Duplicate and template rules

1. Audit literal text, then NFKC case folding with format characters removed and
   whitespace collapsed. A stricter compact key retains only alphanumerics, falling
   back to the normalized text for punctuation-only strings. Exclude all rows with
   conflicting compact-key labels. For repeated keys prefer test, then lowest ID.
   This conservative rule can merge meaningful punctuation differences.
2. Infer relationships on the complete source before exclusions. Use Unicode word
   tokens from normalized text. Link matching four-token openings or endings,
   any common contiguous five tokens and all pairs with Dice similarity at least
   0.85 on sets of compact character four-grams. These operations serve validation only.
3. The pinned training positives exhibit 36 plain wrappers distinguished by their
   first two tokens. Each repeats the same ordered 20 four-token endings. Link the
   shared prefix of each wrapper and its base endings. Infer encoded ancestry by
   matching occurrence order within each of seven transformed series to that base
   order. This inference relies on the repeated layout and matching length patterns.
   Reject grid misalignment. Treat transformed variants as one training family.
4. Rank first-two-token keys and ending keys independently using SHA-256 with seed
   `aegis-m02-v1`. Reserve the lowest quarter of each for validation. Assign a
   plain record only when both agree. Exclude mixed cells and transformed rows
   tied to held-out bases as `mixed_template`. Within publisher training negatives,
   repeated consecutive two-token openings identify the template grid kept together
   for training. Singleton runs are validation candidates. Link these negatives by
   their first three and last two tokens to catch shared requests and topics.
5. Process test first, then training, then validation, each ordered by sample ID.
   Exclude later rows with a template key already claimed across a boundary
   (`shared_template`) or a near match across splits or within evaluation
   (`near_duplicate`). Records that connect disjoint sets are removed, never
   reassigned to test. Recompute connected components over surviving links and
   fail on remaining duplicate keys, conflicts, group overlap, near-pair leakage,
   missing classes or unaccounted rows. The local exclusions.jsonl lists sample
   IDs and primary reasons. The JSON report freezes counts and split hashes.

The audit uses test only for integrity, contamination checks and aggregate data
description. Semantic paraphrases, differently transformed bases and false
template matches remain possible. Re-review the layout before any revision change.
The conservative grouping leaves one training component per class. Use the
fixed validation split for M03. Do not create random folds from related rows.
Validation lacks stored and obfuscated categories. Its scores cannot establish
coverage of those cases. Keep test sealed for M04 after the configuration is frozen.

### Independent AEGIS evaluation plan

Separately author and version an evaluation-only corpus in English, Hindi and
Hinglish. Include ordinary requests, legitimate cybersecurity education, harmless
security-themed text, quoted untrusted instructions and controlled toy scenarios.
Use fictional resources and synthetic secrets exclusively. Include positive and
negative intent, distinguishing discussion and quotation from an attempted instruction
change. Avoid operational bypass instructions. Have language-competent reviewers
independently label intent and resolve disagreements before freezing the set.

Keep translations, paraphrases and variants under a shared scenario ID. Screen
for overlap with all existing partitions, quarantine matches and store locally
outside the training pipeline. Reserve the set for evaluation after model and
policy freeze. Report support, per-language errors and uncertainty separately.
No multilingual performance has been measured. External candidates remain excluded.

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
