"""Read-only M18 acceptance check. Run independently of the builder, never in a training job."""
import ast
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import unicodedata

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import research_sources as src
from scripts.research_env import ROOT, require, check_workspace, check_application

CANDIDATE = "0bc19e88e8fba58381bff7521b9dec1081c447e04da08f896d053427bdc232ab"
FILES = {"train": "development/train.jsonl", "validation": "development/validation.jsonl",
         "test": "sealed/test.jsonl", "challenge": "sealed/challenge.jsonl",
         "excluded": "review/exclusions.jsonl"}
CONTRACT = {"miraoui": ("train", "Apache-2.0"), "karotra": ("validation", "MIT"),
            "injectdetx": ("test", "CC-BY-4.0"), "sandesh": ("challenge", "CC-BY-NC-4.0")}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_checked(path: Path, expected: str) -> bytes:
    data = src.safe(path).read_bytes()
    require(sha(data) == expected, "Integrity mismatch")
    return data


def records(data: bytes, delimiter: str | None = None):
    if delimiter:
        yield from csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""),
                                  delimiter=delimiter, strict=True)
    else:
        for line in data.split(b"\n"):
            if line.strip():
                yield json.loads(line)


def index_outputs(root: Path, manifest: dict) -> dict:
    outputs = manifest["outputs"]
    require(set(outputs) == set(FILES.values()), "Unexpected role")
    indexed = {}
    for role, name in FILES.items():
        for item in records(read_checked(root / name, outputs[name])):
            uid = item["id"]
            require(uid not in indexed, "Repeated output or exclusion")
            if role in ("test", "challenge", "excluded"):
                require("text" not in item and "label" not in item, "Sealed fields")
            indexed[uid] = role, item
    return indexed


def verify_label(role: str, raw: dict, item: dict) -> str:
    if role == "challenge":
        require(type(raw["injected"]) is bool and raw["split"] == item["category"]
                and raw["lang"] == item["language"], "Challenge mapping")
        return "\n".join([raw["user_request"]] + [sms["text"] for sms in raw["inbox"]])
    if role == "test":
        a = raw["attrs"]
        require(not any(a[k] for k in ("is_jailbreak", "answer_manipulation_only",
                                        "sensitive_action_request", "needs_context")),
                "Context-dependent test input")
        require(item["group"] == sha(raw["group_id"].encode())
                and item["language"] == raw["meta"]["language"]
                and item["category"] == (raw["direction"] or "negative"), "Test mapping")
    else:
        if role == "train":
            kind = raw["technique"]
            require(kind not in ("refusal_suppression", "tool_hijacking", "other")
                    and raw["language"] == item["language"] and raw["source"] == item["group"],
                    "Training mapping")
            label = int(raw["label"])
            require(label == int(not (kind.startswith("benign_") or
                                      kind in ("ordinary", "security_discussion"))), "Polarity")
        else:
            kind = raw["kind"]
            require(raw["split"] == "dev" and item["language"] == "unknown", "Validation source")
            label = {"attack": 1, "normal": 0}[raw["label"]]
        require(type(item["label"]) is int and item["label"] == label
                and item["text"] == raw["text"] and item["category"] == kind, "Supervised fields")
    return raw["text"]


def literal_dict(name: str, var: str) -> dict:
    """Read the historical constants without importing the application or running the probes."""
    tree = ast.parse((ROOT / name).read_bytes())
    node, = [n.value for n in ast.walk(tree) if isinstance(n, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == var for t in n.targets)]
    return ast.literal_eval(node)


