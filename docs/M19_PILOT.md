# M19 · Private DistilBERT engineering pilot

## Source review · 24 December 2026

[distilbert/distilbert-base-uncased](https://huggingface.co/distilbert/distilbert-base-uncased/tree/12040accade4e8a0f71eabdb258fecc2e7e948be)
at `12040accade4e8a0f71eabdb258fecc2e7e948be`. Checked the public repository metadata,
pinned card and [license](https://huggingface.co/distilbert/distilbert-base-uncased/blob/12040accade4e8a0f71eabdb258fecc2e7e948be/LICENSE)
before acquiring weights. Apache 2.0 permits local modification including
fine-tuning. Preserve the license, copyright and attribution, applicable
notices and change record. No redistribution approved. Credit Sanh et al.,
DistilBERT (2019). The English uncased masked-language checkpoint draws
on BookCorpus and English Wikipedia. The model license provides no blanket
rights to acquire those corpora. Bias, lowercasing and limited multilingual
coverage constrain interpretation. Use the tokenizer bundled with that revision.

The published LFS SHA-256 for the 267,954,768-byte safetensors file is
`5e3f1108e3cb34ee048634875d8482665b65ac713291a7e32396fb18f6ff0063`.
The reviewed allowlist in `scripts/research_checkpoint.py` pins every file.
No pickle weights, remote code, separate training corpora or provider calls.

## Execution contract

Use a private Windows PowerShell process in the primary checkout, without
credentials, transcripts or package overrides. Stop on any nonzero exit.
Follow [M17 setup](RESEARCH_ENVIRONMENT.md) and [M18 audit](M18_DATASET.md)
first. Keep the application closed. No package installs or shell activation
required. For an empty model cache only, run
`./.venv/Scripts/python.exe -IBS scripts/research_checkpoint.py --fetch`.
The public acquisition path allows HTTPS only, restricts redirects, bounds
file size and verifies bytes before exclusive creation. A changed file
requires investigation. Never replace an existing checkpoint in place.

The parent checks the serving environment, frozen artifacts and training
inventory. It launches the sibling interpreter with a restricted environment.
The worker blocks Python network connects and disables hub access, remote code
and external tracking. Only reviewed config and tokenizer assets load via
local-only Transformers calls. A concrete classifier receives all 100 encoder
tensors strictly. The five masked-language head tensors are unused. Two
classification layers start from seeded initialization. Outputs are class
0 negative and class 1 injection or jailbreak attempt.

Use a qualification with the exact same options and source hashes as the
pilot. A qualification performs one update on synthetic sequences with
dynamic masks and maximum length 128. It checks pre-update logits against
FP32 inference, positive finite gradient norm, updated head, finite parameters,
optimizer moments and post-update predictions. The CUDA allocator is capped
at 78% or less. On OOM stop and inspect free VRAM. Requalify first with
`--microbatch 1` for 16 accumulation passes. If necessary requalify with
`--checkpointing`. No CPU training fallback.

The pilot supports 1–20 steps, AdamW or Adam, configurable learning rate,
seed and BF16 or FP32. Defaults use AdamW at 0.00002, weight decay 0.01,
global gradient clipping at 1.0, seed 1729, effective batch 16, no worker
processes and no data recycling. It samples without replacement from the
pinned provisional training split. Dynamic right padding uses zeros with
explicit attention masks. Count overflow and keep a prefix plus final SEP
at 128 tokens. This can discard the only relevant span. Longer documents
need reviewed windowing and incomplete-inspection handling before deployment.

Every step evaluates the complete pinned development validation split.
Choose minimum mean validation cross-entropy with earlier step winning ties.
Stop after two consecutive non-improvements. On the chosen step select
maximum positive-class validation F1 over 0.3 through 0.7 by 0.1, preferring
higher thresholds on ties. No independent labels, SMS examples, raw text
logs or threshold deployment. Threshold selection here tests wiring only.

A step directory stores model parameters, Adam moments and step counters,
CPU and GPU RNG states as safetensors. The manifest records their hash,
settings, source and data identity and selection history. Use only a trusted
locally recorded reference. Recovery checks both hashes and reruns validation
before continuing in a fresh run. The deterministic order and completed
step count determine the next batch. An incomplete step without a marker is
ineligible. Keep ancestors for earlier best steps. Hashes detect drift and
provide no protection against a compromised account replacing the records.

## Reproduction on this checkout

Run from the primary root. Use the new references printed by each command
in place of the sample values after changing HEAD or source bytes. References
are run IDs and integrity hashes, with no authentication privileges.

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -IBS scripts\research_pilot.py qualify --steps 2
if ($LASTEXITCODE) { throw 'Qualification failed' }
$q = 'm19-20261224T164238Z-d4c8badded1a:4cbfc91fcfa51b9c4ed57ada5e26d4534f8a65c111273f99d0a718edbc758ee1'
& $py -IBS scripts\research_pilot.py pilot --steps 2 --qualification $q
if ($LASTEXITCODE) { throw 'Pilot failed' }
$step = 'm19-20261224T164507Z-35cf92688f24:1:ff1cb49a19b377bd0b2e93971e051e6d3666b10bb905253e0f9e012beae1cb7e'
& $py -IBS scripts\research_pilot.py pilot --steps 2 --qualification $q --resume $step
```

## Measurements · 24 December 2026

The RTX 3050 Laptop ran 66,955,010 parameters with BF16 autocast,
FP32 parameters, eager attention and no gradient checkpointing.
Microbatch 2 times 8 passes gives 16 per update. Adam moments consumed
535,640,080 bytes. Duration covers synchronized training forward, backward,
clipping and optimizer work. It excludes loading, validation and checkpoint
I/O. Free VRAM and system memory are snapshots. CUDA peaks are PyTorch
allocator measurements. Process peak is the Windows peak working set.

| Run | Allocated MiB | Reserved MiB | Free VRAM before / after MiB | System used before / after MiB | Process peak MiB | Update seconds |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Synthetic qualification | 1,212.12 | 1,304 | 5,161 / 3,773 | 9,198.91 / 10,713.89 | 1,517.29 | 0.4864 |
| Two-step pilot | 1,227.89 | 1,314 | 5,161 / 3,761 | 8,931.23 / 11,343.79 | 2,146.63 | 0.6111, 0.2405 |
| Recovered step two | 1,229.51 | 1,402 | 5,161 / 3,673 | 8,826.42 / 12,185.83 | 2,912.54 | 0.4401 |

The pilot saw 32 distinct training rows. Two exceeded the token budget.
All 128 validation rows fit. The two training losses were 0.71521 and
0.68120 with pre-clip gradient norms 2.76473 and 1.18818. Classifier
weights changed in both steps. Validation losses were 0.69475 and 0.71258.
Selection retained step one with development threshold 0.5. These results
verify mechanics only. No accuracy, language readiness or promotion claim.

Pilot reference `m19-20261224T164507Z-35cf92688f24:e3858a49219966a6ae6120b7fcbc70521c73d7e7ffedc9f8c982879bf70ebcc5`.
Recovery reference `m19-20261224T164624Z-311c88b28f3d:807377f0c7e23059337929364d7f280eceb2c26abfac40fe2cbc40dd16b6991b`.
The replay revalidated the restored first step and executed the second
update once. Both second-step safetensors files have SHA-256
`857661a63fa3df0e766faa4d30644229bcf2149b5c92fd109aa2914bf7c33f29`.
All per-step statistics except timings were identical. Three development
optimizer executions in total, two unique steps. The single synthetic
qualification update is separate. No OOM, fallback, early-stop trigger or
interrupted-write recovery occurred. Repeatability beyond this host and
configuration is unknown.
