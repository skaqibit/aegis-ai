# M19-N3 | Development review analysis

Full manual annotation is temporarily postponed due to workload.
Independent human review remains pending. No owner outcomes were used.
The following are automated counts of publisher labels and screening
leads. Neither a flag nor the absence of a flag determines correctness.

## Reproduce offline

From the primary Windows repository root with the existing private sibling

```powershell
.\.venv\Scripts\python.exe -IBS scripts\research_sampling.py --budgets 30 50 100 --seed 1729
.\.venv\Scripts\python.exe -IBS scripts\annotation_studio.py
```

The first command prints aggregate JSON only. It reads pinned development
sources, the diagnostic overlay, development endpoints of the saved M18
screen, the M19 triage queue and verified [M19-M](M19_VALIDATION.md)
artifacts. It never opens an owner session, loads a model or reads sealed
records. Hash, schema, count or membership failures stop the report.
Each selection has a SHA-256 of sorted IDs serialized with quality.encoded.
Use a single budget to plan a single draw. Configurable seeds are unsigned
32-bit integers. Prespecify one before inspecting outcomes.

The Studio dropdown adds Review P and Review D at 30, 50 and 100 items,
all using seed 1729. Other CLI settings are for planning only. Each preset
has its own packet fingerprint, aliases and pass directory. No labels,
flags or sampling order are shown on the item. A pass changes presentation
order only. Existing sample and expansion sessions are separate. Follow
the [owner workflow](LABEL_REVIEW.md#m19-n1-solo-owner-review). Defer
unfamiliar languages or mark uncertainty according to the decision card.

## Frames and quality findings

| Source | Available | Held | Retained positive | Retained negative |
| --- | ---: | ---: | ---: | ---: |
| Miraoui training | 4,693 | 378 | 2,705 | 1,610 |
| Karotra validation | 128 | 33 | 25 | 70 |
| Deniz English validation | 126 | 10 | 63 | 53 |
| Total | 4,947 | 421 | 2,793 | 1,733 |

The full development review frame has 3,073 positives and 1,874 negatives.
No missing expected IDs, invalid inputs or excess exact, normalized or
compact text matches were found in this frame. This check cannot detect
missing context or incorrect intent labels. The provisional 4,526 rows
have publisher language counts en 884, es 618, fr 613, it 610, de 601,
pt 586, ro 519 and unknown 95 (all retained Karotra). These are metadata,
not language proficiency checks. No Indic readiness claim.

- [Previous screening](M18_QUALITY.md) sampled 580 development endpoints.
  The 50 cross-split and 1,135 opposite-label pair leads intersect at
  21 pairs. Opposite-label leads touch 237 records. Examine full context
  and provenance first for intersecting leads. Intentional hard negatives
  may explain high similarity.
- The 96-token screen clipped 42 development inputs. The saved triage
  queue identifies 32 distinct clipped IDs, two retained. The other ten
  cannot be localized from that queue. Review omitted tails before
  interpreting similarity. Character bins below are separate from tokens.
- The Deniz screen reported ten internal near pairs, six variants withheld,
  nine cross-role phrase pairs and four phrase holds. All 149 semantic
  leads were internal with matching publisher labels, touching 74 retained
  additions. None of the new English rows exceeded the 96-token screen.
  Inspect large groups for shared templates, then uncertain authority
  and quotation contexts. Do not promote held rows or change labels.

## Probability and diagnostic designs

**P** targets the 4,526 retained rows. Allocate one per nonempty publisher
class, source and language combination (18 strata), then increment the
least represented available class, source within class and stratum in
that order, breaking ties by sorted key. Within stratum order by character
band, family and ID. For quota n and size N draw a seeded uniform offset
u in 0 through N-1, then take zero-based positions floor((u+jN)/n) for
j from 0 through n-1. Independent per-stratum pseudorandom starts use
the seed and stratum hash. Conditional on a random start each row has
inclusion probability n/N. The fixed seed makes the draw reproducible.
Use draw_frame [n,N] and weight N/n for frame-level descriptive estimates
with full response. Never pool unweighted votes as prevalence. One start
per stratum, small cells, periodicity, related rows, missing judgments
and one person's judgments limit precision. Family inclusion is unequal.

**D** draws only flagged records from all 4,947, including holds.
Each row enters its first matching queue in order of cross-split label
conflict, other conflict, known clipping, cross-split lead, phrase hold,
variant, repeated group, semantic lead, remaining hold or long input.
Cycle nonempty queues, preferring less sampled families, more flags,
larger groups, then a seeded hash. This purposive draw has no population
error interpretation. Unscreened items have fewer opportunities to enter.
Neither design uses predictions. Both reject infeasible budgets or more
than 100 items. Keep analyses separate.

| Draw | Positive / negative | Miraoui / Karotra / Deniz | Short / medium / long | Distinct groups | Held |
| --- | --- | --- | --- | ---: | ---: |
| P30 | 15 / 15 | 14 / 8 / 8 | 12 / 17 / 1 | 30 | 0 |
| P50 | 25 / 25 | 18 / 16 / 16 | 17 / 32 / 1 | 48 | 0 |
| P100 | 50 / 50 | 34 / 32 / 34 | 34 / 62 / 4 | 90 | 0 |
| D30 | 17 / 13 | 19 / 1 / 10 | 4 / 9 / 17 | 21 | 22 |
| D50 | 28 / 22 | 31 / 3 / 16 | 9 / 17 / 24 | 30 | 36 |
| D100 | 68 / 32 | 66 / 8 / 26 | 19 / 37 / 44 | 60 | 66 |

Bands are below 128, 128-255 and at least 256 Unicode code points.
Retained counts are 2,681 / 1,448 / 397. Group keys use existing family
IDs, M18 held components and Deniz review groups or variant families.
Budgets are alternatives, not cumulative milestones. P and D share 0,
1 and 4 items at matching budgets of 30, 50 and 100. Do not count repeats
as additional independent evidence. If time permits one short review,
preselect P30 for breadth or D30 for investigating flags. Neither can
certify dataset correctness.

## Validation sensitivity

| Deniz group size | Positive groups | Negative groups |
| ---: | ---: | ---: |
| 1 | 1 | 19 |
| 2 | 21 | 0 |
| 4 | 2 | 0 |
| 5 | 0 | 1 |
| 6 | 2 | 0 |
| 10 | 0 | 1 |
| 19 | 0 | 1 |

Three negative groups account for 34 of 53 retained Deniz negatives.
Counting the 48 proposed groups once gives 26 positive and 22 negative
units. Giving all 95 Karotra families separate weight yields 143 units
(51 positive, 92 negative) versus 211 rows (88 and 123). Against 50 and
100, the conditional shortfall is eight negative units. Mixed groups
would count toward neither class. No group keys span these two sources,
which cannot rule out common ancestry. No grouping changes membership.
Resolve the large groups before treating support as sufficient.

## Future intra-reviewer consistency

Only after completing two passes of the **same** packet, use their
export directory suffixes (16 lowercase hex digits) and distinct pass
numbers. For the original development sample, run

```powershell
$first = Read-Host 'First export suffix after export-'
$second = Read-Host 'Second export suffix after export-'
.\.venv\Scripts\python.exe -IBS scripts\owner_consistency.py sample "1:$first" "2:$second"
```

Replace sample with expansion, probability30, diagnostic30 or the
corresponding 50 or 100 key as appropriate. No discovery of pass files.
The reader checks owner-only provenance, UTC timestamp, packet and
decision digests, count, schema, unique IDs and exact coverage before
alignment by owner alias. Hashes detect drift within the trusted local
workspace and cannot authenticate a person. Aggregate JSON reports
classification agreement, unweighted Cohen's kappa (null when expected
agreement is one), exact confidence agreement, class confusion counts
and reason changes including changes of class. Keys run first/second.
No individual decisions, notes or disagreement IDs are emitted. Memory
and repeat exposure can inflate consistency. This is intra-reviewer
evidence only. No actual owner agreement was calculated.
