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
