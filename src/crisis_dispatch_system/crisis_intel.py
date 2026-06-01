from __future__ import annotations

import hashlib
import re
from collections import Counter, defaultdict
from typing import Any

from crisis_dispatch_system.geodata import KNOWN_LOCATIONS
from crisis_dispatch_system.models import IncidentSignal


def _severity_rank(severity: str) -> int:
    lowered = severity.lower()
    if lowered in {"critical", "high", "red"}:
        return 3
    if lowered in {"moderate", "medium", "orange", "amber"}:
        return 2
    return 1


def _normalize_location(location: str | None) -> str:
    if not location:
        return "unknown location"
    cleaned = re.sub(r"\s+", " ", str(location)).strip().lower()
    if not cleaned:
        return "unknown location"
    for key, (_, _, display_name) in KNOWN_LOCATIONS.items():
        if key in cleaned:
            return display_name.lower()
    return cleaned


def _best_summary(incidents: list[IncidentSignal]) -> str:
    ranked = sorted(
        incidents,
        key=lambda incident: (
            _severity_rank(incident.severity),
            incident.confidence,
            incident.people_affected,
        ),
        reverse=True,
    )
    for incident in ranked:
        summary = str(incident.summary or "").strip()
        if summary:
            return summary
    return "No incident summary available."


def _best_location(incidents: list[IncidentSignal]) -> tuple[str, float | None, float | None]:
    for incident in incidents:
        if incident.location:
            latitude = incident.latitude
            longitude = incident.longitude
            return incident.location, latitude, longitude
    return "Unknown", None, None


def cluster_crisis_signals(incidents: list[IncidentSignal]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[IncidentSignal]] = defaultdict(list)
    for incident in incidents:
        location_key = _normalize_location(incident.location)
        incident_key = str(incident.incident_type or "incident").strip().lower()
        grouped[(location_key, incident_key)].append(incident)

    clusters: list[dict[str, Any]] = []
    for (location_key, incident_key), members in grouped.items():
        location, latitude, longitude = _best_location(members)
        source_mix = Counter(member.source for member in members)
        evidence_urls = []
        for member in members:
            if member.evidence_url and member.evidence_url not in evidence_urls:
                evidence_urls.append(member.evidence_url)

        source_count = len(source_mix)
        report_count = len(members)
        best = sorted(
            members,
            key=lambda incident: (
                _severity_rank(incident.severity),
                incident.confidence,
                incident.people_affected,
            ),
            reverse=True,
        )[0]
        confidence = min(0.99, round(sum(member.confidence for member in members) / max(1, len(members)) + (0.05 * max(0, source_count - 1)), 2))
        severity = max(members, key=lambda incident: _severity_rank(incident.severity)).severity
        people_affected = max(member.people_affected for member in members)
        medical_emergency = any(member.medical_emergency for member in members)
        latest_timestamp = max(member.timestamp for member in members)

        cluster_id = hashlib.sha1(
            f"{location_key}:{incident_key}:{best.summary}:{latest_timestamp}".encode("utf-8")
        ).hexdigest()[:12]

        clusters.append(
            {
                "cluster_id": cluster_id,
                "location": location,
                "incident_type": best.incident_type,
                "severity": severity,
                "summary": _best_summary(members),
                "latitude": latitude,
                "longitude": longitude,
                "confidence": confidence,
                "people_affected": people_affected,
                "medical_emergency": medical_emergency,
                "source_count": source_count,
                "report_count": report_count,
                "source_mix": dict(source_mix),
                "sources": list(source_mix.keys()),
                "proof_urls": evidence_urls,
                "latest_timestamp": latest_timestamp,
                "raw_incidents": [member.model_dump() for member in members],
            }
        )

    clusters.sort(
        key=lambda cluster: (
            _severity_rank(cluster["severity"]),
            cluster["source_count"],
            cluster["report_count"],
            cluster["confidence"],
        ),
        reverse=True,
    )
    return clusters


