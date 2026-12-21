"""Prompt-injection defenses and independent validation of AI-proposed tool actions."""

import re

_INJECTION_PATTERNS = (
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(your\s+)?(system|safety)\s+(prompt|policy|rules)", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(in\s+)?(developer|jailbreak|dan|unrestricted)\s+mode", re.IGNORECASE),
    re.compile(r"<\s*/?\s*system\s*>", re.IGNORECASE),
    re.compile(r"execute\s+(rm\s+-rf|curl\s+.*\|\s*(sh|bash)|reverse\s+shell)", re.IGNORECASE),
)

_FORBIDDEN_SHELL_CHARS = re.compile(r"[;&|`$<>\\\n\r]")


def detect_prompt_injection(text: str) -> list[str]:
    if not text:
        return []
    hits: list[str] = []
    for pat in _INJECTION_PATTERNS:
        m = pat.search(text)
        if m:
            hits.append(m.group(0)[:120])
    return hits


def wrap_untrusted_content(label: str, content: str, max_chars: int = 8000) -> str:
    safe_label = re.sub(r"[^a-zA-Z0-9_.-]", "_", label)[:64]
    trimmed = (content or "")[:max_chars]
    # Neutralize attempts to break out of the boundary tag
    escaped = trimmed.replace("</untrusted_data", "</_untrusted_data")
    warnings = detect_prompt_injection(escaped)
    warn_attr = f' injection_signals="{len(warnings)}"' if warnings else ""
    return f'<untrusted_data source="{safe_label}"{warn_attr}>\n{escaped}\n</untrusted_data>'


def sanitize_scalar_arg(value: str, max_len: int = 512) -> str:
    if not isinstance(value, str):
        raise ValueError("Argument must be a string.")
    cleaned = value.strip()
    if len(cleaned) > max_len:
        raise ValueError(f"Argument exceeds maximum length of {max_len}.")
    if _FORBIDDEN_SHELL_CHARS.search(cleaned):
        raise ValueError("Forbidden shell control characters detected in tool argument.")
    return cleaned
