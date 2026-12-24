"""Fixed M18 development inputs and bounded, single-worker M19 batch planning."""
from dataclasses import dataclass
import hashlib
import json
import math
import random

from scripts.research_env import PRIVATE, require

CANDIDATE = "0bc19e88e8fba58381bff7521b9dec1081c447e04da08f896d053427bdc232ab"
DEVELOPMENT = PRIVATE / "datasets/m18/derived" / CANDIDATE / "development"
INPUTS = {
    "train": ("miraoui/data/train.csv:", 4693, "b787fa5ed8564cd93131c7b0472556804c5bbbab74982c3629ee23fe39f18e97"),
    "validation": ("karotra/dev.jsonl:", 128, "bdd4024a71f0e0356fd319e86773ea9f115d3a77df725fa4907be7a2924a080c"),
}


@dataclass(frozen=True)
class Settings:
    seed: int = 1729
    steps: int = 4
    microbatch: int = 2
    precision: str = "bf16"
    optimizer: str = "AdamW"
    lr: float = 2e-5
    checkpointing: bool = False
    patience: int = 2
    length: int = 128
    batch: int = 16
    clip: float = 1.0

    def __post_init__(self):
        require(0 <= self.seed < 2**31 and 1 <= self.steps <= 20 and self.microbatch in (1, 2)
                and self.precision in ("bf16", "fp32") and self.optimizer in ("AdamW", "Adam")
                and 0 < self.lr <= 1e-4 and self.length == 128 and self.batch == 16
                and self.clip == 1.0 and self.patience >= 1, "Unsafe settings")


def development(split: str) -> list[tuple[str, int]]:
    require(split in INPUTS, "Development splits only")
    prefix, size, expected = INPUTS[split]
    marker = DEVELOPMENT.parent / "COMPLETE"
    require(marker.resolve() == marker and marker.read_bytes() == (CANDIDATE + "\n").encode(),
            "Incomplete dataset")
    path = DEVELOPMENT / (split + ".jsonl")
    require(path.resolve() == path and path.stat().st_nlink == 1 and path.stat().st_size < 4000000,
            "Bad data path")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == expected, "Dataset drift")
    records = []
    for line in raw.split(b"\n"):
        if not line:
            continue
        row = json.loads(line)
        require(row["id"].startswith(prefix) and type(row["label"]) is int and row["label"] in (0, 1)
                and row["category"] not in ("other", "tool_hijacking", "refusal_suppression"),
                "Bad label")
        records.append((row["text"], row["label"]))
    require(len(records) == size, "Count mismatch")
    return records


def order(size: int, config: Settings) -> list[int]:
    count = config.steps * config.batch
    require(count <= size, "Pilot cannot cycle")
    return random.Random(config.seed).sample(range(size), count)


def tokenize(tokenizer, records: list, limit: int) -> tuple[list, int]:
    packed = []
    over = 0
    for text, label in records:
        ids = tokenizer.encode(text, add_special_tokens=True, truncation=False)
        require(len(ids) >= 2 and ids[-1] == tokenizer.sep_token_id, "Token contract")
        if len(ids) > limit:
            over += 1
            ids = ids[:limit-1] + [tokenizer.sep_token_id]
        packed.append((ids, label))
    return packed, over


def pad(batch: list) -> tuple[list, list, list]:
    width = max(len(ids) for ids, _ in batch)
    require(2 <= width <= 128, "Invalid dynamic length")
    tokens, masks, labels = [], [], []
    for ids, label in batch:
        zeros = [0] * (width - len(ids))
        tokens.append(ids + zeros)
        masks.append([1]*len(ids) + zeros)
        labels.append(label)
    return tokens, masks, labels


def threshold(validation: list[tuple[float, int]]) -> dict:
    require({label for _, label in validation} == {0, 1}
            and all(math.isfinite(score) and 0 <= score <= 1 for score, _ in validation),
            "Invalid validation")
    choices = []
    for point in (0.3, 0.4, 0.5, 0.6, 0.7):
        tp = sum(score >= point and label == 1 for score, label in validation)
        fp = sum(score >= point and label == 0 for score, label in validation)
        fn = sum(score < point and label == 1 for score, label in validation)
        choices.append((2*tp / (2*tp + fp + fn), point))
    f1, selected = max(choices)
    return {"threshold": selected, "f1": f1}


def select(history: list[dict], step: int, loss: float, validation: dict) -> dict:
    require(math.isfinite(loss), "Invalid validation loss")
    previous = history[-1]["selection"] if history else None
    if previous and loss >= previous["loss"]:
        return {**previous, "stale": previous["stale"] + 1}
    return {"step": step, "loss": loss, "stale": 0, **validation}
