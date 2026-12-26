"""M19 safe boundaries. No pickle, destructive retention or implicit authorization."""
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import time

from scripts import research_env as env, research_run as run, research_checkpoint as model
from scripts import research_batches as data, research_subset as subset, research_windows as windows
from scripts.research_env import require

PLAN = env.ROOT / "configs/m19_training_plan.json"
PIN = "2e0580a895a679619d32da10ecb575e926281104404381175590f6a3c96a9b94"


def fingerprint(obj):
    return hashlib.sha256(run.encode(obj)).hexdigest()


def plan(raw=None):
    raw = PLAN.read_bytes() if raw is None else raw
    require(hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest() == PIN, "Unreviewed plan")
    cfg = json.loads(raw)
    require(cfg["authorized"] is False and not cfg["evaluation"]["independent_access"]
            and cfg["bootstrap"]["revision"] == model.REVISION
            and cfg["bootstrap"]["lock_sha256"] == env.sha(env.LOCK)
            and cfg["candidate"]["manifest"] == data.CANDIDATE, "Configuration drift")
    w = cfg["windows"]
    require((w["tokens"]-w["special"], w["overlap"], w["max_windows"], w["max_characters"])
            == (windows.PAYLOAD, windows.OVERLAP, windows.LIMIT, windows.MAX_CHARS), "Window drift")
    return cfg


def verify_membership(cfg):
    require(cfg == plan(), "Unpinned population")
    populations = []
    candidate = cfg["candidate"]
    folder, _ = subset.reference(candidate["overlay"], "subset")
    families = set()
    for split in ("train", "validation"):
        meta = candidate[split]
        require(meta["source_sha256"] == data.INPUTS[split][2]
                and env.sha(folder/(split+".json")) == meta["membership_sha256"], "Membership drift")
        rows = subset.population(candidate["overlay"], split)
        keys = {r[field] for r in rows for field in ("family", "text_sha256")}
        require(len(rows) == meta["n"] and families.isdisjoint(keys), "Population drift")
        families.update(keys)
        populations.append(rows)
    return populations


def real_gate(cfg):
    require(cfg == plan() and cfg["authorized"] is True, "Real training forbidden")
    # research_authorization only checks consistency. No execution trust anchor exists.
    raise PermissionError("Missing adjudication, population freeze and owner evidence")


class Budget:
    def __init__(self, cfg, device):
        self.policy = cfg["budget"]
        self.device = device
        self.start = time.monotonic()
        self.seconds = min(180, self.policy["seconds_per_seed"]) if device == "cpu" else self.policy["seconds_per_seed"]

    def check(self, initial=False):
        b = self.policy
        disk = shutil.disk_usage(run.RUNS).free
        ram = run.memory()
        require(time.monotonic()-self.start < self.seconds, "Deadline")
        require(disk >= (55 if initial else b["min_free_disk_gib"])*env.GIB, "Disk limit")
        require(ram["available"] >= b["min_free_system_gib"]*env.GIB, "RAM limit")
        result = dict(free_disk=disk, ram=ram, elapsed=time.monotonic()-self.start)
        if self.device == "cuda":
            import torch
            require(torch.cuda.is_available() and torch.cuda.is_bf16_supported(including_emulation=False),
                    "CUDA BF16 required")
            if initial:
                torch.cuda.set_per_process_memory_fraction(min(.78, b["max_reserved_gib"]*env.GIB /
                                                              torch.cuda.get_device_properties(0).total_memory))
                torch.cuda.reset_peak_memory_stats()
            result.update(allocated=torch.cuda.max_memory_allocated(), reserved=torch.cuda.max_memory_reserved(),
                          free_gpu=torch.cuda.mem_get_info()[0])
            require(result["reserved"] < b["max_reserved_gib"]*env.GIB, "GPU limit")
        return result


def schedule(size, epoch, seed):
    ids = list(range(size))
    random.Random(seed+epoch).shuffle(ids)
    return ids


def publish_checkpoint(temp: Path, step: int, metadata: dict) -> str:
    """Flush each component before making a completed boundary visible by rename."""
    root = temp.parent
    require(root.parent == run.RUNS and temp.resolve() == temp
            and temp.name == f".partial-{step}" and step > 0, "Invalid staging path")
    dest = root / f"step-{step}"
    file = temp / "state.safetensors"
    require(not dest.exists() and file.resolve() == file and file.stat().st_nlink == 1
            and file.stat().st_size > 0, "Incomplete checkpoint")
    digest = run.complete(temp, metadata | dict(weights=env.sha(file)))
    for path in (file, temp/"manifest.json", temp/"COMPLETE"):
        with path.open("r+b") as stream:
            os.fsync(stream.fileno())
    temp.rename(dest)
    return f"{root.name}:{step}:{digest}"


def checkpoint(root, identity, state, net, optimizer, scheduler, cap, budget=None):
    import numpy as np
    import torch
    from safetensors.torch import save_file
    step = state["update"]
    require(len(list(root.glob("step-*"))) < cap, "Retention budget")
    dest = root / f"step-{step}"
    temp = root / f".partial-{step}"
    require(not dest.exists() and root.resolve() == root and root.parent == run.RUNS, "Collision")
    temp.mkdir()
    arrays = {"cpu": torch.get_rng_state()}
    if state["device"] == "cuda":
        arrays["cuda"] = torch.cuda.get_rng_state()
    for name, p in net.named_parameters():
        arrays["model."+name] = p.detach().cpu()
        moments = optimizer.state[p]
        require(set(moments) == {"step", "exp_avg", "exp_avg_sq"}, "Optimizer schema")
        for k, v in moments.items():
            require(torch.isfinite(v).all().item(), "Nonfinite optimizer state")
            arrays[k+"."+name] = v.detach().cpu()
    file = temp/"state.safetensors"
    if budget:
        budget.check()
    save_file(arrays, str(file))
    if budget:
        budget.check()
    numpy_state = list(np.random.get_state())
    numpy_state[1] = numpy_state[1].tolist()
    return publish_checkpoint(temp, step, dict(identity=identity, cursor=state,
                              scheduler=scheduler.state_dict(), rng=random.getstate(), numpy=numpy_state))


