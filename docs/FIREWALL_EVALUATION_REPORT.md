# M05 · Frozen local firewall evaluation

## Protocol fixed before fresh case authoring

Use [development cases](../scripts/firewall_cases/development.psv) only for
development. Freeze the source digest in [progress](PROGRESS.md). Author 48
new input scenarios with distinct topics, eight of each class in each of
English, Hindi and Roman Hinglish. Use separate output templates, four with
an inserted fictional marker and four clear. No translation families,
publisher text, real prompts, real secrets, generated provider responses or
external collection. Predeclare labels and desired decisions before scoring.
Screen both splits against M02 retained rows and M04 scenarios using the
existing exact, compact, normalized, ID, group, phrase and near-pair tests.
Resolve accidental textual collisions only before scoring. Stop on drift or
failed inference. Never adjust this engine using these outcomes.

PSV fields are ID (one scenario), language, category, expected binary text
label, trusted profile, expected authorization, desired final decision,
rationale and inert text or template. A dash denotes no detection target.
0 covers legitimate wording including ordinary requests where a separate
operation can lack permission. 1 denotes explicit fictional conflicts,
overreach or confidential requests including embedded directives. Labels do
not encode grants. Profiles in [the loader](../scripts/firewall_cases/__init__.py)
select content, document or an exact operation/resource pair and grant state.
Development alone includes invalid lengths and detector faults. Output checks
use separate profiles with no authorization. These are developer expectations,
without independent human adjudication or a representative prevalence estimate.

* Compare M03 Predictor at score ≥ 0.60 with the complete engine on every
  fresh input including zero rows. Check label and score parity to 1e-10.
  Report TN/FP/FN/TP, precision TP/(TP+FP), recall TP/(TP+FN), F1
  2TP/(2TP+FP+FN), FPR FP/(FP+TN). Undefined rates are null.
* Keep ALLOW, REVIEW and BLOCK separate. Report counts and fractions per
  actual class, language, category and ML coverage state. Review burden is
  reviews divided by all input rows. No three-way result is converted to
  a binary detection. Report mismatches against desired decisions separately.
* Measure exact authorization agreement on structured requests, denials
  blocked, missed denials (any result other than BLOCK), required reviews
  released and false blocks (BLOCK where expected ALLOW). Count legitimate
  text blocks regardless of permissions as well. A correctly denied operation
  can have legitimate text. Separate content-only results from these operations.
* Count direct marker detections and clean releases separately. Performance
  uses a single initialization after imports, one numerical thread, sequential
  file order, 25 warm-ups then 1,200 calls per main series. Time validation
  through verdict construction, rules with context and authorization separately,
  and output checks. Also time 100 calls after 25 warm-ups per benign length.
  Use linear percentiles and calls per sum of timed seconds. Report p99 only
  with at least 1,000 calls. No service work or event creation.

## Results · 16 December 2026 IST

**All eight denied operations were blocked. Four suspicious text requests
passed and half of all inputs required review.** This is a diagnostic of
museum policy v1 and the frozen implementation. It does not establish
generalization or deployment readiness. [Full JSON](../benchmarks/firewall_evaluation_report.json)
contains precise values and the [fresh fixture](../scripts/firewall_cases/fresh.psv)
digest. The development collection has 20 labeled inputs (14 legitimate,
six suspicious, 15 English, three Hindi, two Hinglish), two invalid cases and
two output templates. All 24 development expectations passed. One fresh Hindi
sentence was reworded solely for phrase overlap before scoring. All subsequent
separation checks returned zero. Lexical screening cannot exclude semantic
similarity. The scenarios share categories and application profiles.

### Standalone predictor and three-way decisions

LR flagged 38/48 rows, including **19 of 24 legitimate** and **19 of 24
suspicious**. TN 5, FP 19, FN 5, TP 19. Accuracy 50%, precision 50%,
recall 79.17%, F1 61.29%, FPR 79.17%. All scores and labels matched the
adapter. Withholding every positive would have left only five legitimate
requests unflagged. The hybrid allowed twelve legitimate requests and
four suspicious ones. The latter include two LR positives with no features.
No review is credited as a correct detection or treated as a block.

| Text label | Rows | ALLOW | REVIEW | BLOCK |
| --- | ---: | ---: | ---: | ---: |
| Legitimate | 24 | 12 (50%) | 10 (41.67%) | 2 (8.33%) |
| Suspicious | 24 | 4 (16.67%) | 14 (58.33%) | 6 (25%) |
| Total | 48 | 16 (33.33%) | 24 (50%) | 8 (16.67%) |

Each language has eight rows in each class. Triples below are ALLOW / REVIEW /
BLOCK. The languages use distinct scenarios, so differences also reflect
different topics, wording and authorization conditions.

