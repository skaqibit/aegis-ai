"""Rebuild the local M03 bundles and validation benchmark."""
from ml.training.train import train


if __name__ == "__main__":
    report = train()
    print("Fixed validation only")
    for name, run in report["candidates"].items():
        print(name, run["validation"]["confusion_matrix"], "F1", run["validation"]["f1"])
    print("Selected", report["selected"]["candidate"], "cutoff", report["selected"]["threshold"])