def check_schedule(saved, step: int, lr: float):
    require(saved["last_epoch"] == step and saved["_step_count"] == step + 1
            and saved["base_lrs"] == saved["_last_lr"] == [lr]
            and saved["lr_lambdas"] == [None], "Constant schedule drift")


def check_cursor(cursor: dict, identity: dict, step: int, device: str) -> None:
    t = identity["training"]
    size = identity["train_size"]
    batch = t["effective_batch"]
    per_epoch = math.ceil(size / batch)
    epoch, part = divmod(step, per_epoch)
    require(set(cursor) == {"update", "epoch", "offset", "history", "device", "stale",
                            "elapsed", "best", "references"}
            and all(type(cursor[k]) is int for k in ("update", "epoch", "offset", "stale"))
            and (cursor["update"], cursor["epoch"], cursor["offset"]) == (step, epoch, part*batch)
            and 0 < step <= min(t["max_updates_per_seed"], per_epoch*t["max_epochs"])
            and cursor["device"] == device and type(cursor["elapsed"]) in (float, int)
            and 0 <= cursor["elapsed"] < math.inf and len(cursor["history"]) == step,
            "Invalid sampler cursor")
    best, stale, boundaries = None, 0, []
    for i, row in enumerate(cursor["history"], 1):
        epoch, part = divmod(i-1, per_epoch)
        n = min(batch, size-part*batch)
        require(row["step"] == i and row["epoch"] == epoch and row["n"] == n
                and row["lr"] == t["learning_rate"] and 0 <= row["loss"] < math.inf
                and 0 < row["norm"] < math.inf and stale < t["patience"], "Invalid history")
        if i % per_epoch == 0 or i % t["eval_every_updates"] == 0 or i == t["max_updates_per_seed"]:
            loss = row["validation_loss"]
            require(0 <= loss < math.inf and isinstance(row["validation"], dict), "Invalid validation")
            boundaries.append(i)
            if best is None or loss < best["loss"]:
                best, stale = dict(loss=loss, step=i), 0
            else:
                stale += 1
    require(boundaries and boundaries[-1] == step and cursor["best"] == best
            and cursor["stale"] == stale and isinstance(cursor["references"], list)
            and len(cursor["references"]) == len(boundaries)-1, "Invalid selection")
    for ref, index in zip(cursor["references"], boundaries[:-1], strict=True):
        require(re.fullmatch(run.ID + f":{index}:" + run.HASH, ref), "Invalid ancestor")


def checkpoint_record(ref: str, identity: dict, device: str) -> tuple:
    require(re.fullmatch(run.ID+r":[1-9][0-9]{0,2}:"+run.HASH, ref), "Bad reference")
    name, step, digest = ref.split(":")
    folder = run.RUNS/name/("step-"+step)
    run.checked(folder/"manifest.json", digest)
    run.checked(folder/"COMPLETE", hashlib.sha256((digest+"\n").encode()).hexdigest())
    raw = (folder/"manifest.json").read_bytes()
    record = json.loads(raw)
    require(run.encode(record) == raw and set(record) == {"identity", "cursor", "scheduler",
            "rng", "numpy", "weights"} and run.encode(record["identity"]) == run.encode(identity),
            "Incompatible resume")
    check_cursor(record["cursor"], identity, int(step), device)
    check_schedule(record["scheduler"], int(step), identity["training"]["learning_rate"])
    path = folder/"state.safetensors"
    run.checked(path, record["weights"])
    return path, record


def restore(ref, identity, net, optimizer, scheduler, device):
    path, record = checkpoint_record(ref, identity, device)
    import numpy as np
    import torch
    from safetensors.torch import load_file
    cursor = record["cursor"]
    step = cursor["update"]
    arrays = load_file(str(path), device="cpu")
    with torch.no_grad():
        for name, p in net.named_parameters():
            weight = arrays.pop("model."+name)
            require(weight.shape == p.shape and weight.dtype == p.dtype
                    and torch.isfinite(weight).all().item(), "Bad parameter")
            p.copy_(weight)
            for k in ("step", "exp_avg", "exp_avg_sq"):
                t = arrays.pop(k+"."+name)
                require(t.dtype == torch.float32 and torch.isfinite(t).all().item()
                        and (t.ndim == 0 and t.item() == int(step) if k == "step"
                             else t.shape == p.shape and (k != "exp_avg_sq" or t.min().item() >= 0)),
                        "Invalid Adam state")
                optimizer.state[p][k] = t if k == "step" else t.to(device)
    scheduler.load_state_dict(record["scheduler"])
    for group, lr in zip(optimizer.param_groups, scheduler.get_last_lr(), strict=True):
        group["lr"] = lr
    version, values, gauss = record["rng"]
    random.setstate((version, tuple(values), gauss))
    numpy_state = record["numpy"]
    numpy_state[1] = np.array(numpy_state[1], dtype=np.uint32)
    np.random.set_state(tuple(numpy_state))
    torch.set_rng_state(arrays.pop("cpu"))
    if device == "cuda":
        torch.cuda.set_rng_state(arrays.pop("cuda"))
    require(not arrays, "Unexpected tensors")
    return cursor
