"""Bounded Windows DistilBERT engineering checks. No full-training mode."""
import argparse
from dataclasses import asdict
import logging
import os
import random
from pathlib import Path
import subprocess
import sys
import time

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import research_batches as data
from scripts import research_checkpoint as source
from scripts import research_env as env
from scripts import research_gpu as gpu
from scripts import research_run as run
from scripts.research_env import require


def parse(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["qualify", "pilot"])
    parser.add_argument("--qualification")
    parser.add_argument("--resume")
    parser.add_argument("--steps", type=int, default=4)
    parser.add_argument("--microbatch", type=int, default=2)
    parser.add_argument("--seed", type=int, default=1729)
    parser.add_argument("--lr", type=float, default=2e-5)
    parser.add_argument("--optimizer", choices=["AdamW", "Adam"], default="AdamW")
    parser.add_argument("--precision", choices=["bf16", "fp32"], default="bf16")
    parser.add_argument("--checkpointing", action="store_true")
    args = parser.parse_args(argv)
    require((args.action == "pilot" and args.qualification)
            or (args.action == "qualify" and not args.qualification and not args.resume),
            "Pilot needs a qualification")
    config = data.Settings(seed=args.seed, steps=args.steps, microbatch=args.microbatch,
                           precision=args.precision, optimizer=args.optimizer,
                           lr=args.lr, checkpointing=args.checkpointing)
    return args, config


def initialize(config):
    from transformers import AutoConfig, AutoTokenizer, DistilBertForSequenceClassification
    from safetensors.torch import load_file
    kwargs = dict(local_files_only=True, trust_remote_code=False)
    cfg = AutoConfig.from_pretrained(str(source.MODEL), **kwargs)
    tokenizer = AutoTokenizer.from_pretrained(str(source.MODEL), **kwargs)
    require((cfg.model_type, cfg.n_layers, cfg.dim, cfg.vocab_size) == ("distilbert", 6, 768, 30522)
            and tokenizer.pad_token_id == 0 and tokenizer.sep_token_id == 102, "Model contract")
    cfg.num_labels = 2
    cfg.id2label = {0: "negative", 1: "attempt"}
    cfg.label2id = {v: k for k, v in cfg.id2label.items()}
    cfg._attn_implementation = "eager"
    net = DistilBertForSequenceClassification(cfg)
    state = load_file(str(source.MODEL / "model.safetensors"), device="cpu")
    encoder = {k.removeprefix("distilbert."): t for k, t in state.items() if k.startswith("distilbert.")}
    require(len(encoder) == 100 and len(state) == 105, "Unexpected pretrained tensors")
    net.distilbert.load_state_dict(encoder, strict=True)
    if config.checkpointing:
        net.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    net.cuda()
    require(all(p.is_cuda for p in net.parameters()), "Unexpected CPU placement")
    optimizer = getattr(torch.optim, config.optimizer)(net.parameters(), lr=config.lr,
                                                      weight_decay=0.01, foreach=False)
    return net, tokenizer, optimizer


def batch(rows):
    return [torch.tensor(x, device="cuda", dtype=torch.long) for x in data.pad(rows)]


def forward(net, inputs, mask, config):
    with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=config.precision == "bf16"):
        logits = net(input_ids=inputs, attention_mask=mask).logits
    require(logits.is_cuda and tuple(logits.shape) == (len(inputs), 2)
            and logits.dtype == (torch.bfloat16 if config.precision == "bf16" else torch.float32),
            "Bad classifier output")
    return logits.float()


