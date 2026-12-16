"""Best-effort masking of secrets before anything is sent to AI B."""

import re

MASK = "[REDACTED]"

# Whole-match secrets: the full match is replaced.
_TOKENS = [
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----",
    r"\bsk-ant-[A-Za-z0-9_\-]{10,}",
    r"\bsk-[A-Za-z0-9_\-]{16,}",
    r"\bgithub_pat_[A-Za-z0-9_]{20,}",
    r"\bgh[pousr]_[A-Za-z0-9]{20,}",
    r"\bAKIA[0-9A-Z]{16}\b",
    r"\bAIza[0-9A-Za-z_\-]{30,}",
    r"\bxox[bpas]-[A-Za-z0-9\-]{10,}",
    r"\beyJ[A-Za-z0-9_\-]+\.eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+",
]
_TOKEN_RE = re.compile("|".join(f"(?:{p})" for p in _TOKENS), re.DOTALL)

# `key = value` / `key: value`: only the value is replaced, the key name stays readable.
_ASSIGN_RE = re.compile(
    r"(?i)(\b[\w-]*(?:password|passwd|secret|token|api[_-]?key|apikey)\b[\"']?\s*[:=]\s*)"
    r"(?![\"']?\[REDACTED\])(\"[^\"\n]*\"|'[^'\n]*'|[^\s,;]+)"
)


def redact(text: str) -> tuple[str, int]:
    """Return `text` with secrets masked, and how many were masked."""
    text, count = _TOKEN_RE.subn(MASK, text)
    text, assigned = _ASSIGN_RE.subn(lambda m: m.group(1) + MASK, text)
    return text, count + assigned
