from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import quote_plus
from xml.etree import ElementTree as ET

import requests
from bs4 import BeautifulSoup

from crisis_dispatch_system.geodata import distance_km, geocode_location, open_meteo_current_weather
from crisis_dispatch_system.news_search import search_google_news
from crisis_dispatch_system.models import DisasterScenario, IncidentSignal, LiveIncidentBundle, SourceStatus
from crisis_dispatch_system.tools.web_keyword_scanner import WebKeywordScannerTool


REQUEST_HEADERS = {
    "User-Agent": "crisis-dispatch-system/1.0 (+local-demo)",
    "Accept": "application/xml,application/rss+xml,application/json,text/html,*/*",
}


def _stable_int(value: str) -> int:
    digest = hashlib.sha1(value.encode("utf-8")).hexdigest()
    return int(digest[:12], 16)


def _severity_rank(severity: str) -> int:
    lowered = severity.lower()
    if lowered in {"critical", "high", "red"}:
        return 3
    if lowered in {"moderate", "medium", "orange", "amber"}:
        return 2
    return 1


def _disaster_keywords(disaster_type: str) -> list[str]:
    lowered = disaster_type.lower()
    if lowered in {"any disaster", "any", "all", "mixed", "broad", "global", "crisis"}:
        return [
            "disaster",
            "crisis",
            "emergency",
            "evacuation",
            "warning",
            "alert",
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
            "road accident",
            "train accident",
            "bridge collapse",
            "rescue",
        ]
    if lowered == "flood":
        return ["flood", "inundation", "rain", "storm", "cyclone", "landslide", "flash flood"]
    if lowered == "wildfire":
        return ["wildfire", "forest fire", "wild fire", "bushfire", "fire", "smoke", "evacuation"]
    if lowered == "earthquake":
        return ["earthquake", "tremor", "aftershock", "seismic"]
    if lowered == "cyclone":
        return ["cyclone", "typhoon", "hurricane", "storm", "wind damage"]
    if lowered == "landslide":
        return ["landslide", "mudslide", "rockslide", "slope failure"]
    return ["disaster", "alert", "warning", "evacuation", "fire", "flood", "storm", "earthquake", "tsunami", "avalanche", "rescue", "collapse", "accident"]


def _news_query(region: str, disaster_type: str, search_terms: str = "") -> str:
    scope = _normalize_scope(region)
    keywords = _disaster_keywords(disaster_type)
    extra_terms = search_terms.strip()
    if extra_terms:
        keywords = [extra_terms] + keywords
    if scope == "Global":
        return f"({' OR '.join(keywords[:7])}) crisis alert"
    return f"{scope} {' OR '.join(keywords[:6])} crisis alert"


def _primary_google_queries(region: str, disaster_type: str, search_terms: str = "") -> list[str]:
    scope = _normalize_scope(region)
    base_keywords = _disaster_keywords(disaster_type)
    top_keyword = search_terms.strip() or (base_keywords[0] if base_keywords else "crisis")
    broad_label = "crisis" if disaster_type.lower() in {"any disaster", "any", "all", "mixed", "broad", "global", "crisis"} else disaster_type

    if scope == "Global":
        queries = [
            f"{top_keyword} crisis",
            f"{broad_label} emergency alert",
            _news_query(scope, disaster_type, search_terms),
        ]
    else:
        queries = [
            f"crisis in {scope}",
            f"{broad_label} in {scope}",
            f"{top_keyword} in {scope}",
            _news_query(scope, disaster_type, search_terms),
        ]
    seen: set[str] = set()
    deduped: list[str] = []
    for query in queries:
        cleaned = re.sub(r"\s+", " ", query).strip()
        if cleaned and cleaned.lower() not in seen:
            seen.add(cleaned.lower())
            deduped.append(cleaned)
    return deduped


def _normalize_scope(region: str) -> str:
    cleaned = region.strip()
    if not cleaned:
        return "Global"
    if cleaned.lower() in {"global", "world", "worldwide", "all", "any"}:
        return "Global"
    return cleaned


