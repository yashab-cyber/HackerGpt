"""Real CISA Known Exploited Vulnerabilities (KEV) catalog sync client."""

from typing import Any

import httpx

from app.core.config import get_settings


class CISAKEVClient:
    def __init__(self, url: str = "") -> None:
        self.url = url or get_settings().CISA_KEV_URL

    async def fetch_catalog(self, limit: int = 200) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                r = await client.get(self.url, headers={"User-Agent": "HackerGPT-KEV-Sync/1.0"})
            if r.status_code != 200:
                return {"ok": False, "error": f"CISA KEV returned HTTP {r.status_code}", "items": []}
            data = r.json()
            vulns = data.get("vulnerabilities", [])
            items = []
            for v in vulns[:limit]:
                items.append(
                    {
                        "cve_id": v.get("cveID", ""),
                        "title": v.get("vulnerabilityName", ""),
                        "vendor": v.get("vendorProject", ""),
                        "product": v.get("product", ""),
                        "description": v.get("shortDescription", ""),
                        "date_added": v.get("dateAdded", ""),
                        "required_action": v.get("requiredAction", ""),
                    }
                )
            return {
                "ok": True,
                "catalog_version": data.get("catalogVersion", ""),
                "total_in_feed": len(vulns),
                "items": items,
            }
        except Exception as exc:
            return {"ok": False, "error": f"CISA KEV sync failed: {exc}", "items": []}