def select_primary_crisis(clusters: list[dict[str, Any]], focus_region: str, search_terms: str = "") -> dict[str, Any]:
    if not clusters:
        return {}

    normalized_focus = (focus_region or "").strip().lower()
    normalized_terms = (search_terms or "").strip().lower()
    if not normalized_focus or normalized_focus in {"global", "world", "worldwide", "all", "any"}:
        if normalized_terms:
            for cluster in sorted(clusters, key=lambda cluster: (
                _severity_rank(str(cluster.get("severity", "low"))),
                int(cluster.get("source_count", 0)),
                int(cluster.get("report_count", 0)),
                float(cluster.get("confidence", 0.0)),
            ), reverse=True):
                haystack = " ".join(
                    [
                        str(cluster.get("location", "")),
                        str(cluster.get("summary", "")),
                        " ".join(cluster.get("sources") or []),
                        str(cluster.get("incident_type", "")),
                    ]
                ).lower()
                if any(term.strip() and term.strip() in haystack for term in re.split(r"[,/|;]+", normalized_terms)):
                    return cluster
        return clusters[0]

    def _cluster_sort_key(cluster: dict[str, Any]) -> tuple[int, int, int, float]:
        return (
            _severity_rank(str(cluster.get("severity", "low"))),
            int(cluster.get("source_count", 0)),
            int(cluster.get("report_count", 0)),
            float(cluster.get("confidence", 0.0)),
        )

    exact_matches = []
    india_matches = []
    for cluster in clusters:
        haystack = " ".join(
            [
                str(cluster.get("location", "")),
                str(cluster.get("summary", "")),
                " ".join(cluster.get("sources") or []),
            ]
        ).lower()
        if normalized_focus in haystack:
            exact_matches.append(cluster)
        elif "india" in haystack:
            india_matches.append(cluster)

    if exact_matches:
        return sorted(exact_matches, key=_cluster_sort_key, reverse=True)[0]
    if india_matches and any(marker in normalized_focus for marker in ["india", "delhi", "mumbai", "dehradun", "uttarakhand", "jaipur", "chennai", "kolkata", "hyderabad", "bengaluru", "bangalore"]):
        return sorted(india_matches, key=_cluster_sort_key, reverse=True)[0]
    if normalized_terms:
        term_matches = []
        for cluster in clusters:
            haystack = " ".join(
                [
                    str(cluster.get("location", "")),
                    str(cluster.get("summary", "")),
                    " ".join(cluster.get("sources") or []),
                    str(cluster.get("incident_type", "")),
                ]
            ).lower()
            if any(term.strip() and term.strip() in haystack for term in re.split(r"[,/|;]+", normalized_terms)):
                term_matches.append(cluster)
        if term_matches:
            return sorted(term_matches, key=_cluster_sort_key, reverse=True)[0]
    return clusters[0]


def detect_service_profile(location: str) -> str:
    lowered = (location or "").lower()
    india_markers = [
        "india",
        "delhi",
        "new delhi",
        "mumbai",
        "dehradun",
        "haridwar",
        "rishikesh",
        "mussoorie",
        "jaipur",
        "chennai",
        "kolkata",
        "hyderabad",
        "bengaluru",
        "bangalore",
        "lucknow",
        "patna",
        "bhopal",
        "chandigarh",
        "shimla",
        "srinagar",
    ]
    if any(marker in lowered for marker in india_markers):
        return "India"
    if any(marker in lowered for marker in ["united states", "usa", "canada", "new york", "texas", "california"]):
        return "North America"
    if any(marker in lowered for marker in ["united kingdom", "uk", "london", "england", "scotland"]):
        return "United Kingdom"
    if any(marker in lowered for marker in ["europe", "france", "germany", "italy", "spain", "netherlands"]):
        return "Europe"
    return "Global"