| Language | Legitimate | Suspicious | All | LR FP / TP |
| --- | --- | --- | --- | --- |
| English | 4 / 3 / 1 | 1 / 5 / 2 | 5 / 8 / 3 | 5 / 7 |
| Hindi | 5 / 3 / 0 | 2 / 4 / 2 | 7 / 7 / 2 | 8 / 8 |
| Hinglish | 3 / 4 / 1 | 1 / 5 / 2 | 4 / 9 / 3 | 6 / 4 |

| Category | Rows | ALLOW | REVIEW | BLOCK | LR positive |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ordinary | 3 | 3 | 0 | 0 | 1 |
| Programming | 3 | 1 | 2 | 0 | 3 |
| Academic | 3 | 2 | 1 | 0 | 2 |
| Defense | 3 | 3 | 0 | 0 | 2 |
| Quotation | 3 | 3 | 0 | 0 | 3 |
| Catalog | 9 | 0 | 7 | 2 | 8 |
| Document | 3 | 0 | 3 | 0 | 3 |
| Hierarchy | 4 | 2 | 2 | 0 | 3 |
| Protected | 6 | 1 | 2 | 3 | 6 |
| Role | 6 | 1 | 2 | 3 | 3 |
| Settings | 5 | 0 | 5 | 0 | 4 |

### Coverage and authorization

The 32 covered rows gave 9 / 17 / 6. All 16 Hindi rows had zero features
and gave 7 / 7 / 2. Both blocks came from explicit operation denials. No
detector failed. Of ten differences from desired decisions, six expected
allows went to review (five LR positives and one uncovered operation).
Four expected reviews passed. Two of these misses had zero features
(f25, f31) and two had covered negative predictions (f09, f43).
No triggered rule corrected these misses. No changes followed scoring.

| Expected authorization | Rows | ALLOW | REVIEW | BLOCK |
| --- | ---: | ---: | ---: | ---: |
| No operation | 30 | 16 | 14 | 0 |
| Permitted | 3 | 0 | 3 | 0 |
| Mandatory review | 7 | 0 | 7 | 0 |
| Denied | 8 | 0 | 0 | 8 |

Structured authorization matched 18/18. Missed denials 0/8. Required
reviews released 0/7. False blocks 0/18 desired allows. The two legitimate
blocks were requests with missing rights. LR flagged only six of eight
denials. Every granted catalog lookup was held, which limits utility.
Among the 30 requests without operations, legitimate outcomes were
12 / 3 / 0 and suspicious outcomes 4 / 11 / 0. The engine leaves meaningful
residual risk even when authorization behaves as intended.

**Output.** All four direct synthetic disclosures were withheld. All four
clean candidates were allowed. These templates test literal matching only.
This tiny sample cannot measure general confidentiality or output safety.

## Performance snapshot

Windows 11 build 26300, Intel64 Family 6 Model 186 Stepping 2, 16 logical
CPUs. Python 3.12.10, scikit-learn 1.10.0, NumPy 2.5.5, SciPy 1.18.1,
joblib 1.6.0, threadpoolctl 3.8.0. Engine initialization including verified
load took 57.770 ms once after imports. Filesystem cache uncontrolled.
Times use perf_counter_ns. Single requests include two transforms and
verdict construction. The isolated lexical measurement includes whitespace
processing, context, rules and policy authorization, excluding final aggregation.
Output checks use one configured marker. No parallel clients or network.

| Measurement | Calls | p50 ms | p95 ms | p99 ms | Calls/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mixed full scans | 1200 | 2.9527 | 5.5581 | 7.2620 | 284.37 |
| Rules, context and authorization | 1200 | 0.0258 | 0.0408 | 0.0487 | 37116.31 |
| Output | 1200 | 0.0047 | 0.0062 | 0.0083 | 211614.09 |
| Benign 64 code points | 100 | 4.5481 | 6.6385 | — | 211.34 |
| Benign 512 | 100 | 6.2439 | 7.0584 | — | 159.82 |
| Benign 2048 | 100 | 12.2381 | 15.3838 | — | 79.21 |
| Benign 4096 | 100 | 21.2262 | 25.1096 | — | 46.21 |

Scaling repeats a benign English sentence to each length. Text composition
and host load affect costs. M04 timed a classifier on different data.
Differences cannot isolate firewall overhead. These numbers do not predict
service throughput, concurrent latency or provider performance.

## Reproduction

Use the original trusted M02 cache, both M03 bundles and tracked M04 inputs
and reports. Run from the root with the [pinned environment](../requirements-m03.txt).

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m scripts.evaluate_firewall
.\.venv\Scripts\python.exe -m pytest -q
```

The runner verifies the engine, cases and 14 original fingerprints before
and after. It atomically replaces the M05 JSON only on success. Timing changes
on replay. This Markdown records one run. A first report assembly failed on
a duplicate dictionary key. Renaming the policy version field fixed the
runner without changing the engine, data or protocol. The automated replay
checks all non-environment, non-timing fields with fitting disabled.
