"""M17 qualification only. Random tiny encoders, no pretrained assets or external inputs."""
from datetime import datetime, timezone
import hashlib
import importlib.metadata as md
import json
import os
from pathlib import Path
import platform
import secrets
import subprocess
import sys
import time

SOURCE = Path(__file__).resolve().parents[1]
LAB = SOURCE.with_name('AEGIS-AI-research')
PRIVATE = LAB / '.research'
SEED = 1729
GIB = 1024 ** 3
LIMIT = int(4.8 * GIB)


def check(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def deny_remote(event, args):
    if event in {'socket.connect', 'socket.getaddrinfo', 'socket.sendto'}:
        raise PermissionError('External connections disabled in synthetic validation')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_context():
    check(len(sys.argv) == 3 and len(sys.argv[1]) == 40 and sys.argv[2] in ('clean', 'dirty')
          and sys.flags.isolated and sys.version_info[:3] == (3, 12, 10)
          and Path(sys.prefix) == LAB / '.venv-train' and Path.cwd() == LAB
          and (PRIVATE / 'runs').resolve() == PRIVATE / 'runs', 'Wrong validation context')
    check(os.environ.get('HF_HUB_OFFLINE') == '1' and os.environ.get('HF_HOME') == str(PRIVATE / 'hf')
          and os.environ.get('CUBLAS_WORKSPACE_CONFIG') == ':4096:8'
          and not any(k.startswith(('AEGIS_', 'GEMINI_', 'GOOGLE_', 'HF_TOKEN', 'WANDB_'))
                      for k in os.environ), 'Incorrect isolation')
    sys.addaudithook(deny_remote)


def model_factory(kind):
    from transformers import (BertConfig, BertForSequenceClassification,
                              DistilBertConfig, DistilBertForSequenceClassification)
    common = dict(vocab_size=512, max_position_embeddings=128, num_labels=2,
                  attn_implementation='eager')
    if kind == 'distilbert':
        return DistilBertForSequenceClassification(DistilBertConfig(
            **common, dim=64, hidden_dim=128, n_heads=4, n_layers=2,
            dropout=0.0, attention_dropout=0.0, seq_classif_dropout=0.0))
    return BertForSequenceClassification(BertConfig(
        **common, hidden_size=64, intermediate_size=128, num_attention_heads=4,
        num_hidden_layers=2, attention_probs_dropout_prob=0.0, hidden_dropout_prob=0.0))


def trial(torch, kind, dtype, batch):
    """One optimizer step on two examples. Disable dropout for accumulation parity."""
    torch.manual_seed(SEED)
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    start = time.perf_counter()
    model = model_factory(kind).to('cuda').train()
    check(all(p.is_cuda for p in model.parameters()), 'Unexpected model placement')
    initial = model.classifier.weight.detach().clone()
    inputs = torch.randint(1, 512, (2, 64), device='cuda')
    mask = torch.ones_like(inputs)
    mask[1, 48:] = 0
    labels = torch.tensor([1, 0], device='cuda')
    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-5, weight_decay=0., foreach=False)
    scaler = torch.amp.GradScaler('cuda', enabled=dtype == torch.float16, init_scale=256.)
    optimizer.zero_grad(set_to_none=True)
    pieces = []
    losses = []
    for i in range(0, 2, batch):
        view = slice(i, i + batch)
        with torch.amp.autocast('cuda', dtype=dtype, enabled=dtype != torch.float32):
            logits = model(input_ids=inputs[view], attention_mask=mask[view]).logits
            check(logits.device.type == 'cuda' and logits.dtype == dtype, 'Unexpected compute precision')
            loss = torch.nn.functional.cross_entropy(logits.float(), labels[view]) * (batch / 2)
        check(torch.isfinite(loss).item(), 'Nonfinite objective')
        pieces.append(logits.detach().float())
        losses.append(loss.detach())
        scaler.scale(loss).backward()
    scaler.unscale_(optimizer)
    grads = torch.cat([p.grad.flatten() for p in model.parameters() if p.grad is not None])
    norm = grads.norm().item()
    check(torch.isfinite(grads).all().item() and norm > 0, 'Invalid gradients')
    scaler.step(optimizer)
    scaler.update()
    delta = (model.classifier.weight.detach() - initial).abs().max().item()
    check(delta > 0 and all(torch.isfinite(p).all().item() for p in model.parameters()),
          'Optimizer did not produce a finite update')
    with torch.no_grad():
        out = model.eval()(input_ids=inputs, attention_mask=mask).logits
        check(torch.isfinite(out).all().item(), 'Invalid evaluation logits')
    torch.cuda.synchronize()
    allocated = torch.cuda.max_memory_allocated()
    reserved = torch.cuda.max_memory_reserved()
    check(0 < allocated <= reserved < LIMIT, 'Memory budget exceeded')
    stats = dict(loss=sum(losses).item(), gradient_norm=norm, max_update=delta,
                 peak_allocated_bytes=allocated, peak_reserved_bytes=reserved,
                 seconds=round(time.perf_counter() - start, 4), batch=batch, accumulation=2 // batch,
                 parameters=sum(p.numel() for p in model.parameters()))
    return stats, torch.cat(pieces).cpu(), grads.cpu(), out.cpu()


