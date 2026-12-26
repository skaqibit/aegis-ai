# M19 · Proposed full-training plan and authorization checklist

**Blocked.** The [configuration](../configs/m19_training_plan.json)
is inert. The existing [pilot runner](M19_PILOT.md) stays capped at 20
steps. The [G–J runner](M19_INFRASTRUCTURE.md) is synthetic-only in this
revision. No permission for full training or independent evaluation.
This plan does not activate the firewall.

## Window policy and checks

`scripts/research_windows.py` uses the verified fast tokenizer with
truncation disabled, preserving offsets. Hold blank inputs, more than
4,096 code points, invalid offsets, missing non-whitespace spans, unexpected
controls, special or unknown input IDs, errors and nonfinite scores.
Each window adds CLS and SEP to at most 126 payload tokens. With overlap
32 and stride 94 the 16-window ceiling covers at most 1,536 tokens.
Stop at the ceiling with an explicit hold and covered count. Never treat
unseen content as safe. The window maximum is a document risk signal.
The pilot's 0.5 probe threshold only tests mechanics. Low complete scores
yield SCORED, never a permission grant. Expose reason, coverage, token
and chunk counts in local aggregate checks only. A risk hold and incomplete
analysis both require review. Token overflow and representational loss
have distinct reasons.

In the offline CPU run, a synthetic three-token marker at positions 0,
125, 180 and 360 was seen by the marker oracle on all four 363-token
documents, each using four chunks. The real step-one checkpoint also
processed every chunk. It held all four at the probe threshold, including
the innocuous marker. This is no evidence of malicious-intent recognition.
Blank, invisible-control and mixed Hindi/Bengali probes held. The
1,800-token probe held after 1,536 tokens. The 4,097-character probe
held before encoding. Unit tests also inject a synthetic risk marker
and simulate invalid scores and exceptions. The oracle is independent
of the model. Longer cross-boundary dependencies, omitted language
distinctions, loss of case and accent information, and amplification of
false alarms under maximum pooling need explicit study.

## Training proposal

1. Start from the [verified immutable masked-language checkpoint](M19_PILOT.md)
   and pinned tokenizer, never from a pilot fitted on different membership.
   Verify the lock, all seven allowlisted files, app inventory and six release
   hashes. Use M17 isolation, offline loading, no remote code and no provider
   variables. Preserve the current GPU qualification as capacity evidence.
2. The current diagnostic populations (4,315 and 95) fix a planning ceiling.
   Resolve [review](LABEL_REVIEW.md) and [overlap](M18_QUALITY.md) queues
   before freezing a training version. Reject any ambiguous, unreviewed
   conflict or unsupported input. Never silently discard it during a run.
   Reissue IDs, fingerprints, counts and this plan if membership changes.
   No SMS, historical suite, independent test or model predictions as
   training labels.
3. Shuffle document IDs deterministically per epoch, keep related windows
   together and normalize the loss per document. On multi-window documents
   select the highest positive margin with earliest-window ties. Use the
   corresponding two logits for document cross-entropy. Implement bounded
   chunk scoring without accumulating all activation graphs, then backprop
   through the selected window. Verify gradients and dropout behavior on
   synthetic cases before authorization. No naive propagation of positive
   labels to all chunks. Hold incomplete documents and stop for data review.
4. Run fixed seeds 1729, 2718 and 3141 separately. Seed Python, NumPy, CPU
   and CUDA. Use deterministic algorithms, eager attention and the M17
   cuBLAS settings. Dynamic right padding with explicit attention masks,
   workers zero, microbatch 2 documents, accumulation 8, effective 16,
   constant AdamW at 0.00002, weight decay 0.01, FP32 weights, BF16
   autocast, finite checks and norm clip 1.0. Normalize the last partial
   update by actual document count. No implicit CPU fallback.
5. Validate at updates divisible by 90 and at each epoch end, once per
   distinct step. Select earliest minimum validation document log loss.
   Stop after two non-improving evaluations, three epochs or 810 updates
   per seed, whichever comes first. Keep all seed results. Preselect 1729
   as the primary candidate, other seeds for variability. No best-seed
   fishing. Thresholds and calibration never use independent test data.
