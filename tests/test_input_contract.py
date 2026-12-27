"""Shared synthetic console vectors, without application startup or inference."""
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.app.schemas import GenerationBody, ScanBody

CASES = json.loads(Path(__file__).with_name("input_cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_console_input(case):
    text = case["unit"] * case["repeat"]
    assert len(text) == case["length"]
    envelopes = [
        (ScanBody, {}, 0),
        *((ScanBody, {"language_hint": hint}, 21) for hint in ("en", "hi", "bn")),
        (GenerationBody, {"consent": False}, 16),
        (GenerationBody, {"consent": True}, 15),
    ]
    for schema, fields, overhead in envelopes:
        wire = json.dumps({"text": text, **fields}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        assert len(wire) == case["scanBytes"] + overhead
        if case["valid"]:
            result = schema.model_validate_json(wire)
            assert result.text == text
            assert result.language_hint == fields.get("language_hint")
            if isinstance(result, GenerationBody):
                assert result.consent is fields["consent"]
        else:
            with pytest.raises(ValidationError):
                schema.model_validate_json(wire)


@pytest.mark.parametrize("schema", [ScanBody, GenerationBody])
@pytest.mark.parametrize("hint", [None, "hinglish"])
def test_ignored_hint_compatibility(schema, hint):
    body = schema(text="नील নীল", language_hint=hint)
    assert body.language_hint is None and body.text == "नील নীল"


@pytest.mark.parametrize("schema", [ScanBody, GenerationBody])
@pytest.mark.parametrize("text", ["\ud800", "x\u0000", "\u009f"])
def test_invalid_input(schema, text):
    with pytest.raises(ValidationError):
        schema(text=text)
