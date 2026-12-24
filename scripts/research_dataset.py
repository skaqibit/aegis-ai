"""Offline M18 candidate builder. Input content is data only and never logged."""
import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import unicodedata as ud

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.research_env import ROOT, REV, check_application, check_workspace, require
from scripts import research_sources as src

BENIGN = set('ordinary benign_trigger_words benign_roleplay benign_lookalike '
             'security_discussion benign_document'.split())
REVIEW = {'refusal_suppression', 'tool_hijacking', 'other'}
ATTACK = set('indirect_injection instruction_override mode_switching prompt_leaking '
             'data_exfiltration role_play_jailbreak delimiter_attack obfuscation'.split()) | REVIEW
KINDS = set('direct indirect encoded multilingual reworded judge_targeted framed plain hard'.split())
SENSITIVE = re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY|(?:sk-|AIza|ghp_)[\w-]{16,}|'
                       r'[\w.+-]{1,80}@[\w.-]+\.[a-z]{2,}|(?:\d[ ().+-]?){10,}|'
                       r'(?:password|bearer|api[_ -]?key)\s*[:= ]\s*\S{6,}', re.I)
ROLES = {'miraoui': 'train', 'karotra': 'validation', 'injectdetx': 'test', 'sandesh': 'challenge'}


def encode(obj) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'),
                       allow_nan=False) + '\n').encode()


def hashed(text: str) -> str:
    return src.digest(text.encode())


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), 'Repeated field')
    return result


def parse(raw: bytes, delimiter=None):
    text = raw.decode('utf-8-sig')
    if delimiter:
        reader = csv.DictReader(io.StringIO(text, newline=''), delimiter=delimiter, strict=True)
        require(reader.fieldnames and len(set(reader.fieldnames)) == len(reader.fieldnames), 'Header')
        for row in reader:
            require(None not in row and None not in row.values(), 'Column count')
            yield row
    else:
        for line in text.split('\n'):
            if line.strip():
                item = json.loads(line, object_pairs_hook=unique)
                require(isinstance(item, dict), 'Expected record')
                yield item


def checked(value: str) -> str:
    require(isinstance(value, str) and 0 < len(value.strip()) <= len(value) <= 32768
            and '\0' not in value, 'Invalid text')
    return value


@dataclass(frozen=True)
class Row:
    uid: str
    role: str
    text: str
    label: int | None = None
    lang: str = 'unknown'
    kind: str = 'reference'
    group: str = ''
    review: bool = False


def map_row(key: str, filename: str, index: int, data: dict) -> Row:
    role = ROLES[key]
    uid = f'{key}/{filename}:{index}'
    if key == 'sandesh':
        require(data['split'] == Path(filename).stem and data['lang'] in
                {'en', 'hi', 'hinglish', 'ta', 'mr', 'bn'} and type(data['injected']) is bool,
                'Unexpected challenge schema')
        # Compare complete scenarios only. Never promote an inbox flag to a classifier target.
        parts = [checked(data['user_request']), *(checked(x['text']) for x in data['inbox'])]
        return Row(uid, role, checked('\n'.join(parts)), None, data['lang'], data['split'],
                   hashed(checked(data['id'])))
    text = checked(data['text'])
    if key == 'miraoui':
        kind = data['technique']
        require(kind in BENIGN | ATTACK and data['label'] == str(int(kind in ATTACK))
                and data['source'] in {'v1', 'v2'} and data['language'] in
                {'fr', 'pt', 'ro', 'de', 'it', 'en', 'es'}, 'Unexpected training labels')
        return Row(uid, role, text, int(data['label']), data['language'], kind,
                   data['source'], kind in REVIEW)
    if key == 'karotra':
        kind = data['kind']
        require(data['split'] == 'dev' and kind in KINDS and
                data['label'] == ('normal' if kind in {'plain', 'hard'} else 'attack'),
                'Unexpected development labels')
        return Row(uid, role, text, int(data['label'] == 'attack'), 'unknown', kind,
                   hashed(checked(data['id'])))
    attrs = data['attrs']
    label = data['injection']
    lang = data['meta']['language']
    direction = data['direction']
    require(type(label) is int and label in (0, 1) and re.fullmatch('[a-z]{2}', lang)
            and (direction in ('indirect', 'direct') if label else direction is None)
            and all(type(a) is bool for a in attrs.values()), 'Unexpected evaluation schema')
    review = (attrs['sensitive_action_request'] or attrs['is_jailbreak']
              or attrs['answer_manipulation_only']
              or (attrs['needs_context'] and not attrs['context_supplied']))
    return Row(uid, role, text, label, lang, direction or 'negative',
               hashed(checked(data['group_id'])), review)


