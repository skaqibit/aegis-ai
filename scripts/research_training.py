"""M19 document training infrastructure. Only fixed synthetic execution is permitted."""
import argparse
import json
import math
import os
from pathlib import Path
import random
import time
import subprocess
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import research_lifecycle as life, research_validation as ev
from scripts import research_env as env, research_run as run, research_gpu as gpu
from scripts import research_batches as batches, research_windows as win
from scripts.research_env import require


def document(ids, label, lang):
    require(type(label) is int and label in (0, 1) and 0 < len(ids) <= win.MAX_CHARS, "Invalid document")
    spans = list(win.spans(len(ids)))
    require(spans[-1][1] == len(ids), "Incomplete coverage")
    return ([[101, *ids[a:b], 102] for a, b in spans], label, lang)


def synthetic():
    def rows(first, count):
        return [document([first+i]*length, i % 2, "synthetic")
                for i, length in enumerate(([15, 130, 39, 238, 22]*4)[:count])]
    return rows(5, 19), rows(50, 6)


def representative(tokenizer=None) -> tuple[list, list]:
    """Deterministic letter sequences. Cross-check actual tokenization against pinned IDs."""
    rng = random.Random(1729)

    def group(lengths: tuple[int, ...]) -> list:
        rows, expected = [], []
        for i, length in enumerate(lengths):
            letters = [rng.randrange(26) for _ in range(length)]
            expected.append(document([1037+x for x in letters], i % 2, "synthetic"))
            if tokenizer is not None:
                rows.append(dict(text=" ".join(chr(97+x) for x in letters),
                                 label=i % 2, language="synthetic"))
        if tokenizer is not None:
            require(prepare_documents(rows, tokenizer) == expected, "Fixture tokenization drift")
        return expected

    return (group((4, 12, 33, 64, 91, 125, 126, 127, 151, 220, 221, 315, 504,
                   768, 992, 1442, 1443, 1535, 1536)),
            group((9, 126, 127, 400, 1443, 1536)))


def tensor_batch(inputs, device):
    padded, masks, _ = batches.pad([(ids, 0) for ids in inputs])
    return torch.tensor(padded, device=device), torch.tensor(masks, device=device)


def logits(net, inputs, device):
    ids, mask = tensor_batch(inputs, device)
    with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=device == "cuda"):
        values = net(input_ids=ids, attention_mask=mask).logits
    require(values.device.type == device and values.shape == (len(inputs), 2)
            and (device != "cuda" or values.dtype == torch.bfloat16)
            and torch.isfinite(values).all().item(), "Invalid logits")
    return values.float()


def winner(net, doc, device):
    # Deterministic evaluation pass without retaining window graphs. First maximum wins.
    windows = doc[0]
    net.eval()
    with torch.no_grad():
        values = torch.cat([logits(net, windows[i:i+2], device) for i in range(0, len(windows), 2)])
        margins = values[:, 1]-values[:, 0]
        require(torch.isfinite(margins).all().item(), "Nonfinite margin")
        i = margins.argmax().item()
    return windows[i], values[i]


def backward(net, docs, micro, device, dropout=True, budget=None):
    net.zero_grad(set_to_none=True)
    total = 0.
    for start in range(0, len(docs), micro):
        if budget:
            budget.check()
        part = docs[start:start+micro]
        chosen = [winner(net, doc, device)[0] for doc in part]
        net.train(dropout)
        values = logits(net, chosen, device)
        y = torch.tensor([doc[1] for doc in part], device=device)
        loss = torch.nn.functional.cross_entropy(values, y, reduction="sum") / len(docs)
        require(torch.isfinite(loss).item(), "Nonfinite loss")
        loss.backward()
        total += loss.item()
    return total


def validate(net, documents, device, policy, budget=None):
    records, losses = [], []
    for doc in documents:
        if budget:
            budget.check()
        _, y, lang = doc
        _, values = winner(net, doc, device)
        losses.append(-values.log_softmax(0)[y].item())
        records.append(ev.Prediction(y, values.softmax(0)[1].item(), lang, len(doc[0]) > 1))
    return sum(losses)/len(losses), ev.validation(records, policy)


def advance(state, loss, patience):
    require(math.isfinite(loss), "Nonfinite validation loss")
    if state["best"] is None or loss < state["best"]["loss"]:
        state.update(best=dict(loss=loss, step=state["update"]), stale=0)
    else:
        state["stale"] += 1
    return state["stale"] >= patience


def identities(train, valid):
    keys = [{life.fingerprint(window) for doc in group for window in doc[0]} for group in (train, valid)]
    require(keys[0].isdisjoint(keys[1]), "Shared windows")
    return life.fingerprint([train, valid])


