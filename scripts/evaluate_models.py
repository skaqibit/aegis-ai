"""Reproduce M04 from the pinned local cache. No acquisition or training."""
from ml.evaluation.evaluator import run, save


def main() -> int:
    try:
        report = run()
        save(report)
    except Exception as exc:
        print(f"M04 failed ({type(exc).__name__}). Check trusted M02/M03 inputs, fixtures and versions.")
        return 1
    print("Verified M04 results in benchmarks/evaluation_report.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
