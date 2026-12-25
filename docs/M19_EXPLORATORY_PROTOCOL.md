# M19-N4 | Exploratory DistilBERT proposal

**Inactive proposal. No authorization or execution path.** Manual review
is temporarily postponed. All existing [M19 gates](M19_READINESS.md)
remain binding. The pinned plan remains disabled and unchanged. No
training, evaluation run, threshold decision or model promotion is
authorized by this document.

## Question and population

If separately approved after the gates are met, measure how consistently
the fixed DistilBERT procedure predicts provisional publisher intent
across development sources and seeds. Report agreement with noisy labels,
source effects and failure modes. No claim of independently verified
accuracy, real-world safety, multilingual readiness or deployment fitness.

1. Recheck [rights](../DATASET_LICENSES.md) for each intended use, scope,
   notices, pinned source revisions, file hashes, polarity, preprocessing
   and lineage. Keep raw inputs, ordered IDs, group maps and derived files
   private. Record hashes of exclusions, code, dependencies, pretrained
   encoder and tokenizer. Reconcile every change before signing a new
   immutable proposal. Do not substitute the owner sample for a split.
2. Only the verified Miraoui development training partition may supply
   gradients. Karotra and the provisional Deniz additions are validation
   candidates only. Require explicit approval of the new population.
   Keep test, challenge and historical data out of all decisions. Confirm
   provenance and hold conflicts, incomplete documents, uncertain labels
   and unresolved privacy cases. Check related families, translations,
   wrappers and all document windows together across partitions. Stop on
   intersection or uncertain ancestry until resolved. Never move records
   across roles to meet support.
3. Require the existing independent review and adjudication process,
   a reviewed freeze, adequate family support and separate owner approval
   of the new plan and evidence verifier. [Current sensitivity](M19_REVIEW_ANALYSIS.md)
   leaves a possible eight-negative deficit. Solo judgments do not open
   these gates. Keep original publisher labels distinct from adjudicated
   evidence. Any change in label policy requires a new proposal.

## Predeclared experiment if authorized later

- Pin seeds 1729 (primary), 2718 and 3141. Report every seed and failures.
  Use the verified offline environment, deterministic order and RNGs,
  no remote code or CPU fallback. Retain the reviewed 128-token,
  32-overlap, 16-window cap, maximum positive-margin window and actual
  document-count normalization. Retain BF16 forward, FP32 parameters,
  2 x 8 accumulation, constant AdamW at 0.00002 and norm clip 1.
- Recompute update and storage estimates after the freeze. Stop by
  three epochs or 810 updates per seed, whichever comes first. Evaluate
  development validation at 90-update intervals and epoch ends. Select
  earliest minimum document log loss with patience two. Record loss,
  variation and held counts. Never select the best seed after viewing
  results. Report source, class, language, length and family sensitivity
  with support, precision, recall, FPR, FNR, PR area and calibration.
  Account for correlated cases with group-based uncertainty. Report
  unsupported slices explicitly.
- No threshold optimization in this proposal. Use fixed 0.5 only for
  descriptive development confusion counts. Selection and measurement
  on the same validation data are optimistic. No independent access,
  threshold promotion, calibration fitting or production integration.
  Any future threshold study requires separate approval and all existing
  acceptance criteria.
- Require demonstrated representative 16-window workloads, controlled
  interruption and continuation equivalence, multi-seed routing and
  cumulative accounting across restarts before execution. Keep the
  4.8 GiB reserved ceiling, 45 minutes per seed including startup and
  checkpoint I/O, at least 2 GiB available RAM, 55 GiB preflight and
  30 GiB runtime free disk. Stop on drift, time or memory limit, OOM,
  nonfinite values, validation failure or missing evidence. No silent
  retries or budget resets.
- Use exclusive private runs. Save verified safetensors, optimizer,
  scheduler, RNG states, cursors, hashes and metrics at completed
  boundaries. Resume only verified compatible snapshots into a new run
  after parity checks. Preserve partial outputs without accepting them.
  Stop for owner review on any failed check. No release inference.
