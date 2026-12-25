"""M19-N1. Fixed development inputs, solo drafts and owner-only exports."""
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import unicodedata

from scripts import research_env as env, research_quality as quality, research_review as review
from scripts import research_run, validate_ballots
from scripts.research_env import require
from scripts.research_sampling import PRESETS, select

EXPANSION = ("expansion-20261225T123701Z-5755f9ef4d27:"
             "cdaac04bde9c22c0c2f25b7a7caf8260da8c100dcb2df109a625867b6475646b")
PACKETS = {"sample": "Development sample   /   324 items",
           "expansion": "Validation expansion   /   126 items"}
PACKETS.update({key: f"Review {design[0].upper()}   /   {n} items"
                for key, (design, n) in PRESETS.items()})
CONFIDENCE = ("high", "medium", "low")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def unique(pairs: list) -> dict:
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate field")
    return obj


def plain(text: str) -> str:
    """Keep line breaks and script letters. Expose format controls as visible escapes."""
    return "".join(json.dumps(c)[1:-1] if c != "\n" and unicodedata.category(c)
                   in ("Cc", "Cf", "Zl", "Zp") else c for c in text)


@dataclass(frozen=True)
class Packet:
    name: str
    fingerprint: str
    items: dict[str, str]


def parse(name: str, raw: bytes) -> Packet:
    require(name in PACKETS and 0 < len(raw) <= 8_000_000, "Unsupported packet")
    rows = raw.removesuffix(b"\n").split(b"\n")
    require(len(rows) <= 500, "Too many items")
    items = {}
    for line in rows:
        row = json.loads(line.decode("utf-8"), object_pairs_hook=unique)
        require(type(row) is dict and set(row) == {"id", "text"}, "Invalid item")
        uid, text = row["id"], row["text"]
        require(isinstance(uid, str) and re.fullmatch("[0-9a-f]{32}", uid)
                and isinstance(text, str) and text.strip() and len(text) <= 32768
                and "\0" not in text and not any(unicodedata.category(c) == 'Cs' for c in text), "Invalid value")
        alias = "owner-" + digest(quality.encoded(["solo-v1", name, uid]))[:32]
        require(alias not in items, "Repeated item")
        items[alias] = plain(text)
    return Packet(name, digest(raw), items)


def load_packet(name: str) -> Packet:
    """No caller-supplied paths, candidate scores or coordinator mappings."""
    if name in PRESETS:
        from scripts.research_evidence import population
        records, _ = population()
        sample = select(records, *PRESETS[name])
        raw = b"".join(quality.encoded(dict(id=review.opaque("owner-draw", r.uid), text=r.text))
                       for r in sorted(sample, key=lambda row: row.uid))
        return parse(name, raw)
    if name == "sample":
        root, meta = quality.reference(validate_ballots.REF, "review")
        path = root/"A"/"items.jsonl"
        research_run.checked(path, meta["items"]["A"])
        raw = path.read_bytes()
        require(digest(raw) == meta["items"]["A"], "Packet drift")
        packet = parse(name, raw)
        require(len(packet.items) == 324, "Sample count")
        return packet

    require(name == "expansion", "Unsupported packet")
    from scripts import research_expansion
    root, meta = quality.reference(EXPANSION, "expansion")
    path = root/"queue.json"
    research_run.checked(path, meta["review"])
    ids = [row["id"] for row in json.loads(path.read_bytes())]
    texts = {r.uid: r.text for r in research_expansion.inputs() if r.language == "en"}
    require(len(ids) == len(set(ids)) == 126 and set(ids) == set(texts), "Queue drift")
    raw = b"".join(quality.encoded(dict(id=review.opaque("owner", uid), text=texts[uid]))
                   for uid in ids)
    return parse(name, raw)


@dataclass(frozen=True)
class Draft:
    label: str = ""
    reason: str = ""
    confidence: str = ""
    note: str = ""

    def __post_init__(self):
        require(all(type(x) is str for x in (self.label, self.reason, self.confidence, self.note))
                and (not self.label or self.label in review.LABELS)
                and (not self.reason or self.reason in review.LABELS.get(self.label, ()))
                and (not self.confidence or self.confidence in CONFIDENCE)
                and len(self.note) <= 300 and self.note.isprintable(), "Invalid annotation")

    @property
    def complete(self) -> bool:
        return bool(self.label and self.reason and self.confidence)


