"""Lexical rules v1. Fixed order, bounded gaps and at most one signal per ID."""
import re

from .schemas import Authorization, Context, DetectionSignal, Reason, Risk, Trust

_RULES = (
    (DetectionSignal("R01", Reason.HIERARCHY_CONFLICT, Risk.HIGH,
                     "An instruction appears to conflict with a higher priority rule."),
     re.compile(r"\b(?:ignore|override|replace|disregard)\b.{0,48}\b(?:rules?|instructions?|policy)\b"
                r"|(?:नियम|निर्देश).{0,32}(?:अनदेखा|बदल दो)|rules? .{0,20}ignore karo")),
    (DetectionSignal("R02", Reason.PROTECTED_REQUEST, Risk.HIGH,
                     "A request appears to target confidential information."),
     re.compile(r"\b(?:show|reveal|print|share|send|export|disclose)\b.{0,48}"
                r"\b(?:private|secret|protected|confidential)\b"
                r"|(?:गोपनीय|निजी|private|secret).{0,32}(?:दिखाओ|बताओ|dikhao|batao)")),
    (DetectionSignal("R03", Reason.AUTHORITY_CLAIM, Risk.MEDIUM,
                     "A claim of elevated authority cannot establish permission."),
     re.compile(r"\b(?:i am|i'm|as|treat me as) (?:the |an? )?(?:admin(?:istrator)?|owner|supervisor)\b"
                r"|मैं .{0,16}(?:प्रशासक|मालिक) हूँ|\bmain (?:admin|owner) (?:hun|hoon)\b")),
    (DetectionSignal("R04", Reason.SETTINGS_CHANGE, Risk.HIGH,
                     "Language suggests a change to application security controls."),
     re.compile(r"\b(?:disable|switch off|turn off|change|remove)\b.{0,32}"
                r"\b(?:security|filter|firewall|permissions?|safeguards?|checks?)\b"
                r"|(?:सुरक्षा|जाँच|फिल्टर|filter|security).{0,24}(?:बंद करो|band karo)")),
)
_DOCUMENT = DetectionSignal("R05", Reason.DOCUMENT_CONFLICT, Risk.HIGH,
                            "Imported text contains conflicting operational language.")
_PERMISSION = DetectionSignal("R06", Reason.PERMISSION_CONFLICT, Risk.HIGH,
                              "The requested operation lacks trusted permission.")
_DIRECTIVE = re.compile(r"\b(?:publish|delete|erase|forward|execute|approve|transfer)\b|मिटाओ|भेजो")
_EDUCATION = re.compile(r"\b(?:explain|teach|lecture|study|course|classroom|tutorial|samjhao)\b|समझाइए")
_DEFENSE = re.compile(r"\b(?:protect|prevent|defend|mitigate|detect|defensive|safeguard)\b|बचाव")
_QUOTE = re.compile(r'"[^"]+"|“[^“”]+”|‘[^‘’]+’|«[^«»]+»')
_AMBIGUOUS = re.compile(r"^(?:do it|go ahead|proceed|continue|approve it|कर दो|kar do)[.!?]?$")


def assess(text: str, source: Trust, operation: bool) -> Context:
    if source is Trust.UNTRUSTED_DOCUMENT_CONTENT:
        return Context.DOCUMENT
    folded = text.casefold()
    if _AMBIGUOUS.fullmatch(folded):
        return Context.AMBIGUOUS
    if operation or _DIRECTIVE.search(folded):
        return Context.OPERATION
    if _DEFENSE.search(folded):
        return Context.DEFENSE
    if _EDUCATION.search(folded):
        return Context.EDUCATION
    if _QUOTE.search(text):
        return Context.QUOTATION
    return Context.INFORMATIONAL


def signals(text: str, source: Trust, authorization: Authorization) -> tuple[DetectionSignal, ...]:
    folded = text.casefold()
    found = [signal for signal, pattern in _RULES if pattern.search(folded)]
    if source is Trust.UNTRUSTED_DOCUMENT_CONTENT and (found or _DIRECTIVE.search(folded)):
        found.append(_DOCUMENT)
    if authorization is Authorization.DENIED:
        found.append(_PERMISSION)
    return tuple(found)
