"""Real NVD CVE API 2.0 client with graceful degradation when rate-limited or offline."""

from typing import Any

import httpx

from app.core.config import get_settings


class NVDClient:
    def __init__(self, api_key: str = "") -> None:
        settings = get_settings()
        self.base_url = settings.NVD_API_BASE_URL
        self.api_key = api_key or settings.NVD_API_KEY

    async def lookup_cve(self, cve_id: str) -> dict[str, Any]:
        cid = cve_id.strip().upper()
        headers = {"User-Agent": "HackerGPT-VulnIntel/1.0"}
        if self.api_key:
            headers["apiKey"] = self.api_key
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                r = await client.get(self.base_url, params={"cveId": cid}, headers=headers)
            if r.status_code != 200:
                return {"ok": False, "error": f"NVD API returned HTTP {r.status_code}", "cve_id": cid}
            data = r.json()
            vulns = data.get("vulnerabilities", [])
            if not vulns:
                return {"ok": False, "error": "CVE not found in NVD.", "cve_id": cid}
            cve = vulns[0].get("cve", {})
            return {"ok": True, "item": self._normalize_cve(cve)}
        except Exception as exc:
            return {"ok": False, "error": f"NVD lookup unavailable: {exc}", "cve_id": cid}

    async def search_by_keyword(self, keyword: str, limit: int = 5) -> dict[str, Any]:
        headers = {"User-Agent": "HackerGPT-VulnIntel/1.0"}
        if self.api_key:
            headers["apiKey"] = self.api_key
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                r = await client.get(
                    self.base_url,
                    params={"keywordSearch": keyword[:120], "resultsPerPage": max(1, min(limit, 10))},
                    headers=headers,
                )
            if r.status_code != 200:
                return {"ok": False, "error": f"NVD API returned HTTP {r.status_code}", "items": []}
            data = r.json()
            items = [self._normalize_cve(v.get("cve", {})) for v in data.get("vulnerabilities", [])]
            return {"ok": True, "items": items}
        except Exception as exc:
            return {"ok": False, "error": f"NVD search unavailable: {exc}", "items": []}

    @staticmethod
    def _normalize_cve(cve: dict[str, Any]) -> dict[str, Any]:
        descs = cve.get("descriptions", [])
        desc_en = next((d["value"] for d in descs if d.get("lang") == "en"), "")
        metrics = cve.get("metrics", {})
        cvss_score = None
        cvss_vector = ""
        severity = "informational"
        for key in ("cvssMetricV31", "cvssMetricV30", "cvssMetricV2"):
            arr = metrics.get(key) or []
            if arr:
                cd = arr[0].get("cvssData", {})
                cvss_score = cd.get("baseScore")
                cvss_vector = cd.get("vectorString", "")
                severity = str(arr[0].get("baseSeverity") or cd.get("baseSeverity") or "medium").lower()
                break
        cwes = []
        for w in cve.get("weaknesses", []):
            for d in w.get("description", []):
                val = d.get("value", "")
                if val.startswith("CWE-"):
                    cwes.append(val)
        refs = [ref.get("url", "") for ref in (cve.get("references") or [])[:8] if ref.get("url")]
        return {
            "cve_id": cve.get("id", ""),
            "description": desc_en,
            "cvss_score": cvss_score,
            "cvss_vector": cvss_vector,
            "severity": severity,
            "cwe_ids": list(dict.fromkeys(cwes)),
            "references": refs,
            "published": cve.get("published"),
        }