def compare(actual, reference, atol, rtol):
    # Max logit error and relative full-gradient error, independent of wall time.
    logits = (actual[1] - reference[1]).abs().max().item()
    grad = ((actual[2] - reference[2]).norm() / reference[2].norm()).item()
    check(logits <= atol and grad <= rtol and abs(actual[0]['loss'] - reference[0]['loss']) <= atol,
          'Numerical parity failure')
    return dict(max_logit_error=logits, relative_gradient_error=grad)


def validate(report):
    import torch
    import transformers

    check(torch.__version__ == '2.16.0+cu132' and torch.version.cuda == '13.2'
          and transformers.__version__ == '5.27.1', 'Unexpected framework build')
    check(torch.cuda.is_available(), 'CUDA unavailable')
    torch.cuda.set_device(0)
    device = torch.cuda.get_device_properties(0)
    arch = torch.cuda.get_arch_list()
    free, total = torch.cuda.mem_get_info()
    bf16 = torch.cuda.is_bf16_supported(including_emulation=False)
    report.update(device=device.name, capability=list(torch.cuda.get_device_capability()), arch=arch,
                  cuda=torch.version.cuda, torch=torch.__version__, transformers=transformers.__version__,
                  bf16_native=bf16, free_bytes=free, total_bytes=total, trials={})
    check('RTX 3050' in device.name and 'Laptop' in device.name and 5.5 * GIB < total <= 6.1 * GIB
          and torch.cuda.get_device_capability() == (8, 6) and 'sm_86' in arch, 'GPU mismatch')
    check(free >= GIB and bf16, 'Insufficient free VRAM or native BF16 unavailable')
    torch.cuda.set_per_process_memory_fraction(min(0.78, (free - GIB // 2) / total))
    torch.set_float32_matmul_precision('highest')
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(SEED)
    x = torch.randn(128, 64)
    result = x.cuda() @ x.T.cuda()
    torch.cuda.synchronize()
    cpu = x @ x.T
    report['tensor_max_error'] = (result.cpu() - cpu).abs().max().item()
    check(torch.allclose(result.cpu(), cpu, rtol=1e-4, atol=1e-4), 'CUDA tensor mismatch')
    for kind in ('distilbert', 'bert'):
        stats = report['trials'][kind] = {}
        reference = trial(torch, kind, torch.float32, 2)
        stats['batch'] = reference[0]
        for name, dtype, atol, rtol in [('fp32', torch.float32, 1e-5, 1e-4),
                                       ('fp16', torch.float16, 0.002, 0.05),
                                       ('bf16', torch.bfloat16, 0.01, 0.15)]:
            current = trial(torch, kind, dtype, 1)
            repeat = trial(torch, kind, dtype, 1)
            stats[name] = current[0] | compare(current, reference, atol, rtol)
            check(all(torch.equal(a, b) for a, b in zip(current[1:], repeat[1:]))
                  and current[0]['loss'] == repeat[0]['loss'], 'Seed repeat failed')
            stats[name]['repeat'] = repeat[0]
            print(kind, name, 'PASS', stats[name]['loss'], stats[name]['peak_reserved_bytes'], flush=True)
    print("PASS CUDA and synthetic numerical checks", flush=True)


def main():
    verify_context()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    run = PRIVATE / 'runs' / (stamp + '-' + sys.argv[1][:7] + '-' + secrets.token_hex(6))
    run.mkdir()
    report = dict(seed=SEED, utc=stamp, python=platform.python_version(), os=platform.version(),
                  source_head=sys.argv[1], working_tree=sys.argv[2], sequence_length=64,
                  optimizer="AdamW", learning_rate=2e-5, layers=2, hidden_size=64,
                  environment_script_sha256=digest(SOURCE / 'scripts/research_env.py'),
                  lock_sha256=digest(SOURCE / 'requirements-m17.lock'), script_sha256=digest(Path(__file__)),
                  packages={d.metadata['Name']:d.version for d in md.distributions()},
                  command='python -IBS scripts/research_env.py gpu', synthetic=True)
    print('Private run', run.name, flush=True)
    try:
        report['driver'] = subprocess.check_output(
            [str(Path(os.environ['SYSTEMROOT']) / 'System32/nvidia-smi.exe'),
             '--query-gpu=driver_version', '--format=csv,noheader', '-i', '0'],
            text=True, timeout=10).strip()
        validate(report)
    except Exception as exc:
        report['failure_type'] = type(exc).__name__
        raise
    finally:
        path = run / 'manifest.json'
        with path.open('x', encoding='utf8') as f:
            json.dump(report, f, sort_keys=True, indent=2, allow_nan=False)
    with (run / 'COMPLETE').open('x', encoding='ascii') as f:
        f.write(digest(path) + '\n')


if __name__ == '__main__':
    main()
