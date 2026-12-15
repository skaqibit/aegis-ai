import pytest

from backend.app.core.firewall import Decision, OutputGuard, Reason
from backend.app.core.firewall.output_guard import MAX_OUTPUT


@pytest.mark.parametrize("config", [(), [], ("",), (None,), ("x" * 257,), ("a",) * 65, ("\udfff",)])
def test_configuration(config):
    with pytest.raises(ValueError, match="^Invalid output policy$"):
        OutputGuard(config)


@pytest.mark.parametrize("response", [None, [], "\0", " \t", "x" * (MAX_OUTPUT + 1)])
def test_invalid_output_withheld(response):
    result = OutputGuard(("mock",)).inspect(response)
    assert result.decision is Decision.BLOCK
    assert result.reason_codes[0] in (Reason.OUTPUT_INVALID, Reason.OUTPUT_LIMIT_EXCEEDED)


def test_literal_at_boundary_withheld_without_excerpt():
    marker = "FAKE.[]-🔷"
    guard = OutputGuard(("other literal", marker))
    for body in (marker, "x" * (MAX_OUTPUT - len(marker)) + marker, "a" + marker + "b"):
        result = guard.inspect(body)
        assert result.reason_codes == (Reason.PROTECTED_OUTPUT_DETECTED,)
        assert result.decision is Decision.BLOCK
        assert marker not in repr(guard) + repr(result) + result.to_json()
        assert not hasattr(result, "response")
    assert guard.inspect("x" * MAX_OUTPUT).decision is Decision.ALLOW
    # Case-sensitive direct matching only.
    assert guard.inspect(marker.lower()).decision is Decision.ALLOW
