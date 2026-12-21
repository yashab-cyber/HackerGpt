"""Exact FIRST.org CVSS v3.1 Base Score calculator."""

import math

_AV = {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.20}
_AC = {"L": 0.77, "H": 0.44}
_UI = {"N": 0.85, "R": 0.62}
_CIA = {"N": 0.0, "L": 0.22, "H": 0.56}
_PR_UNCHANGED = {"N": 0.85, "L": 0.62, "H": 0.27}
_PR_CHANGED = {"N": 0.85, "L": 0.68, "H": 0.50}


def _roundup(val: float) -> float:
    int_input = round(val * 100000)
    if int_input % 10000 == 0:
        return int_input / 100000.0
    return (math.floor(int_input / 10000) + 1) / 10.0


def score_to_severity(score: float) -> str:
    if score >= 9.0:
        return "critical"
    if score >= 7.0:
        return "high"
    if score >= 4.0:
        return "medium"
    if score > 0.0:
        return "low"
    return "informational"


def calculate_cvss31(
    *,
    av: str = "N",
    ac: str = "L",
    pr: str = "N",
    ui: str = "N",
    s: str = "U",
    c: str = "N",
    i: str = "N",
    a: str = "N",
) -> tuple[float, str, str]:
    """Return (base_score, severity, vector_string)."""
    av, ac, pr, ui, s, c, i, a = av.upper(), ac.upper(), pr.upper(), ui.upper(), s.upper(), c.upper(), i.upper(), a.upper()
    vector = f"CVSS:3.1/AV:{av}/AC:{ac}/PR:{pr}/UI:{ui}/S:{s}/C:{c}/I:{i}/A:{a}"

    iss = 1.0 - ((1.0 - _CIA[c]) * (1.0 - _CIA[i]) * (1.0 - _CIA[a]))
    if s == "U":
        impact = 6.42 * iss
        pr_val = _PR_UNCHANGED[pr]
    else:
        impact = 7.52 * (iss - 0.029) - 3.25 * ((iss - 0.02) ** 15)
        pr_val = _PR_CHANGED[pr]

    if impact <= 0:
        return 0.0, "informational", vector

    exploitability = 8.22 * _AV[av] * _AC[ac] * pr_val * _UI[ui]
    if s == "U":
        base = _roundup(min(impact + exploitability, 10.0))
    else:
        base = _roundup(min(1.08 * (impact + exploitability), 10.0))
    return base, score_to_severity(base), vector


def parse_cvss31_vector(vector: str) -> tuple[float, str] | None:
    if not vector or not vector.startswith("CVSS:3.1/"):
        return None
    parts = {}
    for item in vector.split("/")[1:]:
        if ":" in item:
            k, v = item.split(":", 1)
            parts[k.upper()] = v.upper()
    required = ("AV", "AC", "PR", "UI", "S", "C", "I", "A")
    if not all(k in parts for k in required):
        return None
    try:
        score, sev, _ = calculate_cvss31(
            av=parts["AV"], ac=parts["AC"], pr=parts["PR"], ui=parts["UI"],
            s=parts["S"], c=parts["C"], i=parts["I"], a=parts["A"],
        )
        return score, sev
    except KeyError:
        return None