6. Allocate a new exclusive private run. Save safetensors at validation
   boundaries with optimizer counters and moments, all RNG states, shuffle
   cursor, current epoch, window policy, configuration, code and dataset
   hashes, loss history and parent reference. Write completion markers
   last. Resume only from verified complete boundaries in a new run after
   validation parity. No pickle or arbitrary checkpoint paths. Test
   interruption, tampering and deterministic continuation in the full
   runner. Pilot recovery covers the earlier two-step implementation only.

## Proposed evaluation criteria

- Select a threshold from 0.30–0.90 in increments of .05 on development
  validation only. Require recall ≥90% and FPR ≤10%, maximize positive
  F1, then recall, then higher threshold. If no point qualifies, stop.
  No probability calibration fit on this small sample. Report Brier and
  ten equal-width-bin ECE for probability outputs, with reliability counts.
  Never interpret an uncalibrated SVM margin as a probability.
- Report TN, FP, FN, TP and both held counts. Precision = TP/(TP+FP),
  recall = TP/all positives, F1 = 2TP/(2TP+FP+FN+held positives).
  FPR = FP/all negatives and FNR = FN/all positives. Also report
  (FN + held positives)/all positives, negative holds and review load.
  No credit for abstention. Report average precision (step PR area) and
  ROC-AUC only with both classes and continuous scores. Record support,
  exclusions and undefined denominators. Use the scored subset for
  ranking and calibration, with coverage alongside.
- Require at least 50 positives and 100 negatives per decision population
  for acceptance, pending owner review. The current validation set has
  only 25 and 70. No acceptance claims on undersupported slices. Report
  per source, language, script, intent, direct/indirect, input length,
  window count, boundary and relative location. Require zero unreported
  tail drops, zero incomplete releases and full synthetic marker delivery
  at start, boundary, middle and end. Measure actual misses separately.
- After separate authorization freeze labels, bytes, transformations,
  cutoffs and runner. Compare frozen v1 LR at 0.60, original SVM at its
  recorded rule, the frozen Unicode comparator and DistilBERT on identical
  document IDs and hardware. Report historical data differences. Use
  paired 95% intervals from 2,000 family-level bootstrap replicates.
  Proposed gate against v1 LR requires the upper bound of the FNR
  increase ≤2 percentage points and the upper bound of the FPR difference
  below zero, alongside the absolute gates above. Unsupported comparisons
  stay inconclusive. No tuning after unsealing. Preserve a fresh holdout
  for any revisions informed by the test.
- Measure cold load, warm CPU batch-one median/p95 including tokenization,
  20 warmups and 200 measured documents per supported bucket, same thread
  count and power mode. Report time per window and per document. Proposed
  targets are p95 ≤250 ms for one window and ≤4 s for 16, subject to owner
  approval. Record GPU peak allocated/reserved, free VRAM, host working
  set, system RAM, throughput and wall time. No provider latency included.

## Resource estimate and stops

At current provisional size, ceil(4,315/16) = 270 updates per epoch,
810 per seed and at most 2,430 across three seeds. Scaling just the pilot's
0.2405–0.6111 s/update gives 3.2–8.3 minutes per seed for update work
alone. This excludes window selection, validation, startup and I/O.
Budget 45 minutes per seed including those costs. Stop on nonfinite values,
unsupported CUDA, OOM, a 4.8 GiB allocator peak, less than 2 GiB free host
RAM or less than 30 GiB free disk. Reserve additional space for retained
runs. The measured pilot peak reserved was 1,314 MiB and resumed peak
1,402 MiB. Peak process working set reached 2,912.54 MiB. Neither bounds
the proposed multi-window implementation. Approximately 0.75 GiB per
FP32 model plus two Adam moments checkpoint, about 20.3 GiB for 27 such
checkpoints plus metadata. Preflight at least 55 GiB free for that schedule.
New schedules need a new estimate. On memory failure preserve evidence,
stop, reduce to 1 × 16 and requalify before considering checkpointing.

## Separate training authorization checklist

- [ ] Obtain independent votes, adjudicate, resolve privacy flags and
      review full semantic tails and family membership.
- [ ] Approve a lawful final dataset with sufficient validation support,
      held-out isolation, exact membership hashes and no ambiguous fitting.
- [ ] Review the multi-window learning, CPU latency and fairness protocol.
- [ ] Implement and test a separate full runner, including restart,
      interruption, resource limits and safe failure. Keep the pilot capped.
- [ ] Approve seeds, thresholds, support, uncertainty, budgets and
      unchanged release fingerprints. Freeze comparator configuration.
