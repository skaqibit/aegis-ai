"""M19 pinned public DistilBERT checkpoint. Network use is explicit and acquisition-only."""
import hashlib
from pathlib import Path
import sys
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, HTTPRedirectHandler, build_opener

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.research_env import PRIVATE, check_workspace, check_application, require

REVISION = "12040accade4e8a0f71eabdb258fecc2e7e948be"
REPO = "distilbert/distilbert-base-uncased"
MODEL = PRIVATE / "weights" / "distilbert-base-uncased" / REVISION
FILES = {
    "LICENSE": (11356, "43070e2d4e532684de521b885f385d0841030efa2b1a20bafb76133a5e1379c1"),
    "README.md": (8577, "b925a22d8efd7a29608a0e10d3f2fb33d5d80df7de4ac6e34093853cd8e0274e"),
    "config.json": (483, "69c94b0222d5d1f4b0ad027ca7416cdafb98378cbbb8305d0bf47c9365c60c83"),
    "tokenizer.json": (466062, "ce64fce797c24f68df90b40a3f74f579b336a493db14bd583fd520ea0d8c9a98"),
    "tokenizer_config.json": (48, "a025160ef0431f1a392f6f050c1310f4c5d9fb6f275932dbccba73c4d214bf10"),
    "vocab.txt": (231508, "07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3"),
    "model.safetensors": (267954768, "5e3f1108e3cb34ee048634875d8482665b65ac713291a7e32396fb18f6ff0063"),
}


class PublicRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urlsplit(newurl)
        require(url.scheme == "https" and url.netloc in {
            "huggingface.co", "us.aws.cdn.hf.co", "cas-bridge.xethub.hf.co",
            "cdn-lfs.huggingface.co", "cdn-lfs-us-1.hf.co"}, "Unapproved host")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def verify():
    require(MODEL.resolve() == MODEL and {p.name for p in MODEL.iterdir()} == set(FILES),
            "Unexpected checkpoint layout")
    for name, (size, expected) in FILES.items():
        path = MODEL / name
        require(path.resolve() == path and path.is_file() and path.stat().st_nlink == 1
                and path.stat().st_size == size, "Unsafe checkpoint path")
        with path.open("rb") as stream:
            require(hashlib.file_digest(stream, "sha256").hexdigest() == expected, "Bad checkpoint")


def fetch():
    require(MODEL.resolve() == MODEL, "Redirected path")
    MODEL.mkdir(parents=True, exist_ok=True)
    opener = build_opener(ProxyHandler({}), PublicRedirect())
    for name, (size, expected) in FILES.items():
        path = MODEL / name
        if path.exists():
            continue
        action = "resolve" if name == "model.safetensors" else "raw"
        url = f"https://huggingface.co/{REPO}/{action}/{REVISION}/{name}"
        with opener.open(url, timeout=90) as response:
            require(response.status == 200, "HTTP failure")
            payload = response.read(size + 1)
        require(len(payload) == size and hashlib.sha256(payload).hexdigest() == expected,
                "Source integrity failure")
        with path.open("xb") as out:
            out.write(payload)
        print("Verified", name, size, flush=True)
    verify()


if __name__ == "__main__":
    check_workspace()
    try:
        require(sys.argv[1:] == ["--fetch"], "Explicit acquisition only")
        fetch()
    except Exception as exc:
        raise SystemExit("Checkpoint acquisition stopped: " + type(exc).__name__) from None
    check_application()
