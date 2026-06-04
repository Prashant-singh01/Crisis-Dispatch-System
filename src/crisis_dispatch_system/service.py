from __future__ import annotations

import json
import os
from collections import Counter
import subprocess
import sys
from typing import Any
from uuid import uuid4

from crisis_dispatch_system.crew import CrisisDispatchSystem
from crisis_dispatch_system.crisis_intel import build_emergency_service_dispatches, cluster_crisis_signals, select_primary_crisis
from crisis_dispatch_system.geodata import geocode_location
from crisis_dispatch_system.ingestion import collect_live_incidents, fetch_weather_snapshot
from crisis_dispatch_system.models import DisasterScenario, DispatchPlan, ScoutBrief, VerificationBundle
from crisis_dispatch_system.rag import build_rag_query, ingest_live_bundle, retrieve_relevant_context
from crisis_dispatch_system.tools.resource_tool import ResourceAllocationTool
from crisis_dispatch_system.storage import save_dispatch_run, save_live_incident_snapshot


def _serialize_runtime_value(value: Any) -> Any:
    if value is None:
        return None
    if hasattr(value, "model_dump"):
        return value.model_dump()
    if isinstance(value, (str, int, float, bool, list, dict)):
        return value
    if hasattr(value, "__dict__"):
        return dict(value.__dict__)
    return str(value)


def _serialize_task_output(task_output: Any) -> dict[str, Any]:
    pydantic_output = getattr(task_output, "pydantic", None)
    return {
        "agent": getattr(task_output, "agent", None),
        "description": getattr(task_output, "description", None),
        "raw": getattr(task_output, "raw", None),
        "pydantic": (
            pydantic_output.model_dump()
            if hasattr(pydantic_output, "model_dump")
            else pydantic_output
        ),
    }


def _incident_source_mix(live_bundle: Any) -> dict[str, int]:
    return dict(Counter(incident.source for incident in live_bundle.incidents))


def _cluster_context(live_bundle: Any, focus_region: str = "", search_terms: str = "") -> tuple[list[dict[str, Any]], dict[str, Any]]:
    clusters = cluster_crisis_signals(live_bundle.incidents)
    return clusters, select_primary_crisis(clusters, focus_region, search_terms=search_terms)


def _fallback_scout_report(parsed_scenario: DisasterScenario, live_bundle: Any) -> dict[str, Any]:
    urgent_reports = sum(
        1 for incident in live_bundle.incidents if incident.medical_emergency or incident.severity.lower() in {"high", "critical"}
    )
    crisis_clusters, selected_crisis = _cluster_context(live_bundle)
    scout_report = ScoutBrief(
        region=parsed_scenario.region,
        disaster_type=parsed_scenario.disaster_type,
        total_reports=len(live_bundle.incidents),
        urgent_reports=urgent_reports,
        source_mix=_incident_source_mix(live_bundle),
        source_status=live_bundle.source_status,
        incidents=live_bundle.incidents,
        notes=[
            *(live_bundle.notes or []),
            "CrewAI was unavailable or timed out, so this briefing was synthesized directly from live public sources.",
        ],
        crisis_clusters=crisis_clusters,
        selected_crisis=selected_crisis,
    )
    return scout_report.model_dump()


def _fallback_verification_report(
    parsed_scenario: DisasterScenario,
    live_bundle: Any,
    preview: dict[str, Any],
) -> dict[str, Any]:
    weather = preview.get("weather") or {}
    weather_details = weather.get("weather") or {}
    weather_risk = weather_details.get("risk", "Unknown") if weather.get("found") else "Unknown"

    verified_incidents: list[dict[str, Any]] = []
    unmatched_reports: list[str] = []

    for incident in live_bundle.incidents:
        latitude = incident.latitude
        longitude = incident.longitude
        verified_location = incident.location
        gis_notes: list[str] = []

        if latitude is None or longitude is None:
            geocoded = geocode_location(incident.location)
            if geocoded.get("found"):
                latitude = float(geocoded["latitude"])
                longitude = float(geocoded["longitude"])
                verified_location = geocoded.get("display_name") or geocoded.get("location") or incident.location
                gis_notes.append("Resolved via OpenStreetMap geocoding.")
            else:
                unmatched_reports.append(f"{incident.source}:{incident.location}")
                continue

        gis_notes.append(f"Weather risk at region preview: {weather_risk}.")
        verified_incidents.append(
            {
                "incident_id": incident.incident_id,
                "source": incident.source,
                "incident_type": incident.incident_type,
                "location": incident.location,
                "verified_location": verified_location,
                "latitude": latitude,
                "longitude": longitude,
                "confidence": incident.confidence,
                "severity": incident.severity,
                "people_affected": incident.people_affected,
                "medical_emergency": incident.medical_emergency,
                "weather_risk": weather_risk,
                "gis_notes": gis_notes,
            }
        )

    verification_report = VerificationBundle(
        region=parsed_scenario.region,
        verified_incidents=verified_incidents,
        unmatched_reports=unmatched_reports,
        map_summary=(
            f"Verified {len(verified_incidents)} live incidents for {parsed_scenario.region}; "
            f"{len(unmatched_reports)} reports could not be verified."
        ),
        proof_notes=[
            incident.evidence_url
            for incident in live_bundle.incidents
            if getattr(incident, "evidence_url", None)
        ],
    )
    return verification_report.model_dump()