def update(net, optimizer, rows, cfg):
    require(len(rows) == cfg.batch, "Partial step")
    net.train()
    before = net.classifier.weight.detach().clone()
    optimizer.zero_grad(set_to_none=True)
    torch.cuda.synchronize()
    start = time.perf_counter()
    loss_total = 0.0
    for j in range(0, cfg.batch, cfg.microbatch):
        ids, mask, labels = batch(rows[j:j+cfg.microbatch])
        output = forward(net, ids, mask, cfg)
        loss = torch.nn.functional.cross_entropy(output, labels, reduction="sum") / cfg.batch
        require(torch.isfinite(loss).item(), "Nonfinite loss")
        loss.backward()
        loss_total += loss.item()
    require(all(p.grad is not None for p in net.parameters()), "Missing gradients")
    norm = torch.nn.utils.clip_grad_norm_(net.parameters(), cfg.clip, error_if_nonfinite=True,
                                          foreach=False).item()
    require(norm > 0, "Zero gradient")
    optimizer.step()
    torch.cuda.synchronize()
    seconds = time.perf_counter() - start
    delta = (net.classifier.weight.detach() - before).abs().max().item()
    moments = [s[k] for s in optimizer.state.values() for k in ("exp_avg", "exp_avg_sq")]
    require(delta > 0 and len(optimizer.state) == len(list(net.parameters()))
            and all(torch.isfinite(t).all().item() for t in [*net.parameters(), *moments]),
            "Failed optimizer update")
    optimizer.zero_grad(set_to_none=True)
    return dict(loss=loss_total, norm_before_clip=norm, head_update=delta, seconds=seconds,
                moment_bytes=sum(t.numel()*t.element_size() for t in moments))


def evaluate(net, rows, cfg):
    net.eval()
    loss, scores = 0.0, []
    with torch.no_grad():
        for j in range(0, len(rows), cfg.microbatch):
            ids, mask, labels = batch(rows[j:j+cfg.microbatch])
            out = forward(net, ids, mask, cfg)
            loss += torch.nn.functional.cross_entropy(out, labels, reduction="sum").item()
            scores.extend(zip(out.softmax(-1)[:, 1].tolist(), labels.tolist()))
    return loss / len(rows), data.threshold(scores)


def qualify(net, optimizer, cfg):
    # Worst-case padded width, with one shorter sequence per pair.
    rng = random.Random(cfg.seed)
    rows = [([101] + [rng.randrange(999, 30000) for _ in range(126 - i % 2 * 28)] + [102],
             i % 2) for i in range(16)]
    ids, mask, _ = batch(rows[:cfg.microbatch])
    net.eval()
    with torch.no_grad():
        reference = net(input_ids=ids, attention_mask=mask).logits
        observed = forward(net, ids, mask, cfg)
        error = (observed - reference).abs().max().item()
        require(error <= 0.05, "Precision mismatch")
    metrics = update(net, optimizer, rows, cfg)
    net.eval()
    with torch.no_grad():
        require(torch.isfinite(forward(net, ids, mask, cfg)).all().item(), "Nonfinite eval")
    return dict(step=1, max_logit_error=error, **metrics)


def pilot(root, net, tokenizer, optimizer, report, cfg):
    train = data.development("train")
    indices = data.order(len(train), cfg)
    examples, over = data.tokenize(tokenizer, [train[i] for i in indices], cfg.length)
    validation, v_over = data.tokenize(tokenizer, data.development("validation"), cfg.length)
    report.update(planned_train_overflow=over, validation_overflow=v_over, validation_n=len(validation))
    parent = report["parent"]
    if parent:
        report["steps"] = run.recover(parent, report["provenance"], net, optimizer, torch)
        require(report["steps"][-1]["selection"]["stale"] < cfg.patience
                and len(report["steps"]) < cfg.steps, "Run already stopped")
        require(evaluate(net, validation, cfg)[0] == report["steps"][-1]["validation_loss"],
                "Parent parity failed")
    while len(report["steps"]) < cfg.steps:
        step = len(report["steps"]) + 1
        stats = update(net, optimizer, examples[(step-1)*cfg.batch:step*cfg.batch], cfg)
        val_loss, val = evaluate(net, validation, cfg)
        selection = data.select(report["steps"], step, val_loss, val)
        report["steps"].append(dict(step=step, validation_loss=val_loss, selection=selection, **stats))
        require(run.memory()["available"] > 2 * gpu.GIB, "Insufficient checkpoint RAM")
        ref = run.save(root, net, optimizer, report, torch)
        report["checkpoints"].append(ref)
        print("Saved step", step, ref, flush=True)
        if selection["stale"] >= cfg.patience:
            break
    report["selected"] = report["steps"][-1]["selection"]