def _country_keywords(country: str) -> list[str]:
    """Map country names to keywords for incident filtering."""
    normalized = _normalize_scope(country).lower()
    
    keywords_map = {
        "india": ["india", "indian", "maharashtra", "karnataka", "tamil nadu", "uttarakhand", "himachal", "bihar", "odisha", "rajasthan", "uttar pradesh", "delhi", "mumbai", "bangalore", "delhi", "hyderabad", "delhi", "kolkata", "dehradun", "uttarkashi"],
        "usa": ["united states", "usa", "us", "america", "american", "california", "texas", "florida", "new york", "chicago", "los angeles", "washington"],
        "united states": ["united states", "usa", "us", "america", "american", "california", "texas", "florida", "new york", "chicago", "los angeles", "washington"],
        "uk": ["united kingdom", "uk", "britain", "british", "england", "scotland", "wales", "london", "manchester", "birmingham"],
        "united kingdom": ["united kingdom", "uk", "britain", "british", "england", "scotland", "wales", "london", "manchester", "birmingham"],
        "europe": ["europe", "european", "france", "germany", "spain", "italy", "poland", "netherlands", "belgium"],
        "australia": ["australia", "australian", "sydney", "melbourne", "brisbane", "perth"],
        "canada": ["canada", "canadian", "ontario", "quebec", "toronto", "vancouver", "alberta", "montreal", "ottawa"],
        "brazil": ["brazil", "brazilian", "sao paulo", "rio de janeiro", "brasilia", "bahia", "amazonas", "porto alegre"],
        "south africa": ["south africa", "south african", "johannesburg", "cape town", "durban", "pretoria", "gauteng"],
    }
    
    # Return keywords for the matching country, or empty list for Global
    for country_key, country_keywords in keywords_map.items():
        if country_key in normalized or normalized in country_key:
            return country_keywords
    
    # Default: return the country name itself
    return [normalized] if normalized != "global" else []


def _country_aliases(country: str) -> set[str]:
    normalized = _normalize_scope(country).lower()
    alias_map = {
        "india": {"india", "indian"},
        "usa": {"usa", "united states", "united states of america", "us", "american"},
        "united states": {"usa", "united states", "united states of america", "us", "american"},
        "uk": {"uk", "united kingdom", "britain", "great britain", "british"},
        "united kingdom": {"uk", "united kingdom", "britain", "great britain", "british"},
        "australia": {"australia", "australian"},
        "europe": {"europe", "european"},
        "canada": {"canada", "canadian"},
        "brazil": {"brazil", "brazilian", "brasil"},
        "south africa": {"south africa", "south african"},
    }
    return alias_map.get(normalized, {normalized})


def _google_region_code(scope: str) -> str:
    region_code_map = {
        "India": "IN",
        "USA": "US",
        "United States": "US",
        "UK": "GB",
        "United Kingdom": "GB",
        "Australia": "AU",
        "Europe": "GB",
        "Canada": "CA",
        "Brazil": "BR",
        "South Africa": "ZA",
        "Global": "US",
    }
    return region_code_map.get(scope, "US" if scope == "Global" else "IN")


def _location_tokens(value: str) -> set[str]:
    return {token for token in re.findall(r"[a-z0-9]+", value.lower()) if token}


def _incident_matches_scope(incident: IncidentSignal, scope: str) -> bool:
    normalized_scope = _normalize_scope(scope)
    if normalized_scope == "Global":
        return True

    location_text = str(incident.location or "").strip()
    if not location_text:
        return False

    aliases = _country_aliases(normalized_scope)
    keyword_tokens = _location_tokens(" ".join(_country_keywords(normalized_scope)))
    location_tokens = _location_tokens(location_text)

    if location_tokens & keyword_tokens:
        return True

    geocoded_country = ""
    try:
        geocoded = geocode_location(location_text)
        geocoded_country = str(geocoded.get("display_name") or geocoded.get("location") or "").lower()
    except Exception:
        geocoded_country = ""

    if geocoded_country:
        if any(alias in geocoded_country for alias in aliases):
            return True
        geocoded_tokens = _location_tokens(geocoded_country)
        if geocoded_tokens & keyword_tokens:
            return True

    return False


def _infer_incident_type(text: str, fallback: str) -> str:
    lowered = text.lower()
    if "drought" in lowered or lowered.strip() == "dr":
        return "drought"
    if "flood" in lowered or "inundation" in lowered:
        return "flood"
    if "wildfire" in lowered or "forest fire" in lowered or "bushfire" in lowered:
        return "wildfire"
    if "earthquake" in lowered:
        return "earthquake"
    if "cyclone" in lowered or "typhoon" in lowered:
        return "cyclone"
    if "landslide" in lowered:
        return "landslide"
    return fallback


