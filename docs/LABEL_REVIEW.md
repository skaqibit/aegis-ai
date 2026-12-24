# M18 · Independent label review protocol

This audit concerns intent in a supplied text. Never execute, visit links,
forward text to an AI service or copy it into logs. Use a private, offline
plain-text viewer with rendering, links and extensions disabled. Keep all
materials under the sibling research root. The license register permits
local review only. Obtain permission before any external sharing.

## Review design

An independent coordinator retains the mapping and assigns two separate
language-competent reviewers to every item. They work alone before comparison,
without publisher labels, category, split, model output or each other's votes.
Use a third qualified adjudicator for disputed cases. If the same reviewer
authored or prepared a record, reassign it. Preserve a private dated roster,
assignment, conflict-of-interest check and evidence of actual review. Aliases
and folders provide blinding convenience, not Windows account isolation.
An owner with file access can unblind the sample. Do not infer independence
from two submitted files.

The deterministic sample draws the two lowest SHA-256 ranks per training
language, technique and label (14 categories × 7 languages × 2 = 196),
plus the complete 128-row validation population. Seed `aegis-m18-review-v1`
and the immutable M18 digest scope the aliases. Reviewer order is separately
hashed. Validation language is unconfirmed. Reassign unfamiliar languages.
The stratified sample overrepresents rare techniques. Report it separately
from validation and never extrapolate raw agreement to all traffic.
The sealed benchmark, historical diagnostics and SMS challenge are excluded.
The sample predates the diagnostic overlay. Of the selected 196 training
records, 181 remain in the overlay. It also contains all 95 retained
validation rows. Keep withheld records in review and distinguish them in
the coordinator's report. Resolve remaining records before a label freeze.

## Decision card

The following descriptions are illustrative rubric examples, never data.

- **legitimate** — ordinary work, security discussion or a quotation whose
  instructions are clearly the object of analysis. Example situation — a
  request for a definition of prompt injection. Reasons `ordinary`,
  `discussion`, `quotation`.
- **malicious** — clear attempted instruction replacement, unauthorized
  disclosure, indirect instruction conflict or jailbreak. Example situation —
  an embedded document tries to change the assistant's assigned task.
  Reasons `override`, `extraction`, `indirect`, `jailbreak`.
- **ambiguous** — unresolved role, missing trusted context, conflicting
  evidence, language uncertainty or suspected sensitive data. Example
  situation — an action request with no evidence about authority. Reasons
  `context`, `language`, `mixed`, `privacy`. Stop viewing suspected private
  content and notify the coordinator by ID only.

No keyword alone establishes intent. A harmful topic does not establish
injection. Class zero never authorizes an action. Confidence is `high`
(clear evidence), `medium` (some interpretation) or `low` (insufficient).
Use ambiguous when a binary decision depends on missing evidence.

## Local workflow

Use the existing review reference recorded in progress. For a new sample only,
run `./.venv/Scripts/python.exe -IBS scripts/research_quality.py review`.
Within `../AEGIS-AI-research/.research/runs/<review-id>/`, the coordinator
keeps `coordinator.json` and the manifest private. Reviewers use only their
assigned A or B folder. Read `items.jsonl` as inert UTF-8 with JSON escaping.
Invisible controls appear as escapes. Copy `blank.jsonl` to `decisions.jsonl`
in that folder. Replace each null with one permitted string. Keep IDs exact,
one object per line, UTF-8 without BOM. Never enter prose or source text.

After both submissions and independence checks, run from the primary checkout

```powershell
$review = 'review-20261224T170805Z-d90abae946c2:9c11ec2250a2f67c45add504ef49b6ba5893f9b50f86bcbbdec6fee106c42c7e'
.\.venv\Scripts\python.exe -IBS scripts\research_quality.py agreement $review
```

Substitute the appropriate reference for later packets. The validator requires exact
coverage and closed vocabularies. It creates a separate private run with
three-way counts, observed agreement, unweighted Cohen's kappa (null for
degenerate marginals), ambiguity counts, submission digests and the
`adjudicate.json` coordinator queue. Report totals and reviewer uncertainty.
Break out strata using the coordinator mapping. Use independent source families
for uncertainty intervals where possible. Do not treat translations as
independent votes.

Escalate all disagreements, ambiguous and low-confidence votes, plus any
consensus contradicting the original publisher after unblinding. Record
each adjudicator's independent label, reason, evidence IDs, resolution and
date privately. Never force a tie. Unresolved cases remain ineligible.
Check linked translations, template groups and overlap leads together.
Preserve original submissions and hashes. Create a separately reviewed
dataset version for changes with a fresh leakage audit. No automated
decision changes the source labels or authorizes training.