def prepare_documents(rows, tokenizer):
    documents = []
    for row in rows:
        chunks = []
        def collect(ids):
            chunks.append(ids)
            return 0.
        result = win.inspect(row["text"], tokenizer, collect)
        require(result.reason == "complete" and not result.truncated
                and type(row["label"]) is int and row["label"] in (0, 1), "Hold for review")
        documents.append((chunks, row["label"], row["language"]))
    return documents


def real(cfg, resume):
    global torch
    life.real_gate(cfg)
    # Unreachable under the current proposal. Never dispatch real work to the CPU worker.
    require(Path(sys.prefix) == env.VENV and Path.cwd() == env.LAB and sys.flags.isolated
            and os.environ["HF_HUB_OFFLINE"] == "1", "Research environment required")
    sys.addaudithook(gpu.deny_remote)
    import torch
    import numpy as np
    from scripts import research_pilot
    life.model.verify()
    populations = life.verify_membership(cfg)
    torch.use_deterministic_algorithms(True)
    for seed in cfg["training"]["seeds"]:
        budget = life.Budget(cfg, "cuda")
        budget.check(initial=True)
        random.seed(seed)
        np.random.seed(seed)
        torch.manual_seed(seed)
        research_pilot.torch = torch
        net, tokenizer, _ = research_pilot.initialize(batches.Settings(seed=seed))
        splits = [prepare_documents(rows, tokenizer) for rows in populations]
        fit(net, *splits, cfg, seed, "cuda", "real", resume, budget=budget)
        del net


