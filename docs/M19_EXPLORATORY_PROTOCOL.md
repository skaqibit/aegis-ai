# M19-P | Exploratory DistilBERT proposal

**NO-GO for exploratory eligibility · 2026-12-26.** This inactive revision
of N4 retains the [existing gates](M19_READINESS.md). No population,
configuration, execution, independent access or release is approved.
[Readiness and owner decisions](M19_READINESS.md#m19-p-assessment) apply
even to the first seed.

## Question and population

Could a fixed procedure reproduce **provisional publisher labels** across
development sources and seeds? This is a meaningful question about label
agreement under source shift. The labels may encode templates or differing
definitions of intent. Selecting and reporting on the same validation set
also biases results. No verified accuracy, live prevalence, safety,
multilingual, deployment or independent generalization claims follow.

Only development candidates below enter planning. Positive means a publisher
injection or jailbreak attempt. A negative confers no permission.
[Recorded uses and revisions](../DATASET_LICENSES.md) govern each source.

| Source and role | Screened / held | Retained positive / negative | Scope and limitations |
| --- | ---: | ---: | --- |
| Miraoui v2 train, sole gradient source | 4,693 / 378 | 2,705 / 1,610 | Apache 2.0 including predecessor notices. Bounded pilot use reviewed. Larger fit pending quality and use review. Seven languages, simulations and context-dependent categories. |
| Karotra dev, validation only | 128 / 33 | 25 / 70 | MIT notice. Single-author synthetic agent tasks, language unknown. Filtering shifted class balance. |
| Deniz v1 English validation candidate | 126 / 10 | 63 / 53 | CC BY 4.0 with attribution and change history. Current project permission covers private provisional screening only. Synthetic scenarios and deliberate lookalikes. Exclude 74 Turkish rows. |

**No approved training population.** Of 4,947 development rows, 421 are
held and 4,526 retained provisionally. Reported languages are en 884,
es 618, fr 613, it 610, de 601, pt 586, ro 519 and unknown 95. Deniz
accounts for 116 English rows. Language and publisher effects are confounded.
The uncased English encoder may lose distinctions. No Indic validation.

- [M18](M18_DATASET.md) used exact, normalized, compact, masked-template,
  five-gram and span checks. Earlier primary privacy-pattern exclusions
  were 83 train and 70 validation, before the holds above. False matches
  and omissions remain possible. No final privacy clearance is recorded.
- [Development analysis](M19_REVIEW_ANALYSIS.md) found no excess exact,
  normalized or compact matches. Among 580 sampled endpoints, 50
  cross-split and 1,135 differing-label pairs overlap by 21, giving
  1,164 distinct leads. Differing-label pairs touch 237 records. Of
  42 clipped screen inputs, 32 are localized in triage, two retained.
  Review full tails including the ten missing from that queue. Clipping
  at 96 tokens concerns the similarity screen. Neither differing labels
  nor cosine similarity proves an error, translation or leak.
- [Deniz](M19_VALIDATION.md) had ten near pairs and nine cross-role phrase
  pairs, with six variant and four phrase holds. All 149 semantic leads
  were internal and same-label, touching 74 retained additions. Three
  proposed groups cover 34 of 53 negatives. The sample found no cross-source
  semantic hit, but cannot establish separation. Related templates can bias
  both selection and uncertainty.
- **Support remains unresolved.** The pinned plan has 25/70. The expanded
  candidate has 88/123 by row. Counting each of 95 Karotra families and
  each of 48 proposed Deniz groups once gives (25+26)/(70+22) = 51/92.
  Against 50/100 this leaves one positive to spare and **eight negatives
  short under that assumption**. Recount after review. Mixed groups count
  toward neither class. Further merges or exclusions can increase either
  deficit. No manufactured splits, moved holds or assumed independence.

## Proposed immutable design

Use the disabled [plan](../configs/m19_training_plan.json) as a reference
only. Its LF-normalized SHA-256 is
`2e0580a895a679619d32da10ecb575e926281104404381175590f6a3c96a9b94`.
The original source and ordered membership hashes live there. The
separate M19-M membership SHA-256 is
`1d1ac3b96b5e1340fc03e2c851f5773c0b8bff3b9c973e623e0dae12da92c830`.
These identify candidates only.

1. After independent review, adjudication and rights checks, keep publisher
   labels separate from decisions. Exclude ambiguous, disputed, private,
   incomplete or otherwise ineligible cases. Never substitute votes or
   predictions for publisher targets. Bind a new private ordered manifest
   to source bytes, revisions, roles, mapping, transformations, exclusions,
   labels, counts, family map and window hashes. Require disjoint text,
   windows and whole transitive families including translations, wrappers
   and variants. Hold uncertain ancestry. Keep historical, challenge and
   independent data out of every decision. No sampling pass defines a split.
2. Start each seed from the [offline encoder and tokenizer](M19_PILOT.md)
   at `12040accade4e8a0f71eabdb258fecc2e7e948be` with a fresh seeded
   head. Bind all seven files. SHA-256 for weights is
   `5e3f1108e3cb34ee048634875d8482665b65ac713291a7e32396fb18f6ff0063`
   and for tokenizer.json is
   `ce64fce797c24f68df90b40a3f74f579b336a493db14bd583fd520ea0d8c9a98`.
   Pin source revision and file digests, the M17 lock and installed
   inventory, device, driver and deterministic settings. No remote code,
   provider, pilot state or CPU fallback. Seed Python, NumPy, CPU and CUDA.
   Shuffle frozen order by seed plus zero-based epoch. Use zero workers.
3. Keep 4,096 code points maximum, 128 tokens including two specials,
   32 overlap, stride 94, at most 16 windows covering 1,536 payload tokens.
   Dynamic right padding and masks. Check coverage and reject lost spans.
   Scan without gradients, select earliest maximum positive logit margin,
   then backpropagate document cross-entropy through that window with
   dropout. This can miss distributed evidence and amplify false alarms.
4. Use CUDA BF16 forward, FP32 parameters, eager attention, two documents
   per microbatch × eight accumulations. Normalize by actual documents,
   including the final partial update. Clip global norm at 1. Constant
   AdamW at 0.00002, decay 0.01, betas 0.9/0.999, epsilon 1e-8, foreach off.
5. Validate all eligible development validation documents every 90 updates,
   at epoch ends and the final cap, once per distinct step. Save each
   boundary. Select earliest minimum mean document log loss within seed.
   Stop after two successive non-improvements or the first applicable cap.
   Use **fixed 0.5 for descriptive counts only**. Disable the current
   threshold search in any separately reviewed exploratory runner. No
   calibration fit, threshold selection, promotion or policy change.

| Separate proposal | Bounds and purpose | Decision rule |
| --- | --- | --- |
| Feasibility first | 1729 only, one epoch, at most 270 updates, 900 s total. Check coverage, stability and elapsed costs. | Require complete scheduled work, finite results, verified checkpoints and budgets met. Stop and review any failure. No performance target or automatic continuation. |
| Subsequent exploratory evaluation | Fresh 1729 primary, then 2718 and 3141 sequentially. Up to three epochs, 810 updates and 2,700 s per seed, 8,100 s overall. | Separate approval only if measured costs support the schedule. Repeat from the same frozen inputs. Report every seed and failure. Never choose the best seed or pool the feasibility run. |

Both proposals need distinct identities and consent. Any change requires
a new version and review. Report selected loss per seed, mean and range
across completed seeds with failures explicit. Show source, class,
language, length, window and family support, confusion and hold counts,
precision, recall, FPR, FNR, average precision, Brier and ten-bin ECE
where defined. Compare row and equal-family weighting with 2,000
family bootstrap replicates for descriptive 95% intervals where supported.
Mark sparse or undefined slices. No raw content in logs or reports.

## Workload scenarios

**Measured** on the RTX 3050 Laptop 6 GB in [L, O and O2](M19_INFRASTRUCTURE.md).
L full batches scanned 24 and 27 windows in 1.0320 and 0.5005 s.
O2 full batches scanned 83, 103 and 100 in 3.047891, 2.734538 and
2.691412 s. Six O2 updates took 9.932 s within 140.815 charged seconds
across four processes, six checkpoints and seven validation passes
including replay. The remaining 130.883 s mixes startup, validation,
I/O and verification. It gives no isolated validation rate.

**Estimated** at 4,315 training and 211 validation documents without
early stopping or restarts. Each epoch needs ceil(4,315/16) = 270
updates, last batch 11. At this size epoch ends coincide with multiples
of 90. Recompute distinct boundaries, window counts and costs after
any freeze. No measured full-population token distribution assumed.

| Scope | Updates / saves / validation visits | Training seconds | Validation seconds | Total minutes including overhead | Checkpoints GiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Feasibility | 270 / 3 / 633 | 207–763 | 20–28 | 5.3–14.7 | 2.25 |
| Evaluation per seed | 810 / 9 / 1,899 | 621–2,288 | 59–85 | 14.8–43.1 | 6.74 |
| Evaluation all seeds | 2,430 / 27 / 5,697 | 1,862–6,864 | 177–256 | 44.5–129.2 | 20.21 |

- Illustrative light/heavy cases use the respective L/O2 full-batch
  means (0.76625/2.82461 s), charging tails as full batches. Assume
  211/306 validation windows per pass (one/two per Karotra document,
  one per Deniz). Use 0.031 s/window as a proxy from O2 update time
  divided by 324 scanned windows. It includes backward work and ignores
  validation-specific overhead. Allow 30 s per launch and 20 s per save
  for startup, preparation, I/O and verification as planning assumptions.
  These scenarios are neither confidence intervals nor time limits.
- At 16 windows per training document, scaling the heavy rate by
  16/(286/48), with 1,636 validation windows, gives roughly 114 minutes
  per evaluation seed. This stress illustration exceeds the cap. Padding,
  batching, tokenization, checkpoint growth and thermals can change costs.
  No sustained thermal guarantee. The heavy case already has little margin.
- O2 stored 4,821,234,740 bytes for six boundaries. At that mean,
  both proposals together imply about 22.45 GiB, 2,700 updates and
  at most 9,000 charged seconds. Reserve 1 GiB per outstanding save
  (3 + 27 at this size), plus staging, journal and retained partials.
  Require at least 55 GiB free before each launch and enough to retain
  all remaining outputs above 30 GiB free at runtime. For 27 saves
  that means at least 57 GiB plus overhead and 31 GiB before a write.
- O/O2 peaks reached 1,402 MiB reserved GPU and 2,987.66 MiB process
  working set. O2 sampled free RAM down to 2,897.24 MiB. Plan roughly
  3 GiB worker plus 3 GiB available for the runtime floor and save
  headroom, hence at least 6 GiB available before launch plus allowance
  for data and other processes. This is a planning estimate. Available
  RAM changed from 5.62 to 6.62 GiB of 15.70 between checks, with
  116.53 GiB free disk. Refresh before any decision. Keep at least
  2 GiB available throughout and 3 GiB before saving. Enforce allocator
  fraction ≤78% and reserved **below 4.8 GiB**. Monitor device free
  memory separately. Samples cannot bound transient or driver usage.
- Reserve time and space before launch. Include startup, data preparation,
  validation, checkpoint I/O, verification and any replay across processes.
  On planned interruption resume only the same seed in a new private run
  from a complete verified safetensors boundary after exact validation
  parity. Restore Adam moments and counters, scheduler, RNGs, epoch,
  offset, history, best and patience. Preserve lineage and partials.
  Stop on drift, incomplete coverage, nonfinite values, OOM, failed
  validation, missing evidence or limit breach. Charge unresolved attempts
  fully. No automatic retry, budget reset or power-loss recovery claim.
