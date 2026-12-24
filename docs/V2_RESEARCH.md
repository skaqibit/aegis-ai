# V2 research protocol · M17–M23

**Proposed work.** M15 Phase B creates no environment, dataset, fitted
model or performance result. Historical [ML strategy](ML_STRATEGY.md),
[training](TRAINING_REPORT.md), [evaluation](EVALUATION_REPORT.md) and
[policy results](FIREWALL_EVALUATION_REPORT.md) remain the v1 record.

## Environment and output boundaries

Target Windows PowerShell 5.1, Python 3.12, an RTX 3050 Laptop GPU with
6 GB VRAM and 16 GB system RAM. The Phase A hardware inventory found no
PyTorch in the project environment. Driver output alone cannot establish
toolkit installation, wheel compatibility, available precision or training
capacity.

M17 verified the [separate checkout and training environment](RESEARCH_ENVIRONMENT.md)
with tiny synthetic encoders. See [progress](PROGRESS.md) for results.
Use explicit interpreter paths and a separate training lock with
wheel sources, versions and hashes. Record Python, OS, driver, framework,
CUDA runtime, device and package versions. Keep the serving `.venv`,
v1 pins and frontend dependencies unchanged. Do not inherit operator or
provider secrets. Disable remote tracking, unsolicited uploads, downloads
during fitting and execution of model-supplied code.

Before acquisition or real training, test imports, actual CUDA discovery,
a synchronized tensor operation and a bounded synthetic forward, backward
and optimizer step. Check for finite values, measure memory and test
precision separately. Record failures. Do not claim GPU support or speed
until verified. Recheck runtime and release fingerprints after setup.

### Private layout for future runners

```text
.venv-train/
.research/
  hf/                           private HF_HOME and hub caches
  weights/<source>/<revision>/  pinned, reviewed downloads
  datasets/<dataset-id>/<revision>/
    raw/
    splits/
    exclusions/
  runs/<utc>-<commit>-<unique-id>/
    manifest.json
    config.json
    checkpoints/<step>/
    tokenizer/
    metrics/
    logs/
    export/
    checksums.json
    COMPLETE
  registry/<model-id>/<version>/
```

- Allocate each run with exclusive directory creation. Reject collisions,
  absolute paths, parent traversal and redirected destinations outside the
  approved private root. Derive IDs internally. Scope temporary writes,
  caches, failure logs and outputs explicitly. Never resolve a missing
  output path to the current directory.
- Record source commit and working-tree state, environment lock, dataset
  and split hashes, base model and tokenizer revision, preprocessing, seed,
  batch and accumulation settings, optimizer, precision, threshold protocol,
  resource limits, actual commands without secrets and run lineage.
- Finalize with artifact hashes and a completion marker only after checks
  succeed. Keep incomplete runs ineligible. Resume into a new run referring
  to the verified parent checkpoint. Treat completed runs as immutable.
- Keep summaries content-free. Exclude raw prompts, outputs, token sequences,
  vocabulary fragments, credentials and trace payloads from reports and logs.
  Keep trained weights and tokenizers local. Prefer reviewed non-executable
  tensor formats and verify all accompanying configuration before loading.
- Protect [v1 paths and backups](V2_FOUNDATION.md). The existing
  `scripts.train_model`, `scripts.evaluate_models` and
  `scripts.evaluate_firewall` target fixed paths. Never use them as v2
  output writers. Require tests that reject writes to `models/`,
  `benchmarks/` and historical datasets. Verify release hashes before and
  after runs. Only reviewed, separately named aggregate reports may later
  enter Git. Git exclusions do not enforce access control.

## Dataset governance

The [quality follow-up](M18_QUALITY.md) screens development membership
without rewriting any sealed data. Use the [review procedure](LABEL_REVIEW.md)
before freezing annotations. The [training checklist](M19_READINESS.md)
and machine-readable plan remain proposals. No approval for full training
or independent scoring follows from the bounded experiments.

M18 produced a [reproducible candidate and overlap report](M18_DATASET.md).
The engineering snapshot pins input bytes. Label adjudication and
performance acceptance remain separate open gates.

1. Before acquiring data, verify original sources, upstream terms, privacy,
   intended uses, attribution and redistribution rights in the
   [license register](../DATASET_LICENSES.md). Separately review model and
   tokenizer licenses, revisions and allowed derivative uses. Quarantine
   uncertain sources. Existing excluded datasets remain excluded.
2. Preserve the pinned ai-mitra partitions for historical reproduction.
   The 629 training rows form only two inferred groups. Validation lacks
   stored and obfuscated categories. Do not use random row folds to inflate
   the apparent independent sample count.
3. Collect independently authored ordinary and difficult benign examples,
   including education, defensive security discussion and quoted text.
   Separate malicious intent labels from authorization and policy outcomes.
   Include indirect document conflicts, ambiguous cases, long inputs,
   English, Hindi, Bengali, Roman Hinglish and mixed scripts.
4. Use language-competent independent annotators with written criteria,
   disagreement records and adjudication before freezing labels. Keep
   unresolved ambiguity separate. Exclude live operator logs, provider
   transcripts and historical diagnostic examples from training.