def _fallback_dispatch_plan(
    parsed_scenario: DisasterScenario,
    preview: dict[str, Any],
    live_bundle: Any,
) -> dict[str, Any]:
    resource_preview = preview.get("resource_preview") or {}
    weather = preview.get("weather") or {}
    weather_summary = weather.get("weather") or {}
    shortages = resource_preview.get("shortages") or []
    allocated = resource_preview.get("allocated_resources") or []
    urgent_incidents = [
        incident
        for incident in live_bundle.incidents
        if incident.medical_emergency or incident.severity.lower() in {"high", "critical"}
    ]
    selected_crisis = preview.get("selected_crisis") or {}
    emergency_services = preview.get("emergency_services") or []
    priority = "High" if urgent_incidents or shortages else "Medium" if live_bundle.incidents else "Low"

    hotspots: list[str] = []
    for incident in live_bundle.incidents:
        if incident.location not in hotspots:
            hotspots.append(incident.location)
        if len(hotspots) >= 5:
            break

    recommended_actions = [
        "Continue monitoring NDMA, GDACS, and GDELT for new public signals.",
    ]
    if urgent_incidents:
        recommended_actions.insert(0, "Prioritize the highest-severity live incidents and any medical emergencies first.")
    if shortages:
        recommended_actions.insert(0, f"Dispatch coverage for {', '.join(shortages)} immediately.")
    else:
        recommended_actions.append("Maintain current coverage and re-check the region for fresh alerts.")

    dispatch_plan = DispatchPlan(
        region=parsed_scenario.region,
        disaster_type=parsed_scenario.disaster_type,
        priority=priority,
        incident_count=len(live_bundle.incidents),
        resource_shortages=shortages,
        recommended_actions=recommended_actions,
        critical_hotspots=hotspots,
        dispatch_summary=(
            f"Fallback dispatch plan generated from live public sources for {parsed_scenario.region}. "
            f"{len(live_bundle.incidents)} incidents were reviewed and {len(shortages)} shortages were detected."
        ),
        weather_overview=(
            f"Temperature {weather_summary.get('temperature_c', 'unknown')}°C, "
            f"wind {weather_summary.get('wind_speed_kmh', 'unknown')} km/h, "
            f"risk {weather_summary.get('risk', 'Unknown')}."
        ),
        resource_assignments=[
            {
                "resource_id": assignment.get("resource_id", ""),
                "resource_type": assignment.get("resource_type", ""),
                "location": assignment.get("location", ""),
                "distance_km": assignment.get("distance_km"),
                "status": assignment.get("status", "assigned"),
                "assigned_to": assignment.get("assigned_to"),
            }
            for assignment in allocated
        ],
        emergency_services=emergency_services,
    )
    return dispatch_plan.model_dump()


