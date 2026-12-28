# Vocabulary diagnostic and multilingual model plan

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
| U06 · Language coverage guidance | Defer broader security presentation to separate owner approval. |
| U07 · Input methods | Exercise browser composition and keyboard handling. Physical device and native accessibility review remain open. |

The proposed product sequence covers input handling, security presentation,
defensive regressions and integration. Only input handling is in M23-B.
Retain the [scientific exit criteria](ROADMAP.md#m22-a-coordinated-tracks)
and [independent evaluation requirements](V2_RESEARCH.md). Research remains
NO-GO. Training and independent access remain FALSE.

## M23-C language coverage presentation

U06 is addressed in the [console](FRONTEND.md#m23-c-interpreting-language-coverage).
The interface locale changes labels. The Unicode column describes input
compatibility within [v1 limits](API_SPECIFICATION.md#post-scan). The
evidence column describes the frozen `aegis-m03-v1` classifier. Independent
validation would require separate scientific evidence for that population.

| Input group | Matching UI locale | Unicode input | Historical evidence | Independent detection validation |
| --- | --- | --- | --- | --- |
| English | en | Yes | M04 synthetic LR flagged 11 of 24 benign rows. | None |
| Hindi | hi | Yes | M04 had 48 zero vectors and a constant positive label. M05 had 16 uncovered Hindi rows. | None |
| Hinglish | None | Yes | M04 Roman Hinglish had 13 misses among 24 positives despite feature matches. | None |
| Bengali | bn | Yes | M04 and M05 omitted Bengali. No matches in six M07.2 phrases. Detection performance remains unknown. | None |
| Mixed-language text | None | Yes | All six M07.2 mixed-script phrases matched at least one feature. One fragment can account for a match. | None |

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
