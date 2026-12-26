"""Single-machine synthetic campaign. Replay immutable events instead of resetting counters."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import secrets
from typing import Iterator

from scripts import research_env as env, research_lifecycle as life, research_run as run
from scripts.research_env import require

SEEDS = (1729, 2718, 3141)
ARM_MS, TOTAL_MS = 600_000, 1_800_000
CAP = 2
METRICS = {"allocated", "reserved", "free_gpu", "free_disk", "free_ram", "peak_ram"}


def location() -> Path:
    folder = run.RUNS/"m19-o2"
    require(folder.resolve() == folder and folder.is_relative_to(env.PRIVATE)
            and not folder.is_relative_to(env.ROOT), "Private workspace only")
    return folder


@contextmanager
def exclusive() -> Iterator[None]:
    path = location().with_suffix(".lock")
    require(path.resolve() == path, "Redirected lock")
    with path.open("a+b") as f:
        require(path.stat().st_nlink == 1, "Linked lock")
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def validate_metrics(values: dict) -> None:
    require(type(values) is dict and set(values) == METRICS
            and all(type(v) is int and v > 0 for v in values.values())
            and values["allocated"] <= values["reserved"] < 4.8*env.GIB
            and values["free_ram"] >= 2*env.GIB and values["free_disk"] >= 30*env.GIB,
            "Invalid or over-budget telemetry")


class Ledger:
    """One journal per qualification. Caller holds exclusive() throughout execution."""

    def __init__(self, spec: dict):
        self.folder = location()
        self.spec = spec
        self.identity = life.fingerprint(spec)
        self.previous = self.identity
        self.sequence = 0
        self.attempts: list[dict] = []
        self.seeds = {s: dict(status="pending", updates=0, charged_ms=0, bytes=0,
                              checkpoints=[], selected=None) for s in SEEDS}

    def open(self, create: bool = False) -> None:
        require(self.sequence == 0, "Already opened")
        if create:
            self.folder.mkdir()
            self.append(dict(spec=self.spec))
            return
        files = sorted(self.folder.iterdir())
        require(1 <= len(files) <= 9, "Missing or excess journal entries")
        for file in files:
            require(file.resolve() == file and file.is_file() and file.stat().st_nlink == 1
                    and file.stat().st_size <= 200_000, "Unsafe journal file")
            raw = file.read_bytes()
            event = json.loads(raw)
            require(run.encode(event) == raw and file.name == self.name(event), "Journal corruption")
            self.apply(event)

    def name(self, event: dict) -> str:
        return f"{self.sequence:02d}-{life.fingerprint(event)}.json"

    def append(self, body: dict) -> None:
        event = dict(previous=self.previous, body=body)
        target = self.folder/self.name(event)
        temp = self.folder/(".partial-"+secrets.token_hex(8))
        self.apply(event)
        # On any I/O error discard this in-memory object and stop. Preserve partial files.
        with temp.open("xb") as out:
            out.write(run.encode(event))
            out.flush()
            os.fsync(out.fileno())
        temp.rename(target)

    def next_seed(self) -> int:
        for seed, state in self.seeds.items():
            if state["status"] != "completed":
                require(state["status"] in ("pending", "interrupted"), "Running or failed attempt")
                return seed
        raise ValueError("Already complete")

    def reservation(self, name: str) -> dict:
        seed = self.next_seed()
        state = self.seeds[seed]
        require(re.fullmatch(run.ID, name) and all(a["run"] != name for a in self.attempts),
                "Duplicate or invalid run")
        remaining = min(ARM_MS-state["charged_ms"], TOTAL_MS-self.charged_ms)
        require(remaining > 0, "Exhausted budget")
        refs = state["checkpoints"]
        return dict(status="running", seed=seed, run=name, parent=refs[-1] if refs else None,
                    reserved_ms=remaining, reserved_bytes=(CAP-len(refs))*env.GIB)

    @property
    def charged_ms(self) -> int:
        return sum(s["charged_ms"] for s in self.seeds.values())

    def apply(self, event: dict) -> None:
        require(set(event) == {"body", "previous"} and event["previous"] == self.previous,
                "Broken journal chain")
        body = event["body"]
        if self.sequence == 0:
            require(run.encode(body) == run.encode(dict(spec=self.spec)), "Experiment drift")
        elif self.sequence % 2:
            require(run.encode(body) == run.encode(self.reservation(body["run"])), "Invalid reservation")
            s = self.seeds[body["seed"]]
            s["status"] = "running"
            s["charged_ms"] += body["reserved_ms"]
            self.attempts.append(body | dict(reservation=life.fingerprint(event)))
        else:
            self.settle(body)
        self.previous = life.fingerprint(event)
        self.sequence += 1

    def settle(self, result: dict) -> None:
        attempt = self.attempts[-1]
        seed = attempt["seed"]
        s = self.seeds[seed]
        elapsed = result["elapsed_ms"]
        require(attempt["status"] == "running" and type(elapsed) is int and elapsed > 0,
                "Invalid settlement")
        if result["status"] == "failed":
            require(set(result) == {"status", "elapsed_ms"}, "Invalid failure")
            # No credit for uncertain work. Keep the full reservation and stop.
            s["status"] = "failed"
        else:
            stop = seed == 2718 and not attempt["parent"]
            status = "interrupted" if stop else "completed"
            end = 1 if stop else CAP
            refs = result["checkpoints"]
            count = end-s["updates"]
            size = result["bytes"]
            require(set(result) == {"status", "elapsed_ms", "bytes", "metrics", "checkpoints",
                                    "selected", "pid", "report"} and result["status"] == status
                    and elapsed < attempt["reserved_ms"] and type(size) is int
                    and 0 < size <= count*env.GIB and type(result["pid"]) is int and result["pid"] > 0
                    and type(refs) is list and len(refs) == count, "Invalid attempt")
            validate_metrics(result["metrics"])
            for i, ref in enumerate(refs, s["updates"]+1):
                require(re.fullmatch(attempt["run"]+f":{i}:"+run.HASH, ref), "Misrouted checkpoint")
            if stop:
                require(result["report"] is None and result["selected"] is None, "Premature selection")
            else:
                require(re.fullmatch(attempt["run"]+":"+run.HASH, result["report"])
                        and result["selected"] in s["checkpoints"]+refs, "Invalid selection")
            s["charged_ms"] += elapsed-attempt["reserved_ms"]
            s["bytes"] += size
            s["checkpoints"].extend(refs)
            s.update(status=status, updates=end, selected=result["selected"])
        attempt.update(result)

    def summary(self) -> dict:
        uncertain = [a for a in self.attempts if a["status"] in ("running", "failed")]
        return dict(experiment=self.identity, seeds=self.seeds, attempts=self.attempts,
                    complete=all(s["status"] == "completed" for s in self.seeds.values()),
                    updates=sum(s["updates"] for s in self.seeds.values()),
                    checkpoint_bytes=sum(s["bytes"] for s in self.seeds.values()),
                    reserved_unverified_bytes=sum(a["reserved_bytes"] for a in uncertain),
                    measured_ms=sum(a.get("elapsed_ms", 0) for a in self.attempts),
                    charged_ms=self.charged_ms)
