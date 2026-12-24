"""M18 reviewed static files only. Never import code or follow a link from a dataset."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import build_opener, ProxyHandler

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.research_env import ROOT, PRIVATE, check_workspace, require, check_application
from scripts.research_wheels import NoRedirect

INDEX = ROOT / 'datasets/metadata/m18_sources.json'
PIN = 'f9a8f4f91fbb07d4752e9ed15f587ac3d20d442973901824aa145c3f5586d64e'
DATA = PRIVATE / 'datasets' / 'm18'
V1 = ('https://huggingface.co/datasets/yanismiraoui/prompt_injections/raw/'
      'b1e3ba53e3290512e7a37c25a90e10c1b4cfd166/')
NOTICES = {
    'miraoui-v1-LICENSE': (V1 + 'LICENSE', '08809c1eedeeda82c1c092a312fde29ba3f3b718d7242e2054de6709c571beb2'),
    'miraoui-v1-NOTICE': (V1 + 'NOTICE', 'a58048d3a7e402b06ae269ba29ae4a18a1edc1ee19a3ba8cca89e48beab7ad71'),
    'miraoui-v2-LICENSE': ('https://huggingface.co/datasets/yanismiraoui/prompt_injections_v2/raw/'
                           'adc779eb42f42bc7dbbe14c767b5ed1d9d50800d/LICENSE',
                           'c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4'),
    'karotra-LICENSE': ('https://raw.githubusercontent.com/DivyaKarotra/agent-firewall/'
                        '859391d55df7fca0f6407e30e8b9131754cc34f5/LICENSE',
                        '523765baef253d9a4baaa5b46715d4bca07b3d9e9eb8cacad3c77b4b1be349e6'),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sources():
    raw = INDEX.read_bytes().replace(b'\r\n', b'\n')
    require(digest(raw) == PIN, "Changed source inventory. Recheck license decisions.")
    items = json.loads(raw)
    register = (ROOT / "DATASET_LICENSES.md").read_text(encoding="utf8")
    for spec in items.values():
        require(spec['revision'] in register, "Missing license record")
    return items


def safe(path):
    require(path.is_relative_to(DATA) and path.resolve() == path
            and (not path.is_file() or path.stat().st_nlink == 1), 'Redirected dataset path')
    return path


def verify(payload, spec):
    require(len(payload) == spec.get("bytes", len(payload)), "Length mismatch")
    if 'git_blob' in spec:
        header = f"blob {len(payload)}\0".encode()
        require(hashlib.sha1(header + payload).hexdigest() == spec['git_blob'], "Source blob mismatch")
    if 'sha256' in spec:
        require(digest(payload) == spec['sha256'], "Source SHA-256 mismatch")
    return digest(payload)


def obtain(path, url, spec):
    safe(path)
    if path.is_file():
        payload = path.read_bytes()
    else:
        limit = spec.get('bytes', 65536)
        require(0 < limit < 6_000_000, "File outside budget")
        with build_opener(ProxyHandler({}), NoRedirect()).open(url, timeout=60) as reply:
            require(reply.status == 200, 'HTTP failure')
            payload = reply.read(limit + 1)
        require(len(payload) <= limit, 'File too large')
        verify(payload, spec)
        path.parent.mkdir(parents=True, exist_ok=True)
        with safe(path).open('xb') as out:
            out.write(payload)
    return verify(payload, spec)


def inputs():
    for key, spec in sources().items():
        base = f"https://huggingface.co/datasets/{spec['publisher_repo']}/raw/{spec['revision']}/"
        root = DATA / key / spec['revision']
        for filename, identity in spec['files'].items():
            yield key, spec, filename, safe(root / filename), base + filename, identity


def acquire():
    checked = sources()
    record = {}
    for name, (url, sha) in NOTICES.items():
        record[name] = obtain(DATA / 'notices' / name, url, {'sha256':sha})
    for key, spec in checked.items():
        url = f"https://huggingface.co/datasets/{spec['publisher_repo']}/raw/{spec['revision']}/README.md"
        record[key] = obtain(DATA / 'notices' / (key + '.md'), url, {'sha256':spec['card_sha256']})
    for key, spec, filename, path, url, identity in inputs():
        checksum = obtain(path, url, identity)
        record[key + '/' + filename] = checksum
        print(key, filename, identity['bytes'], checksum, flush=True)
    index = safe(DATA / 'acquisition.json')
    if not index.exists():
        with index.open('x', encoding='utf8') as out:
            json.dump(dict(verified_utc=datetime.now(timezone.utc).isoformat(), sha256=record),
                      out, indent=2, sort_keys=True)
    require(json.loads(index.read_bytes())['sha256'] == record, "Acquisition record mismatch")


if __name__ == '__main__':
    check_workspace()
    acquire()
    check_application()