- [ ] Obtain explicit owner approval of a new immutable authorized plan.
      Independent evaluation and deployment require separate approvals.

## M19-K and L status, 2026-12-25

[Four synthetic GPU updates](M19_INFRASTRUCTURE.md) passed. Real fitting
remains unauthorized. The [triage queue](M18_QUALITY.md) awaits human
review. Validation currently has 25 positives and 70 negatives. The
minimum of 50 and 100 requires at least 25 more positives and 30 more
negatives after adjudication and exclusions. Even restoring all 33 held
rows cannot meet the total. Plan separately approved, licensed and
family-disjoint validation expansion with language and long-input
coverage. Recheck support and freeze membership before selecting any
threshold. Leave the independent population sealed.

Outstanding work includes evidence verification, reviewer separation,
privacy resolution, representative resource and interruption tests,
cumulative restart accounting including checkpoint I/O, multi-seed
resume routing, latency and fairness review and explicit new plan approval.

## M19-M provisional support, 2026-12-25

[Candidate v1](M19_VALIDATION.md) has 88 positive and 123 negative
publisher labels. Counting added review groups once gives 51 and 92.
Human decisions and independent family support remain unresolved.
The plan still references the original 25 and 70. No authorization change.

## M19-N3 and N4 status

The [development analysis](M19_REVIEW_ANALYSIS.md) and optional short
passes do not resolve the pending family or independent review gates.
The [exploratory proposal](M19_EXPLORATORY_PROTOCOL.md) is inactive.
No new population, label policy, threshold or execution is approved.

## M19-O status and conditions before M19-P