def _execute_crew_subprocess(crew_inputs: dict[str, Any], timeout_seconds: float | None) -> dict[str, Any]:
    crew_script = """
import contextlib
import io
import json
import sys

from crisis_dispatch_system.crew import CrisisDispatchSystem


def serialize_task_output(task_output):
    pydantic_output = getattr(task_output, "pydantic", None)
    if hasattr(pydantic_output, "model_dump"):
        pydantic_output = pydantic_output.model_dump()
    return {
        "agent": getattr(task_output, "agent", None),
        "description": getattr(task_output, "description", None),
        "raw": getattr(task_output, "raw", None),
        "pydantic": pydantic_output,
    }


inputs = json.loads(sys.stdin.read())
buffer = io.StringIO()
with contextlib.redirect_stdout(buffer), contextlib.redirect_stderr(buffer):
    crew_result = CrisisDispatchSystem().crew().kickoff(inputs=inputs)

dispatch_plan = getattr(crew_result, "pydantic", None)
if hasattr(dispatch_plan, "model_dump"):
    dispatch_plan = dispatch_plan.model_dump()

usage_metrics = getattr(crew_result, "usage_metrics", None)
if hasattr(usage_metrics, "model_dump"):
    usage_metrics = usage_metrics.model_dump()

payload = {
    "dispatch_plan": dispatch_plan,
    "task_outputs": [serialize_task_output(task_output) for task_output in getattr(crew_result, "tasks_output", [])],
    "raw_output": getattr(crew_result, "raw", None),
    "token_usage": usage_metrics,
}

print(json.dumps(payload))
"""

    completed_process = subprocess.run(
        [sys.executable, "-c", crew_script],
        input=json.dumps(crew_inputs),
        text=True,
        capture_output=True,
        timeout=timeout_seconds,
        check=True,
    )
    return json.loads(completed_process.stdout.strip() or "{}")


def _crew_timeout_seconds() -> float | None:
    raw_value = str(os.getenv("CREWAI_TIMEOUT_SECONDS", "20")).strip().lower()
    if raw_value in {"", "none", "null", "off", "false", "0", "-1"}:
        return None
    return float(raw_value)


def run_dispatch_scenario(
    scenario: DisasterScenario | dict[str, Any],
    preview: dict[str, Any] | None = None,
) -> dict[str, Any]:
    parsed_scenario = (
        scenario
        if isinstance(scenario, DisasterScenario)
        else DisasterScenario.model_validate(scenario)
    )
    preview = preview or build_ui_preview(parsed_scenario)
    live_bundle = preview["live_bundle"]
    crew_scope = live_bundle.region if getattr(live_bundle, "region", "").strip() else (parsed_scenario.region or "Global")
    crew_scenario = parsed_scenario.model_copy(update={"region": crew_scope})
    crisis_clusters, primary_crisis = _cluster_context(live_bundle, crew_scope, parsed_scenario.search_terms)
    emergency_services = build_emergency_service_dispatches(
        location=str(primary_crisis.get("location") or crew_scope or "Global"),
        incident_type=str(primary_crisis.get("incident_type") or crew_scenario.disaster_type),
        severity=str(primary_crisis.get("severity") or "medium"),
        medical_emergency=bool(primary_crisis.get("medical_emergency", False)),
    )
    crew_inputs = {
        **crew_scenario.model_dump(),
        "live_incidents_json": json.dumps(live_bundle.model_dump(), indent=2),
        "crisis_clusters_json": json.dumps(crisis_clusters, indent=2),
        "selected_crisis_json": json.dumps(primary_crisis, indent=2),
        "retrieved_context_json": json.dumps(preview.get("retrieved_context", {}), indent=2),
        "live_incident_count": len(live_bundle.incidents),
        "live_source_status_json": json.dumps([status.model_dump() for status in live_bundle.source_status], indent=2),
        "weather_snapshot_json": json.dumps(preview.get("weather", {}), indent=2),
        "location_snapshot_json": json.dumps(preview.get("location", {}), indent=2),
        "resource_preview_json": json.dumps(preview.get("resource_preview", {}), indent=2),
        "emergency_services_json": json.dumps(emergency_services, indent=2),
    }

    execution_mode = "crewai"
    crew_execution_error: str | None = None

    try:
        crew_payload = _execute_crew_subprocess(
            crew_inputs,
            timeout_seconds=_crew_timeout_seconds(),
        )
        dispatch_plan_data = crew_payload.get("dispatch_plan")
        task_outputs = crew_payload.get("task_outputs") or []
        raw_output = crew_payload.get("raw_output")
        token_usage = crew_payload.get("token_usage")
    except Exception as exc:
        crew_execution_error = str(exc)
        execution_mode = "fallback"
        scout_report_data = _fallback_scout_report(parsed_scenario, live_bundle)
        verification_report_data = _fallback_verification_report(parsed_scenario, live_bundle, preview)
        dispatch_plan_data = _fallback_dispatch_plan(parsed_scenario, preview, live_bundle)
        task_outputs = [
            {
                "agent": "Disaster Scout Agent",
                "description": "Fallback scout briefing built from live public sources.",
                "raw": json.dumps(scout_report_data, indent=2),
                "pydantic": scout_report_data,
            },
            {
                "agent": "Verification Agent",
                "description": "Fallback verification bundle built from live public sources.",
                "raw": json.dumps(verification_report_data, indent=2),
                "pydantic": verification_report_data,
            },
            {
                "agent": "Dispatch Orchestrator Agent",
                "description": "Fallback dispatch plan built from live public sources.",
                "raw": json.dumps(dispatch_plan_data, indent=2),
                "pydantic": dispatch_plan_data,
            },
        ]
        raw_output = None
        token_usage = None

    scout_report = task_outputs[0] if len(task_outputs) > 0 else {}
    verification_report = task_outputs[1] if len(task_outputs) > 1 else {}

    if isinstance(dispatch_plan_data, dict):
        dispatch_plan_data.setdefault("emergency_services", emergency_services)
        dispatch_plan_data.setdefault("primary_crisis", primary_crisis)

    run_id = uuid4().hex
    save_dispatch_run(
        run_id=run_id,
        scenario=crew_scenario,
        scout_report=scout_report,
        verification_report=verification_report,
        dispatch_plan=dispatch_plan_data or {},
    )

    return {
        "run_id": run_id,
        "scenario": crew_scenario.model_dump(),
        "preview": preview,
        "crisis_clusters": crisis_clusters,
        "selected_crisis": primary_crisis,
        "emergency_services": emergency_services,
        "dispatch_plan": dispatch_plan_data,
        "task_outputs": task_outputs,
        "raw_output": raw_output,
        "dispatch_mode": execution_mode,
        "crew_error": crew_execution_error,
        "token_usage": _serialize_runtime_value(token_usage),
    }


