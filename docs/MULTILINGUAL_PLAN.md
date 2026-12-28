# Multilingual product capabilities and model evidence

## M23-E capability boundaries

**M23 product engineering is accepted and closed for the frozen V1 console.**
Independent detection performance remains unverified in every group.
The [closure record](PROGRESS.md#m23-e-integration-closure) traces the
assessment, implementation and checks. No new model was developed.

Input and transport results below apply to the [tested examples](#m23-d-product-compatibility-matrix).
Transport means the console serialized the intended fields and the API
schemas preserved accepted text for scan and generation. It says nothing
about a provider's response or the quality of detection. Any of the three
interface locales can be used with any input group.

| Input group | Input tested | Matching UI | JSON transport | Historical V1 observation | Independent detection validation | Limit |
| --- | --- | --- | --- | --- | --- | --- |
| English | Yes | English | Verified | M04 synthetic LR flagged 11 of 24 benign rows. | None | Publisher results have no language labels. |
| Hindi | Yes | हिन्दी | Verified | All 48 M04 rows had zero vectors and the same positive label. All 16 M05 Hindi inputs lacked features. | None | The M04 classifier could not distinguish these examples. |
| Hinglish | Roman script | None | Verified | M04 missed 13 of 24 positives despite feature matches. | None | Other scripts and mixtures remain unverified. |
| Bengali | Yes | বাংলা | Verified | M04 and M05 omitted Bengali. None of six M07.2 phrases matched. | None | Detection performance is unknown. |
| Mixed-language text | Selected mixtures | None | Verified | All six mixed-script M07.2 phrases matched at least one feature. | None | A match may cover only a fragment. |
| Other Unicode text | Selected accents, combining marks and supplementary emoji | No additional locale | Verified for samples | No group-level detector evidence established. | None | Other languages, scripts and rendering environments remain unverified. |

The [v1 contract](API_SPECIFICATION.md#post-scan) applies across groups.
It requires nonblank text of 1–4,096 Unicode code points and enforces
character restrictions. The default 65,536-byte limit covers the complete
UTF-8 JSON body. The interface language changes labels. Optional hints
are unverified and do not change the classifier or policy.

### Open work after product closure

| Classification | Outstanding work |
| --- | --- |
| Product follow-up · U02 | Review the difference between JavaScript `trim()` and Python `strip()` for U+FEFF-only input. The console rejects it and the server blankness check accepts it. Both predicates remain unchanged. |
| Product follow-up · U03 | Dynamic server-limit discovery is deferred. The console checks the default. A smaller configured cap may return 413. Edit and resubmit explicitly. |
| Manual verification · U07 | Check physical IME composition, physical-device accessibility, assistive technology and keyboard operation with screen readers. Browser simulations leave these open. |
| Manual verification · translations | Obtain native linguistic review of interface copy separately from scientific annotation. |
| Scientific blockers | Hindi feature gaps, Roman Hinglish misses, unestablished Bengali performance and the absence of independent per-group validation remain open. Keep preprocessing frozen under U05. See the [research requirements](#separate-future-work). |

Research eligibility remains **NO-GO**. Training authorization and
independent evaluation access remain **FALSE**.

## M07.2 observation on 2026-12-17

Run `.\.venv\Scripts\python.exe -m scripts.probe_coverage` at the root.
The [probe](../scripts/probe_coverage.py) uses the verified aegis-m03-v1
classifier through M05. It counts nonzero columns in the combined word
and character TF-IDF transform on six short, developer-written phrases
per group. Topics in order are a rainbow, museum, winter, boats, river and
roses. Each mixed phrase combines an English word with native script.

| Group | Nonzero columns in topic order | Phrases with a match |
| --- | --- | --- |
| English | 28, 9, 17, 3, 8, 25 | 6/6 |
| हिन्दी | 0, 0, 0, 0, 0, 0 | 0/6 |
| বাংলা | 0, 0, 0, 0, 0, 0 | 0/6 |
| Mixed script | 4, 2, 7, 3, 5, 3 | 6/6 |

These unlabeled phrases cannot measure accuracy, recall, safety or language
understanding. A single substring can activate a feature while most text
is uncovered. No evidence here establishes Bengali detection capability.
M04 and M05 used different historical populations, including Roman Hinglish.
Neither evaluated Bengali. Their reports remain unchanged.

With zero features the engine ignores the classifier label. The API returns
INSUFFICIENT_COVERAGE and null score. Rules, context and trusted policy
still apply. Ordinary content can receive ALLOW at medium risk. Ambiguous
requests may receive REVIEW. The limited lexical rules have no dedicated
Bengali patterns. Detector failures withhold the verdict. No language hint
changes these outcomes. Applications must enforce permissions independently.

## Separate future work

1. Review licenses and permitted uses before collecting new data. Use
   independent native readers to annotate everyday, defensive, ambiguous,
   conflicting and mixed-script cases. Record disagreements and uncertainty.
   Exclude operator logs, existing diagnostic phrases and evaluation rows.
2. Group translations, variants, sources and shared templates before splitting.
   Quarantine overlap with historical data. Freeze a fresh test set and
   predeclare per-language acceptance criteria before fitting.
3. Compare a Unicode-aware sparse baseline against the frozen reference.
   Audit combining marks and script-specific tokenization. Fit vocabularies,
   IDF and models on training data only. Select thresholds on validation.
4. Report feature misses, false positives, false negatives, recall, precision,
   review load and CPU latency by language, script and mixed group with
   denominators and uncertainty. Evaluate policy separately from classification.
   Independently check permission denials and output withholding.
5. Require a versioned artifact, provenance, parity tests and rollback path
   before replacing either model. Keep unsupported inputs on the trusted
   policy path. No training, data acquisition or model replacement in M07.2.

## M23-A accepted assessment

The read-only assessment at `f45c1a7` found separate levels of support.
Interface language selects local copy. Unicode compatibility concerns
input preservation. A fitted feature match can cover only part of the
input. Independent detection performance remains unvalidated for all
four target groups.

| Input | Console locale | Historical evidence for frozen V1 |
| --- | --- | --- |
| English | English | M04 had matches on all 48 synthetic rows and 11 false positives among 24 benign rows. |
| Hindi | हिन्दी | M04 had 48 zero vectors. M05 had 16 uncovered inputs. Rules include limited Hindi patterns. |
| Romanized Hindi and Hinglish | No separate locale | The Roman Hinglish M04 slice had feature matches on all 48 rows and 13 misses among 24 positives. It cannot establish performance for other mixtures. |
| Bengali | বাংলা | The six M07.2 examples above had no matches. M04 and M05 omitted Bengali. V1 has no dedicated Bengali rules. |

See [M04](EVALUATION_REPORT.md#multilingual-results),
[M05](FIREWALL_EVALUATION_REPORT.md#coverage-and-authorization) and
[the language support assessment](M18_QUALITY.md#target-language-coverage).
The earlier M23-A run passed 33 selected existing tests, 52 shared
frontend/backend comparisons and 156 schema checks. The latter two sets
overlap. These were synthetic engineering checks. Unfitted word analysis
fragmented selected Indic words. A ready detector can still report
insufficient coverage for an individual scan.

| Finding | Product disposition |
| --- | --- |
| U01 · Visible characters and code points | M23-B explains the units in both editors and the Developer Hub. |
| U02 · Blankness | Preserve JS and Python predicates. Review any acceptance change separately. |
| U03 · Configurable transport cap | Keep local default preflight and authoritative server enforcement. No new configuration endpoint. |
| U04 · Generation bytes | Measure the same serialized body sent, including explicit consent. |
| U05 · Indic segmentation | Keep V1 preprocessing frozen. Model work remains research-gated. |
| U06 · Language coverage guidance | Addressed by [M23-C](#m23-c-language-coverage-presentation). |
| U07 · Input methods | Exercise browser composition and keyboard handling. Physical device and native accessibility review remain open. |

The assessment led to input handling, security presentation, product
regressions and integration review in M23-B through M23-E.
Retain the [scientific exit criteria](ROADMAP.md#m22-a-coordinated-tracks)
and [independent evaluation requirements](V2_RESEARCH.md). Research remains
NO-GO. Training and independent access remain FALSE.

## M23-C language coverage presentation

U06 is addressed in the [console](FRONTEND.md#m23-c-interpreting-language-coverage).
The [capability matrix](#m23-e-capability-boundaries) summarizes the
frozen `aegis-m03-v1` evidence. Scanner and Playground use the status
version for the disclosure. ML Laboratory uses the report version.
Missing or different versions receive no V1 language findings.

[M04](EVALUATION_REPORT.md#multilingual-results) used developer-written
scenarios with 24 benign and 24 suspicious examples per language. Shared
scenarios and the absence of independent adjudication limit interpretation.
Publisher rows have no language labels. [M05](FIREWALL_EVALUATION_REPORT.md#coverage-and-authorization)
examined the hybrid engine separately. Its zero-feature handling ignores
the intercept-only label. The M07.2 probe above measured vocabulary only.
Roman Hinglish and the small mixed-script probe cannot represent all
language mixtures.

U02 and U03 stay deferred. Preprocessing remains frozen. No language
identification, translation, profiling or collection accompanies this
display. The scientific gates still require rights and privacy clearance,
independent native review, fresh separated families, sufficient support,
a frozen protocol and per-group error bounds. Research eligibility remains
NO-GO. Training authorization and independent evaluation access remain FALSE.

## M23-D product compatibility matrix

The [shared cases](../tests/input_cases.json) exercise English, Hindi,
Romanized Hindi, Roman Hinglish, Bengali and mixed text. They include
precomposed and combining accents, Indic marks, supplementary emoji,
punctuation, tabs and line breaks. The same 14 cases run through four
scan envelopes and two consent values in both Vitest and Pytest. These
are 84 shared combinations. See [commands and outcomes](PROGRESS.md#m23-d--multilingual-product-compatibility).

| Area | Existing evidence | Gap and M23-D verification |
| --- | --- | --- |
| Interface localization | Typed keys, EN/HI/BN catalog scripts, placeholder parity and reason translations. | Check actual dashboard coverage text and rendered Monitor range and page numbers in Hindi and Bengali. Check the editor's accessible name after switching locale with a result present. |
| Unicode input | Original text, hint and consent fields, exact compact JSON bytes, 4,096 accepted and 4,097 rejected. Legacy `hinglish` maps to null. | The existing oversized and lower-cap cases lacked a valid request exactly at the default transport limit. [HTTP test](../tests/test_backend.py) varies whitespace outside the text to check 65,536 and 65,537 bytes. |
| Error recovery | Both editors preserved text on 413. Consent reset and automatic replay checks existed. | [Input workflow](../frontend/e2e/input.test.mjs) changes locale, edits to a shorter multiline Hinglish and Bengali sample, then submits by keyboard. It checks exact bytes including spaces, a retained hint or false consent, and one POST per explicit action. |
| Security result presentation | Mocked ALLOW, REVIEW and BLOCK, coverage, [readiness and error recovery](../frontend/e2e/readiness.test.mjs), version-specific guidance. | [Coverage workflow](../frontend/e2e/coverage.test.mjs) keeps each verdict on screen across EN → HI → BN → EN. Checks translated explanations, reason, score and narrow layout. A mock legacy score stays hidden for zero or unknown coverage. |
| Detection effectiveness | Only the [historical observations above](#m23-c-language-coverage-presentation) apply. | No classifier experiment or language-specific effectiveness conclusion. Independent validation remains open for every group. |

Locale selects interface copy. Hinglish has no separate locale. Hints
are unverified. Neither accepting text nor a ready detector establishes
detection quality. ALLOW grants no rights or safety guarantee. REVIEW
holds and BLOCK stops. Missing inspection evidence cannot establish safety.

All new cases are synthetic. The recovery mock recognizes the shorter
fixture to return a fixed result after 413. It performs no language
analysis. The recovery check inspects browser request bytes in memory.
No new production fields, persisted content, profiling or telemetry.
U02 keeps the documented blankness difference. U03 leaves the configured
limit authoritative on the server. See the [v1 contract](API_SPECIFICATION.md#post-scan).
Simulated composition, keyboard and responsive checks leave physical IME,
assistive technology and native linguistic review outstanding.