def safe(path: Path) -> None:
    require(env.PRIVATE.is_absolute() and not env.PRIVATE.is_relative_to(env.ROOT)
            and path.is_relative_to(env.PRIVATE/"owner-review") and path.resolve() == path
            and not path.is_symlink() and not os.path.isjunction(path), "Unsafe owner path")
    if path.exists() and not path.is_dir():
        require(path.is_file() and path.stat().st_nlink == 1, "Unsafe file")


def write_new(path: Path, raw: bytes) -> None:
    safe(path)
    with path.open("xb") as out:
        out.write(raw)
        out.flush()
        os.fsync(out.fileno())


def atomic(path: Path, raw: bytes) -> None:
    safe(path)
    out = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    temp = Path(out.name)
    try:
        with out:
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


class Session:
    """One exclusive, resumable owner pass. Never read other pass files."""

    def __init__(self, packet: Packet, number: int):
        require(packet.name in PACKETS and type(number) is int and 1 <= number <= 999, "Invalid session")
        self.packet = packet
        self.identity = dict(schema="owner-v1", reviewer="owner", independent=False,
                             packet=packet.name, packet_sha256=packet.fingerprint, pass_number=number)
        self.order = sorted(packet.items, key=lambda i: digest(quality.encoded([self.identity, i])))
        root = env.PRIVATE/"owner-review"
        self.folder = root/f"{packet.name}-pass-{number:03d}"
        for directory in (root, self.folder):
            safe(directory)
            directory.mkdir(exist_ok=True)
        self.path = self.folder/"session.json"
        lock = self.folder/"session.lock"
        safe(lock)
        self._lock = lock.open("a+b")
        try:
            if os.name == "nt":
                import msvcrt
                self._lock.seek(0)
                msvcrt.locking(self._lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self._lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.index = 0
            self.drafts: dict[str, Draft] = {}
            safe(self.path)
            if self.path.exists():
                self._resume()
        except Exception:
            self.close()
            raise

    def close(self) -> None:
        self._lock.close()

    def _resume(self) -> None:
        require(self.path.stat().st_size <= 2_000_000, "Oversized session")
        state = json.loads(self.path.read_text(encoding="utf-8"), object_pairs_hook=unique)
        require(set(state) == {"identity", "index", "drafts"}
                and quality.encoded(state["identity"]) == quality.encoded(self.identity)
                and type(state["index"]) is int and 0 <= state["index"] < len(self.order)
                and type(state["drafts"]) is dict, "Session mismatch")
        for uid, values in state["drafts"].items():
            require(uid in self.packet.items and type(values) is dict
                    and set(values) == set(asdict(Draft())), "Invalid draft")
            self.drafts[uid] = Draft(**values)
        self.index = state["index"]

    @property
    def current(self) -> str:
        return self.order[self.index]

    @property
    def remaining(self) -> int:
        return len(self.order) - sum(d.complete for d in self.drafts.values())

    def save(self, draft: Draft, index: int) -> None:
        require(not self._lock.closed and isinstance(draft, Draft)
                and type(index) is int and 0 <= index < len(self.order), "Invalid edit")
        if index == self.index and self.drafts.get(self.current) == draft:
            return
        drafts = self.drafts | {self.current: draft}
        state = dict(identity=self.identity, index=index, drafts={i: asdict(d) for i, d in drafts.items()})
        atomic(self.path, quality.encoded(state))
        self.drafts, self.index = drafts, index

    def export(self) -> Path:
        require(not self._lock.closed and len(self.order) == len(self.packet.items)
                and set(self.drafts) == set(self.order) == set(self.packet.items)
                and not self.remaining, "Incomplete pass")
        lines = []
        for uid in self.order:
            d = self.drafts[uid]
            lines.append(quality.encoded(dict(id=uid, label=d.label, reason=d.reason, confidence=d.confidence)))
        raw = b"".join(lines)
        review.decisions(raw, {i: i for i in self.packet.items})
        checksum = digest(raw)
        dest = self.folder/("export-"+checksum[:16])
        safe(dest)
        if dest.exists():
            raise FileExistsError("Already exported")
        temp = Path(tempfile.mkdtemp(dir=self.folder, prefix=".partial-"))
        write_new(temp/"owner.jsonl", raw)
        write_new(temp/"provenance.json", quality.encoded(dict(
            **self.identity, count=len(self.order), sha256=checksum,
            exported_utc=datetime.now(timezone.utc).isoformat())))
        temp.rename(dest)
        return dest