def build_ui_preview(scenario: DisasterScenario | dict[str, Any]) -> dict[str, Any]:
    parsed_scenario = (
        scenario
        if isinstance(scenario, DisasterScenario)
        else DisasterScenario.model_validate(scenario)
    )

    focus_region = (parsed_scenario.region or "").strip()
    global_mode = not focus_region or focus_region.lower() in {"global", "world", "worldwide", "all", "any"}

    location_data = (
        {
            "found": False,
            "location": "Global discovery mode",
            "display_name": "Global crisis discovery",
        }
        if global_mode
        else geocode_location(focus_region)
    )
    live_bundle = collect_live_incidents(parsed_scenario)
    rag_ingestion = ingest_live_bundle(parsed_scenario, live_bundle)
    crisis_clusters, primary_crisis = _cluster_context(live_bundle, focus_region, parsed_scenario.search_terms)
    rag_query = build_rag_query(parsed_scenario, primary_crisis)
    retrieved_context = retrieve_relevant_context(
        rag_query,
        region=focus_region or live_bundle.region,
        disaster_type=parsed_scenario.disaster_type,
        limit=int(os.getenv("RAG_TOP_K", "6")),
    )
    dispatch_location = (
        primary_crisis.get("location")
        or (location_data.get("display_name") if location_data.get("found") else focus_region)
        or "Global"
    )
    weather_data = fetch_weather_snapshot(str(dispatch_location), parsed_scenario.disaster_type)
    weather_error = None if weather_data.get("found") else weather_data.get("error")

    allocation_data: dict[str, Any] = {}
    if dispatch_location and dispatch_location != "Unknown":
        allocation_tool = ResourceAllocationTool()
        allocation_raw = allocation_tool.run(
            location=str(dispatch_location),
            disaster_type=parsed_scenario.disaster_type,
        )
        allocation_data = json.loads(allocation_raw)

    emergency_services = build_emergency_service_dispatches(
        location=str(dispatch_location or focus_region or "Global"),
        incident_type=str(primary_crisis.get("incident_type") or parsed_scenario.disaster_type),
        severity=str(primary_crisis.get("severity") or "medium"),
        medical_emergency=bool(primary_crisis.get("medical_emergency", False)),
    )

    snapshot_id = uuid4().hex
    save_live_incident_snapshot(snapshot_id, parsed_scenario, live_bundle)

    return {
        "scenario": parsed_scenario.model_dump(),
        "location": location_data,
        "weather": weather_data,
        "weather_error": weather_error,
        "live_bundle": live_bundle,
        "rag_ingestion": rag_ingestion,
        "rag_query": rag_query,
        "retrieved_context": retrieved_context,
        "crisis_clusters": crisis_clusters,
        "selected_crisis": primary_crisis,
        "emergency_services": emergency_services,
        "resource_preview": allocation_data,
        "snapshot_id": snapshot_id,
    }