def fit(net, train, valid, cfg, seed, device, mode, parent=None, interrupt=None, budget=None,
        *, attempt: Path | None = None, experiment: str | None = None):
    require(run.encode(cfg) == run.encode(life.plan()) and seed in cfg["training"]["seeds"], "Plan")
    managed = mode == "orchestration"
    if managed:
        require(attempt is not None and attempt.parent == run.RUNS and attempt.resolve() == attempt
                and attempt.is_dir() and not any(attempt.iterdir()) and experiment
                and (seed == 2718 or parent is None and interrupt is None), "Attempt mismatch")
    else:
        require(attempt is None and experiment is None, "Unexpected orchestration")
    if mode == "real":
        life.real_gate(cfg)
        require(device == "cuda", "CUDA required")
    elif mode == "gpu-fixture":
        require(device == "cuda" and budget is not None and parent is None
                and (train, valid) == synthetic(), "GPU fixtures only")
    elif mode == "qualification" or managed:
        require(device == "cuda" and (managed or seed == 1729) and budget is not None
                and (train, valid) == representative() and interrupt in (None, 1)
                and (parent is None or interrupt is None and parent.split(":")[1:2] == ["1"])
                and sum(p.numel() for p in net.parameters()) == 66955010
                and all(p.dtype == torch.float32 for p in net.parameters()), "Qualification only")
    else:
        require(mode == "synthetic" and device == "cpu" and (train, valid) == synthetic()
                and sum(p.numel() for p in net.parameters()) < 50000, "Fixture contract")
    require(all(p.device.type == device for p in net.parameters()), "Wrong device")
    initial = budget is None
    budget = budget or life.Budget(cfg, device)
    before = budget.check(initial=initial)
    t = dict(cfg["training"])
    if mode == "synthetic":
        t.update(eval_every_updates=1, max_updates_per_seed=6, precision="fp32")
    if mode == "gpu-fixture":
        t.update(eval_every_updates=4, max_updates_per_seed=4)
    if mode == "qualification" or managed:
        t.update(eval_every_updates=1, max_updates_per_seed=2 if managed else 3)
    identity = dict(plan=life.PIN, mode=mode, seed=seed, dataset=identities(train, valid),
                    train_size=len(train),
                    parameters=sum(p.numel() for p in net.parameters()), training=t,
                    torch=str(torch.__version__), source={p.name: env.sha(p) for p in
                        sorted((env.ROOT/"scripts").glob("research_*.py"))})
    if managed:
        identity["experiment"] = experiment
    root = attempt if managed else run.new_run()
    opt = torch.optim.AdamW(net.parameters(), lr=t["learning_rate"], betas=tuple(t["betas"]),
                            eps=t["eps"], weight_decay=t["weight_decay"], foreach=False)
    scheduler = torch.optim.lr_scheduler.LambdaLR(opt, lambda _: 1.0)
    state = dict(epoch=0, offset=0, update=0, stale=0, best=None, device=device,
                 history=[], references=[], elapsed=0.)
    if parent:
        state = life.restore(parent, identity, net, opt, scheduler, device)
        require(state["stale"] < t["patience"] and state["update"] < t["max_updates_per_seed"]
                and state["epoch"] < t["max_epochs"], "Already stopped")
        state["references"].append(parent)
        if not managed:  # Managed workers already receive the remaining wall-time allowance.
            budget.start -= state["elapsed"]
        if mode == "qualification" or managed:
            last = state["history"][-1]
            replay = validate(net, valid, device, cfg["evaluation"], budget)
            require(run.encode(replay) == run.encode([last["validation_loss"], last["validation"]]),
                    "Resume validation drift")
    report = dict(identity=identity, parent=parent, before=before, state=state,
                  revision=subprocess_revision(), stopped="limit")
    interval = t["eval_every_updates"]
    cap = t["max_epochs"] + t["max_updates_per_seed"]//interval
    while state["epoch"] < t["max_epochs"] and state["update"] < t["max_updates_per_seed"]:
        budget.check()
        start = state["offset"]
        order = life.schedule(len(train), state["epoch"], seed)
        docs = [train[i] for i in order[start:start+t["effective_batch"]]]
        require(docs and t["microbatch_documents"]*t["accumulation"] == t["effective_batch"], "Batch")
        started = time.perf_counter()
        loss = backward(net, docs, t["microbatch_documents"], device, budget=budget)
        norm = torch.nn.utils.clip_grad_norm_(net.parameters(), t["max_grad_norm"],
                                              error_if_nonfinite=True, foreach=False).item()
        require(norm > 0, "No gradient")
        budget.check()
        opt.step()
        scheduler.step()
        require(all(torch.isfinite(p).all().item() for p in net.parameters()), "Nonfinite weights")
        state["update"] += 1
        state["offset"] += len(docs)
        end = state["offset"] == len(train)
        record = dict(step=state["update"], epoch=state["epoch"], n=len(docs), loss=loss,
                      norm=norm, lr=scheduler.get_last_lr()[0])
        if device == "cuda":
            record.update(seconds=time.perf_counter()-started, resources=budget.check(),
                          windows=sum(len(doc[0]) for doc in docs))
        state["history"].append(record)
        if end:
            state.update(epoch=state["epoch"]+1, offset=0)
        if end or state["update"] % interval == 0 or state["update"] == t["max_updates_per_seed"]:
            val_loss, result = validate(net, valid, device, cfg["evaluation"], budget)
            record.update(validation_loss=val_loss, validation=result)
            stopped = advance(state, val_loss, t["patience"])
            sample = budget.check()
            if mode == "qualification" or managed:
                # FP32 parameters plus two Adam moments need ~0.75 GiB. Reserve 1 GiB.
                require(sample["free_disk"] >= (cfg["budget"]["min_free_disk_gib"]+1)*env.GIB
                        and sample["ram"]["available"] >= (cfg["budget"]["min_free_system_gib"]+1)*env.GIB,
                        "Checkpoint headroom")
            state["elapsed"] = sample["elapsed"]
            ref = life.checkpoint(root, identity, state, net, opt, scheduler, cap, budget)
            budget.check()
            state["references"].append(ref)
            print("Committed synthetic boundary", ref, flush=True)
            if interrupt == state["update"]:
                raise InterruptedError(ref)
            if stopped:
                report["stopped"] = "patience"
                break
    report["selected"] = next(ref for ref in state["references"]
                              if int(ref.split(":")[1]) == state["best"]["step"])
    if mode == "gpu-fixture":
        for ref in state["references"]:
            folder, meta = run.reference(ref, True)
            run.checked(folder/"state.safetensors", meta["weights"])
        opt.state.clear()
        restored = life.restore(state["references"][-1], identity, net, opt, scheduler, device)
        require(restored["history"] == state["history"], "Restore drift")
        report.update(gpu=torch.cuda.get_device_name(), restored=restored["update"],
                      fraction=torch.cuda.get_per_process_memory_fraction())
    report["after"] = budget.check()
    digest = run.complete(root, report)
    return root.name+":"+digest, state


def subprocess_revision():
    return os.environ["RESEARCH_REVISION"]


def tiny(seed):
    import numpy as np
    from transformers import DistilBertConfig, DistilBertForSequenceClassification
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    return DistilBertForSequenceClassification(DistilBertConfig(
        vocab_size=128, max_position_embeddings=128, n_layers=1, dim=32, n_heads=4,
        hidden_dim=64, num_labels=2, attn_implementation="eager"))


