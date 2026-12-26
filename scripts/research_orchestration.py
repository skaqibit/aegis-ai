"""M19-O2 fixed qualification only. No data paths or caller-selected seeds."""
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import research_env as env, research_ledger as journal, research_lifecycle as life
from scripts import research_qualification as qualification, research_run as run
from scripts import research_training as training
from scripts.research_env import require


def specification() -> dict:
    cfg = life.plan()
    require(tuple(cfg["training"]["seeds"]) == journal.SEEDS, "Seed drift")
    return dict(schema="m19-o2-1", plan=life.PIN, mode="orchestration", parameters=66955010,
                dataset=training.identities(*training.representative()), train_size=19,
                training=cfg["training"] | dict(max_updates_per_seed=journal.CAP, eval_every_updates=1),
                torch=env.PINS["torch"], source={p.name: env.sha(p) for p in
                                                (env.ROOT/"scripts").glob("research_*.py")})


def identity(ledger: journal.Ledger, seed: int) -> dict:
    return {k: v for k, v in ledger.spec.items() if k != "schema"} | dict(
        experiment=ledger.identity, seed=seed)


def claim_path(seed: int, resumed: bool) -> Path:
    return run.RUNS/f"m19-o2-{seed}-{int(resumed)}.claim"


def check_claims(ledger: journal.Ledger) -> None:
    # A missing suffix of complete journal entries must not make a spent slot reusable.
    for seed, resumed in ((1729, False), (2718, False), (2718, True), (3141, False)):
        path = claim_path(seed, resumed)
        attempts = [a for a in ledger.attempts if a["seed"] == seed and bool(a["parent"]) == resumed]
        if not attempts:
            require(not path.exists(), "Unaccounted launch")
        elif attempts[0]["status"] in ("completed", "interrupted"):
            run.checked(path, life.fingerprint(dict(experiment=ledger.identity,
                                                   reservation=attempts[0]["reservation"])))


def worker() -> None:
    # Each launch must consume a unique durable reservation from the supervisor.
    ledger = journal.Ledger(specification())
    ledger.open()
    a = ledger.attempts[-1]
    require(a["status"] == "running" and sys.stdin.readline().strip() == ledger.previous,
            "No current reservation")
    seed, parent = a["seed"], a["parent"]
    claim = claim_path(seed, bool(parent))
    run.write(claim, dict(experiment=ledger.identity, reservation=ledger.previous))
    cfg = life.plan()
    net, train, valid, budget = qualification.initialize(cfg, seed)
    budget.seconds = min(budget.seconds, a["reserved_ms"]/1000)
    stop = 1 if seed == 2718 and not parent else None
    try:
        report, state = training.fit(net, train, valid, cfg, seed, "cuda", "orchestration",
                                     parent, stop, budget, attempt=run.RUNS/a["run"],
                                     experiment=ledger.identity)
        require(not stop, "Missed interruption")
        refs = state["references"][int(parent is not None):]
        selected = state["references"][state["best"]["step"]-1]
    except InterruptedError as exc:
        require(stop, "Unexpected interruption")
        refs, selected, report = [str(exc)], None, None
    budget.check()
    print("RESULT", json.dumps(dict(status="interrupted" if stop else "completed", checkpoints=refs,
                                    selected=selected, report=report, metrics=budget.extrema, pid=os.getpid())))


