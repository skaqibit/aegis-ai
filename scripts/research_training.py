"""M19 document training infrastructure. Only tiny synthetic execution is permitted."""
import argparse
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import research_lifecycle as life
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


def tensor_batch(inputs, device):
    padded, masks, _ = batches.pad([(ids, 0) for ids in inputs])
    return torch.tensor(padded, device=device), torch.tensor(masks, device=device)


def logits(net, inputs, device):
    ids, mask = tensor_batch(inputs, device)
    with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=device == "cuda"):
        values = net(input_ids=ids, attention_mask=mask).logits
    require(values.device.type == device and values.shape == (len(inputs), 2)
            and torch.isfinite(values).all().item(), "Invalid logits")
    return values.float()


def winner(net, doc, device):
    # Deterministic evaluation pass without retaining window graphs. First maximum wins.
    windows = doc[0]
    net.eval()
    with torch.no_grad():
        values = torch.cat([logits(net, windows[i:i+2], device) for i in range(0, len(windows), 2)])
        i = (values[:, 1]-values[:, 0]).argmax().item()
    return windows[i], values[i]


def backward(net, docs, micro, device, dropout=True):
    net.zero_grad(set_to_none=True)
    total = 0.
    for start in range(0, len(docs), micro):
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