| Decision | Status on 2026-12-26 |
| --- | --- |
| Engineering qualification | Pass within the [fixed synthetic protocol](M19_INFRASTRUCTURE.md#m19-o--synthetic-recovery-protocol). Full-size 16-window workloads, partial accumulation and fresh-process continuation matched the predeclared criteria. |
| Exploratory fitting | Blocked. The N4 proposal remains inactive. No approval, real-data execution or threshold change. |
| Independently validated research | Blocked. No adjudicated freeze, established independent support, authorized independent evaluation or release evidence. |

### What evidence verification establishes

`scripts/research_authorization.py` is an offline consistency check
with no CLI, file discovery or execution capability. Its prospective
freeze references the disabled plan by SHA-256 and inherits its exact
resource constraints. Both canonical documents must explicitly say
authorized with JSON boolean true. Both must match separately trusted
digests. Evidence must name the exact config digest and bind distinct
nonempty receipt bytes for every required gate. Exact reconstruction
rejects missing and extra fields, duplicate keys, noncanonical encodings,
wrong types, independent access and budget changes.

The verifier compares the supplied observed snapshot to the pinned
configuration, including manifest and code digests, ordered membership
and source digests, counts, bootstrap lock, weights and tokenizer.
Only Miraoui training and Karotra validation fit this schema. It rejects
identical partition fingerprints and validation totals below 150.
The current diagnostic plan has only 95 validation rows. The Deniz
extension needs a new reviewed schema and explicit population approval.

Synthetic tests supplied all inputs in memory. There are no live approval
pins. The verifier assumes independently derived snapshot fingerprints
and trusted receipt pins. It cannot authenticate an approver, interpret
receipt content, establish disjoint families or prove class support.
Those checks and a verified link to the exact bytes consumed by a future
runner require separate review. Nothing calls this checker to authorize
training. The pinned real gate still rejects execution before loading
data or initializing the framework.

### Outstanding work

Require explicit owner acceptance of M19-O and separate scope and
approval before M19-P. Any proposal to fit even exploratory data must
retain the checklist above and resolve these items first.

- Establish a trusted approval process, independently verify all
  receipts and provenance and freeze a new immutable population and
  plan. Recheck rights, exclusions, family and cross-window isolation,
  label policy, training and validation identities and comparator pins.
- Complete independent human review, adjudication, privacy resolution,
  conflict and semantic tail review. M19-N2 is postponed. Solo review
  cannot supply independent evidence. The [group sensitivity](M19_REVIEW_ANALYSIS.md)
  of 51 positives and 92 negatives still falls eight negatives short,
  even before unresolved exclusions. Reassess support per decision
  population and review fairness, language and long-input coverage.
- Review multi-seed routing and persistent, cumulative time and storage
  accounting across independent invocations, including startup and I/O.
  The M19-O supervisor only shares deadlines within one comparison.
  Review sustained resource use, crash durability and latency separately.
  Reconcile N4's descriptive-only threshold rule with any later proposal.
  No independent test, promotion or deployment approval follows.

## M19-O2 | Local trust and engineering readiness

**Training remains disabled.** The [multi-seed supervisor](M19_INFRASTRUCTURE.md#m19-o2--sequential-synthetic-qualification)
only handles fixed synthetic fixtures. Neither a matching evidence
bundle nor a valid signature opens the real execution gate.

| Question | Verification boundary |
| --- | --- |
| Integrity | M19-O checks canonical bytes, independent config and evidence pins, all six receipt digests, provenance and the supplied snapshot. It cannot establish truth of receipt contents. |
| Authenticity | The application-side verifier uses the existing cryptography library's Ed25519 public-key verification. A valid signature demonstrates use of a corresponding signing key. It identifies the owner only after trustworthy key enrollment. |
| Consent | Require a signed versioned statement, explicit consent, exact development-only scope, no independent access, the trusted experiment/configuration/evidence digests and a current validity interval in Unix seconds. |
| Scientific adequacy | Separate review of rights, adjudication, lineage, family support and protocol remains mandatory even with a valid signature. |

For single-owner use, the owner would generate and retain the private
key separately, verify the public key fingerprint out of band, and
provision that public key and independently reviewed pins outside the
submitted bundle. Fix the experiment identity to the exact reviewed
population, code, environment, seeds, budgets and intended use. Review
the displayed scope and expiry before signing. Keep signing access away
from the runner. Replace or revoke compromised trust configuration before
further use. A trusted clock and an independent record of approvals
already consumed are needed for future live use. The interface itself
does not prevent replay of a valid statement during its validity window.

The tests use ephemeral in-memory test keys. No owner key, identity,
signed authorization, enrollment store, revocation service or signing
workflow was created. The isolated training lock remains unchanged.
Verification runs in the application environment. The future handoff to
an execution service and its trust configuration require separate review.

### Readiness matrix

| Category | Status after M19-O2 | Evidence or remaining condition |
| --- | --- | --- |
| A. Completed engineering | Pass for fixed synthetic scope | [Three seeds](M19_INFRASTRUCTURE.md#o2-results-on-2026-12-26), sequential admission, private checkpoints, planned resume, validation replay, persistent budgets, duplicate prevention, failed and incomplete states, controlled integrity tests and detached signature interface. |
| B. Partially verified engineering | Bounded evidence | One GPU and one epoch per seed with one interrupted seed. M19-O demonstrated exact continuation for 1729. Controlled staging faults preserve earlier checkpoints. Available resource samples are discontinuous. No physical power-loss or long-duration guarantee. |
| C. Outstanding engineering | Required before real execution | Bind a reviewed frozen population to the actual bytes consumed, enforce trust and one-use approval, review persistent campaign limits including failed-work reconciliation, full retention, expected duration and validation cadence. Requalify any changed configuration. |
| D. Scientific blockers | Open | Independent review, adjudication, lawful final use, privacy, semantic tails, source and family isolation, long-input and language support, fairness and comparator protocol. Group sensitivity remains 51 positive and 92 negative, eight negatives short. |
| E. Owner decisions | Pending | Choose the owner trust anchor and key lifecycle, approve the population, intended exploratory claim, label policy, stop limits and review evidence, then separately authorize an immutable plan. Independent evaluation and promotion require distinct decisions. |

**Exploratory engineering readiness is partial.** The synthetic
orchestration requirements passed. A separately scoped exploratory
fit still lacks an approved data binding, operating envelope and live
consent process. The existing diagnostic plan remains disabled.

### Finite path to a decision

1. Resolve human review and support, including the possible validation
   deficit. Freeze eligible membership, rights and exclusions or stop.
2. Have the owner decide whether to pursue the N4 question, choose a
   trust and revocation process and approve an exact protocol for review.
3. Independently review the future runner against that freeze. Bind
   configured trust, receipt verification, one-use approval, training
   inputs and resource budgets. Include storage estimates and an
   operator procedure for stale attempts. Test changed paths with
   synthetic fixtures and review latency and fairness requirements.
4. Obtain a separate explicit go/no-go decision on an immutable plan.
   Keep all existing gates closed until then.