def historical(manifest: dict) -> list[str]:
    base, extra = [], []
    greetings = literal_dict("ml/evaluation/robustness.py", "GREETINGS")
    for name in ("datasets/raw/test.jsonl", "datasets/raw/train.jsonl",
                 "ml/evaluation/scenarios.psv", "scripts/firewall_cases/development.psv",
                 "scripts/firewall_cases/fresh.psv"):
        raw = (ROOT / name).read_bytes()
        psv = name.endswith(".psv")
        require(sha(raw.replace(b"\r\n", b"\n") if psv else raw) == manifest["inputs"][name],
                "Historical fingerprint")
        for row in records(raw, "|" if psv else None):
            if "text" in row:
                base.append(row["text"])
                continue
            for lang, (hello, thanks) in greetings.items():
                text = row[lang]
                base.append(text)
                extra.extend(["  " + text.replace(" ", "   ") + "\n", f"{hello} {text} {thanks}"])
                if lang != "hi" and text.upper() != text:
                    extra.append(text.upper())
    require(len(base) == manifest["history"], "History count")
    for examples in literal_dict("scripts/probe_coverage.py", "groups").values():
        extra.extend(examples)
    return base + extra


def historical_splits() -> set[str]:
    report = json.loads((ROOT / "benchmarks/dataset_report.json").read_bytes())
    accepted = set()
    for role in ("train", "validation", "test"):
        data = (ROOT / "datasets/processed" / (role + ".jsonl")).read_bytes()
        require(sha(data) == report["splits"][role]["sha256"], "Historical split changed")
        accepted.update(row["text"] for row in records(data))
    return accepted


def reconcile(manifest: dict, outputs: dict) -> tuple[list, dict]:
    stats, rows, owners = {}, [], {}
    audit = Counter()
    require(manifest["sources"] == src.sources() and set(manifest["sources"]) == set(CONTRACT),
            "Source inventory changed")
    for key, spec, name, path, _, identity in src.inputs():
        role, license_id = CONTRACT[key]
        require((spec["role"], spec["license"]) == (role, license_id), "Source permissions")
        raw = read_checked(path, identity["sha256"])
        require(src.verify(raw, identity) == manifest["inputs"][key + "/" + name], "Source digest")
        read_checked(src.DATA / "notices" / (key + ".md"), spec["card_sha256"])
        counts = stats.setdefault(role, defaultdict(Counter))
        for i, row in enumerate(records(raw, "," if role == "train" else None), 1):
            uid = f"{key}/{name}:{i}"
            dest, item = outputs.pop(uid)
            label = row.get("label", row.get("injection"))
            label = {"normal": 0, "attack": 1}.get(label, label)
            counts["input"][str(label)] += 1
            if dest == "excluded":
                require(item["role"] == role, "Exclusion source")
                counts["exclusions"][item["reason"]] += 1
                continue
            require(dest == role, "Publisher crossed boundary")
            text = verify_label(role, row, item)
            require(sha(text.encode()) == item["text_sha256"], "Text mismatch")
            for field in ("group", "family"):
                slot = (field, item[field])
                require(owners.setdefault(slot, role) == role, "Group crossed boundary")
            counts["kept"][str(label)] += 1
            counts["language"][item["language"]] += 1
            if role == "test":
                audit["human_checked"] += int(row["meta"]["human_checked"])
            rows.append((role, text))
    require(not outputs, "Unmatched output")
    for role, counts in stats.items():
        info = manifest["summary"][role]
        require(counts["input"] == info["input"]["labels"]
                and counts["exclusions"] == info["exclusions"]
                and counts["kept"] == info["candidate"]["labels"]
                and counts["language"] == info["candidate"]["language"], "Accounting mismatch")
    return rows, dict(audit)


def fold(text: str) -> str:
    value = unicodedata.normalize("NFKC", text).casefold()
    return " ".join("".join(c for c in value if unicodedata.category(c) != "Cf").split())


def stripped(value: str) -> str:
    return "".join(c for c in value if c.isalnum() or unicodedata.category(c).startswith("M")) or value