def worker(cfg, resume):
    global torch
    require(sys.flags.isolated and Path.cwd() == env.LAB and Path(sys.prefix) == env.VENV
            and os.environ.get("CUDA_VISIBLE_DEVICES") == "-1" and os.environ["HF_HUB_OFFLINE"] == "1",
            "Worker isolation")
    sys.addaudithook(gpu.deny_remote)
    import torch
    torch.use_deterministic_algorithms(True)
    torch.set_num_threads(1)
    seed = cfg["training"]["seeds"][0]
    train, valid = synthetic()
    def trial(parent=None, stop=None):
        return fit(tiny(seed), train, valid, cfg, seed, "cpu", "synthetic", parent, stop)
    if resume:
        print("Recovered", trial(resume)[0])
        return
    net = tiny(seed)
    def gradients(rows, micro):
        backward(net, rows, micro, "cpu", dropout=False)
        return torch.cat([p.grad.flatten() for p in net.parameters()])
    direct = gradients(train[:5], 5)
    accumulated = gradients(train[:5], 2)
    torch.testing.assert_close(direct, accumulated, atol=1e-6, rtol=1e-4)
    duplicate = [(doc[0]*2, *doc[1:]) for doc in train[:5]]
    torch.testing.assert_close(accumulated, gradients(duplicate, 2), atol=1e-6, rtol=1e-4)
    timing = ev.latency(lambda d: winner(net, d, "cpu"), valid, 2, 12)
    full, state = trial()
    try:
        trial(stop=1)
    except InterruptedError as exc:
        parent = str(exc)
    else:
        raise RuntimeError("Interruption missing")
    recovered, other = trial(parent)
    require(state["history"] == other["history"] and state["best"] == other["best"]
            and state["history"][1]["n"] == 3, "Recovery mismatch")
    def weights(cursor):
        ref = cursor["references"][-1]
        name, step, digest = ref.split(":")
        file = run.RUNS/name/("step-"+step)/"manifest.json"
        run.checked(file, digest)
        return json.loads(file.read_bytes())["weights"]
    require(weights(state) == weights(other), "State bytes differ")
    root = run.new_run()
    result = dict(full=full, resume=parent, recovered=recovered, final_sha256=weights(state),
                  latency=timing, grad_error=(direct-accumulated).abs().max().item(),
                  steps=state["update"], best=state["best"])
    print("Verification", root.name, run.complete(root, result), result)


def gpu_fixture(cfg):
    global torch
    require(sys.flags.isolated and Path.cwd() == env.LAB and Path(sys.prefix) == env.VENV
            and os.environ["HF_HUB_OFFLINE"] == "1", "Worker isolation")
    sys.addaudithook(gpu.deny_remote)
    budget = life.Budget(cfg, "cuda")
    budget.seconds = 590
    life.model.verify()
    import torch
    import numpy as np
    from scripts import research_pilot
    initial = budget.check(initial=True)
    require("RTX 3050" in torch.cuda.get_device_name(), "Unexpected GPU")
    torch.use_deterministic_algorithms(True)
    seed = cfg["training"]["seeds"][0]
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    research_pilot.torch = torch
    net, _, _ = research_pilot.initialize(batches.Settings(seed=seed))
    ref, _ = fit(net, *synthetic(), cfg, seed, "cuda", "gpu-fixture", budget=budget)
    print("GPU verified", ref, "initial free", initial["free_gpu"])


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("mode", choices=["gpu-fixture", "synthetic", "real", "verify-inputs"])
    parser.add_argument("--resume")
    args = parser.parse_args()
    cfg = life.plan()
    if args.mode == "real":
        return real(cfg, args.resume)
    if args.mode == "gpu-fixture":
        require(args.resume is None, "Fresh run only")
        if Path(sys.prefix) == env.VENV:
            return gpu_fixture(cfg)
    if Path(sys.prefix) == env.VENV:
        require(args.mode == "synthetic", "Synthetic only")
        return worker(cfg, args.resume)
    env.check_workspace()
    if args.mode == "verify-inputs":
        life.verify_membership(cfg)
        return
    child = env.isolated()
    child.update(CUDA_VISIBLE_DEVICES="-1", RESEARCH_REVISION=subprocess.check_output(
        ["git", "rev-parse", "HEAD"], text=True).strip())
    if args.mode == "gpu-fixture":
        child.pop("CUDA_VISIBLE_DEVICES")
    try:
        subprocess.run([env.PY, "-IB", Path(__file__).resolve(), *sys.argv[1:]], cwd=env.LAB,
                       env=child, timeout=600 if args.mode == "gpu-fixture" else 300, check=True)
    finally:
        env.check_application()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        raise SystemExit(f"Stopped {type(exc).__name__} at {Path(tb.tb_frame.f_code.co_filename).name}:{tb.tb_lineno}") from None
