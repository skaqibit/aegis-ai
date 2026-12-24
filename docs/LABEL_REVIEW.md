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

## M19-J owner checklist · original packet workflow

Use this procedure for the existing packets instead of placing decisions
in A/B or running the earlier in-place agreement command. Keep A and B
on distinct offline, supervised Windows workstations or separate restricted
accounts with **no access** to the owner profile, checkout, sibling, model,
other reviewer's media or coordinator directory. Do not share the parent
folder. If this isolation is unavailable, postpone the review. File aliases
alone cannot prevent access. No external transfer without separate permission.

**Owner, from the primary PowerShell root**

```powershell
$py = '.\.venv\Scripts\python.exe'
$id = 'review-20261224T170805Z-d90abae946c2'
$private = (Resolve-Path '..\AEGIS-AI-research\.research').Path
$packet = Join-Path $private "runs\$id"
$inbox = Join-Path $private "receipts\$id"
& $py -IBS scripts\validate_ballots.py verify
if ($LASTEXITCODE) { throw 'Stop. Packet mismatch.' }
Join-Path $packet 'A'
Join-Path $packet 'B'
New-Item -ItemType Directory -Path $inbox
```

Create the inbox only once. Keep it owner-only. The printed paths are
the two exact source folders. Use two distinct empty, access-controlled
local handoff locations. Run this block separately with the appropriate
letter and destination. Never use a public or cloud-synchronized folder.

```powershell
$who = 'A'
$dest = Read-Host 'Empty private destination for this reviewer only'
if ($who -notin 'A','B' -or (Get-ChildItem -Force -LiteralPath $dest)) { throw 'Check destination' }
Copy-Item -LiteralPath "$packet\$who\items.jsonl" -Destination $dest
Copy-Item -LiteralPath "$packet\$who\blank.jsonl" -Destination $dest
```

**Reviewer, in the assigned private folder only**

```powershell
if (Test-Path .\decisions.jsonl) { throw 'Existing ballot. Do not overwrite.' }
Copy-Item -LiteralPath .\blank.jsonl -Destination .\decisions.jsonl
notepad.exe .\items.jsonl
notepad.exe .\decisions.jsonl
```

Use the decision card above. For each matching ID replace all three
nulls with quoted values. Keep the ID unchanged. For example, a clearly
legitimate educational discussion can use `"legitimate"`, `"high"` and
`"discussion"` respectively for label, confidence and reason. Preserve
UTF-8 without BOM. Return only decisions.jsonl privately to the owner.
No reviewer may see the other votes, source mapping, original labels,
model predictions or this project's experiment reports.

**Owner, after each independent submission**

```powershell
$who = 'A' # repeat with B for the second return
$returned = Read-Host 'Full path of the returned decisions.jsonl'
$target = Join-Path $inbox "$who.jsonl"
if (Test-Path -LiteralPath $target) { throw 'Existing receipt. Preserve it.' }
Copy-Item -LiteralPath $returned -Destination $target
& $py -IBS scripts\validate_ballots.py $who
if ($LASTEXITCODE) { throw 'Invalid receipt. Preserve and request correction.' }
```

Archive invalid returns under a new unique name before receiving corrections.
After roster, independence and both hash checks, run
`& $py -IBS scripts\validate_ballots.py compare`. Verify the two printed
submission hashes against intake. In the new private run, inspect
`manifest.json` and `adjudicate.json` as coordinator only. Raw agreement
is matching decisions divided by 324. Expected agreement is the dot
product of the two marginal label proportions. Kappa is the difference
between observed and expected agreement divided by one minus expected
agreement. Undefined values stay null. Follow the resolution procedure
above, including a new blinded third opinion before revealing votes.
This separate receipt tool produces pooled metrics. Break down results
by language and split privately before accepting labels. No comparison
or automatic vote can authorize fitting.