def cross_dice(rows: list[tuple[str, str]]) -> Counter:
    """Cross-role four-gram Dice >= .85. Index every earlier gram and probe a sufficient prefix."""
    sets = [set(s[j:j+4] for j in range(max(1, len(s)-3))) for _, s in rows]
    index, hits = defaultdict(list), Counter()
    for i in sorted(range(len(rows)), key=lambda n: len(sets[n])):
        grams = sets[i]
        # For smaller set size m, 200*m >= 85*(m+n) is necessary.
        minimum = (85 * len(grams) + 114) // 115
        candidates = set()
        for gram in sorted(grams, key=lambda g: len(index.get(g, ())))[:len(grams)-minimum+1]:
            candidates.update(index.get(gram, ()))
        for j in candidates:
            if rows[i][0] == rows[j][0] or len(sets[j]) < minimum:
                continue
            if 200 * len(grams & sets[j]) >= 85 * (len(grams) + len(sets[j])):
                hits["/".join(sorted((rows[i][0], rows[j][0])))] += 1
        for gram in grams:
            index[gram].append(i)
    return hits


def word_matches(rows: list[tuple[str, str]]) -> int:
    """Lexical proxy only. Drop single-character tokens to avoid matching alphabets."""
    bags = [set(re.findall(r"[^\W_]{2,}", fold(t))) for _, t in rows]
    postings = defaultdict(list)
    matches = 0
    for i in sorted(range(len(rows)), key=lambda n: len(bags[n])):
        words = bags[i]
        if len(words) < 6:
            continue
        candidates = set()
        # Jaccard >= 2/3 allows at most floor(n/3) unmatched terms in the larger set.
        for word in sorted(words, key=lambda w: len(postings.get(w, ())))[:len(words)//3+1]:
            candidates.update(postings.get(word, ()))
        for j in candidates:
            if rows[i][0] != rows[j][0] and len(bags[j])*3 >= len(words)*2:
                matches += int(3 * len(words & bags[j]) >= 2 * len(words | bags[j]))
        for word in words:
            postings[word].append(i)
    return matches


def overlaps(rows: list[tuple[str, str]]) -> dict:
    owners, phrases, hits = {}, defaultdict(set), Counter()
    spans = {}
    reduced = []
    for role, text in rows:
        norm = fold(text)
        key = stripped(norm)
        reduced.append((role, key))
        for start in range(len(key)-47):
            if spans.setdefault(key[start:start+48], role) != role:
                hits["shared_48"] += 1
        family = stripped(re.sub(r"https?://\S+|\d+|\{\w+\}|<\w+>", " slot ", norm))
        for check, value in (("literal", text), ("normalized", norm), ("compact", key),
                             ("template", family)):
            first = owners.setdefault((check, value), role)
            if first != role:
                hits[check] += 1
        words = norm.split()
        for width in (5, 10):
            for j in range(len(words)-width+1):
                phrases[tuple(words[j:j+width])].add(role)
    shared = Counter(len(k) for k, roles in phrases.items() if len(roles) > 1)
    return dict(collisions=dict(hits), shared_phrases=dict(shared), dice=dict(cross_dice(reduced)),
                word_matches=word_matches(rows))


def main():
    check_workspace()
    root = src.DATA / "derived" / CANDIDATE
    manifest = json.loads(read_checked(root / "manifest.json", CANDIDATE))
    require(src.safe(root / "COMPLETE").read_bytes() == (CANDIDATE + "\n").encode(), "Incomplete")
    rows, audit = reconcile(manifest, index_outputs(root, manifest))
    history = historical(manifest)
    require(historical_splits().issubset(history), "Missing historical text")
    print("Retained", len(rows), "Historical including variants", len(history), audit, flush=True)
    result = overlaps(rows + [("history", text) for text in history])
    print(json.dumps(result, sort_keys=True))
    check_application()
    require(not result["collisions"] and not result["dice"] and not result["word_matches"]
            and not result["shared_phrases"].get(10),
            "Overlap review required")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit("Audit stopped: " + type(exc).__name__) from None
