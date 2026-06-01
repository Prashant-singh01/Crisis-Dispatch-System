from __future__ import annotations

import json
import hashlib
import html
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Type, Any
from urllib.parse import quote_plus
from xml.etree import ElementTree as ET

import requests
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from crisis_dispatch_system.geodata import KNOWN_LOCATIONS
from crisis_dispatch_system.models import IncidentSignal


REQUEST_HEADERS = {
    "User-Agent": "crisis-dispatch-system/1.0 (+local-demo)",
    "Accept": "application/rss+xml,application/xml,text/html,*/*",
}

DISASTER_TERMS = [
    "flood",
    "flash flood",
    "wildfire",
    "forest fire",
    "fire",
    "earthquake",
    "cyclone",
    "storm",
    "tornado",
    "tsunami",
    "avalanche",
    "landslide",
    "mudslide",
    "explosion",
    "collapse",
    "stampede",
    "chemical spill",
    "gas leak",
    "accident",
    "derailment",
    "train accident",
    "bridge collapse",
    "rescue",
    "injury",
    "injured",
    "dead",
    "death",
]

SOFT_TERMS = [
    "disaster",
    "crisis",
    "emergency",
    "warning",
    "alert",
]

PHYSICAL_INDICATORS = [
    "flood",
    "fire",
    "wildfire",
    "earthquake",
    "cyclone",
    "storm",
    "tornado",
    "tsunami",
    "avalanche",
    "landslide",
    "mudslide",
    "explosion",
    "collapse",
    "stampede",
    "chemical spill",
    "gas leak",
    "evacuat",
    "accident",
    "derailment",
    "rescue",
    "injur",
    "death",
]


def _clean_text(value: Any, *, max_length: int = 220) -> str:
    text = str(value or "").strip()
    text = html.unescape(text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\s+", " ", text).strip(" -–—")
    if len(text) > max_length:
        text = text[: max_length - 1].rstrip() + "…"
    return text


def _extract_location(text: str, fallback: str) -> str:
    lowered = text.lower()
    for key, (_, _, display_name) in KNOWN_LOCATIONS.items():
        if key in lowered:
            return display_name

    match = re.search(r"\bin\s+([A-Z][A-Za-z0-9 .,'-]{2,80})", text)
    if match:
        return match.group(1).strip(" ,.-")

    return fallback


def _infer_incident_type(text: str, fallback: str) -> str:
    lowered = text.lower()
    if "drought" in lowered or lowered.strip() == "dr":
        return "drought"
    if "flood" in lowered or "inundation" in lowered or "flash flood" in lowered:
        return "flood"
    if "wildfire" in lowered or "forest fire" in lowered or "bushfire" in lowered:
        return "wildfire"
    if "cyclone" in lowered or "typhoon" in lowered:
        return "cyclone"
    if "landslide" in lowered:
        return "landslide"
    if "earthquake" in lowered:
        return "earthquake"
    if "tsunami" in lowered:
        return "tsunami"
    if "avalanche" in lowered:
        return "avalanche"
    if "explosion" in lowered:
        return "explosion"
    if "collapse" in lowered:
        return "collapse"
    if "stampede" in lowered:
        return "stampede"
    if "chemical spill" in lowered or "hazmat" in lowered or "gas leak" in lowered:
        return "hazmat"
    if "accident" in lowered or "derailment" in lowered or "train accident" in lowered:
        return "accident"
    return fallback


def _severity_from_text(text: str) -> str:
    lowered = text.lower()
    if any(token in lowered for token in ["red alert", "evacuat", "major", "critical", "severe", "deadly"]):
        return "high"
    if any(token in lowered for token in ["warning", "alert", "watch", "orange", "amber"]):
        return "medium"
    return "low"


def _is_disaster_related(text: str) -> bool:
    lowered = text.lower()
    if any(term in lowered for term in DISASTER_TERMS):
        return True
    if any(term in lowered for term in SOFT_TERMS):
        return any(marker in lowered for marker in PHYSICAL_INDICATORS)
    return False


def search_google_news(query: str, limit: int = 5, region: str = "IN") -> tuple[list[IncidentSignal], dict[str, Any]]:
    rss_url = f"https://news.google.com/rss/search?q={quote_plus(query)}&hl=en-IN&gl={region}&ceid={region}:en"
    response = requests.get(rss_url, headers=REQUEST_HEADERS, timeout=8)
    response.raise_for_status()
    root = ET.fromstring(response.text)

    incidents: list[IncidentSignal] = []
    items = root.findall("./channel/item")
    for item in items[:limit]:
        title = _clean_text(item.findtext("title") or "Google News result", max_length=160)
        description = _clean_text(item.findtext("description") or "", max_length=260)
        link = item.findtext("link") or rss_url
        pub_date = item.findtext("pubDate") or ""
        try:
            timestamp = parsedate_to_datetime(pub_date) if pub_date else datetime.now(timezone.utc)
        except Exception:
            timestamp = datetime.now(timezone.utc)
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)

        text = f"{title} {description}"
        if not _is_disaster_related(text):
            continue
        location = _extract_location(text, "Global")
        lowered_location = location.lower()
        if location == query or "(" in location or ")" in location or " or " in lowered_location:
            location = "Global"
        latitude = None
        longitude = None
        confidence = 0.68
        if location != query:
            confidence = 0.74
        summary = _clean_text(description or title)
        incidents.append(
            IncidentSignal(
                incident_id=int(
                    hashlib.sha1(
                        f"google-news:{title}:{location}:{timestamp.isoformat()}".encode("utf-8")
                    ).hexdigest()[:12],
                    16,
                ),
                source="google_news",
                incident_type=_infer_incident_type(text, "incident"),
                location=location,
                summary=summary,
                severity=_severity_from_text(text),
                people_affected=0,
                medical_emergency=any(token in text.lower() for token in ["injur", "medical", "rescue", "evacuat"]),
                timestamp=timestamp.isoformat(),
                latitude=latitude,
                longitude=longitude,
                confidence=confidence,
                evidence_url=link,
            )
        )

    meta = {
        "query": query,
        "source": "google_news",
        "count": len(incidents),
        "url": rss_url,
    }
    return incidents, meta


class GoogleNewsSearchInput(BaseModel):
    query: str = Field(..., description="Search query for live crisis discovery")
    limit: int = Field(default=5, ge=1, le=10)
    region: str = Field(default="IN", description="Locale hint for Google News RSS")


class GoogleNewsSearchTool(BaseTool):
    name: str = "Google News Search Tool"
    description: str = (
        "Searches public Google News RSS results for live crisis reports and returns"
        " cleaned titles, locations, summaries, and proof links."
    )
    args_schema: Type[BaseModel] = GoogleNewsSearchInput

    def _run(self, query: str, limit: int = 5, region: str = "IN") -> str:
        incidents, meta = search_google_news(query=query, limit=limit, region=region)
        return json.dumps(
            {
                "meta": meta,
                "results": [incident.model_dump() for incident in incidents],
            },
            indent=2,
        )
