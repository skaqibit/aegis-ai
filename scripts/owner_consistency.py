"""Compare two completed owner exports locally. Never read live session state."""
import argparse
from collections import Counter
from datetime import datetime, timedelta
import json
from pathlib import Path
import re
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import owner_review as owner
from scripts.research_env import require
from scripts.research_gpu import deny_remote


def read_export(packet: owner.Packet, ref: str) -> tuple[int, dict, dict]:
    match = re.fullmatch(r"([1-9][0-9]{0,2}):([0-9a-f]{16})", ref)
    require(match and packet.name in owner.PACKETS, "Invalid export reference")
    number = int(match[1])
    folder = owner.env.PRIVATE/"owner-review"/f"{packet.name}-pass-{number:03d}"/("export-"+match[2])

    def read(name: str, limit: int) -> bytes:
        path = folder/name
        owner.safe(path)
        require(path.is_file() and 0 < path.stat().st_size <= limit, "Invalid export file")
        return path.read_bytes()

    meta = json.loads(read("provenance.json", 4096).decode(), object_pairs_hook=owner.unique)
    raw = read("owner.jsonl", 1_000_000)
    sha = owner.digest(raw)
    expected = dict(schema="owner-v1", reviewer="owner", independent=False, packet=packet.name,
                    packet_sha256=packet.fingerprint, pass_number=number, count=len(packet.items), sha256=sha)
    require(type(meta) is dict and type(meta.get("exported_utc")) is str, "Missing provenance")
    stamp = datetime.fromisoformat(meta.pop("exported_utc"))
    require(stamp.utcoffset() == timedelta(0) and sha.startswith(match[2])
            and owner.quality.encoded(meta) == owner.quality.encoded(expected), "Provenance mismatch")
    votes = owner.review.decisions(raw, {uid: uid for uid in packet.items})
    reasons = {}
    for line in raw.decode("utf-8").splitlines():
        row = json.loads(line, object_pairs_hook=owner.unique)
        require(type(row) is dict, "Expected decision object")
        reasons[row["id"]] = row["reason"]
    return number, votes, reasons


def compare(packet: owner.Packet, first: str, second: str) -> dict:
    a, left, reasons = read_export(packet, first)
    b, right, other = read_export(packet, second)
    require(a != b, "Two distinct owner passes required")
    stats, _ = owner.review.agreement(left, right)
    changes = Counter(reasons[i]+"/"+other[i] for i in left if reasons[i] != other[i])
    return dict(scope="intra-reviewer", independent=False, passes=[a, b], count=len(left),
                classification_agreement=stats["agreement"], kappa=stats["kappa"],
                confusion=stats["matrix"],
                confidence_agreement=sum(left[i][1] == right[i][1] for i in left)/len(left),
                reason_disagreements=sum(changes.values()), reason_transitions=dict(changes))


if __name__ == "__main__":
    sys.addaudithook(deny_remote)
    parser = argparse.ArgumentParser(allow_abbrev=False, description=__doc__)
    parser.add_argument("packet", choices=owner.PACKETS)
    parser.add_argument("exports", nargs=2, metavar="PASS:HASH16")
    args = parser.parse_args()
    try:
        result = compare(owner.load_packet(args.packet), *args.exports)
        print(json.dumps(result, sort_keys=True, allow_nan=False))
    except Exception:
        raise SystemExit("No report. Check the packet, two distinct pass numbers and complete owner exports.") from None