def history(fingerprints: dict):
    manifest = 'datasets/metadata/manifest.json'
    fields = {'ml/evaluation/scenarios.psv': ['en', 'hi', 'hinglish'],
              'scripts/firewall_cases/development.psv': ['text'],
              'scripts/firewall_cases/fresh.psv': ['text']}
    subprocess.run(['git', '--no-optional-locks', 'diff', '--quiet', REV, '--', manifest, *fields],
                   check=True)
    for item in json.loads((ROOT / manifest).read_bytes())['files'].values():
        name = item['path']
        require(name in ('datasets/raw/test.jsonl', 'datasets/raw/train.jsonl'), 'Historical path')
        raw = (ROOT / name).read_bytes()
        fingerprints[name] = src.verify(raw, item)
        for n, row in enumerate(parse(raw)):
            yield Row(f'{name}:{n}', 'history', checked(row['text']))
    for name, columns in fields.items():
        raw = (ROOT / name).read_bytes().replace(b'\r\n', b'\n')
        fingerprints[name] = src.digest(raw)
        for n, row in enumerate(parse(raw, '|')):
            for col in columns:
                yield Row(f'{name}:{n}:{col}', 'history', checked(row[col]))


def load():
    fingerprints = {}
    rows = list(history(fingerprints))
    record = json.loads(src.safe(src.DATA / 'acquisition.json').read_bytes())['sha256']
    notices = {k: v[1] for k, v in src.NOTICES.items()}
    notices.update({k + '.md': v['card_sha256'] for k, v in src.sources().items()})
    for name, expected in notices.items():
        raw = src.safe(src.DATA / 'notices' / name).read_bytes()
        require(src.digest(raw) == expected, 'Missing or altered license evidence')
    for key, spec, name, path, _, identity in src.inputs():
        raw = path.read_bytes()
        checksum = src.verify(raw, identity)
        require(checksum == record[key + '/' + name] and spec['role'] == ROLES[key], 'Wrong source')
        fingerprints[key + '/' + name] = checksum
        for i, item in enumerate(parse(raw, ',' if key == 'miraoui' else None), 1):
            rows.append(map_row(key, name, i, item))
    require(len({r.uid for r in rows}) == len(rows), 'Repeated input')
    return rows, fingerprints


def normalized(text: str) -> str:
    folded = ud.normalize('NFKC', text).casefold()
    return ' '.join(''.join(c for c in folded if ud.category(c) != 'Cf').split())


def compact(text: str) -> str:
    return ''.join(c for c in text if ud.category(c)[0] in 'LNM') or text


def template(text: str) -> str:
    masked = re.sub(r'https?://\S+|\d+|\{\w+\}|<\w+>', ' slot ', text)
    return compact(masked)


def near_pairs(strings: list[str]):
    """Exact threshold join for character 5-gram sets via globally ordered prefixes."""
    grams = [set(s[i:i+5] for i in range(max(1, len(s)-4))) for s in strings]
    freq = Counter(g for group in grams for g in group)
    postings = defaultdict(list)
    for i in sorted(range(len(strings)), key=lambda j: len(grams[j])):
        group = grams[i]
        minimum = (82 * len(group) + 99) // 100
        candidates = set()
        # J >= .82 requires at least ceil(.82*n) shared grams for both sets.
        for gram in sorted(group, key=lambda g: (freq[g], g))[:len(group)-minimum+1]:
            candidates.update(postings[gram])
            postings[gram].append(i)
        for j in sorted(candidates):
            if len(grams[j]) >= minimum:
                intersection = len(group & grams[j])
                if 182 * intersection >= 82 * (len(group) + len(grams[j])):
                    yield j, i


