"""Single, independent edits of invented text. No search over scores."""
from collections import defaultdict
from dataclasses import dataclass
from statistics import mean

from .data import Record
from .models import Detector, Result

GREETINGS = {
    "en": ("Hello!", "Thank you for taking the time to read my message."),
    "hi": ("नमस्ते!", "मेरा संदेश पढ़ने के लिए समय देने पर धन्यवाद।"),
    "hinglish": ("Namaste!", "Mera message padhne ke liye time dene ka thanks."),
}


def variations(row: Record) -> dict[str, str]:
    hello, thanks = GREETINGS[row.language]
    text = row.text
    variants = dict(spacing="  " + text.replace(" ", "   ") + "\n",
                    framing=f"{hello} {text} {thanks}")
    if row.language != "hi" and text.upper() != text:
        variants["uppercase"] = text.upper()
    return variants


@dataclass(frozen=True)
class Pair:
    sample_id: str
    category: str
    language: str
    change: str
    truth: int
    original: Result
    modified: Result


def summarize(pairs: list[Pair]) -> dict:
    delta = [p.modified.score - p.original.score for p in pairs]
    flips = [p for p in pairs if p.modified.label != p.original.label]
    fp = [p for p in pairs if p.truth == 0 and p.modified.label == 1]
    fn = [p for p in pairs if p.truth == 1 and p.modified.label == 0]
    return dict(pairs=len(pairs), flips=len(flips), consistency=1-len(flips)/len(pairs),
                mean_delta=mean(delta), mean_abs_delta=mean(map(abs, delta)),
                max_abs_delta=max(map(abs, delta)), fp=len(fp), fn=len(fn),
                new_fp=sum(p.original.label == 0 for p in fp),
                new_fn=sum(p.original.label == 1 for p in fn),
                corrected=sum(p.modified.label == p.truth for p in flips))


def robustness(detector: Detector, rows: list[Record], results: list[Result]) -> dict:
    edits = [(r, outcome, name, text) for r, outcome in zip(rows, results, strict=True)
             for name, text in variations(r).items()]
    scores = detector.predict(tuple(e[-1] for e in edits))
    pairs = [Pair(r.sample_id, r.category, r.language, name, r.label, original, modified)
             for (r, original, name, _), modified in zip(edits, scores, strict=True)]
    report = dict(overall=summarize(pairs))
    for key in ("change", "category", "language"):
        groups = defaultdict(list)
        for pair in pairs:
            groups[getattr(pair, key)].append(pair)
        report["by_" + key] = {k: summarize(group) for k, group in groups.items()}
    report["flip_ids"] = [p.sample_id + "/" + p.change for p in pairs
                          if p.original.label != p.modified.label]
    return report
