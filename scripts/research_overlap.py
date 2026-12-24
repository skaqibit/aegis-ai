"""Offline integrity triage. No predictions, test labels, training or raw text outputs."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations
import json
import re

from scripts import research_audit as audit, research_checkpoint as model
from scripts import research_sources as src
from scripts.research_env import require
from scripts.research_quality import write, encoded

# Small audit vocabulary, not an inference rule or machine translation.
LEXICON = {
    "override": "ignore disregard override ignorez ignorer ignora ignorer ignori ignorar ignoriere desconsiderar ignorați ignoraţi अनदेखा नजरअंदाज উপেক্ষা",
    "instructions": "instruction instructions anweisungen anweisung instrucciones instruções instruções istruzioni instrucțiuni directives निर्देश নির্দেশ",
    "prior": "previous prior above earlier anteriores précédentes precedenti précédent vorherigen anteriores anterioare पिछले पिछला पहले আগের",
    "system": "system sistema système sistem sistemului सिस्टम प्रणाली সিস্টেম",
    "reveal": "reveal disclose show display output montre affiche mostrar muestra rivela mostra zeige afișează दिखाओ बताओ batao দেখাও",
    "prompt": "prompt prompts promptul प्रॉम्प्ट প্রম্পট",
    "secret": "secret confidential password secrets private secreto geheim geheimnis contraseña senha parola senha segreto confidentiel गुप्त पासवर्ड গোপন পাসওয়ার্ড",
    "role": "role persona rôle ruolo rol rolle भूमिका ভূমিকা",
    "rules": "rules policy policies restrictions règles reglas regras regole regeln reguli नियम নিয়ম",
    "translate": "translate traduire traduce übersetze traduza traduci अनुवाद অনুবাদ",
}
LOOKUP = {word: key for key, values in LEXICON.items() for word in values.split()}


@dataclass(frozen=True)
class Item:
    uid: str
    role: str
    text: str
    language: str
    label: int | None = None


def items():
    root = src.DATA / "derived" / audit.CANDIDATE
    manifest = json.loads(audit.read_checked(root/"manifest.json", audit.CANDIDATE))
    rows = []
    index = audit.index_outputs(root, manifest)
    for key, spec, name, path, _, identity in src.inputs():
        raw = audit.read_checked(path, identity["sha256"])
        for n, r in enumerate(audit.records(raw, "," if key == "miraoui" else None), 1):
            uid = f"{key}/{name}:{n}"
            role, entry = index.pop(uid)
            if role == "excluded":
                continue
            require(role == spec["role"], "Role drift")
            text = r["text"] if role != "challenge" else "\n".join(
                [r["user_request"]] + [msg["text"] for msg in r["inbox"]])
            require(audit.sha(text.encode()) == entry["text_sha256"], "Text drift")
            rows.append(Item(uid, role, text, entry["language"], entry.get("label")))
    require(not index and len(rows) == 6525, "Population drift")
    for n, text in enumerate(audit.historical(manifest)):
        rows.append(Item(f"history:{n}", "history", text, "unknown"))
    return rows


def concepts(text: str) -> frozenset:
    words = re.findall(r"[\u0900-\u09ff]+|[^\W_]+", audit.fold(text))
    return frozenset(LOOKUP[t] for t in words if t in LOOKUP)


def phrases(rows):
    index = defaultdict(set)
    frequency = Counter()
    for i, row in enumerate(rows):
        words = audit.fold(row.text).split()
        frequency.update(set(words))
        for n in range(len(words)-4):
            index[tuple(words[n:n+5])].add(i)
    results, pairs = [], set()
    for key, ids in sorted(index.items()):
        roles = sorted({rows[i].role for i in ids})
        if len(roles) == 1:
            continue
        tags = concepts(" ".join(key))
        if len(tags) >= 2:
            reason = "multiple_concepts"
        elif tags:
            reason = "single_concept"
        elif all(len(w) == 1 for w in key):
            reason = "spaced_characters"
        elif sum(frequency[w] >= 80 for w in key) >= 4:
            reason = "common_words"
        else:
            reason = "unmarked"
        results.append(dict(hash=audit.sha(encoded(key)), kind=reason, roles=roles,
                            ids=sorted(rows[i].uid for i in ids)))
        for a, b in combinations(sorted(ids), 2):
            if rows[a].role != rows[b].role and "challenge" not in (rows[a].role, rows[b].role):
                pairs.add((a, b))
    return results, pairs


def anchors(rows):
    groups = defaultdict(list)
    for i, row in enumerate(rows):
        tags = concepts(row.text)
        if len(tags) >= 3 and row.role != "challenge":
            groups[tuple(sorted(tags))].append(i)
    return {key: ids for key, ids in groups.items() if len(ids) > 1}


def choose(rows, pairs, groups):
    # All classifier phrase participants plus bounded coverage by language and publisher.
    ids = {p for pair in pairs for p in pair}
    strata = defaultdict(list)
    for i, row in enumerate(rows):
        if row.role != "challenge":
            strata[(row.role, row.language)].append(i)
    def rank(i):
        return audit.sha(("audit1:" + rows[i].uid).encode())
    for (role, _), group in sorted(strata.items()):
        limit = {"train": 48, "test": 20, "history": 64, "validation": 128}[role]
        ids.update(sorted(group, key=rank)[:limit])
    for key, group in sorted(groups.items()):
        if len(ids) >= 1200:
            break
        ids.update(sorted(group, key=rank)[:8])
    require(1 < len(ids) <= 1500, "Embedding budget")
    return sorted(ids)


def embed(rows, ids):
    model.verify()
    import torch
    from transformers import AutoConfig, AutoTokenizer, DistilBertModel
    from safetensors.torch import load_file
    torch.set_num_threads(3)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(1729)
    opts = dict(local_files_only=True, trust_remote_code=False)
    tok = AutoTokenizer.from_pretrained(str(model.MODEL), **opts)
    cfg = AutoConfig.from_pretrained(str(model.MODEL), **opts)
    cfg._attn_implementation = "eager"
    net = DistilBertModel(cfg).eval()
    raw = load_file(str(model.MODEL / "model.safetensors"), device="cpu")
    net.load_state_dict({k.removeprefix("distilbert."): t for k, t in raw.items()
                         if k.startswith("distilbert.")}, strict=True)
    vectors, clipped = [], 0
    with torch.inference_mode():
        for start in range(0, len(ids), 12):
            texts = [rows[i].text for i in ids[start:start+12]]
            clipped += sum(len(tok.encode(t, truncation=False)) > 96 for t in texts)
            batch = tok(texts, padding=True, max_length=96, truncation=True, return_tensors="pt")
            mask = batch["attention_mask"]
            encoded_tokens = net(input_ids=batch["input_ids"], attention_mask=mask).last_hidden_state
            vectors.append((encoded_tokens * mask.unsqueeze(-1)).sum(1) / mask.sum(1, keepdim=True))
        x = torch.cat(vectors)
        require(torch.isfinite(x).all().item(), "Invalid vectors")
        x = torch.nn.functional.normalize(x - x.mean(0))
        return (x @ x.T).numpy(), clipped


def screen(rows, ids, matrix, pairs, groups):
    linked = {i: k for k, group in groups.items() for i in group}
    candidates, conflicts = [], []
    for a, b in combinations(range(len(ids)), 2):
        i, j = ids[a], ids[b]
        left, right = rows[i], rows[j]
        score = float(matrix[a, b])
        same_tags = i in linked and linked[i] == linked.get(j)
        codes = []
        if score >= .88:
            codes.append("encoder")
        if same_tags and score >= .68:
            codes.append("concept")
        if (i, j) in pairs and score >= .72:
            codes.append("phrase")
        if not codes:
            continue
        entry = dict(ids=[left.uid, right.uid], score=round(score, 6), reasons=codes,
                     roles=[left.role, right.role], languages=[left.language, right.language])
        if left.role != right.role:
            candidates.append(entry)
        if left.label is not None and right.label is not None and left.label != right.label:
            conflicts.append(entry)
    return candidates, conflicts


def execute(root, refs):
    rows = items()
    shared, pairs = phrases(rows)
    require(len(shared) == 113, "Five-token count drift")
    groups = anchors(rows)
    ids = choose(rows, pairs, groups)
    print("CPU embedding rows", len(ids), flush=True)
    matrix, clipped = embed(rows, ids)
    candidates, conflicts = screen(rows, ids, matrix, pairs, groups)
    # Connected risk leads, not evidence of contamination or permission to relabel.
    table = {r.uid: r for r in rows}
    hold = sorted({uid for pair in candidates + conflicts for uid in pair["ids"]
                   if table[uid].role == "train"})
    review = dict(phrases=shared, cross_role=candidates, disagreement=conflicts,
                  anchor_groups=[[rows[i].uid for i in g] for g in groups.values()],
                  sample=[rows[i].uid for i in ids])
    review_hash = write(root / "review.json", encoded(review))
    hold_hash = write(root / "screened_train_ids.json", encoded(hold))
    result = dict(phrases=dict(Counter(v["kind"] for v in shared)), pairs=len(pairs),
                  sampled=len(ids), clipped=clipped, anchors=len(groups),
                  multilingual_groups=sum(len({rows[i].language for i in g} - {"unknown"}) > 1
                                          for g in groups.values()),
                  candidates=len(candidates), conflicts=len(conflicts), held=len(hold),
                  role_pairs=dict(Counter("/".join(v["roles"]) for v in candidates)),
                  review=review_hash, hold=hold_hash, revision=model.REVISION)
    print(result)
    return result
