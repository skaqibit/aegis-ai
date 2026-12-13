"""Offline preparation and aggregate reporting. Run from repository root."""
from pathlib import Path

from ml.data_processing.pipeline import build
from ml.data_processing.source import write_json
from ml.data_processing.validation import CATEGORIES, SPLITS


def markdown(report: dict) -> str:
    splits = report["splits"]
    grouping = report["grouping"]
    lines = [
        "# M02 dataset quality report", "",
        f"Source **{report['source']}** at `{report['revision']}`. {report['license']}.",
        "See the [license review](../DATASET_LICENSES.md), [manifest](../datasets/metadata/manifest.json)",
        "and [machine-readable report](../benchmarks/dataset_report.json) for provenance and hashes.",
        "", "## Row accounting", "",
        f"Downloaded {sum(report['downloaded'].values()):,} rows. Accepted {report['accepted']:,} "
        f"and excluded {report['excluded']:,}. All validation data comes from publisher training rows.",
        "", "| Source split | Downloaded | Class 0 | Class 1 | Excluded |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for s, d in report["source_distribution"].items():
        lines.append(f"| {s} | {d['rows']} | {d['classes']['0']} | {d['classes']['1']} | "
                     f"{report['excluded_by_source_split'][s]} |")
    lines.extend(["", "Exclusions by primary reason", ""])
    for reason, count in sorted(report["exclusion_reasons"].items()):
        lines.append(f"- {reason.replace('_', ' ')} — {count}")
    lines.extend([
        "", "## Accepted partitions", "",
        "Lengths count Unicode code points in original text. Class 0 indicates a negative",
        "injection label and makes no broader safety claim.", "",
        "| Split | Rows | Class 0 | Class 1 | Groups | Min | Median | Max |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for s, d in splits.items():
        length = d["characters"]
        lines.append(f"| {s} | {d['rows']} | {d['classes']['0']} | {d['classes']['1']} | "
                     f"{d['groups']} | {length['min']} | {length['median']} | {length['max']} |")
    lines.extend(["", "| Category | Train | Validation | Test |", "| --- | ---: | ---: | ---: |"])
    for category in sorted(CATEGORIES):
        counts = [str(splits[s]["categories"].get(category, 0)) for s in SPLITS]
        lines.append(f"| {category} | " + " | ".join(counts) + " |")
    lines.extend([
        "", "## Leakage and validity", "",
        f"Missing or empty values — {report['missing_values']}. Schema errors — {sum(report['schema_errors'].values())}.",
        "Duplicates count extra rows. Conflicts and overlaps count distinct keys.",
        "Groups are connected components recomputed after exclusions.", "",
        "| Check | Publisher splits | Final splits |", "| --- | ---: | ---: |",
    ])
    for key, value in report["before"].items():
        lines.append(f"| {key.replace('_', ' ')} | {value} | {report['after'][key]} |")
    lines.extend([
        f"| cross split near pairs | {grouping['cross_split_near_before']} | {grouping['cross_split_near_after']} |",
        "", f"The initial scan found {grouping['near_pairs_before']} similar pairs across the corpus.",
        f"After exclusions, {grouping['near_pairs_after']} pairs met the same threshold.",
        "See [ML strategy](ML_STRATEGY.md) for grouping, normalization and exclusion rules.",
        "", "## Limitations", "", *("- " + item for item in report["limitations"]),
        "", "No model was trained or evaluated.", "",
    ])
    return "\n".join(lines)


def main() -> None:
    try:
        report = build()
        write_json(Path("benchmarks/dataset_report.json"), report)
        Path("docs/DATASET_REPORT.md").write_text(markdown(report), encoding="utf8", newline="\n")
    except FileNotFoundError:
        raise SystemExit("Missing files. Run acquisition from the repository root first.") from None
    except ValueError as error:
        raise SystemExit(str(error)) from None
    except OSError:
        raise SystemExit("Dataset I/O failed. Check local paths and permissions.") from None
    print(f"Accepted {report['accepted']} and excluded {report['excluded']}. See docs/DATASET_REPORT.md.")


if __name__ == "__main__":
    main()
