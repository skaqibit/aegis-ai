"""Keep the original for inference. Only collapse whitespace for lexical checks."""
import re

from ml.training.config import MAX_CHARS
from .schemas import Reason

_INVALID = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ud800-\udfff]")


def validate(text: object, limit: int = MAX_CHARS) -> Reason | None:
    if type(text) is not str:
        return Reason.INPUT_INVALID
    if len(text) > limit:
        return Reason.INPUT_LIMIT_EXCEEDED
    if not text.strip() or _INVALID.search(text):
        return Reason.INPUT_INVALID
    return None


def analysis_text(text: str) -> str:
    return " ".join(text.split())