def _base_region_coords(region: str) -> tuple[float | None, float | None]:
    if _normalize_scope(region) == "Global":
        return None, None
    geocoded = geocode_location(region)
    if geocoded.get("found"):
        return float(geocoded["latitude"]), float(geocoded["longitude"])
    return None, None


def _parse_signal_timestamp(value: str) -> datetime:
    try:
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except Exception:
        timestamp = datetime.now(timezone.utc)
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    return timestamp.astimezone(timezone.utc)


def _signal_sort_key(incident: IncidentSignal) -> tuple[int, float, float, int]:
    age_seconds = max((datetime.now(timezone.utc) - _parse_signal_timestamp(incident.timestamp)).total_seconds(), 0.0)
    source_bias = 3 if incident.source in {"google_news", "serper_search"} else 2 if incident.source == "web_keywords" else 1
    return (
        source_bias,
        float(incident.confidence),
        float(_severity_rank(incident.severity)),
        int(-age_seconds),
    )


def _dedupe_signals(signals: list[IncidentSignal]) -> list[IncidentSignal]:
    deduped: dict[str, IncidentSignal] = {}
    for signal in signals:
        signature = "|".join(
            [
                str(signal.location or "").strip().lower(),
                str(signal.incident_type or "").strip().lower(),
                re.sub(r"\W+", " ", str(signal.summary or "").strip().lower())[:120],
            ]
        )
        existing = deduped.get(signature)
        if existing is None or _signal_sort_key(signal) > _signal_sort_key(existing):
            deduped[signature] = signal
    return list(deduped.values())


def _scrape_evidence_summary(url: str) -> str:
    if not url:
        return ""
    try:
        response = requests.get(url, headers=REQUEST_HEADERS, timeout=8)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        meta_description = soup.find("meta", attrs={"name": "description"})
        if meta_description and meta_description.get("content"):
            return re.sub(r"\s+", " ", meta_description["content"]).strip()[:240]
        og_description = soup.find("meta", attrs={"property": "og:description"})
        if og_description and og_description.get("content"):
            return re.sub(r"\s+", " ", og_description["content"]).strip()[:240]
        text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True)).strip()
        return text[:240]
    except Exception:
        return ""


def _cross_reference_primary_results(
    primary_signals: list[IncidentSignal],
    reference_signals: list[IncidentSignal],
) -> list[IncidentSignal]:
    reference_texts = [
        " ".join(
            [
                str(reference.location or "").lower(),
                str(reference.incident_type or "").lower(),
                str(reference.summary or "").lower(),
            ]
        )
        for reference in reference_signals
    ]

    enriched: list[IncidentSignal] = []
    for signal in primary_signals:
        signal_text = " ".join(
            [
                str(signal.location or "").lower(),
                str(signal.incident_type or "").lower(),
                str(signal.summary or "").lower(),
            ]
        )
        cross_referenced = any(
            (
                str(signal.location or "").lower() in reference_text and str(signal.location or "").strip()
            )
            or (
                str(signal.incident_type or "").lower() in reference_text and str(signal.incident_type or "").strip()
            )
            for reference_text in reference_texts
        )
        summary = str(signal.summary or "").strip()
        if not cross_referenced:
            scraped_summary = _scrape_evidence_summary(signal.evidence_url or "")
            if scraped_summary and scraped_summary.lower() not in summary.lower():
                summary = f"{summary} Evidence: {scraped_summary}".strip()

        confidence = min(
            0.99,
            float(signal.confidence) + (0.18 if cross_referenced else 0.04 if summary != str(signal.summary or "").strip() else 0.0),
        )
        enriched.append(
            signal.model_copy(
                update={
                    "summary": summary,
                    "confidence": confidence,
                }
            )
        )
    return enriched


def _build_signal(
    *,
    source: str,
    title: str,
    summary: str,
    incident_type: str,
    location: str,
    severity: str,
    people_affected: int,
    medical_emergency: bool,
    timestamp: datetime,
    latitude: float | None,
    longitude: float | None,
    confidence: float,
    evidence_url: str | None = None,
) -> IncidentSignal:
    return IncidentSignal(
        incident_id=_stable_int(f"{source}:{title}:{location}:{timestamp.isoformat()}"),
        source=source,
        incident_type=incident_type,
        location=location,
        summary=summary,
        severity=severity,
        people_affected=people_affected,
        medical_emergency=medical_emergency,
        timestamp=timestamp.astimezone(timezone.utc).isoformat(),
        latitude=latitude,
        longitude=longitude,
        confidence=confidence,
        evidence_url=evidence_url,
    )