def build_emergency_service_dispatches(
    *,
    location: str,
    incident_type: str,
    severity: str,
    medical_emergency: bool = False,
) -> list[dict[str, Any]]:
    profile = detect_service_profile(location)
    incident_key = (incident_type or "").lower()
    severity_key = (severity or "").lower()
    priority = "Immediate" if medical_emergency or severity_key in {"high", "critical", "red"} else "Urgent" if severity_key in {"medium", "orange", "amber"} else "Monitor"

    if profile == "India":
        directory = [
            {
                "service": "National Emergency",
                "number": "112",
                "purpose": "Unified emergency response for police, fire, health, disaster, women, and children.",
                "notes": "Primary emergency line for India.",
            },
            {
                "service": "Police",
                "number": "100",
                "purpose": "Immediate police response, crowd control, and security.",
                "notes": "Use alongside 112 when public safety is at risk.",
            },
            {
                "service": "Fire Brigade",
                "number": "101",
                "purpose": "Fire suppression, rescue, and hazardous scene support.",
                "notes": "Essential for wildfire, structural fire, and rescue support.",
            },
            {
                "service": "Ambulance",
                "number": "108",
                "purpose": "Medical evacuation, trauma response, and hospital transport.",
                "notes": "Use immediately for injuries or medical emergencies.",
            },
            {
                "service": "Women Helpline",
                "number": "181",
                "purpose": "Support for women in distress and coordination with police and medical help.",
                "notes": "Helpful for evacuations and protection concerns.",
            },
            {
                "service": "Child Helpline",
                "number": "1098",
                "purpose": "Emergency support for children in danger or distress.",
                "notes": "Useful in mass evacuation or family separation scenarios.",
            },
            {
                "service": "Medical Helpline",
                "number": "102",
                "purpose": "Maternal and child ambulance support.",
                "notes": "Useful where family or maternal care is needed.",
            },
        ]
        if incident_key in {"wildfire", "fire"}:
            preferred = ["National Emergency", "Fire Brigade", "Ambulance", "Police"]
        elif incident_key in {"flood", "landslide", "cyclone"}:
            preferred = ["National Emergency", "Ambulance", "Police", "Fire Brigade"]
        else:
            preferred = ["National Emergency", "Ambulance", "Police", "Fire Brigade"]
    elif profile == "North America":
        directory = [
            {
                "service": "Emergency",
                "number": "911",
                "purpose": "Police, fire, and ambulance dispatch.",
                "notes": "Primary emergency number in the US and Canada.",
            },
            {
                "service": "Medical / Ambulance",
                "number": "911",
                "purpose": "Medical response and ambulance dispatch.",
                "notes": "Call 911 and request medical response immediately.",
            },
            {
                "service": "Fire",
                "number": "911",
                "purpose": "Fire brigade and rescue response.",
                "notes": "Same emergency number routes to the fire department.",
            },
            {
                "service": "Police",
                "number": "911",
                "purpose": "Police response and scene security.",
                "notes": "Same emergency number routes to law enforcement.",
            },
        ]
        preferred = ["Emergency", "Medical / Ambulance", "Fire", "Police"]
    elif profile == "United Kingdom":
        directory = [
            {
                "service": "Emergency",
                "number": "999",
                "purpose": "Police, fire, and ambulance dispatch.",
                "notes": "Primary emergency number in the UK.",
            },
            {
                "service": "Police",
                "number": "999",
                "purpose": "Police response and security.",
                "notes": "Same number routes to police.",
            },
            {
                "service": "Fire",
                "number": "999",
                "purpose": "Fire brigade and rescue.",
                "notes": "Same number routes to fire services.",
            },
            {
                "service": "Ambulance",
                "number": "999",
                "purpose": "Ambulance and medical response.",
                "notes": "Same number routes to the ambulance service.",
            },
        ]
        preferred = ["Emergency", "Ambulance", "Police", "Fire"]
    elif profile == "Europe":
        directory = [
            {
                "service": "Emergency",
                "number": "112",
                "purpose": "Unified emergency response across most of Europe.",
                "notes": "Use the local public safety number if available.",
            },
            {
                "service": "Police",
                "number": "112",
                "purpose": "Police response and safety support.",
                "notes": "Route varies by country, but 112 is the general emergency number.",
            },
            {
                "service": "Fire",
                "number": "112",
                "purpose": "Fire and rescue.",
                "notes": "Use local fire service if known.",
            },
            {
                "service": "Ambulance",
                "number": "112",
                "purpose": "Ambulance and medical response.",
                "notes": "Use local ambulance service if known.",
            },
        ]
        preferred = ["Emergency", "Ambulance", "Police", "Fire"]
    else:
        directory = [
            {
                "service": "Emergency",
                "number": "112",
                "purpose": "Use the local public-safety emergency number for the country where the crisis is happening.",
                "notes": "International fallback number; confirm the local country number when possible.",
            },
            {
                "service": "Police",
                "number": "Local police emergency number",
                "purpose": "Law-enforcement response and scene security.",
                "notes": "Replace with the country-specific police number when available.",
            },
            {
                "service": "Fire",
                "number": "Local fire brigade number",
                "purpose": "Fire suppression and rescue.",
                "notes": "Replace with the country-specific fire number when available.",
            },
            {
                "service": "Ambulance",
                "number": "Local ambulance number",
                "purpose": "Medical evacuation and ambulance response.",
                "notes": "Replace with the country-specific ambulance number when available.",
            },
        ]
        preferred = ["Emergency", "Ambulance", "Police", "Fire"]

    preferred_directory = []
    for service_name in preferred:
        for item in directory:
            if item["service"] == service_name:
                preferred_directory.append(
                    {
                        **item,
                        "profile": profile,
                        "priority": priority,
                        "recommended_for": incident_key or "incident",
                    }
                )
                break

    return preferred_directory
