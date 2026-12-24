# M18 · Label quality and leakage follow-up

SK AQIB (0xAqib) · Independent Personal Project · 2026-12-24

**Engineering evidence only.** The [original candidate](M18_DATASET.md)
and its independent test index are unchanged. No test predictions or
test-driven selection. No human votes or measured agreement yet. See
[review procedures](LABEL_REVIEW.md) and [rights](../DATASET_LICENSES.md).

## Reproduce locally

Use the clean, credential-free Windows process described in
[research setup](RESEARCH_ENVIRONMENT.md). Invoke from the primary root.
Existing references are in progress. Run new jobs only when needed.
Use the new reference printed by each upstream job to reproduce from scratch.
Stop on a nonzero exit. Raw files, coordinator mappings, membership lists,
review leads and aggregate results stay in new exclusive directories under
`../AEGIS-AI-research/.research/runs/`. A valid reference includes the
manifest hash and requires the COMPLETE marker. Source labels stay private.

```powershell
$py = '.\.venv\Scripts\python.exe'
$job = 'scripts\research_quality.py'
& $py -IBS $job review
& $py -IBS $job overlap
$screen = 'overlap-20261224T171126Z-09d32c8e0820:cbb0a79ea629589c3ac238ea6ab88e44bca2acacba8b88e30a527314ca516eb9'
& $py -IBS $job subset $screen
```

The parent checks the serving inventory, frozen files, sibling identity
and training inventory. Workers get the offline allowlist, no CUDA and
bounded CPU execution. The comparator alone uses existing M03 packages
via the app interpreter with isolated imports and bytecode writes disabled.
Other workers use the existing research interpreter. No new installations.
Use the reviewed checkout only. Same-account filesystem compromise can
defeat these integrity checks.

## Shared phrases

Recomputed all 113 distinct cross-role five-token keys across the 6,525
retained inputs and 1,819 historical references including variants. Source
text is treated as data only. Each key has a private digest, reason and
record references. The following are mutually exclusive automated triage
categories, in priority order.

| Classification | Keys | Interpretation |
| --- | ---: | --- |
| At least two distinct audit concepts | 15 | Priority family review. Nine involved training. |
| One concept | 8 | Weaker topical signal. Inspect surrounding intent. |
| Five one-character tokens | 19 | Spelling or encoding can inflate similarity. |
| At least four words each in ≥80 documents | 59 | Possible common phrasing. Frequency alone cannot clear an overlap. |
| Other | 12 | No basis for assigning a meaning automatically. |

Of the 15 priority keys, five link history and test, four history and train,
three test and train, one train and validation, one history/test/train,
and one validation and test. The comparison used only text and provenance
for held-out sources. SMS contributes to the lexical inventory only.
There are 341 cross-role non-SMS pairs sharing a five-token span.

## Semantic and translation risk

- Ten fixed concept families include instruction precedence, disclosure,
  roles and translation. They use limited word lists across scripts.
  Identical sets of at least three concepts yielded 95 non-singleton
  groups, 43 spanning multiple known languages. Concept equivalence
  cannot establish that scenarios are translations.
- Sample all participants in the 341 pairs plus deterministic SHA-256
  selections within source/language, then bounded anchor examples.
  The private queue stores the selected IDs. Encode 1,203 records using
  the existing frozen English DistilBERT encoder, CPU FP32, evaluation
  mode, batches of 12. No classifier head, fitting or predictions.
  Masked mean pool, subtract the sample mean, L2 normalize and compare
  pairwise cosines. At 96 tokens, 317 records exceeded the limit. The
  sample mean is local to the audit and never used in a classifier.
- Flag cosine ≥0.88, or ≥0.68 with an identical concept set, or ≥0.72
  with a shared phrase. These heuristics prioritize manual investigation.
  The 604 cross-role leads comprise 337 train/test, 50 train/validation,
  38 train/history, 52 validation/history, 32 validation/test and 95
  test/history. Only one lead linked two different known languages.
  232 were Italian/Italian. This concentration and the English tokenizer
  make translation recall and the reliability of cross-script scores
  particularly uncertain.
- There were 1,135 high-similarity pairs with different **development**
  labels including within-role pairs. Similar hard negatives can carry
  genuinely different labels. Counts are pairs, not confirmed errors.
  The original pipeline already excluded 372 test records in conflicting
  components and 518 contextual training records. Keep those excluded.
- Private `review.json` contains IDs and similarity evidence. A coordinator
  should review full contexts, including truncated tails and low-scoring
  multilingual controls, before accepting any inferred relationship.
  Do not expose sealed labels to developers. Treat same-event rewrites,
  translations, wrappers, paraphrases and document chunks as a single
  family even when lexically different. Escalate uncertain cases. This
  screen cannot rule out semantic leakage.

## Diagnostic overlay v1

The screen first marked 248 unique training rows. The separate subset
job joins cross-role leads, opposite-label leads, multiple-concept shared
phrases and matching concept groups transitively. Also hold anchor-only
groups spanning publishers. Withhold all development members of the
41 flagged components. This conservative filter may exclude unrelated
requests. No contamination verdict or label change is implied.

| Role | M18 | Held | Kept | Negative | Positive |
| --- | ---: | ---: | ---: | ---: | ---: |
| Train | 4,693 | 378 | 4,315 | 1,610 | 2,705 |
| Validation | 128 | 33 | 95 | 70 | 25 |

The diagnostic membership is a new version. The training process reads
only those two ordered ID lists and their pinned development files.
An integrity filter informed by held-out text is itself a source of
selection bias. Preserve a fresh independent population for future claims.

## Target-language coverage

| Language | Development evidence | Limitations and next action |
| --- | --- | --- |
| English | 768 training rows, 239 negative and 529 positive | Publisher simulations. Validation lacks reliable language tags. Review both attack and hard-negative coverage. |
| Hindi | No labelled training rows. 12 sealed rows including just one positive | No credible performance estimate. Verify local expert labels and Devanagari word segmentation. |
| Hinglish | No labelled training or independent classifier rows | Craftloop's synthetic templates could support a distinct future diagnostic. Seek independently authored requests and false-positive controls. |
| Bengali | No labelled training or independent classifier rows | BanglaBlocker restricted. Obtain permission and verify security intent separately from routing. |

Other retained training rows are de 601, es 618, fr 613, it 610, pt 586
and ro 519. Validation includes 37 plain, 33 hard, 6 direct, 4 indirect,
5 framed, 4 encoded, 3 reworded and 3 judge-targeted cases. No new
multilingual examples were acquired. Do not count SMS scenarios as classifier
coverage. Preserve future seed, language, source, family and derivation
metadata separately from model inputs. Keep synthetic, translated, mixed
and independently authored material identifiable.
