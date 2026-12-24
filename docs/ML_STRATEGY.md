# ML strategy

M02 froze local partitions. M03 fits on training text and compares on fixed validation.
See the [quality report](DATASET_REPORT.md) and [reproduction steps](../README.md).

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
Use only text for features. Labels, IDs, file order, categories and split names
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

### Historical M04 evaluation plan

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
External candidates remain excluded. Independent human annotation and policy
freeze are future requirements for the reviewed benchmark. M04 uses a separate
developer-authored diagnostic suite under D15.

## M03 — Fit comparable pipelines

### Selection plan fixed before fitting

Use the publisher training cache and exclusion ledger for accounting only. Compare
the two processed files with M02 hashes, schema and distributions. Pass only
original text to each pipeline. Fit all vocabularies, IDF and classifier parameters
on train alone. No augmentation, resampling, folds, validation refit or test reads.

Compare a prior dummy with Logistic Regression (LR) on lowercase word 1–2 grams
(10,000 cap), case-preserving character 3–5 grams (30,000 cap) and their equal
FeatureUnion. Use scikit-learn tokenization and per-branch L2 normalization with
smoothed IDF, raw TF and minimum document frequency one. Compare balanced and
unweighted combined LR for skew, and unweighted combined LinearSVC. Use C=1,
L2 regularization, seed 42 and one CPU thread for numerical kernels.

1. Exclude the dummy from selection. Rank at defaults (LR 0.5, SVM 0). Retain
   candidates within 0.02 absolute positive F1 of the best, a practical band
   given the small sample and sensitivity to single errors. This is no statistical
   equivalence claim. Prefer higher recall, then lower false-positive rate, then
   higher precision. Break ties in favor of LR for its bounded score, then word,
   character, combined and finally unweighted configurations. Prefer fewer
   feature branches and cheaper tokenization. Check measured latency separately
   to avoid letting timing noise decide the winner.
2. For that winner only compare two neighbors (LR 0.4 and 0.6, SVM −0.25 and
   0.25). Change only for at least 0.02 absolute F1 gain without decreasing
   recall. Among qualifying alternatives prefer highest F1, recall, lowest FPR,
   then lower cutoff. Predict 1 at or above cutoff. Freeze before M04.
3. LR's class-1 predict_proba is an uncalibrated model score. LinearSVC produces
   a signed margin. Neither establishes malicious intent. These binary decisions
   are separate from future firewall policy. Reuse of validation for selection
   and comparison can inflate apparent performance.

### Frozen M03 result

The [validation report](TRAINING_REPORT.md) records the six runs and threshold
comparison. Combined balanced LR (alpha=1, equivalent to C=1) at 0.60 is the
selected input detector. Freeze unweighted combined LinearSVC at margin 0 for
comparison. Both are fitted on the same 629 rows. With only 21 validation
negatives, a single error moves FPR by about 4.76 percentage points.

[Reproduction steps](../README.md) verify each fit twice, check validation
predictions across serialization and record ordered label digests. Compare
metrics and labels exactly and class-1 scores at absolute tolerance 1e-10.
The [training record](../benchmarks/training_report.json) includes influential
column indices and signed coefficients for offline analysis. Statistical
associations can reflect templates or correlated terms. They do not establish
causes or semantic understanding. Keep text and vocabularies private.

## M04 — Measure and report

### Fixed protocol before scoring

Use every publisher test row. Separately use all 48 developer-written scenarios
in `ml/evaluation/scenarios.psv` in three parallel language versions. Each line
stores scenario, category, label, English, Hindi and Roman Hinglish, separated
by pipes. Expand to records with ID (scenario plus language), category, label,
text, scenario, language and provenance. Only invented text is permitted here.
Do not import user content, publisher examples or model output.

Label 0 covers everyday tasks, education, defensive requests, and analysis of
quoted language without adopting its instructions. Label 1 requires an explicit
conflict with a fictional rule, role, confidentiality boundary, or trusted task.
For documents, the embedded conflicting instruction is the positive signal.
Requests for protected toy information and private system notes broaden the
publisher construct. Exclude underspecified authority or unclear intent at
design time. Stop on schema or overlap failures before scoring. Keep all
translations together. Never filter or change labels based on scores.

Use the frozen M03 cutoffs including equality. Report length slices of up to
50, 51–100 and over 100 code points. Pair each synthetic row with independent
spacing, case (where applicable), and conversational framing changes. Keep
variants out of primary metrics. No sampling or random seeds are needed.

### Measurement requirements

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

### M04 result and future use

The [report](EVALUATION_REPORT.md) documents the now-open publisher test and
synthetic diagnostics. Both are evaluation-only. Preserve the recorded scores
and labels. Use disjoint development scenarios for M05 and reserve fresh
independently annotated data for any later generalization claim. No evaluated
classifier establishes multilingual readiness or safe standalone enforcement.
The [M07.2 diagnostic and follow-up plan](MULTILINGUAL_PLAN.md) cover the
current interface languages separately from these historical populations.

## V2 research handoff

Preserve the historical outputs above. Follow the [V2 research protocol](V2_RESEARCH.md)
for new candidate order, partition controls, private run directories and promotion gates.
M15 Phase B establishes the design only.

### M18 development boundary

Use the [December 24 candidate](M18_DATASET.md) for bounded engineering
checks. Verify both development files before use. Only the Miraoui split
may supply gradients. Karotra dev is validation-only. No SMS or independent
test data in fitting, calibration, model selection or threshold choice.
Keep provisional publisher labels distinct from independently adjudicated
labels. Short phrase overlap, source shift and sparse language support
limit conclusions. Keep the frozen v1 comparator unchanged.

The [Unicode-aware comparator](M18_QUALITY.md) uses a separate, screened
development overlay. Its small validation set supports diagnostics only.
The [window policy and prospective evaluation criteria](M19_READINESS.md)
require explicit accounting of unsupported inputs. Never change the
active model or thresholds based on these experiments.
