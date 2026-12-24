"""Bounded download of reviewed binary packages. No repository or provider credentials."""
from hashlib import file_digest
from pathlib import Path
import os
import re
import shutil
from urllib.parse import unquote, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request

TORCH = "torch-2.16.0+cu132-cp312-cp312-win_amd64.whl"
TORCH_URL = "https://download-r2.pytorch.org/whl/cu132/" + TORCH.replace("+", "%2B")
TORCH_HASH = "ef6e00db6d3577e5c32850276f3317aeeeb18a90bc6c7f150b9deb974c8e8bb7"
GIB = 1024 ** 3


def sha(path: Path) -> str:
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(folder: Path, url: str, digest: str) -> Path:
    """Resume an interrupted download in place. Only publish verified complete files."""
    parsed = urlsplit(url)
    name = unquote(parsed.path.split('/')[-1])
    if (parsed.scheme != 'https' or parsed.query or parsed.fragment
            or not re.fullmatch(r'[\w.+-]+\.whl', name, re.ASCII)
            or not re.fullmatch('[a-f0-9]{64}', digest)
            or folder.resolve() != folder or not folder.is_dir()):
        raise ValueError("Invalid wheel source or target")
    if name == TORCH:
        if (url, digest) != (TORCH_URL, TORCH_HASH):
            raise ValueError("Torch pin mismatch")
    elif parsed.netloc != 'files.pythonhosted.org' or not parsed.path.startswith('/packages/'):
        raise ValueError("Unapproved wheel host")
    dest = folder / name
    part = dest.with_suffix('.part')
    for path in (part, dest):
        if path.resolve() != path or (path.exists() and path.stat().st_nlink != 1):
            raise ValueError("Redirected or linked wheel")
    if dest.exists():
        if sha(dest) != digest:
            raise ValueError("Existing wheel differs from lock")
        return dest
    limit = 6 * GIB if name == TORCH else GIB
    if shutil.disk_usage(folder).free < limit + 15 * GIB:
        raise OSError("Insufficient disk headroom")
    offset = part.stat().st_size if part.exists() else 0
    if offset and sha(part) == digest:
        part.rename(dest)
        return dest
    headers = {'Range': f'bytes={offset}-'} if offset else {}
    with build_opener(ProxyHandler({}), NoRedirect()).open(Request(url, headers=headers), timeout=90) as r:
        length = int(r.headers['Content-Length'])
        if (length <= 0 or length + offset > limit or r.status != (206 if offset else 200)
                or (offset and not r.headers.get('Content-Range', '').startswith(f'bytes {offset}-'))):
            raise ValueError("Unexpected wheel size or range")
        print('Fetching', name, length, 'bytes', flush=True)
        with part.open('ab' if offset else 'xb') as out:
            while block := r.read(1024 * 1024):
                if out.tell() + len(block) > length + offset:
                    raise ValueError("Response exceeded advertised size")
                out.write(block)
            out.flush()
            os.fsync(out.fileno())
    if part.stat().st_size != offset + length or sha(part) != digest:
        raise ValueError("Incomplete or incorrect wheel. Stop before installation.")
    part.rename(dest)
    print('Verified', name, digest, flush=True)
    return dest
