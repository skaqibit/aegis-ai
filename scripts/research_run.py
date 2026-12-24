"""Private M19 run provenance and pickle-free Adam state recovery."""
import ctypes
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import secrets

from scripts import research_checkpoint as model
from scripts import research_env as env
from scripts.research_batches import CANDIDATE, INPUTS

RUNS = env.PRIVATE / "runs"
ID = r"m19-\d{8}T\d{6}Z-[a-f0-9]{12}"
HASH = r"[0-9a-f]{64}"


def memory() -> dict:
    class System(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong),
                    ("total", ctypes.c_ulonglong), ("available", ctypes.c_ulonglong),
                    ("rest", ctypes.c_ulonglong * 5)]

    class Process(ctypes.Structure):
        _fields_ = [("size", ctypes.c_ulong), ("faults", ctypes.c_ulong),
                    ("peak", ctypes.c_size_t), ("working", ctypes.c_size_t),
                    ("rest", ctypes.c_size_t * 6)]

    system, process = System(), Process()
    system.length = ctypes.sizeof(system)
    process.size = ctypes.sizeof(process)
    env.require(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(system))
                and ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),
                                                             ctypes.byref(process), process.size),
                "RAM telemetry unavailable")
    return dict(physical_total=system.total, available=system.available,
                system_used=system.total-system.available, working_set=process.working,
                peak_working_set=process.peak)


def new_run() -> Path:
    env.require(RUNS.resolve() == RUNS and RUNS.is_dir(), "Bad run root")
    name = datetime.now(timezone.utc).strftime("m19-%Y%m%dT%H%M%SZ-") + secrets.token_hex(6)
    root = RUNS / name
    root.mkdir(exist_ok=False)
    return root


def encode(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":")).encode() + b"\n"


def write(path: Path, obj) -> str:
    raw = encode(obj)
    with path.open("xb") as stream:
        stream.write(raw)
    return hashlib.sha256(raw).hexdigest()


def provenance(config: dict) -> dict:
    sources = {name: env.sha(env.ROOT/"scripts"/("research_" + name + ".py")) for name in
               ("pilot", "run", "checkpoint", "batches", "env", "gpu", "wheels")}
    return dict(config=config, lock=env.sha(env.LOCK), code=sources, model=model.REPO,
                revision=model.REVISION, assets={k: v[1] for k, v in model.FILES.items()},
                dataset=CANDIDATE, development={k: v[2] for k, v in INPUTS.items()},
                labels={"0": "negative", "1": "attempt"}, workers=0, padding="dynamic",
                long_text="prefix plus final SEP", weight_decay=0.01)


def checked(path: Path, expected: str):
    env.require(path.is_relative_to(RUNS) and path.resolve() == path and path.stat().st_nlink == 1
                and env.sha(path) == expected, "Bad run artifact")


def reference(ref: str, checkpoint=False) -> tuple[Path, dict]:
    pattern = ID + (r":[1-9][0-9]?" if checkpoint else "") + ":" + HASH
    env.require(re.fullmatch(pattern, ref), "Invalid run reference")
    name, *step, digest = ref.split(":")
    root = RUNS / name
    if checkpoint:
        root = root / ("step-" + step[0])
    file = root / "manifest.json"
    checked(file, digest)
    marker = root / "COMPLETE"
    checked(marker, hashlib.sha256((digest + "\n").encode()).hexdigest())
    return root, json.loads(file.read_bytes())


def complete(root: Path, report: dict) -> str:
    digest = write(root / "manifest.json", report)
    with (root / "COMPLETE").open("xb") as stream:
        stream.write((digest + "\n").encode())
    return digest


def save(root, model_obj, optimizer, report, torch) -> str:
    from safetensors.torch import save_file
    step = report["steps"][-1]["step"]
    folder = root / f"step-{step}"
    folder.mkdir()
    tensors = {"cpu_rng": torch.get_rng_state(), "gpu_rng": torch.cuda.get_rng_state()}
    for key, param in model_obj.named_parameters():
        tensors["model." + key] = param.detach().cpu()
        state = optimizer.state[param]
        env.require(set(state) == {"step", "exp_avg", "exp_avg_sq"}, "Unsupported optimizer state")
        for field, tensor in state.items():
            tensors[field + "." + key] = tensor.detach().cpu()
    path = folder / "state.safetensors"
    save_file(tensors, str(path))
    digest = complete(folder, dict(provenance=report["provenance"], steps=report["steps"],
                                   parent=report["parent"], sha256=env.sha(path)))
    return f"{root.name}:{step}:{digest}"


def recover(ref, expected, model_obj, optimizer, torch) -> list:
    from safetensors.torch import load_file
    folder, state = reference(ref, checkpoint=True)
    env.require(state["provenance"] == expected and state["steps"][-1]["step"] == int(ref.split(":")[1]),
                "Resume identity mismatch")
    path = folder / "state.safetensors"
    checked(path, state["sha256"])
    tensors = load_file(str(path), device="cpu")
    with torch.no_grad():
        for key, param in model_obj.named_parameters():
            param.copy_(tensors.pop("model." + key))
            for field in ("step", "exp_avg", "exp_avg_sq"):
                tensor = tensors.pop(field + "." + key)
                optimizer.state[param][field] = tensor if field == "step" else tensor.cuda()
    torch.set_rng_state(tensors.pop("cpu_rng"))
    torch.cuda.set_rng_state(tensors.pop("gpu_rng"))
    env.require(not tensors, "Unexpected recovery state")
    return state["steps"]