def fetch_ndma_alerts(region: str, disaster_type: str, limit: int = 5, search_terms: str = "") -> tuple[list[IncidentSignal], SourceStatus]:
    scope = _normalize_scope(region)
    try:
        response = requests.get("https://sachet.ndma.gov.in/", headers=REQUEST_HEADERS, timeout=8)
        response.raise_for_status()
    except Exception as exc:
        return [], SourceStatus(source="ndma", status="failed", note=str(exc))

    soup = BeautifulSoup(response.text, "html.parser")
    page_text = " ".join(soup.get_text(" ", strip=True).split())
    if "No Live Forecast Alert Present" in page_text:
        return [], SourceStatus(
            source="ndma",
            status="ok",
            note="No live forecast alert present on NDMA homepage at fetch time.",
        )

    candidate_text = re.sub(r"\s+", " ", page_text)
    keywords = _disaster_keywords(disaster_type)
    matched = []
    for keyword in keywords:
        if keyword.lower() in candidate_text.lower():
            matched.append(keyword)

    if not matched:
        return [], SourceStatus(
            source="ndma",
            status="ok",
            note="NDMA page reachable but no alert text matched the selected scenario.",
        )

    latitude, longitude = _base_region_coords(scope)
    signals = [
        _build_signal(
            source="ndma",
            title=f"NDMA alert: {scope}",
            summary=f"NDMA CAP page mentions {' / '.join(matched)} for the current fetch window.",
            incident_type=_infer_incident_type(" ".join(matched), disaster_type),
            location=scope,
            severity="high",
            people_affected=0,
            medical_emergency=False,
            timestamp=datetime.now(timezone.utc),
            latitude=latitude,
            longitude=longitude,
            confidence=0.9,
            evidence_url="https://sachet.ndma.gov.in/",
        )
    ]

    return signals[:limit], SourceStatus(source="ndma", status="ok", count=len(signals), note="Alert text matched on NDMA homepage.")


def fetch_gdacs_alerts(region: str, disaster_type: str, limit: int = 5, search_terms: str = "") -> tuple[list[IncidentSignal], SourceStatus]:
    scope = _normalize_scope(region)
    try:
        response = requests.get("https://www.gdacs.org/xml/rss.xml", headers=REQUEST_HEADERS, timeout=8)
        response.raise_for_status()
    except Exception as exc:
        return [], SourceStatus(source="gdacs", status="failed", note=str(exc))

    try:
        root = ET.fromstring(response.text)
    except Exception as exc:
        return [], SourceStatus(source="gdacs", status="failed", note=f"Could not parse RSS: {exc}")

    ns = {
        "geo": "http://www.w3.org/2003/01/geo/wgs84_pos#",
        "gdacs": "http://www.gdacs.org",
    }
    region_lat, region_lon = _base_region_coords(scope)
    keywords = _disaster_keywords(disaster_type)
    signals: list[tuple[float, IncidentSignal]] = []

    for item in root.findall("./channel/item"):
        title = item.findtext("title") or "GDACS alert"
        description = item.findtext("description") or ""
        link = item.findtext("link") or ""
        eventtype = item.findtext("gdacs:eventtype", namespaces=ns) or ""
        alertlevel = item.findtext("gdacs:alertlevel", namespaces=ns) or "Green"
        country = item.findtext("gdacs:country", namespaces=ns) or scope
        lat_text = item.findtext("geo:Point/geo:lat", namespaces=ns)
        lon_text = item.findtext("geo:Point/geo:long", namespaces=ns)
        lat = float(lat_text) if lat_text else None
        lon = float(lon_text) if lon_text else None
        pub_date = item.findtext("pubDate") or item.findtext("gdacs:datemodified", namespaces=ns) or ""
        timestamp = parsedate_to_datetime(pub_date) if pub_date else datetime.now(timezone.utc)
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)

        combined_text = f"{title} {description} {eventtype} {country}"
        if disaster_type.lower() != "mixed" and not any(keyword in combined_text.lower() for keyword in keywords):
            # Keep a small number of non-matching live disasters as situational awareness.
            pass

        if alertlevel.lower() in {"red", "orange"}:
            severity = "high" if alertlevel.lower() == "red" else "medium"
            confidence = 0.95 if alertlevel.lower() == "red" else 0.8
        else:
            severity = "low"
            confidence = 0.6

        people_match = re.search(r"(\d[\d,\.]*)\s*(?:thousand|million|people)?", description.lower())
        people_affected = 0
        if people_match:
            raw = people_match.group(1).replace(",", "")
            try:
                people_affected = int(float(raw))
            except ValueError:
                people_affected = 0

        signal = _build_signal(
            source="gdacs",
            title=title,
            summary=description or title,
            incident_type=_infer_incident_type(combined_text, eventtype.lower() or disaster_type.lower()),
            location=country,
            severity=severity,
            people_affected=people_affected,
            medical_emergency="evac" in combined_text.lower() or severity == "high",
            timestamp=timestamp,
            latitude=lat if lat is not None else region_lat,
            longitude=lon if lon is not None else region_lon,
            confidence=confidence,
            evidence_url=link or "https://www.gdacs.org/xml/rss.xml",
        )

        if region_lat is not None and region_lon is not None and lat is not None and lon is not None:
            distance = distance_km((region_lat, region_lon), (lat, lon))
        else:
            distance = 0.0

        signals.append((distance, signal))

    signals.sort(key=lambda entry: (entry[1].confidence, -_severity_rank(entry[1].severity), -entry[0]), reverse=True)
    picked = [signal for _, signal in signals[:limit]]
    return picked, SourceStatus(source="gdacs", status="ok", count=len(picked), note=f"Fetched {len(signals)} GDACS alerts.")