def worker(args, cfg, revision, dirty):
    global torch
    require(Path(sys.prefix) == env.VENV and Path.cwd() == env.LAB and sys.flags.isolated
            and os.environ.get("HF_HUB_OFFLINE") == "1"
            and os.environ.get("CUBLAS_WORKSPACE_CONFIG") == ":4096:8"
            and not any(k.startswith(("GOOGLE", "GEMINI", "AEGIS", "HF_TOKEN", "WANDB"))
                        for k in os.environ), "Isolation failed")
    sys.addaudithook(gpu.deny_remote)
    logging.disable(logging.CRITICAL)
    source.verify()
    provenance = run.provenance(asdict(cfg))
    if args.action == "pilot":
        _, proof = run.reference(args.qualification)
        require(proof["action"] == "qualify" and proof["provenance"] == provenance
                and proof["peak_reserved"] < gpu.LIMIT and proof["revision"] == revision,
                "Wrong qualification")
    first = run.memory()
    require(first["available"] >= 3 * gpu.GIB, "Insufficient RAM")
    import torch
    import transformers
    require(torch.__version__ == "2.16.0+cu132" and transformers.__version__ == "5.27.1"
            and torch.cuda.is_available() and torch.cuda.get_device_capability() == (8, 6)
            and "RTX 3050" in torch.cuda.get_device_name()
            and (cfg.precision == "fp32" or torch.cuda.is_bf16_supported(including_emulation=False)),
            "GPU gate failed")
    free, total = torch.cuda.mem_get_info()
    require(free > 3*gpu.GIB, "Low GPU memory")
    torch.cuda.set_per_process_memory_fraction(min(0.78, (free - gpu.GIB // 2) / total))
    torch.use_deterministic_algorithms(True)
    torch.set_float32_matmul_precision("highest")
    torch.manual_seed(cfg.seed)
    torch.cuda.reset_peak_memory_stats()
    root = run.new_run()
    report = dict(action=args.action, provenance=provenance, revision=revision, tree=dirty,
                  parent=args.resume, qualification=args.qualification, steps=[], checkpoints=[],
                  device=torch.cuda.get_device_name(), torch=torch.__version__, cuda=torch.version.cuda,
                  gpu_total=total, free_before=free, ram_before=first)
    print("Started", root.name, flush=True)
    try:
        net, tokenizer, optimizer = initialize(cfg)
        report["parameters"] = sum(p.numel() for p in net.parameters())
        if args.action == "qualify":
            report["steps"].append(qualify(net, optimizer, cfg))
        else:
            pilot(root, net, tokenizer, optimizer, report, cfg)
        torch.cuda.synchronize()
        report.update(peak_allocated=torch.cuda.max_memory_allocated(),
                      peak_reserved=torch.cuda.max_memory_reserved(),
                      free_after=torch.cuda.mem_get_info()[0], ram_after=run.memory())
        require(0 < report["peak_allocated"] <= report["peak_reserved"] < gpu.LIMIT, "VRAM budget")
        digest = run.complete(root, report)
        print("Verified", root.name + ":" + digest)
        print("Peak allocated/reserved", report["peak_allocated"], report["peak_reserved"])
    except torch.cuda.OutOfMemoryError:
        raise SystemExit("CUDA OOM. Stop and requalify with microbatch 1.") from None


def main():
    if sys.argv[1:2] == ["--worker"]:
        args, cfg = parse(sys.argv[4:])
        worker(args, cfg, sys.argv[2], sys.argv[3])
        return
    parse(sys.argv[1:])
    env.check_workspace()
    source.verify()
    names = env.inventory(env.LOCK)
    found = {env.canonical(d.metadata["Name"]): d.version for d in
             env.metadata.distributions(path=[str(env.VENV / "Lib/site-packages")])}
    require(found == {n: v[0] for n, v in names.items()} | {"pip": "25.0.1"}, "Environment drift")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    dirty = subprocess.check_output(["git", "--no-optional-locks", "status", "--porcelain"])
    try:
        env.run(Path(__file__).resolve(), "--worker", head, "dirty" if dirty else "clean",
                *sys.argv[1:], timeout=600)
    finally:
        env.check_application()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print("Stopped", type(exc).__name__, Path(tb.tb_frame.f_code.co_filename).name, tb.tb_lineno)
        raise SystemExit(1) from None