5. Verify schema, source revision, file hashes, sensitive-data screening
   and complete row accounting. Connect templates, paraphrases, translations,
   variants, original documents and derived chunks before splitting.
   Reserve whole independent sources or collection periods for testing.
   Check literal, normalized, compact, phrase, group, near-duplicate and
   semantic overlap against all partitions and historical suites. Preserve
   original script and combining marks for inference. Quarantine conflicts
   and report exclusions by reason without copying text into reports.
6. Freeze disjoint train, validation and independent test manifests. Give
   training jobs access only to approved training and validation inputs.
   Fit learned transforms and weights on train only. Use validation for
   selection, early stopping, cutoffs and any separately partitioned
   calibration. Keep test inaccessible until model and policy freeze.

## Candidate sequence

| Order | Candidate | Question |
| --- | --- | --- |
| 1 | Frozen balanced Logistic Regression at 0.60 | How does the release reference perform on the new population? Preserve the original SVM as a secondary historical comparator. |
| 2 | Unicode-aware sparse baseline | Does script-aware word and character processing improve coverage and legitimate request preservation at CPU cost? |
| 3 | DistilBERT | Can a smaller contextual encoder improve discrimination within measured memory limits? |
| 4 | BERT-base | Does increased capacity justify its memory and latency costs? |
| 5 | Multilingual DistilBERT | How well does the smaller multilingual candidate transfer across scripts? |
| 6 | Multilingual BERT | Does multilingual capacity yield consistent improvements across language groups? |
| 7 | Additional transformers only with justification | Require a documented error pattern, hypothesis, license review, cost budget and comparison plan before expanding the search. |

Compare new candidates under common partitions and declared tuning budgets.
Separate results from frozen v1 training data and retrained baselines to
distinguish data effects from model effects. Predeclare seeds, stopping
conditions and selection rules. Preserve the original score semantics.
Classifier scores alone cannot authorize an operation.

### Memory and long inputs

- Start with conservative lengths such as 128 tokens and microbatches of
  one or two as **trial settings**. Use dynamic padding. Increase only after
  measuring headroom. Record the effective batch size and gradient accumulation.
- Verify mixed precision with finite-loss and parity checks before enabling
  it. Use gradient checkpointing if needed and report its time tradeoff.
  Consider partial freezing if resources require it. Keep worker and
  prefetch counts low until system memory is measured.
- Measure peak allocated and reserved GPU memory through optimizer steps
  and evaluation, host RAM, throughput and elapsed time. Record OOMs and
  failed configurations. Changing length or batch size creates a new run.
- The current 4,096-code-point API bound differs from a token budget.
  Measure token lengths per language. Compare bounded overlapping windows
  with a declared aggregation rule. Test signals at the beginning, middle,
  end and across boundaries. Mark uninspected spans explicitly and require
  a reviewed hold path for incomplete inspection. Avoid silent truncation.

## Independent evaluation and promotion

Before scoring, register populations, minimum class support, primary metrics,
acceptable uncertainty, non-inferiority margins for misses, target reductions
in false positives and review burden, latency and memory ceilings. Agree on
the numerical criteria using development evidence. Do not choose gates after
seeing test results.

1. Freeze candidate bytes, tokenizer, calibration, policy and evaluation
   runner. Replay validation after export. Compare the frozen reference
   and candidates on identical held-out examples. Restrict the test run
   to the predeclared comparison. Any test-informed revision needs fresh
   independent evidence. M04 and M05 remain regression diagnostics.
2. Report denominators, confusion matrices, precision, recall, F1, FPR,
   FNR, average precision and calibration where applicable by source,
   language, script, length and category. Report missing coverage, truncation
   and abstentions. Estimate paired differences and confidence intervals
   by independent scenario or document group. Mark low-support slices
   inconclusive. Report variation across seeds.
3. Measure the full policy separately. Report ALLOW, REVIEW and BLOCK
   by class, legitimate holds, overall review load, suspicious allows,
   missed denials and released mandatory reviews. Never credit a REVIEW
   as a correct detection. Evaluate output withholding separately on
   approved output cases. Recheck consent and failure paths with mocks.
4. Record cold load, warm CPU batch-one p50/p95, full scanner latency,
   throughput and peak resources with hardware, input lengths, warm-up
   and repetitions. Keep provider time separate. Require target-machine
   serving evidence even if training used GPU acceleration.
5. Reject promotion on integrity, licensing or privacy failures, unauthorized
   execution, missed mandatory denials, released required reviews, unchecked
   output or provider calls without all gates. Require predeclared quality,
   per-language and resource criteria to pass with adequate evidence.
   Inconclusive results leave the incumbent active.
6. After review, register a new immutable version with a model card, checksums,
   input contract, supported populations and rollback target. Test parity,
   corrupted artifacts, unavailable detectors and rollback in isolation.
   Compare in shadow mode on approved offline inputs without affecting
   decisions or forwarding. Require explicit approval to change the active
   version. Roll back on drift or failed checks. Never rewrite the v1 files.
