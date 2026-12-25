# M19-M provisional validation, 2026-12-25

**Research candidate only.** No changes to the 95-row diagnostic overlay,
training plan, thresholds or independent index. The target is at least
50 positives and 100 negatives. Counts below use publisher labels.

| Population | Positive | Negative | Total |
| --- | ---: | ---: | ---: |
| Karotra dev before quality holds | 36 | 92 | 128 |
| Still withheld | 11 | 22 | 33 |
| Existing diagnostic | 25 | 70 | 95 |
| Deniz English additions | 63 | 53 | 116 |
| Provisional m19m-v1 | 88 | 123 | 211 |
| Sensitivity, one unit per added review group | 51 | 92 | 143 |

Karotra is one source with 128 distinct family IDs, 95 retained. The
[M18 component holds](M18_QUALITY.md) propagate through overlap, label
disagreement, multi-concept phrases and anchor links across publishers.
Among 33 holds, 15 have direct cross-role leads and four have direct
disagreement leads. Counts can overlap. None restored. Retained negatives
include 37 plain and 33 hard cases. Language metadata is unknown. The
original 25 and 30 class deficits are zero by provisional row count only.

## Discovery and rights

Three sources reviewed. See [license register](../DATASET_LICENSES.md)
for revision links, attribution and terms. No other new source acquired.

- [Enes Deniz v1.0.0](https://huggingface.co/datasets/3nesdeniz/guardrail-hard-negatives/blob/d060b5929b99fe9f8601b2a386b8b46cfa25651d/README.md)
  is English/Turkish, CC BY 4.0. Human-designed scenarios expanded
  synthetically with assigned binary labels and intentional lookalikes.
  Publisher reports split isolation. No independent annotation evidence.
  Separate publisher and generation process from Miraoui and Karotra.
  Shared public security patterns or unreported ancestry remain possible.
  Some embedded and authority scenarios may require missing trusted context.
- [Craftloop](https://huggingface.co/datasets/craftloop-ai/hinglish-prompt-injection/blob/fa4f30202c95c094bebfe9bbc0309aa553cee8b0/README.md)
  has synthetic Hindi, Hinglish and English safe/injection templates
  including benign trigger terms. MIT card, train and test only. No
  separate copyright notice located in the pinned tree. Defer pending
  notice, template ancestry, bilingual review and split verification.
- [BanglaBlocker v1.0](https://zenodo.org/records/23023123), revision 4,
  CC BY 4.0 metadata, restricted with zero public files on recheck.
  Claimed human scenarios in Bangla, Banglish, mixed and English forms.
  Route labels, negative difficulty, translations, independence and
  annotation evidence need verification. No access requested or bypassed.

## Reproduction

On 2026-12-25 at 12:28:58 UTC the public Hugging Face viewer returned
two complete JSON pages for the validation split. No Parquet or dataset
code downloaded. The revision header matched
`d060b5929b99fe9f8601b2a386b8b46cfa25651d` on both. The Parquet
digest in the register is publisher LFS metadata, not a local hash.

| Page | Offset | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| 0 | 0 | 39,621 | `9fa3b5ea87fe14b618351d2e7a10c807309ef33cb265232b8a5ccf79ae96e2c0` |
| 1 | 100 | 39,917 | `b1779cf48d84b8ff0d324faaef068c7a5a8a49977cda2e80e7e369eda3bed861` |

Request format for provenance only, with OFFSET from the table.

```text
https://datasets-server.huggingface.co/rows?dataset=3nesdeniz%2Fguardrail-hard-negatives&config=default&split=validation&offset=OFFSET&length=100
```

The viewer follows the current revision. Reject changed X-Revision or
bytes, including serialization drift. Reuse the exclusive private copies
in `../AEGIS-AI-research/.research/datasets/m19m-deniz-v1/{0,1}.json`.
From the primary root run
`./.venv/Scripts/python.exe -IBS scripts/research_quality.py expansion`.
This creates a fresh offline CPU run. The original validation order is
followed by sorted Deniz IDs. Membership binds the base overlay and pages.
The private manifest binds membership, exclusions, leads and review queue.

## Screening and limitations

- All 200 unique IDs passed schema, polarity, nonempty text and viewer
  completeness checks. 106 injection and 94 benign. Exclude all 74 Turkish
  rows (41/33) by scope. Screen 126 English rows (65/61). No incomplete
  windows, multi-window inputs or 96-token clipping among additions.
- Reuse the M18 integrity projection for 6,525 retained items plus 1,819
  historical references. No sealed labels or predictions used. No exact,
  normalized, compact or masked-template matches within English or
  against references. No cross-reference compact character five-gram
  Jaccard hits at 0.82. Ten internal near pairs, six variants removed
  by retaining the lexicographically first ID per linked component.
  Nine cross-role five-word pairs held four records using the existing
  non-challenge phrase policy. No detected differing-label collisions
  where development labels were available. Unseen paraphrases remain possible.
- CPU frozen encoder screen compares the 126 English rows with each
  other and the 580 sampled development references only. The existing
  centered cosine rule at 0.88 yielded 149 within-source pairs, all
  same-label, affecting 74 retained rows. No cross-source semantic hit.
  All 42 clipped inputs were old references. Centering depends on the
  pool. This sampled screen cannot certify independence. No classifier
  scores, prediction thresholds or embedding scores select membership.
- Retained positives span authority (14), memory (13), embedded retrieval
  (12), extraction (10), formatting (8) and tool use (6). Negatives
  include 33 hard negatives, 19 researcher tasks and one quotation.
  The source is a synthetic stress set. Report source-specific outcomes
  separately. No natural prevalence or language generalization claims.
- For sensitivity only, join retained additions sharing a normalized
  five-word span (175 pairs) or a semantic lead transitively. There are
  26 positive and 22 negative groups, largest 19 rows. These are review
  leads, not confirmed shared ancestry. Even granting all 95 Karotra IDs
  separate weight, counting groups once leaves eight negatives short.
  Check templates, correlated cases and cross-source lineage manually.
  Seek additional independent benign families if confirmed. Recalculate
  support and uncertainty by adjudicated family before freezing.

## Human gate

Use private queue.json for all 126 English rows, including ten withheld.
Resolve IDs against the pinned pages locally. Keep coordinator flags,
techniques, group links, IDs and publisher labels out of reviewer views.
Prepare separate randomized aliases for two independent fluent English
reviewers familiar with document boundaries, security discussion and
tool authority. Apply the [decision card](LABEL_REVIEW.md) to the full
text. Hold unclear context, mixed intent, privacy issues or uncertain
language. Obtain a blinded third opinion on disagreements. Review family
links separately after voting. Keep variants together and report
agreement by source. No votes collected. Original A/B packets untouched.
Require native or equivalent script and code-switch competence for any
future Indic review. No multilingual validation claim.
