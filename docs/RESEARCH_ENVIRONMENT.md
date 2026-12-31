# M17 · Windows research environment

Owner and Developer — SK AQIB (0xAqib) · Independent Personal Project

Run from the **primary** `AEGIS-AI` root on `develop/v2.0`. Keep the
launcher stopped and use a clean, private Windows PowerShell 5.1 process
without API credentials, shell transcripts or package-index overrides.
The setup tool checks the pinned 3.12.10 base executable behind the
application interpreter. Bare `py` selects 3.15 on the audited machine.

## Layout and first use

The sibling is a clean, detached copy of the M16 baseline. It has its own
Git objects. Run the following two commands **only for a new installation**,
with no existing sibling. The local source must still contain the specified
commit. Check each native exit code in PowerShell and stop on failure.

```powershell
git clone --no-hardlinks --no-tags --no-checkout --single-branch --branch develop/v2.0 . ..\AEGIS-AI-research
git -C ..\AEGIS-AI-research switch --detach 5c88a683eba7d54ebbc8b908a1446fb3254b8057
```

Keep the research scripts and lock in the primary repository. The sibling
provides a working directory with no private models, user datasets,
application environment or database copied from the primary. Use these
commands in order, stopping on any error. The bootstrap uses only Python
standard library modules. No activation, global installation or changes to
Git trust settings are needed.

```powershell
$Python = '.\.venv\Scripts\python.exe'
& $Python -IBS scripts\research_env.py create
& $Python -IBS scripts\research_env.py fetch
& $Python -IBS scripts\research_env.py resolve
& $Python -IBS scripts\research_env.py install
```

- `create` refuses an existing environment or private directory. It uses
  the verified base Python executable without system site packages.
- `fetch` is the online step. It reads [the lock](../requirements-m17.lock),
  fetches exact HTTPS URLs without forwarding proxy settings or following
  redirects, and publishes a wheel only after a matching SHA-256. Rerun to
  verify existing files and continue incomplete transfers. Never run two
  writers for the same wheel. The bootstrap used a separate Torch transfer
  with `fetch-deps` for the other wheels.
- `resolve` checks the exact wheel set, embedded names, versions and
  SHA-256 values and refuses direct URL dependencies. It resolves the six
  roots with pip offline and compares every dependency and hash against
  the lock. The resolution report lives in the private directory.
- `install` repeats the checks, installs wheel-only with `--no-index` and
  `--require-hashes`, runs `pip check`, checks the entire distribution
  inventory including bundled pip, and imports both classifier classes.
- Child processes get an allowlisted environment, private temp, cache and
  profile paths, offline Hub mode and telemetry opt-out. The Windows
  account and host remain trusted. A virtual environment is not a sandbox.
  Do not supply a Hub token or log in through this environment.

## Provenance and reproducibility

