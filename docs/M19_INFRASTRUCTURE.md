# M19-G through J · Training infrastructure

**Real training is blocked.** The accepted [plan](M19_READINESS.md)
and its exact LF-normalized configuration digest are pinned. The runner
rejects changed bytes including an authorization flip. Future approval
requires an independently reviewed evidence verifier and new plan.
Neither command-line arguments nor a user-supplied boolean can unlock it.
The pilot remains separate and capped. No M20 work.

Use an offline credential-free PowerShell in the primary root with the
existing M17 sibling. Stop on errors.

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -IBS scripts\research_training.py verify-inputs
& $py -IBS scripts\research_training.py synthetic
```

The first checks both development source and ordered membership hashes,
counts and disjoint family and text IDs. It never scores or trains.
The second runs CPU synthetic verification with the isolated training
interpreter, no Hub/network or visible GPU, generated integer sequences
only, one tiny random layer and 17,922 parameters. It requires exactly
the built-in fixtures. No checkpoint is loaded from the pilot. The
`real` command stops before framework initialization. Its prospective
CUDA path, unreachable today, uses the reviewed offline encoder loader,
BF16 and FP32 parameters with no CPU fallback. Real orchestration,
authorization evidence, multi-seed resumption and full-size behavior
require further review. No actual GPU benchmark was performed here.

## Objective and validation

Reuse the M19 inspection tokenizer, coverage checks and window generator.
Reject incomplete records and identical cross-partition windows.
Training receives documents as units. Scan each document under eval
mode without gradients, take the first maximum positive logit margin
and backpropagate once through that window with training dropout enabled.
Inference uses the same maximum because binary softmax is monotonic in
the margin. This hard multiple-instance objective avoids labeling every
window as malicious and backpropagating once per window. Dropout makes
the second pass stochastic. Weak distributed evidence can be missed,
gradients reach only the winning span and more windows give more
opportunities for false alarms. Mean pooling can dilute rare evidence.
A smoother pooling experiment would require separate approval.

Sum the selected document losses and divide by the actual update size,
including a partial tail. Clip once after accumulation. AdamW follows
the plan's constant schedule. Seed Python, NumPy and PyTorch. Shuffle
the frozen order by seed plus zero-based epoch. Validate on interval
and epoch boundaries once, select earliest minimum document loss and
stop after two non-improvements. Synthetic mode uses 19 training and
six validation fixtures, interval one, maximum six updates and FP32.
No validation threshold qualifies with six fixtures.

The validation library provides confusion and hold counts, precision,
recall, F1, FPR, FNR, step PR area (average precision), tie-aware ROC
area, Brier, ECE, bin counts, Wilson 95% descriptive intervals for
recall and FPR, language and long/short slices. Single-class ranking
is undefined. No threshold for undersupported or incomplete populations.
0.5 is a reporting probe only in that case. Reported intervals assume
independence. The later paired family bootstrap, independent comparison
and release criteria in the plan remain required. CPU timing here uses
12 warm measurements of already tokenized synthetic documents after
two warmups. No end-to-end latency claim.

## Publication and recovery

Each validation boundary writes a hidden staging directory in a fresh
private run. Write safetensors, JSON metadata and a digest marker before
a same-volume directory rename. This protects visibility of a complete
boundary, without a power-loss durability guarantee. Reject wrong paths,
hashes, source versions, plans, fixture identities, device and step
mismatches. Preserve model tensors, Adam moments/counters, scheduler,
Python, NumPy, torch CPU and applicable CUDA RNG, epoch and next document
offset, selection and histories. An interrupted partial step is replayed
from the last published boundary. Only resume trusted printed references.

```powershell
$checkpoint = Read-Host 'Published synthetic step reference including its SHA-256'
& $py -IBS scripts\research_training.py synthetic --resume $checkpoint
```

Recovery always creates a new run. Keep the original ancestors. The runner
limits writes per run to epoch count plus the interval count, refuses
collisions, preserves incomplete directories and never prunes older runs.
Stop for disk review instead of deleting files. Preflight 55 GiB free,
maintain 30 GiB disk and 2 GiB available RAM, enforce the planned
4.8 GiB CUDA ceiling. Resource checks are cooperative at update or
validation boundaries. The synthetic child also has a 300-second outer
timeout and 180-second trial budget. Hard failures can leave a partial
directory. Hostile same-account modification is outside the hash trust
boundary. Test power loss, real multi-seed orchestration, total runtime
and memory under representative workloads before any future approval.

For human review use the [M19-J owner workflow](LABEL_REVIEW.md#m19-j-owner-checklist--original-packet-workflow).
See [progress](PROGRESS.md) for verification evidence.

## M19-K and L bounded verification, 2026-12-25

The earlier CPU result above covers G through J. The separate
`gpu-fixture` mode uses only the fixed integer fixtures, seed 1729 and
verified offline DistilBERT encoder with a new binary head. It refuses
resume and does at most four updates. The real plan remains pinned false.

K found that input verification discarded the checked rows and the
future real path read them again. It now consumes the verified snapshot.
The prior fit budget restarted after initialization. One budget now
spans model loading and fit, with checks per microbatch, before AdamW,
per validation document and after checkpoint writes. A nonfinite FP32
margin stops selection even if both logits were finite. Recovery checks
constant LR, scheduler counters, parameter and moment shape, dtype and
finiteness, nonnegative second moments and each Adam step. No objective
change. BF16 autocast covers forward computation, followed by FP32
margins, cross entropy and parameter updates. Accumulation divides
each microbatch sum by 16 or the actual tail size of three.

L used an RTX 3050 6GB Laptop GPU and 66,955,010 parameters. Each epoch
scanned 31 windows across 19 documents, including eight multi-window
documents. Each validation scanned nine windows across six documents.
Payloads of 15 to 238 tokens used up to three windows with 32-token
overlap and full coverage. Repeated token fixtures limit semantic realism.

| Update | Documents | Windows | Seconds | Mean loss | Preclip norm | Validation loss |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 16 | 24 | 1.0320 | 0.689661 | 1.4951 | |
| 2 | 3 | 7 | 0.1547 | 0.703537 | 3.5706 | 0.657695 |
| 3 | 16 | 27 | 0.5005 | 0.676336 | 1.8475 | |
| 4 | 3 | 4 | 0.1927 | 0.760896 | 3.7909 | 0.637591 |

Update timing includes window scans through post-step finite checks,
excluding validation and checkpoint I/O. All gradients required clipping
at norm 1. Step 4 won by validation loss. Both immutable checkpoints
passed manifest, marker and state hashes. Step 4 reloaded on CUDA after
clearing optimizer state. No continuation update or crash replay.

The worker measured 68.922 s through restore, with a 590 s cooperative
limit and 600 s parent timeout. CUDA reported the configured 78% allocator
fraction, below the 4.8 GiB ceiling. Peak allocated/reserved memory was
1,228.13/1,306 MiB. Free GPU memory was 5,161 MiB initially and 3,769 MiB
at the lowest recorded boundary. Peak process working set was 2,322.93
MiB and lowest recorded available host RAM was 4,182.70 MiB. Boundary
samples do not establish continuous minima. No actual exhaustion or
timeout occurred. Limit trips and unavailable CUDA were mocked. No
full-length 16-window stress, accuracy, fairness or real-data inference
claim follows from this experiment.

## M19-O | Synthetic recovery protocol

The [predeclared comparison](DECISIONS.md#m19-o-2026-12-26) extends
K/L with an isolated supervisor. The command is
`.\.venv\Scripts\python.exe -IBS scripts\research_qualification.py`.
It takes no input paths, seed overrides or external checkpoints. Each
invocation creates fresh private directories and requires separate GPU
authorization. It uses the M17 environment, offline model loader and
the shared document optimizer. The supervisor times subprocess startup,
checkpoint writes and exit. It caps A at 600 seconds, shares another
600 seconds across both B workers and caps the whole comparison at
1,800 seconds. No retry. Preflight 55 GiB free per worker, 30 GiB disk
and 2 GiB host RAM floors, one extra GiB of each before checkpointing.
The allocator fraction is capped at 78% on this 6 GiB GPU. The 4.8 GiB
reserved limit and native CUDA BF16 requirement remain in force.

Seed 1729 generates space-separated letters with alternating binary
targets. The verified tokenizer must reproduce the expected window IDs
and lengths with complete coverage. A warning above 512 tokens occurs
before chunking. No model input exceeds 128 tokens. Payload lengths
include 125/126/127, 1,442/1,443 and 1,535/1,536. The 19 training
documents span 108 windows (seven single-window and twelve multi-window
documents). Six validation documents span 40 windows. Three training
and two validation documents reach 16 windows. The ordered fixture digest
is `0e2a251ef2e6af3a31c7d8a1169ab433dd4fa9eea96a4edfecba279ba4a9e9eb`.
The 1,537-token negative control must stop before fitting.

As in K/L, forward logits must be BF16 on CUDA. Parameters stay FP32.
Use the pinned 2 × 8 accumulation and dynamic right padding. The partial
update uses two microbatches of sizes two and one with denominator three.
Check finite logits, margins, loss, gradients, updated weights and saved
Adam state. Validation runs every update for this fixture. Recovery
also repeats the saved validation before the next update. The checkpoint
reader verifies canonical metadata, sampler position, history counts,
selection, ancestry shape, constant schedule and complete hashed files.
Source fingerprints include every research script. Changing any of them
invalidates earlier resume identities. Existing evidence stays private.

### Measured on 2026-12-26

NVIDIA GeForce RTX 3050 6GB Laptop GPU, torch 2.16.0+cu132,
66,955,010 parameters. All six optimizer updates completed within
budget. Both arms processed 35 training document visits and 211 scanned
windows. A validated 18 document visits (120 windows). B validated 24
(160 windows) including the separate six-document parity pass.

| Update | Documents | Windows | Seconds A | Seconds B | Loss | Norm before clipping | Validation loss |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 16 | 83 | 3.0911 | 2.3689 | 0.694983 | 1.515237 | 0.693099 |
| 2 | 3 | 25 | 0.5852 | 0.7497 | 0.757230 | 3.463547 | 0.694982 |
| 3 | 16 | 103 | 1.7533 | 1.7640 | 0.690650 | 2.019043 | 0.695463 |

Update durations span document scanning through post-step finite checks,
excluding validation and writes. All gradients required clipping at 1.
No nonfinite values or resource trips. Both arms selected step 1,
then stopped at patience two coinciding with the three-update cap.
No threshold qualified. Synthetic losses have no accuracy interpretation.

| Worker | Wall seconds | Peak allocated MiB | Peak reserved MiB | Min free GPU MiB | Peak process MiB | Min free RAM MiB | Min free disk GiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A uninterrupted | 101.094 | 1,228.13 | 1,304 | 3,771 | 2,221.24 | 3,883.02 | 123.29 |
| B through step 1 | 30.016 | 1,212.10 | 1,304 | 3,771 | 2,202.76 | 3,947.51 | 122.55 |
| B fresh restore and steps 2–3 | 37.375 | 1,229.51 | 1,402 | 3,673 | 2,987.66 | 3,205.98 | 121.05 |

Supervisor comparison time was **174.657 seconds** including child
startup, checkpoint I/O, process exit and cross-run verification. Worker
times sum to 168.485 seconds. CUDA allocator peaks and Windows peak
working sets are high-water marks. Available memory and disk minima
are cooperative samples including microbatch, validation and checkpoint
checks. Transient lows between checks remain unknown.

### Recovery outcome

The interrupted worker exited normally after publishing step 1. A new
interpreter restored it, reproduced validation exactly and processed
the remaining three documents of epoch 0 before entering epoch 1.
The three (epoch, next offset, stale count) tuples were (0,16,0),
(1,0,1) and (1,16,2). Both arms had identical optimizer and scheduler
counters, learning rates, Python and NumPy RNG, history including
validation metrics, selection and cursor. Each pair of independent
803,518,504-byte state files matched byte for byte. Each contained 104
FP32 parameter tensors, both Adam moments and a step scalar per parameter,
plus CPU and CUDA RNG. Final parameter difference was exactly zero.

| Step | Shared state SHA-256 |
| --- | --- |
| 1 | `f3b58484c09cdde738370a61466f7f6ce5a274a5a1ff9cdc8ef4acce3c6ffdf9` |
| 2 | `e866d79bf26b1df1027b0df292831dc3222ce6ad79ed4c44bf5cf6a22478a29a` |
| 3 | `338c782f6f28da139ca9a38f974cd44366ca5112e6905973aaeaf4f503b3cef9` |

This establishes controlled replay at one complete boundary on this
machine. Physical power loss, abrupt termination mid-write, sustained
loads and other seeds or hardware remain unverified. See
[readiness](M19_READINESS.md) for outstanding gates.
