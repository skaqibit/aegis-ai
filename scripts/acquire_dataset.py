"""Run from the repository root with python -m scripts.acquire_dataset."""
import argparse

from ml.data_processing.source import MANIFEST, acquire, write_json


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="Require both verified cache files.")
    args = parser.parse_args()
    try:
        manifest = acquire(args.offline)
        write_json(MANIFEST, manifest)
    except ValueError as error:
        raise SystemExit(str(error)) from None
    except OSError:
        raise SystemExit("Cannot read or write local dataset files. Check paths and permissions.") from None
    print(f"Verified {len(manifest['files'])} files. See {MANIFEST.as_posix()}.")


if __name__ == "__main__":
    main()
