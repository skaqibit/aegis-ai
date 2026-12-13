"""Acquire only the two reviewed Git blobs. Never follow links from records."""
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

SOURCE = "ai-mitra/prompt-injection-dataset"
REVISION = "82baf561be4496f6e38620d33fe9ffdfc7d8d706"
FILES = {
    "train": (177862, "c541f6dd94e1a366c67c8e395a4aab6c1187fe04"),
    "test": (9861, "2ab68391e117b4b02664af3a68ac03e4180e9bc6"),
}
SHA256 = {
    "train": "7f442bf895fc3959489ce1429587cc503a0b49d3d0e4271ee873f0c82c6b8275",
    "test": "d8e0200ca3bcbdcd6d106771c9a7102ea4971f4207f5ea983a257ed38ba49471",
}
DATA = Path("datasets")
MANIFEST = DATA / "metadata/manifest.json"


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n")


def verify(blob: bytes, split: str) -> str:
    size, oid = FILES[split]
    git_blob = f"blob {len(blob)}\0".encode() + blob
    if len(blob) != size or hashlib.sha1(git_blob).hexdigest() != oid:
        raise ValueError(f"{split}: size or Git blob mismatch. Inspect cache before retrying.")
    digest = hashlib.sha256(blob).hexdigest()
    if digest != SHA256[split]:
        raise ValueError(f"{split}: SHA-256 mismatch.")
    return digest


def acquire(offline: bool = False) -> dict:
    raw = DATA / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    if not (DATA / "metadata/NOTICE.txt").is_file():
        raise ValueError("Restore datasets/metadata/NOTICE.txt before acquisition.")
    files = {}
    for split, (size, oid) in FILES.items():
        name = f"data/{split}.jsonl"
        url = f"https://huggingface.co/datasets/{SOURCE}/resolve/{REVISION}/{name}"
        path = raw / f"{split}.jsonl"
        if path.exists():
            blob = path.read_bytes()
        elif offline:
            raise ValueError(f"{split}: cache missing. Run acquisition online first.")
        else:
            try:
                with urlopen(url, timeout=30) as response:
                    blob = response.read(size + 1)
            except HTTPError as error:
                raise ValueError(f"{split}: HTTP {error.code} fetching pinned file.") from None
            except (URLError, OSError):
                raise ValueError(f"{split}: unable to reach Hugging Face. Check network access.") from None
            verify(blob, split)
            with path.open("xb") as stream:
                stream.write(blob)
        files[split] = {
            "url": url, "path": path.as_posix(), "bytes": len(blob),
            "git_blob": oid, "sha256": verify(blob, split),
            "acquired_utc": datetime.fromtimestamp(path.stat().st_mtime, UTC).isoformat(),
        }
    return {"source": SOURCE, "revision": REVISION, "version": "1.0.0",
            "license": "MIT", "files": files}