The [PyTorch index](https://download.pytorch.org/whl/cu132/torch/) lists
the CPython 3.12 AMD64 CUDA wheel. Other wheel URLs and SHA-256 values come
from PyPI release metadata for the exact distribution and version, with
yanked artifacts excluded. Wheel sources and hashes are paired in the lock.
Installations are specific to Windows x64. The lock excludes pip itself,
which is supplied by the fingerprinted base interpreter's ensurepip bundle
(25.0.1). Check the [release matrix](https://github.com/pytorch/pytorch/blob/main/RELEASE.md)
and [NVIDIA compatibility table](https://docs.nvidia.com/deploy/cuda-compatibility/latest/minor-version-compatibility.html)
before changing the PyTorch build.

The six roots are PyTorch 2.16.0+cu132, NumPy 2.5.5, Transformers 5.27.1,
Tokenizers 0.23.3, Safetensors 0.8.0 and Hugging Face Hub 2.8.0.
PyTorch requests selected NVIDIA Windows libraries through the
[cuda-toolkit 13.2.2 metapackage](https://pypi.org/project/cuda-toolkit/13.2.2/).
It carries dependency metadata. No system Toolkit installer, nvcc or driver
installation is part of this setup. The driver-reported UMD version and
PyTorch's runtime version describe different components.

For a new lock, resolve the six roots on the same platform with binary-only
pip in a disposable environment. Review every package name, source, selected
build and hash against official release metadata. Never copy an unreviewed
pip report into Git. Hash review protects repeat installations against
unexpected changes, not a compromised publisher. Keep original binaries
private. Preserve the prior lock and freeze a new run with its own lineage.

## M17-C synthetic qualification

After install, verify the source branch and allow an uninterrupted run.

```powershell
.\.venv\Scripts\python.exe -IBS scripts\research_env.py gpu
```

The child checks the training interpreter and runtime, denies Python
socket connections and uses offline settings. It constructs tiny random
encoders from local configs. No input text, datasets, model references,
checkpoint loading or external tracker is involved. Seed 1729, vocabulary
512, two layers, hidden width 64, four attention heads, length 64, two
labels and no dropout. Each trial takes a single AdamW step at 0.00002.
The goal is to exercise the numerical path without fitting a classifier.

Require GPU placement, finite losses and gradients, nonzero gradients,
changed finite parameters and finite evaluation outputs. Compare the
matrix operation to the CPU with absolute and relative tolerances 0.0001.
Compare accumulation (two microbatches of one) against the FP32 batch of
two. Absolute loss and max logit differences must be at most 0.00001,
0.002 and 0.01 for FP32, FP16 and BF16 respectively. Relative gradient
L2 errors must be at most 0.0001, 0.05 and 0.15. Require identical seeded
logits, gradients, loss and post-update outputs on the repeated runs.
These are qualification tolerances for these tiny synthetic fixtures only.

The child uses a 240-second deadline, a CUDA allocator cap of at most
78% and a peak reserved limit below 4.8 GiB. Peak values cover the
forward, backward, first optimizer step and evaluation. They measure
PyTorch's allocator, excluding some driver and desktop memory. Review the
private `.research/runs/<id>/manifest.json` and its SHA-256 in `COMPLETE`.
An incomplete run is never a pass. Use a new run ID after any failure.
Check the application and release fingerprints again before acceptance.

## M19-P4 bootstrap compatibility

DEP-03 changed Starlette from 1.10.0 to 1.11.2 in the application
environment. The bootstrap hashes sorted, canonical `name==version`
entries joined by LF, including pip. The [P4 verification record](PROGRESS.md#m19-p4-bootstrap-compatibility)
documents the single accepted replacement and the prior inventory.
Keep the M17 research lock separate. Stop on any further drift.

The bootstrap check runs before supervised work, including O2 status.
Passing it leaves a separate source identity check. Pilot provenance
includes the bootstrap file, and checkpoint and O2 identities include
the research scripts. The P4 change makes current-code O2 status replay
and resume incompatible with the old journal. Preserve the recorded
specification, journal, claims, checkpoints and measurements together.
Do not relabel historical evidence, reset accounting or retry the old
campaign. Any future execution needs a new reviewed identity and separate
explicit authorization. Scientific work remains on hold.

## Recovery and troubleshooting

- Reserve at least 30 GiB free before setup. Wheel payloads total
  2,311,068,589 bytes. Allow for extracted libraries and temporary files.
- If the checkout or app fingerprint is wrong, stop. Check the workspace,
  branch and interpreter. Do not change ownership, use a global safe-directory
  exception, or install into the serving environment.
- On network interruption retry the affected fetch only after its previous
  process exits. If the server refuses resume, preserve the partial for
  investigation and use a fresh private workspace. Never ignore TLS errors
  or bless a new hash. Stop on version, origin or hash discrepancies.
- For missing DLLs, first verify the selected interpreter, Microsoft Visual
  C++ runtime, package inventory, architecture and NVIDIA driver. Do not
  install a system Toolkit or replace the driver as an automatic repair.
- If the NVIDIA utility works in PowerShell but fails in the isolated
  process with NVML exit 255, verify that the allowed Windows system paths
  include `PROGRAMFILES`. Do not pass the entire shell environment.
- Stop research processes for rollback. Leave the primary application,
  frozen files and both checkouts in place. Rebuild in an independently
  approved clean workspace if necessary. Never run the v1 fixed-path
  training or evaluation writers here.

See [the research protocol](V2_RESEARCH.md) for storage and qualification
rules and [progress](PROGRESS.md) for measured evidence.