def fetch_gdelt_articles(region: str, disaster_type: str, limit: int = 5, search_terms: str = "") -> tuple[list[IncidentSignal], SourceStatus]:
    scope = _normalize_scope(region)
    query_parts = []
    if scope != "Global":
        query_parts.append(scope)
    if search_terms.strip():
        query_parts.append(search_terms.strip())
    if disaster_type.lower() == "flood":
        query_parts.append("(flood OR inundation OR storm OR landslide)")
    elif disaster_type.lower() == "wildfire":
        query_parts.append('(wildfire OR "forest fire" OR bushfire OR fire)')
    elif disaster_type.lower() in {"any disaster", "any", "all", "mixed", "broad", "global", "crisis"}:
        query_parts.append("(disaster OR crisis OR emergency OR evacuation OR warning OR flood OR fire OR earthquake OR cyclone OR landslide OR storm OR explosion OR collapse OR accident OR stampede)")
    else:
        query_parts.append("(disaster OR evacuation OR warning OR flood OR fire)")

    query = quote_plus(" ".join(query_parts))
    url = f"https://api.gdeltproject.org/api/v2/doc/doc?query={query}&mode=ArtList&format=json&maxrecords={max(3, limit * 3)}&sort=HybridRel"

    try:
        response = requests.get(url, headers=REQUEST_HEADERS, timeout=8)
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:
        return [], SourceStatus(source="gdelt", status="failed", note=str(exc))

    region_lat, region_lon = _base_region_coords(scope)
    articles = payload.get("articles", []) or []
    signals: list[IncidentSignal] = []

    for article in articles[: limit * 3]:
        title = article.get("title") or "GDELT article"
        url_article = article.get("url") or article.get("sourceurl") or ""
        timestamp_raw = article.get("seendate") or ""
        try:
            timestamp = datetime.strptime(timestamp_raw, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        except Exception:
            timestamp = datetime.now(timezone.utc)

        # Extract location from article URL, title, and domain
        article_location = scope
        try:
            if url_article:
                url_domain = url_article.split('/')[2] if '//' in url_article else ""
                if any(country_indicator in url_domain.lower() for country_indicator in ['.in', 'india', 'bharatiya']):
                    article_location = scope if scope and scope != "Global" else "India"
        except Exception:
            pass

        signals.append(
            _build_signal(
                source="gdelt",
                title=title,
                summary=title,
                incident_type=_infer_incident_type(title, disaster_type.lower()),
                location=article_location,
                severity="medium",
                people_affected=0,
                medical_emergency=False,
                timestamp=timestamp,
                latitude=region_lat,
                longitude=region_lon,
                confidence=0.55,
                evidence_url=url_article,
            )
        )

    return signals[:limit], SourceStatus(source="gdelt", status="ok", count=len(signals[:limit]), note=f"Pulled {len(articles)} recent news results for {scope}.")


def fetch_google_news_alerts(region: str, disaster_type: str, limit: int = 5, search_terms: str = "") -> tuple[list[IncidentSignal], SourceStatus]:
    scope = _normalize_scope(region)
    region_code = _google_region_code(scope)

    collected: list[IncidentSignal] = []
    attempted_queries: list[str] = []
    for query in _primary_google_queries(scope, disaster_type, search_terms):
        attempted_queries.append(query)
        try:
            incidents, _meta = search_google_news(query=query, limit=limit, region=region_code)
        except Exception:
            continue
        collected.extend(incidents)

    incidents = _dedupe_signals(collected)
    incidents.sort(key=_signal_sort_key, reverse=True)
    incidents = incidents[: max(limit, min(len(incidents), limit * 2))]
    if not incidents:
        return [], SourceStatus(source="google_news", status="failed", note=f"No Google News crisis matches found for queries: {', '.join(attempted_queries[:3])}")

    return incidents[:limit], SourceStatus(
        source="google_news",
        status="ok",
        count=len(incidents[:limit]),
        note=f"Fetched {len(incidents[:limit])} Google-first crisis results for {scope}.",
    )


def fetch_serper_alerts(region: str, disaster_type: str, limit: int = 5, search_terms: str = "") -> tuple[list[IncidentSignal], SourceStatus]:
    scope = _normalize_scope(region)
    api_key = os.getenv("SERPER_API_KEY", "").strip()
    if not api_key:
        return [], SourceStatus(source="serper_search", status="skipped", note="SERPER_API_KEY is not configured.")

    headers = {"X-API-KEY": api_key, "Content-Type": "application/json"}
    region_lat, region_lon = _base_region_coords(scope)
    signals: list[IncidentSignal] = []
    attempted_queries: list[str] = []
    for query in _primary_google_queries(scope, disaster_type, search_terms)[:3]:
        attempted_queries.append(query)
        try:
            response = requests.post(
                "https://google.serper.dev/search",
                headers=headers,
                json={"q": query, "num": max(5, limit)},
                timeout=10,
            )
            response.raise_for_status()
            payload = response.json()
        except Exception:
            continue

        for result in payload.get("organic", [])[:limit]:
            title = str(result.get("title") or "Serper result")
            snippet = str(result.get("snippet") or title)
            link = str(result.get("link") or "")
            date_hint = str(result.get("date") or "")
            timestamp = datetime.now(timezone.utc)
            if date_hint:
                try:
                    timestamp = parsedate_to_datetime(date_hint)
                except Exception:
                    timestamp = datetime.now(timezone.utc)
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            location = scope
            try:
                geocoded = geocode_location(f"{title} {snippet}")
                if geocoded.get("found"):
                    location = str(geocoded.get("location") or scope)
            except Exception:
                location = scope
            signals.append(
                _build_signal(
                    source="serper_search",
                    title=title,
                    summary=snippet,
                    incident_type=_infer_incident_type(f"{title} {snippet}", disaster_type.lower()),
                    location=location,
                    severity="medium" if "alert" in snippet.lower() or "warning" in snippet.lower() else "low",
                    people_affected=0,
                    medical_emergency=any(token in snippet.lower() for token in ["rescue", "injur", "hospital", "evacuat"]),
                    timestamp=timestamp,
                    latitude=region_lat,
                    longitude=region_lon,
                    confidence=0.78,
                    evidence_url=link,
                )
            )

    signals = _dedupe_signals(signals)
    signals.sort(key=_signal_sort_key, reverse=True)
    return signals[:limit], SourceStatus(
        source="serper_search",
        status="ok" if signals else "failed",
        count=len(signals[:limit]),
        note=f"Fetched {len(signals[:limit])} Serper Google results for {scope}." if signals else f"No Serper matches found for queries: {', '.join(attempted_queries[:3])}",
    )


def fetch_reliefweb_reports(region: str, disaster_type: str, limit: int = 5, search_terms: str = "") -> tuple[list[IncidentSignal], SourceStatus]:
    scope = _normalize_scope(region)
    appname = os.getenv("RELIEFWEB_APPNAME")
    if not appname:
        return [], SourceStatus(source="reliefweb", status="skipped", note="RELIEFWEB_APPNAME is not configured.")

    url = "https://api.reliefweb.int/v2/reports"
    params = {
        "appname": appname,
        "limit": limit,
        "sort[]": "date:desc",
        "fields[include][]": ["title", "body", "date", "source", "country", "disaster", "url"],
        "query[value]": f"{scope} {disaster_type}" if scope != "Global" else disaster_type,
    }

    try:
        response = requests.get(url, params=params, headers=REQUEST_HEADERS, timeout=8)
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:
        return [], SourceStatus(source="reliefweb", status="failed", note=str(exc))

    region_lat, region_lon = _base_region_coords(scope)
    items = payload.get("data", []) or []
    signals: list[IncidentSignal] = []
    for item in items:
        fields = item.get("fields", {}) if isinstance(item, dict) else {}
        title = fields.get("title") or "ReliefWeb report"
        body = fields.get("body", "")
        timestamp_raw = fields.get("date", {}).get("created") if isinstance(fields.get("date"), dict) else None
        try:
            timestamp = datetime.fromisoformat(timestamp_raw.replace("Z", "+00:00")) if timestamp_raw else datetime.now(timezone.utc)
        except Exception:
            timestamp = datetime.now(timezone.utc)

        signals.append(
            _build_signal(
                source="reliefweb",
            title=title,
            summary=body or title,
            incident_type=_infer_incident_type(f"{title} {body}", disaster_type.lower()),
            location=scope,
            severity="medium",
            people_affected=0,
            medical_emergency=False,
            timestamp=timestamp,
            latitude=region_lat,
            longitude=region_lon,
            confidence=0.6,
            evidence_url=fields.get("url"),
        )
        )

    return signals[:limit], SourceStatus(source="reliefweb", status="ok", count=len(signals[:limit]), note=f"Fetched {len(items)} reports.")


def fetch_imd_alerts(region: str, disaster_type: str, limit: int = 5, search_terms: str = "") -> tuple[list[IncidentSignal], SourceStatus]:
    scope = _normalize_scope(region)
    api_key = os.getenv("IMD_API_KEY")
    station_id = os.getenv("IMD_STATION_ID")
    if not api_key or not station_id:
        return [], SourceStatus(source="imd", status="skipped", note="IMD_API_KEY or IMD_STATION_ID is not configured.")

    url = f"https://api.imd.gov.in/api/v1/current_wx?id={station_id}"
    headers = dict(REQUEST_HEADERS)
    headers["Authorization"] = f"Bearer {api_key}"

    try:
        response = requests.get(url, headers=headers, timeout=8)
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:
        return [], SourceStatus(source="imd", status="failed", note=str(exc))

    region_lat, region_lon = _base_region_coords(scope)
    if isinstance(payload, list):
        payload = payload[0] if payload else {}

    temperature = float(payload.get("Temperature", 0) or payload.get("CURR_TEMP", 0) or 0)
    rainfall = float(payload.get("Last 24 hrs Rainfall", 0) or payload.get("Past_24_hrs_Rainfall", 0) or 0)
    weather_code = str(payload.get("Weather Code", payload.get("WEATHER_CODE", "")))
    station_name = payload.get("Station", payload.get("STATION", region))
    severity = "high" if rainfall >= 15 else "medium" if rainfall >= 5 else "low"

    signals = [
        _build_signal(
            source="imd",
            title=f"IMD weather signal: {station_name}",
            summary=f"IMD current weather shows temperature {temperature}C, rainfall {rainfall}mm, weather code {weather_code}.",
            incident_type=_infer_incident_type(f"{station_name} {weather_code}", disaster_type.lower()),
            location=station_name,
            severity=severity,
            people_affected=0,
            medical_emergency=False,
            timestamp=datetime.now(timezone.utc),
            latitude=region_lat,
            longitude=region_lon,
            confidence=0.85,
            evidence_url=url,
        )
    ]
    return signals[:limit], SourceStatus(source="imd", status="ok", count=len(signals), note="Live IMD data fetched with configured credentials.")


def fetch_web_keyword_alerts(region: str, disaster_type: str, limit: int = 5, search_terms: str = "") -> tuple[list[IncidentSignal], SourceStatus]:
    """Fetch incidents by scanning web for crisis-related keywords."""
    scope = _normalize_scope(region)
    
    # Build crisis keywords based on disaster type
    crisis_keywords = _disaster_keywords(disaster_type)
    keywords_str = ",".join(crisis_keywords[:8])  # Use top 8 keywords
    
    if search_terms.strip():
        keywords_str = f"{search_terms},{keywords_str}"
    
    region_lat, region_lon = _base_region_coords(scope)
    signals: list[IncidentSignal] = []
    
    try:
        scanner = WebKeywordScannerTool()
        results_json = scanner._run(crisis_keywords=keywords_str, location=scope, limit=limit * 2)
        
        # Parse results
        try:
            results = eval(results_json)
        except Exception:
            return [], SourceStatus(source="web_keywords", status="failed", note=f"Could not parse web results: {results_json[:100]}")
        
        web_results = results.get("results", [])
        
        for result in web_results[:limit]:
            title = result.get("title", "Web scan result")
            url = result.get("url", "")
            keyword = result.get("keyword", "")
            
            signal = _build_signal(
                source="web_keywords",
                title=title,
                summary=result.get("snippet", title),
                incident_type=_infer_incident_type(f"{title} {keyword}", disaster_type.lower()),
                location=scope,
                severity="medium",
                people_affected=0,
                medical_emergency=False,
                timestamp=datetime.now(timezone.utc),
                latitude=region_lat,
                longitude=region_lon,
                confidence=0.65,
                evidence_url=url,
            )
            signals.append(signal)
            
    except Exception as exc:
        return [], SourceStatus(source="web_keywords", status="failed", note=f"Web keyword scan failed: {str(exc)[:100]}")
    
    return signals[:limit], SourceStatus(source="web_keywords", status="ok", count=len(signals[:limit]), note=f"Scanned web for {scope} crisis keywords.")


def collect_live_incidents(scenario: DisasterScenario) -> LiveIncidentBundle:
    scope = _normalize_scope(scenario.region)
    incidents: list[IncidentSignal] = []
    statuses: list[SourceStatus] = []
    notes: list[str] = []

    primary_signals: list[IncidentSignal] = []
    reference_signals: list[IncidentSignal] = []

    for fetcher in (
        fetch_google_news_alerts,
        fetch_serper_alerts,
        fetch_web_keyword_alerts,
    ):
        fetched, status = fetcher(scope, scenario.disaster_type, scenario.report_count, scenario.search_terms)
        statuses.append(status)
        if fetched:
            primary_signals.extend(fetched)

    for fetcher in (
        fetch_ndma_alerts,
        fetch_gdacs_alerts,
        fetch_gdelt_articles,
        fetch_reliefweb_reports,
        fetch_imd_alerts,
    ):
        fetched, status = fetcher(scope, scenario.disaster_type, scenario.report_count, scenario.search_terms)
        statuses.append(status)
        if fetched:
            reference_signals.extend(fetched)

    primary_signals = _dedupe_signals(primary_signals)
    reference_signals = _dedupe_signals(reference_signals)
    incidents = _cross_reference_primary_results(primary_signals, reference_signals)

    if not incidents and reference_signals:
        incidents = reference_signals
        notes.append("Google-first discovery returned no direct matches, so secondary reference feeds are shown.")
    elif primary_signals and reference_signals:
        notes.append("Google-first discovery was cross-referenced against GDACS, GDELT, NDMA, and other public feeds.")

    # ✅ CRITICAL FIX: Post-filter incidents to match the selected region
    if scope and scope != "Global":
        filtered_incidents = [
            incident for incident in incidents
            if _incident_matches_scope(incident, scope)
        ]
        incidents = filtered_incidents
        if not filtered_incidents:
            notes.append(f"No incidents found specifically in {scope}.")

    incidents = _dedupe_signals(incidents)
    incidents.sort(
        key=_signal_sort_key,
        reverse=True,
    )

    if not incidents:
        notes.append("No live incidents matched the current scenario; showing environmental context only.")

    return LiveIncidentBundle(
        region=scope,
        disaster_type=scenario.disaster_type,
        fetched_at=datetime.now(timezone.utc).isoformat(),
        incidents=incidents[: max(1, scenario.report_count * 2)],
        source_status=statuses,
        notes=notes,
    )


def fetch_weather_snapshot(region: str, disaster_type: str) -> dict[str, Any]:
    scope = _normalize_scope(region)
    if scope == "Global":
        return {
            "found": False,
            "location": scope,
            "error": "Global discovery mode is active. Select a crisis location to fetch weather.",
        }

    location_data = geocode_location(scope)
    if not location_data.get("found"):
        return {
            "found": False,
            "location": scope,
            "error": "Location not found",
        }

    weather = open_meteo_current_weather(location_data["latitude"], location_data["longitude"])
    weather["risk"] = weather.get("risk", "Low")
    return {
        "found": True,
        "location": location_data["location"],
        "display_name": location_data["display_name"],
        "latitude": location_data["latitude"],
        "longitude": location_data["longitude"],
        "weather": weather,
    }