def verify_attempt(ledger: journal.Ledger, attempt: dict, result: dict) -> int:
    """Verify every new boundary, the seed-specific lineage and exact logical file sizes."""
    seed, parent = attempt["seed"], attempt["parent"]
    expected = identity(ledger, seed)
    refs = [parent] if parent else []
    history = []
    if parent:
        _, previous = life.checkpoint_record(parent, expected, "cuda")
        history = previous["cursor"]["history"]
    size = 0
    files = set()
    for ref in result["checkpoints"]:
        step = len(refs)+1
        require(ref.startswith(attempt["run"]+f":{step}:"), "Unexpected run")
        path, meta = life.checkpoint_record(ref, expected, "cuda")
        cursor = meta["cursor"]
        row = cursor["history"][-1]
        samples = row["resources"]
        metrics = result["metrics"]
        require(samples["allocated"] <= metrics["allocated"] and samples["reserved"] <= metrics["reserved"]
                and samples["free_gpu"] >= metrics["free_gpu"] and samples["free_disk"] >= metrics["free_disk"]
                and samples["ram"]["available"] >= metrics["free_ram"]
                and samples["ram"]["peak_working_set"] <= metrics["peak_ram"], "Telemetry drift")
        require(cursor["references"] == refs and cursor["history"][:-1] == history
                and row["validation"]["selected_threshold"] is None
                and row["validation"]["groups"]["overall"]["n"] == 6
                and 0 < row["seconds"] < 600, "Invalid validation history")
        require({f.name for f in path.parent.iterdir()} ==
                {"state.safetensors", "manifest.json", "COMPLETE"}, "Unexpected components")
        boundary_bytes = sum(f.stat().st_size for f in path.parent.iterdir())
        require(0 < boundary_bytes <= env.GIB, "Checkpoint storage limit")
        size += boundary_bytes
        files.add(path.parent.name)
        history = cursor["history"]
        refs.append(ref)
    require(result["checkpoints"] and (len(refs) == 2 or seed == 2718 and not parent),
            "Incomplete attempt")
    if result["report"]:
        folder, report = run.reference(result["report"])
        require(folder.name == attempt["run"] and report["identity"] == expected
                and report["parent"] == parent and report["state"] == cursor | dict(references=refs)
                and report["selected"] == result["selected"] == refs[cursor["best"]["step"]-1]
                and sum(row["windows"] for row in history) == 108, "Run summary drift")
        files.update(["manifest.json", "COMPLETE"])
    require({f.name for f in (run.RUNS/attempt["run"]).iterdir()} == files, "Unexpected run contents")
    return size


def preflight() -> None:
    require(shutil.disk_usage(run.RUNS).free >= 55*env.GIB and
            run.memory()["available"] >= 2*env.GIB, "Insufficient headroom")


def execute(ledger: journal.Ledger, revision: str) -> None:
    started = time.monotonic()
    preflight()
    seed = ledger.next_seed()
    reservation = ledger.reservation(run.new_run().name)
    ledger.append(reservation)
    limit = reservation["reserved_ms"]
    def elapsed() -> int:
        return max(1, math.ceil(1000*(time.monotonic()-started)))
    try:
        child = env.isolated()
        child["RESEARCH_REVISION"] = revision
        # Leave time for process shutdown and the read-back check. Never reset on resume.
        timeout = (limit-elapsed())/1000-10
        require(timeout > 0, "No time remaining")
        process = subprocess.run([env.PY, "-IB", Path(__file__).resolve(), "worker"],
                                 cwd=env.LAB, env=child, text=True, input=ledger.previous+"\n",
                                 stdout=subprocess.PIPE, check=True, timeout=timeout)
        line, = [s for s in process.stdout.splitlines() if s.startswith("RESULT ")]
        result = json.loads(line.removeprefix("RESULT "))
        result["bytes"] = verify_attempt(ledger, reservation, result)
        result["elapsed_ms"] = elapsed()
        require(result["elapsed_ms"] < limit, "Deadline")
        journal.validate_metrics(result["metrics"])
    except BaseException:
        ledger.append(dict(status="failed", elapsed_ms=elapsed()))
        raise
    ledger.append(result)
    print("Seed", seed, result["status"], result["elapsed_ms"], "ms", flush=True)


def supervise(action: str) -> None:
    require(action in ("start", "resume", "status"), "Fixed qualification only")
    env.check_workspace()
    with journal.exclusive():
        ledger = journal.Ledger(specification())
        if action == "start":
            preflight()
        ledger.open(create=action == "start")
        check_claims(ledger)
        for attempt in ledger.attempts:
            if attempt["status"] in ("completed", "interrupted"):
                require(verify_attempt(ledger, attempt, attempt) == attempt["bytes"], "Storage drift")
        if action != "status":
            ledger.next_seed()
            revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
            while not ledger.summary()["complete"]:
                execute(ledger, revision)
                if ledger.attempts[-1]["status"] == "interrupted":
                    break
        print(json.dumps(ledger.summary(), sort_keys=True))


if __name__ == "__main__":
    try:
        require(len(sys.argv) == 2, "One action required")
        if Path(sys.prefix) == env.VENV:
            require(sys.argv[1] == "worker", "Supervisor required")
            worker()
        else:
            try:
                supervise(sys.argv[1])
            finally:
                env.check_application()
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        raise SystemExit(f"Stopped {type(exc).__name__} at {Path(tb.tb_frame.f_code.co_filename).name}:{tb.tb_lineno}") from None
