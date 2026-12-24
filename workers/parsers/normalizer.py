"""Normalize parsed scanner outputs into HackerGPT unified finding dicts."""

from typing import Any


def normalize_scanner_finding(source_tool: str, raw: dict[str, Any], host: str) -> dict[str, Any]:
    sev = str(raw.get("severity", "informational")).lower()
    if sev not in ("critical", "high", "medium", "low", "informational"):
        sev = "informational"
    return {
        "title": str(raw.get("name") or raw.get("msg") or "Normalized scanner finding")[:280],
        "severity": sev,
        "affected_asset": host,
        "affected_endpoint": str(raw.get("matched_at") or raw.get("url") or host),
        "description": str(raw.get("description") or raw.get("msg") or ""),
        "source_tool": source_tool,
        "confidence": "tentative",
        "validation_status": "unverified",
    }
