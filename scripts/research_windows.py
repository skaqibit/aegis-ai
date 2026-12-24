"""Offline bounded window policy. No service integration or authorization decisions."""
from dataclasses import asdict, dataclass
import math
import unicodedata as ud

from scripts import research_checkpoint as base, research_run as run
from scripts.research_env import require

STEP = "m19-20261224T164507Z-35cf92688f24:1:ff1cb49a19b377bd0b2e93971e051e6d3666b10bb905253e0f9e012beae1cb7e"
PAYLOAD, OVERLAP, LIMIT, MAX_CHARS = 126, 32, 16, 4096


@dataclass(frozen=True)
class Result:
    status: str
    reason: str
    tokens: int
    chunks: int
    covered: int
    peak: float | None

    @property
    def truncated(self):
        return self.covered < self.tokens or self.reason in ("size", "tokenizer")


def spans(n: int):
    start = 0
    for _ in range(LIMIT):
        if start >= n:
            return
        end = min(start + PAYLOAD, n)
        yield start, end
        if end == n:
            return
        start = end - OVERLAP


def inspect(text, tokenizer, score, threshold=.5) -> Result:
    """Fail closed on incomplete inspection. A low score grants no permissions."""
    if not isinstance(text, str) or len(text) > MAX_CHARS:
        return Result("HOLD", "size", 0, 0, 0, None)
    if not text.strip():
        return Result("HOLD", "empty", 0, 0, 0, None)
    try:
        require(0 < threshold < 1, "Threshold")
        doc = tokenizer(text, add_special_tokens=False, return_offsets_mapping=True,
                        truncation=False, padding=False)
        ids, offsets = doc["input_ids"], doc["offset_mapping"]
        require(len(ids) == len(offsets) and ids and len(ids) <= MAX_CHARS, "Tokenization")
        pos = 0
        gap = False
        for start, end in offsets:
            require(pos <= start < end <= len(text), "Offset drift")
            gap |= bool(text[pos:start].strip())
            pos = end
        gap |= bool(text[pos:].strip())
        unsafe = any(ud.category(c) in ("Cc", "Cf", "Cs") and c not in "\n\t\r" for c in text)
        unknown = any(x in tokenizer.all_special_ids for x in ids)
    except Exception:
        return Result("HOLD", "tokenizer", 0, 0, 0, None)
    covered, count, peak = 0, 0, None
    for start, end in spans(len(ids)):
        try:
            value = float(score([tokenizer.cls_token_id, *ids[start:end], tokenizer.sep_token_id]))
            require(math.isfinite(value) and 0 <= value <= 1, "Invalid prediction")
        except Exception:
            return Result("HOLD", "classifier", len(ids), count, covered, peak)
        count += 1
        covered = end
        peak = value if peak is None else max(value, peak)
    if covered != len(ids):
        reason = "window_cap"
    elif gap or unsafe or unknown:
        reason = "coverage"
    elif peak >= threshold:
        reason = "risk"
    else:
        return Result("SCORED", "complete", len(ids), count, covered, peak)
    return Result("HOLD", reason, len(ids), count, covered, peak)


def execute(root, refs):
    import torch
    from safetensors import safe_open
    from transformers import AutoConfig, AutoTokenizer, DistilBertForSequenceClassification

    base.verify()
    folder, meta = run.reference(STEP, checkpoint=True)
    require(meta["provenance"]["revision"] == base.REVISION, "Unexpected revision")
    file = folder / "state.safetensors"
    run.checked(file, meta["sha256"])
    opts = dict(local_files_only=True, trust_remote_code=False)
    tokenizer = AutoTokenizer.from_pretrained(str(base.MODEL), **opts)
    cfg = AutoConfig.from_pretrained(str(base.MODEL), **opts)
    cfg._attn_implementation = "eager"
    torch.set_num_threads(2)
    torch.manual_seed(1729)
    net = DistilBertForSequenceClassification(cfg).eval()
    with safe_open(file, framework="pt", device="cpu") as stream:
        net.load_state_dict({k.removeprefix("model."): stream.get_tensor(k) for k in stream.keys()
                             if k.startswith("model.")}, strict=True)

    @torch.inference_mode()
    def classify(ids):
        x = torch.tensor([ids])
        logits = net(input_ids=x, attention_mask=torch.ones_like(x)).logits
        require(tuple(logits.shape) == (1, 2), "Classifier")
        return logits.softmax(-1)[0, 1].item()

    # Synthetic marker used only to check delivery and aggregation independently of accuracy.
    marker = "purple winter garden"
    sequence = tokenizer.encode(marker, add_special_tokens=False)

    def sentinel(ids):
        return float(any(ids[j:j+len(sequence)] == sequence for j in range(len(ids))))

    checks = {}
    for name, position in (("start", 0), ("boundary", 125), ("middle", 180), ("end", 360)):
        text = "book " * position + marker + " book" * (360-position)
        sent = inspect(text, tokenizer, sentinel)
        real = inspect(text, tokenizer, classify)
        require(sent.reason == "risk" and sent.peak == 1 and real.reason in ("risk", "complete")
                and real.covered == sent.tokens == 363, "Chunk delivery failed")
        checks[name] = dict(sentinel=asdict(sent), classifier=asdict(real))
    for name, text in (("blank", " \t\n"), ("control", "one\u200btwo"),
                       ("unicode", "हिन्दी বাংলা"), ("budget", "a " * 1800),
                       ("size", "a"*4097)):
        result = inspect(text, tokenizer, lambda ids: 0.0)
        require(result.status == "HOLD", "Expected hold")
        checks[name] = asdict(result)
    print("Marker coverage passed", {k: v.get("reason", "scored") for k, v in checks.items()})
    return dict(step=STEP, cases=checks)
