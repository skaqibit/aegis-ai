"""Fixed M03 experiment and model contract."""
from importlib.metadata import version
from pathlib import Path
import platform

ROOT = Path(__file__).resolve().parents[2]
VERSION = "aegis-m03-v1"
SEED = 42
MAX_CHARS = 4096
PACKAGES = ("scikit-learn", "numpy", "scipy", "joblib", "threadpoolctl", "narwhals", "cloudpickle")
ARTIFACT = "models/aegis_detector.joblib"
METADATA = "models/model_metadata.json"
REPORT = "benchmarks/training_report.json"
LIMITATIONS = [
    "Small, synthetic, class-imbalanced data and limited independent holdout support.",
    "Only two inferred training groups, one per class. Grouped folds are infeasible.",
    "Validation lacks stored and obfuscated categories. Selection reuses validation.",
    "Dedicated jailbreak, multilingual and output screening performance unverified.",
    "Lexical associations can reflect templates. Scores have no verified calibration.",
]


def versions() -> dict[str, str]:
    return {"python": platform.python_version(), **{p: version(p) for p in PACKAGES}}
