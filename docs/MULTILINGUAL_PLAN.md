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