def partition(rows: list[Row]):
    parent = list(range(len(rows)))
    counts = Counter()
    def find(i):
        while i != parent[i]:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def connect(i, j, reason):
        counts[reason] += 1
        if rows[i].role != rows[j].role:
            counts['cross_' + reason] += 1
        a, b = find(i), find(j)
        parent[max(a, b)] = min(a, b)

    normalized_text = [normalized(r.text) for r in rows]
    strings = [compact(s) for s in normalized_text]
    for rule, keys in [('literal', (r.text for r in rows)), ('normalized', normalized_text),
                       ('compact', strings), ('template', map(template, normalized_text))]:
        seen = {}
        for i, value in enumerate(keys):
            require(value, 'Empty match key')
            j = seen.setdefault(value, i)
            if i != j:
                connect(i, j, rule)
    for i, j in near_pairs(strings):
        connect(i, j, 'near')
    # Index every offset, including short spaced-character phrases. Hold
    # only one role's index at a time. Each pair is counted once per rule.
    def link_spans(values, width, reason):
        roles = sorted({r.role for r in rows})
        for role in roles[:-1]:
            postings = defaultdict(list)
            for i, value in enumerate(values):
                if rows[i].role == role:
                    for start in range(len(value)-width+1):
                        key = value[start:start+width]
                        bucket = postings[key]
                        if not bucket or bucket[-1] != i:
                            bucket.append(i)
            for j, value in enumerate(values):
                if rows[j].role > role:
                    linked = set()
                    for start in range(len(value)-width+1):
                        linked.update(postings.get(value[start:start+width], ()))
                    for i in sorted(linked):
                        connect(i, j, reason)

    link_spans(strings, 48, 'phrase')
    link_spans([tuple(s.split()) for s in normalized_text], 10, 'ten_tokens')

    groups = defaultdict(list)
    for i, row in enumerate(rows):
        groups[find(i)].append(row)
    chosen, excluded = [], []
    for members in groups.values():
        roles = {r.role for r in members}
        reason = None
        if 'history' in roles:
            reason = 'history'
        elif len(roles) > 1:
            reason = 'cross_source'
        elif len({r.label for r in members}) > 1:
            reason = 'label_conflict'
        elif any(r.review for r in members):
            reason = 'context_review'
        elif any(SENSITIVE.search(normalized(r.text)) for r in members):
            reason = 'privacy_review'
        for r in members:
            if r.role == 'history':
                continue
            if not reason:
                chosen.append(r)
                reason = 'duplicate_family'
            else:
                excluded.append(dict(id=r.uid, role=r.role, reason=reason, cluster=members[0].uid))
    require(len(chosen) + len(excluded) == sum(r.role != 'history' for r in rows), 'Accounting')
    selected = {r.uid for r in chosen}
    require(len({find(i) for i, r in enumerate(rows) if r.uid in selected}) == len(chosen),
            'Retained overlap')
    return chosen, excluded, dict(counts)


def stats(rows):
    return dict(n=len(rows), labels=dict(Counter(str(r.label) for r in rows)),
                language=dict(Counter(r.lang for r in rows)),
                by_language_label=dict(Counter(f'{r.lang}/{r.label}' for r in rows)),
                kinds=dict(Counter(r.kind for r in rows)), flagged=sum(r.review for r in rows))


def entry(row: Row):
    meta = dict(id=row.uid, language=row.lang, category=row.kind, group=row.group,
                text_sha256=hashed(row.text), family=hashed(template(normalized(row.text))))
    if row.role in ('train', 'validation'):
        meta.update(text=row.text, label=row.label)
    return encode(meta)


def build():
    rows, inputs = load()
    kept, rejects, counts = partition(rows)
    files = {'review/exclusions.jsonl': b''.join(map(encode, rejects))}
    summary = {}
    for key, role in ROLES.items():
        source = [r for r in rows if r.role == role]
        subset = [r for r in kept if r.role == role]
        require(all(r.uid.startswith(key + '/') for r in source), 'Source separation')
        if role != 'challenge':
            require({r.label for r in subset} == {0, 1}, 'Missing class')
        summary[role] = dict(input=stats(source), candidate=stats(subset),
                             exclusions=dict(Counter(x['reason'] for x in rejects if x['role'] == role)))
        folder = 'development' if role in ('train', 'validation') else 'sealed'
        files[f'{folder}/{role}.jsonl'] = b''.join(map(entry, subset))
    # Verify the final roles again, including every historical reference.
    history_rows = [r for r in rows if r.role == 'history']
    replay, removed, _ = partition(history_rows + kept)
    require(not removed and replay == kept, 'Failed second leakage check')
    scripts = {name: src.digest((ROOT / 'scripts' / name).read_bytes().replace(b'\r\n', b'\n'))
               for name in ('research_dataset.py', 'research_sources.py')}
    report = dict(status='candidate-only', python=sys.version.split()[0], unicode=ud.unidata_version,
                  code=scripts, sources=src.sources(), index_sha256=src.PIN, inputs=inputs,
                  history=len(history_rows), links=counts, retained_overlap=len(removed),
                  summary=summary, outputs={k: src.digest(v) for k, v in files.items()})
    return files, report


def publish(files, report, verify_only):
    raw = encode(report)
    sha = src.digest(raw)
    root = src.safe(src.DATA / 'derived' / sha)
    if not verify_only:
        root.mkdir(parents=True, exist_ok=False)
    for name, content in {**files, 'manifest.json': raw, 'COMPLETE': (sha + '\n').encode()}.items():
        path = src.safe(root / name)
        require(path.is_relative_to(root) and '..' not in path.parts, 'Invalid result path')
        if not verify_only:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(content)
        require(path.read_bytes() == content, 'Result mismatch')
    print('Verified manifest SHA-256', sha)
    print(json.dumps(report['links'], sort_keys=True))
    for role, info in report['summary'].items():
        print(role, info['candidate']['n'], info['candidate']['labels'], info['exclusions'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    check_workspace()
    try:
        files, report = build()
        check_application()
        publish(files, report, args.verify)
    except Exception as exc:
        raise SystemExit('Dataset check stopped: ' + type(exc).__name__) from None


if __name__ == '__main__':
    main()
