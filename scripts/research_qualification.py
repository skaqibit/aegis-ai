"""M19-O fixed offline CUDA comparison. No user inputs or external resume path."""
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import time

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import research_env as env, research_gpu as gpu, research_lifecycle as life
from scripts import research_training as training, research_run as run
from scripts.research_env import require


class Monitor(life.Budget):
    def __init__(self, cfg: dict):
        super().__init__(cfg, "cuda")
        self.seconds = 590
        self.extrema: dict[str, int] = {}

    def check(self, initial: bool = False) -> dict:
        sample = super().check(initial)
        for name, value in dict(allocated=sample["allocated"], reserved=sample["reserved"],
                                peak_ram=sample["ram"]["peak_working_set"],
                                free_ram=sample["ram"]["available"], free_gpu=sample["free_gpu"],
                                free_disk=sample["free_disk"]).items():
            pick = min if name.startswith("free") else max
            self.extrema[name] = pick(value, self.extrema.get(name, value))
        return sample


def initialize(cfg: dict, seed: int):
    require(sys.flags.isolated and Path.cwd() == env.LAB and Path(sys.prefix) == env.VENV
            and os.environ.get("HF_HUB_OFFLINE") == "1"
            and os.environ.get("CUBLAS_WORKSPACE_CONFIG") == ":4096:8"
            and seed in cfg["training"]["seeds"], "Invalid worker")
    sys.addaudithook(gpu.deny_remote)
    budget = Monitor(cfg)
    life.model.verify()
    import torch
    import numpy as np
    from scripts import research_pilot as pilot

    budget.check(initial=True)
    require(torch.cuda.device_count() == 1 and "RTX 3050" in torch.cuda.get_device_name(),
            "Unexpected GPU")
    torch.use_deterministic_algorithms(True)
    training.torch = pilot.torch = torch
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    net, tokenizer, _ = pilot.initialize(training.batches.Settings(seed=seed))
    train, valid = training.representative(tokenizer)
    return net, train, valid, budget


def worker(stage: str, parent: str | None) -> None:
    require(stage in ("full", "interrupt", "resume")
            and (stage == "resume") == (parent is not None), "Invalid worker stage")
    cfg = life.plan()
    seed = cfg["training"]["seeds"][0]
    net, train, valid, budget = initialize(cfg, seed)
    torch = training.torch
    try:
        ref, _ = training.fit(net, train, valid, cfg, seed, "cuda", "qualification",
                              parent, 1 if stage == "interrupt" else None, budget)
        require(stage != "interrupt", "Missed interruption")
    except InterruptedError as exc:
        require(stage == "interrupt", "Unexpected interruption")
        ref = str(exc)
    budget.check()
    print("RESULT", json.dumps(dict(ref=ref, extrema=budget.extrema,
                                    fraction=torch.cuda.get_per_process_memory_fraction(),
                                    gpu=torch.cuda.get_device_name(), pid=os.getpid())))


def comparable(record: dict) -> bytes:
    """Compare the entire checkpoint except process-specific bookkeeping."""
    cursor = record["cursor"].copy()
    del cursor["elapsed"], cursor["references"]
    cursor["history"] = [{k: v for k, v in row.items() if k not in ("resources", "seconds")}
                         for row in cursor["history"]]
    return run.encode(record | dict(cursor=cursor))


def boundaries(ref: str, parent: str | None) -> list[dict]:
    root, report = run.reference(ref)
    identity, state = report["identity"], report["state"]
    refs = state["references"]
    require(identity["mode"] == "qualification" and report["parent"] == parent
            and identity["dataset"] == training.identities(*training.representative())
            and len(refs) == state["update"] == 3 and (parent is None or refs[0] == parent)
            and report["selected"] == refs[state["best"]["step"]-1], "Incomplete run")
    records = []
    for i, checkpoint in enumerate(refs, 1):
        if i != 1 or parent is None:
            require(checkpoint.startswith(f"{root.name}:{i}:"), "Wrong checkpoint")
        _, record = life.checkpoint_record(checkpoint, identity, "cuda")
        require(record["cursor"]["references"] == refs[:i-1]
                and record["cursor"]["history"] == state["history"][:i], "History drift")
        records.append(record)
    require(records[-1]["cursor"] == state | dict(references=refs[:-1]), "Final cursor drift")
    return records


def remaining(start: float, arm: float) -> float:
    now = time.monotonic()
    seconds = min(1800 - (now-start), 600 - (now-arm))
    require(seconds > 0, "Qualification timeout")
    return seconds


def compare() -> None:
    life.plan()
    env.check_workspace()
    child = env.isolated()
    child["RESEARCH_REVISION"] = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], text=True).strip()
    start = time.monotonic()

    def launch(stage: str, arm: float, parent: str | None = None) -> dict:
        cmd = [env.PY, "-IB", Path(__file__).resolve(), stage]
        if parent:
            cmd.append(parent)
        before = time.monotonic()
        result = subprocess.run(cmd, cwd=env.LAB, env=child, text=True, stdout=subprocess.PIPE,
                                check=True, timeout=remaining(start, arm))
        remaining(start, arm)
        line, = [s for s in result.stdout.splitlines() if s.startswith("RESULT ")]
        sample = json.loads(line.removeprefix("RESULT "))
        sample["seconds"] = time.monotonic()-before
        print(stage, sample, flush=True)
        return sample

    full = launch("full", start)
    original = boundaries(full["ref"], None)
    arm = time.monotonic()
    interrupted = launch("interrupt", arm)
    parent = interrupted["ref"]
    _, first = life.checkpoint_record(parent, original[0]["identity"], "cuda")
    require(comparable(first) == comparable(original[0]), "Interruption boundary drift")
    resumed = launch("resume", arm, parent)
    recovered = boundaries(resumed["ref"], parent)
    for a, b in zip(original, recovered, strict=True):
        require(comparable(a) == comparable(b), "Continuation drift")
    require(time.monotonic()-start < 1800, "Experiment timeout")
    root = run.new_run()
    summary = dict(full=full, interrupted=interrupted, resumed=resumed,
                   elapsed=time.monotonic()-start, hashes=[r["weights"] for r in original])
    print("Exact replay", root.name+":"+run.complete(root, summary), summary["elapsed"])


if __name__ == "__main__":
    try:
        if Path(sys.prefix) == env.VENV:
            require(len(sys.argv) in (2, 3), "Worker arguments")
            worker(sys.argv[1], sys.argv[2] if len(sys.argv) == 3 else None)
        else:
            require(len(sys.argv) == 1, "No external inputs")
            try:
                compare()
            finally:
                env.check_application()
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        raise SystemExit(f"Stopped {type(exc).__name__} at {Path(tb.tb_frame.f_code.co_filename).name}:{tb.tb_lineno}") from None
