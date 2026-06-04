from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

PROJECT_SRC = Path(__file__).resolve().parent / "src"
load_dotenv(Path(__file__).resolve().parent / ".env")
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from crisis_dispatch_system.models import DisasterScenario  # noqa: E402
from crisis_dispatch_system.crisis_intel import build_emergency_service_dispatches  # noqa: E402
from crisis_dispatch_system.service import build_ui_preview, run_dispatch_scenario  # noqa: E402
from crisis_dispatch_system.storage import load_recent_dispatch_runs, load_recent_live_snapshots  # noqa: E402
from crisis_dispatch_system.tools.resource_tool import ResourceAllocationTool  # noqa: E402


PAGE_CSS = """
<style>
    :root {
        --bg: #0a1020;
        --panel: rgba(17, 24, 39, 0.88);
        --panel-strong: #111827;
        --ink: #edf2ff;
        --muted: #a8b3c9;
        --accent: #ff8a3d;
        --accent-soft: rgba(255, 138, 61, 0.18);
        --line: rgba(255, 255, 255, 0.08);
        --ok: #6ee7b7;
        --warn: #fbbf24;
        --danger: #fb7185;
    }

    .stApp {
        color: var(--ink);
        background:
            radial-gradient(circle at top left, rgba(255, 138, 61, 0.14), transparent 28%),
            radial-gradient(circle at top right, rgba(59, 130, 246, 0.12), transparent 24%),
            radial-gradient(circle at bottom left, rgba(110, 231, 183, 0.10), transparent 22%),
            linear-gradient(180deg, #0a1020 0%, #111827 100%);
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1250px;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, rgba(10, 16, 32, 0.98), rgba(17, 24, 39, 0.98));
        border-right: 1px solid var(--line);
    }

    [data-testid="stSidebar"] * {
        color: var(--ink);
    }

    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] span {
        color: var(--muted);
    }

    [data-testid="stSidebar"] input,
    [data-testid="stSidebar"] textarea,
    [data-testid="stSidebar"] div[data-baseweb="select"] > div,
    [data-testid="stSidebar"] div[data-baseweb="base-input"] {
        background: #0f172a !important;
        color: var(--ink) !important;
        border-color: var(--line) !important;
    }

    button[kind="primary"],
    .stButton > button {
        background: linear-gradient(135deg, #ff8a3d 0%, #ff5f2e 100%);
        color: #fff !important;
        border: 0 !important;
        border-radius: 14px !important;
        font-weight: 700 !important;
        box-shadow: 0 12px 30px rgba(255, 95, 46, 0.26);
    }

    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 14px 34px rgba(255, 95, 46, 0.34);
    }

    .hero {
        background: linear-gradient(135deg, rgba(17, 24, 39, 0.96), rgba(15, 23, 42, 0.96));
        border: 1px solid var(--line);
        border-radius: 24px;
        padding: 1.6rem 1.8rem;
        box-shadow: 0 16px 44px rgba(2, 8, 23, 0.48);
        margin-bottom: 1.2rem;
    }

    .hero-kicker {
        color: var(--accent);
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        margin-bottom: 0.6rem;
    }

    .hero-title {
        color: var(--ink);
        font-size: 2.2rem;
        line-height: 1.1;
        font-weight: 800;
        margin-bottom: 0.55rem;
    }

    .hero-copy {
        color: var(--muted);
        font-size: 1rem;
        line-height: 1.6;
        max-width: 760px;
    }

    .metric-card {
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: 18px;
        padding: 1rem 1.1rem;
        box-shadow: 0 10px 28px rgba(2, 8, 23, 0.34);
    }

    .metric-label {
        color: var(--muted);
        font-size: 0.78rem;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        margin-bottom: 0.35rem;
    }

    .metric-value {
        color: var(--ink);
        font-size: 1.7rem;
        font-weight: 800;
        line-height: 1.1;
    }

    .metric-note {
        color: var(--muted);
        font-size: 0.9rem;
        margin-top: 0.35rem;
    }

    .section-card {
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: 22px;
        padding: 1.1rem 1.2rem;
        box-shadow: 0 10px 28px rgba(2, 8, 23, 0.34);
    }

    .section-title {
        color: var(--ink);
        font-size: 1.15rem;
        font-weight: 700;
        margin-bottom: 0.35rem;
    }

    .section-copy {
        color: var(--muted);
        font-size: 0.94rem;
        line-height: 1.5;
        margin-bottom: 0.8rem;
    }

    .chip {
        display: inline-block;
        padding: 0.3rem 0.65rem;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 700;
        margin-right: 0.4rem;
        margin-bottom: 0.4rem;
        background: var(--accent-soft);
        color: var(--ink);
        border: 1px solid rgba(255, 138, 61, 0.22);
    }

    .status-high {
        background: rgba(168, 51, 51, 0.14);
        color: var(--danger);
    }

    .status-medium {
        background: rgba(164, 91, 10, 0.16);
        color: var(--warn);
    }

    .status-low {
        background: rgba(36, 114, 79, 0.14);
        color: var(--ok);
    }

    .empty-state {
        background: rgba(17, 24, 39, 0.84);
        border: 1px dashed rgba(24, 34, 45, 0.18);
        border-radius: 22px;
        padding: 2rem 1.4rem;
        text-align: center;
        color: var(--muted);
    }

    h1, h2, h3, h4, h5, h6, label, p, li, div, span {
        color: var(--ink);
    }

    .stCaptionContainer, .stCaptionContainer p {
        color: var(--muted) !important;
    }

    [data-testid="stDataFrame"] {
        border: 1px solid var(--line);
        border-radius: 14px;
        overflow: hidden;
    }

    [data-testid="stDataFrame"] * {
        color: var(--ink);
    }

    div[data-testid="stAlert"] {
        background: rgba(15, 23, 42, 0.92) !important;
        color: var(--ink) !important;
        border: 1px solid var(--line) !important;
        border-radius: 16px !important;
    }

    div[data-testid="stAlert"] p,
    div[data-testid="stAlert"] div,
    div[data-testid="stAlert"] span {
        color: var(--ink) !important;
    }
</style>
"""


def _inject_styles() -> None:
    st.set_page_config(
        page_title="Crisis Dispatch Dashboard",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(PAGE_CSS, unsafe_allow_html=True)


def _hero() -> None:
    st.markdown(
        """
        <div class="hero">
            <div class="hero-kicker">Local and Free Control Room</div>
            <div class="hero-title">Crisis Dispatch Dashboard</div>
            <div class="hero-copy">
                Discover live crisis reports across broad public feeds, inspect proof links,
                group similar incidents, verify locations with OpenStreetMap, and dispatch the
                right emergency services from one clean Streamlit interface.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_metric(label: str, value: Any, note: str) -> None:
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _status_class(value: str) -> str:
    lowered = value.lower()
    if lowered == "high":
        return "status-high"
    if lowered == "medium":
        return "status-medium"
    return "status-low"


def _extract_task_payload(result: dict[str, Any], index: int) -> dict[str, Any]:
    task_outputs = result.get("task_outputs", [])
    if index >= len(task_outputs):
        return {}
    return task_outputs[index].get("pydantic") or {}


def _clean_text(value: Any, *, max_length: int = 160) -> str:
    text = str(value or "").strip()
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\s+", " ", text).strip(" -–—")
    if len(text) > max_length:
        text = text[: max_length - 1].rstrip() + "…"
    return text


def _friendly_status_note(status: Any) -> str:
    source = str(getattr(status, "source", "source")).lower()
    state = str(getattr(status, "status", "unknown")).lower()
    note = _clean_text(getattr(status, "note", ""), max_length=160)

    if state == "skipped":
        if source == "reliefweb":
            return "Optional ReliefWeb credentials are not configured yet."
        if source == "imd":
            return "Optional IMD credentials are not configured yet."
        return "This source is currently disabled."

    if state == "failed":
        if "429" in note or "too many requests" in note.lower() or "rate" in note.lower():
            return "Temporarily rate-limited. We are skipping this source for now."
        if "timeout" in note.lower():
            return "The source timed out while fetching live data."
        return "Live fetch failed briefly. The rest of the sources are still usable."

    if note:
        return note
    if getattr(status, "count", 0):
        return f"Fetched {getattr(status, 'count', 0)} live signals."
    return "Source checked successfully."


def _incident_frame(verification_bundle: dict[str, Any]) -> pd.DataFrame:
    incidents = verification_bundle.get("verified_incidents") or []
    if not incidents:
        return pd.DataFrame()

    frame = pd.DataFrame(incidents)
    if "weather_risk" in frame.columns:
        frame["weather_risk"] = frame["weather_risk"].fillna("Unknown")
    return frame


def _assignment_frame(dispatch_plan: dict[str, Any]) -> pd.DataFrame:
    assignments = dispatch_plan.get("resource_assignments") or []
    if not assignments:
        return pd.DataFrame()

    frame = pd.DataFrame(assignments)
    if "distance_km" in frame.columns:
        frame["distance_km"] = frame["distance_km"].round(2)
    return frame


def _history_frame(history_rows: list[dict[str, Any]]) -> pd.DataFrame:
    if not history_rows:
        return pd.DataFrame()

    normalized = []
    for row in history_rows:
        scenario = row.get("scenario") or {}
        plan = row.get("dispatch_plan") or {}
        normalized.append(
            {
                "run_id": row.get("run_id"),
                "created_at": row.get("created_at"),
                "region": scenario.get("region"),
                "disaster_type": scenario.get("disaster_type"),
                "priority": plan.get("priority"),
                "incident_count": plan.get("incident_count"),
                "shortages": ", ".join(plan.get("resource_shortages") or []) or "None",
            }
        )
    return pd.DataFrame(normalized)


def _preview_incident_frame(preview: dict[str, Any]) -> pd.DataFrame:
    return pd.DataFrame(_preview_incident_records(preview))


def _preview_incident_records(preview: dict[str, Any]) -> list[dict[str, Any]]:
    live_bundle = preview.get("live_bundle")
    reports = getattr(live_bundle, "incidents", []) if live_bundle is not None else []
    if not reports:
        return []

    normalized = [report.model_dump() if hasattr(report, "model_dump") else report for report in reports]
    return normalized


def _format_incident_timestamp(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        return "Unknown"
    return text.replace("T", " ").replace("+00:00", " UTC")


def _incident_display_summary(incident: dict[str, Any]) -> str:
    summary = _clean_text(incident.get("summary", ""), max_length=260)
    if summary:
        return summary
    incident_type = str(incident.get("incident_type") or "incident").replace("_", " ").title()
    location = incident.get("location") or "Unknown location"
    return f"{incident_type} reported near {location}."


def _incident_display_title(incident: dict[str, Any], position: int) -> str:
    location = incident.get("location") or "Unknown location"
    incident_type = str(incident.get("incident_type") or "incident").replace("_", " ").title()
    severity = str(incident.get("severity") or "unknown").upper()
    return f"{position + 1}. {location} · {incident_type} · {severity}"


def _dispatch_action_message(location: str, incident_type: str, severity: str) -> str:
    clean_location = location or "Unknown location"
    clean_type = incident_type or "incident"
    clean_severity = severity or "unknown"
    return f"Dispatch alert prepared for {clean_location} regarding {clean_type} ({clean_severity})."


def _crisis_cluster_records(preview: dict[str, Any]) -> list[dict[str, Any]]:
    clusters = preview.get("crisis_clusters") or []
    return [cluster if isinstance(cluster, dict) else dict(cluster) for cluster in clusters]


def _map_frame(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty:
        return pd.DataFrame()
    if {"latitude", "longitude"}.issubset(frame.columns):
        mapped = frame.rename(columns={"latitude": "lat", "longitude": "lon"})[["lat", "lon"]].dropna()
        return mapped if not mapped.empty else pd.DataFrame()
    return pd.DataFrame()


def _incident_label(row: pd.Series | dict[str, Any], position: int) -> str:
    getter = row.get if hasattr(row, "get") else lambda key, default=None: row[key] if key in row else default
    source = str(getter("source", "source")).upper()
    location = getter("location", "Unknown") or getter("verified_location", "Unknown") or "Unknown"
    incident_type = getter("incident_type", "incident") or "incident"
    severity = getter("severity", "unknown") or "unknown"
    report_count = getter("report_count", None)
    source_count = getter("source_count", None)
    headline = getter("title", None) or getter("summary", "Incident") or "Incident"
    headline = str(headline).strip()
    headline = headline[:90] + ("..." if len(headline) > 90 else "")
    if report_count is not None and source_count is not None:
        return f"{position + 1}. {location} · {incident_type} · {report_count} reports / {source_count} sources · {headline}"
    return f"{position + 1}. {source} · {location} · {incident_type} · {severity} · {headline}"


def _render_preview(preview: dict[str, Any]) -> None:
    scenario = preview.get("scenario") or {}
    location = preview.get("location") or {}
    weather = preview.get("weather") or {}
    live_bundle = preview.get("live_bundle")
    resource_preview = preview.get("resource_preview") or {}
    incident_records = _preview_incident_records(preview)
    incidents = pd.DataFrame(incident_records)
    crisis_records = _crisis_cluster_records(preview)
    source_status = getattr(live_bundle, "source_status", []) if live_bundle is not None else []
    global_mode = str(scenario.get("region") or "").strip().lower() in {"", "global", "world", "worldwide", "all", "any"}
    emergency_services = preview.get("emergency_services") or []
    selected_cluster_index = int(st.session_state.get("selected_live_crisis_index", 0) or 0)
    selected_cluster_index = max(0, min(selected_cluster_index, len(crisis_records) - 1)) if crisis_records else 0
    selected_cluster = crisis_records[selected_cluster_index] if crisis_records else {}
    selected_location = str(
        selected_cluster.get("location")
        or location.get("display_name")
        or scenario.get("region")
        or "Global"
    )
    selected_services = build_emergency_service_dispatches(
        location=selected_location,
        incident_type=str(selected_cluster.get("incident_type") or scenario.get("disaster_type", "incident")),
        severity=str(selected_cluster.get("severity") or "medium"),
        medical_emergency=bool(selected_cluster.get("medical_emergency", False)),
    )
    selected_resource_preview = resource_preview
    if selected_location and selected_location != "Unknown":
        try:
            selected_resource_preview = json.loads(
                ResourceAllocationTool().run(
                    location=selected_location,
                    disaster_type=str(scenario.get("disaster_type", "Flood")),
                )
            )
        except Exception:
            selected_resource_preview = resource_preview

    metric_cols = st.columns(4)
    with metric_cols[0]:
        _render_metric("Discovery", "Global" if global_mode else scenario.get("region", "Unknown"), "Crisis search scope")
    with metric_cols[1]:
        _render_metric("Crises", len(crisis_records) or len(incident_records), "Grouped live crisis reports")
    with metric_cols[2]:
        _render_metric("Live Reports", len(incident_records), "Signals collected from public sources")
    with metric_cols[3]:
        _render_metric("Services", len(selected_services) or len(emergency_services), "Emergency response routes")

    st.write("")

    left, right = st.columns([1.15, 0.95])
    with left:
        st.markdown('<div class="section-card">', unsafe_allow_html=True)
        st.markdown('<div class="section-title">Discovery Scope</div>', unsafe_allow_html=True)
        if global_mode:
            st.markdown(
                '<div class="section-copy">Global crisis discovery is active. The dashboard searches live public sources first, then lets you pick a reported crisis to inspect and dispatch help.</div>',
                unsafe_allow_html=True,
            )
        else:
            if location.get("found"):
                st.markdown(
                    f'<div class="section-copy">{location.get("display_name", location.get("location", "Unknown"))}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f"Latitude: {location.get('latitude')}  |  Longitude: {location.get('longitude')}"
                )
            else:
                st.warning(f"Could not geocode location: {location.get('location', scenario.get('region', 'Unknown'))}")

        if weather and weather.get("found"):
            weather_payload = weather.get("weather") or {}
            st.markdown("#### Weather Snapshot")
            weather_cols = st.columns(4)
            with weather_cols[0]:
                st.markdown(f"**Temperature**  \n{weather_payload.get('temperature_c', '—')} °C")
            with weather_cols[1]:
                st.markdown(f"**Rainfall**  \n{weather_payload.get('precipitation_mm', '—')} mm")
            with weather_cols[2]:
                st.markdown(f"**Wind**  \n{weather_payload.get('wind_speed_kmh', '—')} km/h")
            with weather_cols[3]:
                st.markdown(f"**Risk**  \n{weather_payload.get('risk', 'Unknown')}")
        elif preview.get("weather_error"):
            st.info(preview["weather_error"])
        if source_status:
            st.markdown("#### Source Status")
            for status in source_status:
                source_name = str(getattr(status, "source", "source")).upper()
                source_state = str(getattr(status, "status", "unknown")).capitalize()
                st.markdown(f"**{source_name}** — {source_state}")
                st.caption(_friendly_status_note(status))
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown('<div class="section-card">', unsafe_allow_html=True)
        st.markdown('<div class="section-title">Live Crisis Signals</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="section-copy">Fetched {len(incident_records)} live signals and grouped them into {len(crisis_records) or len(incident_records)} crisis clusters. Each fetched signal is listed below with place name, incident type, summary, source, and proof link so you can decide where help should go.</div>',
            unsafe_allow_html=True,
        )
        crisis_rows = pd.DataFrame(crisis_records)
        map_points = _map_frame(crisis_rows if not crisis_rows.empty else incidents)
        if not map_points.empty:
            st.map(map_points, width="stretch")
        else:
            st.info("Coordinates are not available for these reports. The crisis details still appear below.")

        st.markdown("#### All Fetched Incident Signals")
        if incident_records:
            st.caption(
                "These are the raw live incidents collected for the selected country or focus area, including lower-severity reports."
            )
            for idx, incident in enumerate(incident_records):
                severity = str(incident.get("severity", "unknown")).upper()
                severity_class = _status_class(severity)
                source = str(incident.get("source") or "unknown").upper()
                incident_title = _incident_display_title(incident, idx)
                with st.expander(incident_title, expanded=idx == 0):
                    incident_location = str(incident.get("location") or "Unknown")
                    incident_type_label = str(incident.get("incident_type") or "incident").replace("_", " ").title()
                    st.markdown(f'<span class="chip {severity_class}">Severity: {severity}</span>', unsafe_allow_html=True)
                    st.markdown(f'<span class="chip">Source: {source}</span>', unsafe_allow_html=True)
                    if incident.get("medical_emergency"):
                        st.markdown('<span class="chip status-high">Medical Emergency</span>', unsafe_allow_html=True)

                    st.markdown(f"**Where:** {incident_location}")
                    st.markdown(f"**What happened:** {incident_type_label}")
                    st.markdown(f"**Summary:** {_incident_display_summary(incident)}")
                    st.markdown(f"**Reported at:** {_format_incident_timestamp(incident.get('timestamp'))}")

                    info_cols = st.columns(3)
                    with info_cols[0]:
                        st.markdown(f"**Confidence:** {float(incident.get('confidence') or 0):.0%}")
                    with info_cols[1]:
                        st.markdown(f"**People affected:** {incident.get('people_affected') or 0}")
                    with info_cols[2]:
                        coords = (
                            f"{float(incident.get('latitude')):.4f}, {float(incident.get('longitude')):.4f}"
                            if incident.get("latitude") is not None and incident.get("longitude") is not None
                            else "Not available"
                        )
                        st.markdown(f"**Coordinates:** {coords}")

                    proof_url = incident.get("evidence_url")
                    if proof_url:
                        st.link_button("Open source proof", proof_url)
                    else:
                        st.caption("No proof URL was attached for this incident.")

                    resource_preview = {}
                    if incident_location and incident_location != "Unknown":
                        try:
                            resource_preview = json.loads(
                                ResourceAllocationTool().run(
                                    location=incident_location,
                                    disaster_type=str(scenario.get("disaster_type", incident.get("incident_type", "Flood"))),
                                )
                            )
                        except Exception:
                            resource_preview = {}

                    guidance_cols = st.columns(2)
                    with guidance_cols[0]:
                        st.markdown("**Resource readiness:**")
                        allocated_resources = resource_preview.get("allocated_resources") or []
                        shortages = resource_preview.get("shortages") or []
                        if allocated_resources:
                            allocated_frame = pd.DataFrame(allocated_resources)
                            display_cols = [
                                col
                                for col in ["resource_type", "location", "distance_km", "status"]
                                if col in allocated_frame.columns
                            ]
                            st.dataframe(allocated_frame[display_cols], width="stretch", hide_index=True)
                        else:
                            st.caption("No nearby resource allocation preview available yet.")
                        if shortages:
                            st.markdown(f"**Shortages:** {', '.join(shortages)}")

                    with guidance_cols[1]:
                        st.markdown("**Emergency contacts:**")
                        try:
                            incident_services = build_emergency_service_dispatches(
                                location=incident_location,
                                incident_type=str(incident.get("incident_type") or scenario.get("disaster_type", "incident")),
                                severity=str(incident.get("severity") or "medium"),
                                medical_emergency=bool(incident.get("medical_emergency", False)),
                            )
                        except Exception:
                            incident_services = []

                        if incident_services:
                            service_frame = pd.DataFrame(incident_services)
                            display_cols = [
                                col
                                for col in ["service", "number", "purpose", "priority"]
                                if col in service_frame.columns
                            ]
                            st.dataframe(service_frame[display_cols], width="stretch", hide_index=True)
                        else:
                            st.caption("No emergency contact mapping available for this incident.")

                    if st.button(
                        f"Send help to {incident_location}",
                        key=f"dispatch_incident_{idx}",
                        use_container_width=True,
                    ):
                        st.success(
                            _dispatch_action_message(
                                incident_location,
                                incident_type_label,
                                severity,
                            )
                        )
        else:
            st.info("No live incident rows were collected from the current fetch.")

        if not crisis_rows.empty:
            # Show all crises in tabs for easy browsing
            crisis_tabs = st.tabs([f"Crisis {idx + 1}" for idx in range(len(crisis_records))])
            
            for tab_idx, crisis_tab in enumerate(crisis_tabs):
                with crisis_tab:
                    selected_crisis = crisis_records[tab_idx]
                    selected_location = selected_crisis.get("location") or "Unknown"
                    
                    # Crisis header with severity badge
                    severity = str(selected_crisis.get('severity', 'unknown')).upper()
                    severity_class = _status_class(severity)
                    st.markdown(
                        f'<div class="section-title">{selected_crisis.get("location", "Unknown")} - {selected_crisis.get("incident_type", "Incident")}</div>',
                        unsafe_allow_html=True,
                    )
                    st.markdown(f'<span class="chip {severity_class}">Severity: {severity}</span>', unsafe_allow_html=True)
                    
                    # Key details grid
                    detail_cols = st.columns(3)
                    with detail_cols[0]:
                        st.metric("Reports", selected_crisis.get('report_count', 0))
                    with detail_cols[1]:
                        st.metric("Sources", selected_crisis.get('source_count', 0))
                    with detail_cols[2]:
                        st.metric("Confidence", f"{selected_crisis.get('confidence', 0):.0%}")
                    
                    st.divider()
                    
                    # Detailed information
                    st.markdown("**Crisis Summary:**")
                    st.write(selected_crisis.get('summary', 'No summary available.'))
                    
                    info_cols = st.columns(2)
                    with info_cols[0]:
                        st.markdown(f"**Source mix:** {', '.join((selected_crisis.get('sources') or [])) or 'Unknown'}")
                        st.markdown(f"**What happened:** {selected_crisis.get('incident_type', 'Unknown')}")
                        st.markdown(f"**Where it happened:** {selected_location}")
                        st.markdown(f"**People affected:** {selected_crisis.get('people_affected', 'Unknown')}")
                    with info_cols[1]:
                        coords = (
                            f"{selected_crisis.get('latitude'):.4f}, {selected_crisis.get('longitude'):.4f}"
                            if selected_crisis.get("latitude") is not None and selected_crisis.get("longitude") is not None
                            else "Not available"
                        )
                        st.markdown(f"**Coordinates:** {coords}")
                        st.markdown(f"**Reported at:** {selected_crisis.get('latest_timestamp', 'Unknown')}")
                        st.markdown(f"**Medical Emergency:** {'Yes ⚠️' if selected_crisis.get('medical_emergency') else 'No'}")
                    
                    # Proof links
                    proof_urls = selected_crisis.get("proof_urls") or []
                    if proof_urls:
                        st.markdown("**Proof links:**")
                        proof_cols = st.columns(min(3, len(proof_urls)))
                        for idx, proof_url in enumerate(proof_urls[:3]):
                            with proof_cols[idx]:
                                st.link_button(f"Proof {idx + 1}", proof_url)
                    
                    st.divider()
                    
                    # Resource allocation for this specific crisis
                    if selected_location and selected_location != "Unknown":
                        st.markdown("**Dispatch Resources:**")
                        try:
                            dispatch_preview_raw = ResourceAllocationTool().run(
                                location=selected_location,
                                disaster_type=str(scenario.get("disaster_type", "Flood")),
                            )
                            dispatch_preview = json.loads(dispatch_preview_raw)
                            
                            # Resource summary
                            res_cols = st.columns(2)
                            with res_cols[0]:
                                st.write(f"**Required:** {', '.join(dispatch_preview.get('required_types') or []) or 'None'}")
                            with res_cols[1]:
                                shortages = dispatch_preview.get('shortages') or []
                                if shortages:
                                    st.markdown(f'**⚠️ Shortages:** {", ".join(shortages)}')
                                else:
                                    st.markdown("**✅ All resources available**")
                            
                            # Allocated resources table
                            if dispatch_preview.get("allocated_resources"):
                                st.markdown("**Allocated Resources:**")
                                st.dataframe(
                                    pd.DataFrame(dispatch_preview["allocated_resources"]),
                                    width="stretch",
                                    hide_index=True,
                                    use_container_width=True,
                                )
                        except Exception as e:
                            st.warning(f"Could not allocate resources: {str(e)}")
                    
                    st.divider()
                    
                    # Emergency services for this specific crisis
                    st.markdown("**Emergency Services to Contact:**")
                    try:
                        crisis_services = build_emergency_service_dispatches(
                            location=selected_location,
                            incident_type=str(selected_crisis.get("incident_type") or scenario.get("disaster_type", "incident")),
                            severity=severity,
                            medical_emergency=bool(selected_crisis.get("medical_emergency", False)),
                        )
                        if crisis_services:
                            services_df = pd.DataFrame(crisis_services)
                            display_cols = ["service", "number", "purpose", "priority"]
                            display_cols = [c for c in display_cols if c in services_df.columns]
                            st.dataframe(services_df[display_cols], width="stretch", hide_index=True, use_container_width=True)
                        else:
                            st.info("No emergency services mapped for this crisis.")
                    except Exception as e:
                        st.warning(f"Could not fetch emergency services: {str(e)}")
                    
                    # Send dispatch button
                    if st.button(f"📤 Send Dispatch Alert for Crisis {tab_idx + 1}", key=f"dispatch_crisis_{tab_idx}", use_container_width=True):
                        st.success(f"✅ Dispatch alert sent for {selected_location}!")
                        st.balloons()
        else:
            st.info("No crisis clusters found in the data.")
        st.markdown("</div>", unsafe_allow_html=True)

    st.write("")

    # Add a comprehensive crisis summary grid below the tabs
    if not crisis_rows.empty and len(crisis_records) > 0:
        st.markdown("## Crisis Summary Grid (All Detected Crises)")
        st.caption(f"Total crises detected: {len(crisis_records)}")
        
        # Create a summary dataframe with key info for all crises
        crisis_summary = []
        for idx, crisis in enumerate(crisis_records):
            crisis_summary.append({
                "🔢 #": idx + 1,
                "📍 Location": crisis.get("location", "Unknown")[:30],
                "🚨 Type": crisis.get("incident_type", "Unknown")[:20],
                "⚠️ Severity": crisis.get("severity", "unknown").upper(),
                "👥 Reports": crisis.get("report_count", 0),
                "📰 Sources": crisis.get("source_count", 0),
                "🎯 Confidence": f"{crisis.get('confidence', 0):.0%}",
                "🏥 Medical": "Yes" if crisis.get("medical_emergency") else "No",
            })
        
        summary_df = pd.DataFrame(crisis_summary)
        st.dataframe(summary_df, width="stretch", hide_index=True, use_container_width=True)
        
        st.caption("Click on any Crisis tab above to view full details, dispatch resources, and contact emergency services for that specific crisis.")

    lower_left, lower_right = st.columns(2)

    with lower_left:
        st.subheader("Incident Stream")
        if incidents.empty:
            st.info("No live reports generated.")
        else:
            incident_stream = incidents.copy()
            if "incident_type" in incident_stream.columns:
                incident_stream["incident_type"] = incident_stream["incident_type"].apply(
                    lambda value: str(value or "incident").replace("_", " ").title()
                )
            if "timestamp" in incident_stream.columns:
                incident_stream["timestamp"] = incident_stream["timestamp"].apply(_format_incident_timestamp)
            if "summary" in incident_stream.columns:
                incident_stream["summary"] = incident_stream["summary"].apply(
                    lambda value: _clean_text(value, max_length=120)
                )
            show_columns = [
                col
                for col in [
                    "location",
                    "incident_type",
                    "summary",
                    "source",
                    "severity",
                    "confidence",
                    "people_affected",
                    "medical_emergency",
                    "timestamp",
                ]
                if col in incident_stream.columns
            ]
            renamed = incident_stream[show_columns].rename(
                columns={
                    "location": "Location",
                    "incident_type": "Incident",
                    "summary": "Summary",
                    "source": "Source",
                    "severity": "Severity",
                    "confidence": "Confidence",
                    "people_affected": "People Affected",
                    "medical_emergency": "Medical Emergency",
                    "timestamp": "Reported At",
                }
            )
            st.dataframe(renamed, width="stretch", hide_index=True)

    with lower_right:
        st.subheader("Resource Preview")
        allocated = selected_resource_preview.get("allocated_resources") or []
        shortages = selected_resource_preview.get("shortages") or []
        if allocated:
            st.dataframe(pd.DataFrame(allocated), width="stretch", hide_index=True)
        else:
            st.info("No resource matches found.")
        if shortages:
            st.caption("Shortages")
            for shortage in shortages:
                st.markdown(f'<span class="chip status-medium">{shortage}</span>', unsafe_allow_html=True)


def _render_overview(result: dict[str, Any]) -> None:
    scenario = result.get("scenario") or {}
    scout = _extract_task_payload(result, 0)
    verification = _extract_task_payload(result, 1)
    plan = result.get("dispatch_plan") or _extract_task_payload(result, 2)

    verified_incidents = verification.get("verified_incidents") or []
    shortages = plan.get("resource_shortages") or []

    metric_cols = st.columns(4)
    with metric_cols[0]:
        _render_metric("Region", scenario.get("region", "Unknown"), "Active dispatch theatre")
    with metric_cols[1]:
        _render_metric("Priority", plan.get("priority", "Pending"), "Crew decision level")
    with metric_cols[2]:
        _render_metric("Incidents", plan.get("incident_count", len(verified_incidents)), "Verified active signals")
    with metric_cols[3]:
        _render_metric("Shortages", len(shortages), "Resources still needed")

    st.write("")

    left, right = st.columns([1.2, 1])
    with left:
        st.markdown('<div class="section-card">', unsafe_allow_html=True)
        st.markdown('<div class="section-title">Dispatch Summary</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="section-copy">{plan.get("dispatch_summary", "Run a scenario to generate a dispatch plan.")}</div>',
            unsafe_allow_html=True,
        )
        hotspot_items = plan.get("critical_hotspots") or []
        if hotspot_items:
            for hotspot in hotspot_items:
                st.markdown(f'<span class="chip">{hotspot}</span>', unsafe_allow_html=True)
        else:
            st.info("No critical hotspots recorded for this run.")
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown('<div class="section-card">', unsafe_allow_html=True)
        st.markdown('<div class="section-title">Weather and Risk</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="section-copy">{plan.get("weather_overview", "Weather data will appear after a run.")}</div>',
            unsafe_allow_html=True,
        )
        urgency = scout.get("urgent_reports", 0)
        total_reports = scout.get("total_reports", 0)
        st.progress(min(urgency / total_reports, 1.0) if total_reports else 0.0, text=f"Urgent reports: {urgency} of {total_reports}")
        st.markdown("</div>", unsafe_allow_html=True)

    st.write("")

    list_cols = st.columns(2)
    with list_cols[0]:
        st.subheader("Recommended Actions")
        actions = plan.get("recommended_actions") or []
        if actions:
            for action in actions:
                st.write(f"- {action}")
        else:
            st.info("No actions generated yet.")

    with list_cols[1]:
        st.subheader("Resource Shortages")
        if shortages:
            for shortage in shortages:
                st.markdown(f'<span class="chip status-medium">{shortage}</span>', unsafe_allow_html=True)
        else:
            st.markdown(f'<span class="chip status-low">No shortages recorded</span>', unsafe_allow_html=True)

    assignments = _assignment_frame(plan)
    st.subheader("Assignments")
    if assignments.empty:
        st.info("No resource assignments are available for this run.")
    else:
        st.dataframe(assignments, width="stretch", hide_index=True)

    emergency_services = plan.get("emergency_services") or []
    st.subheader("Dispatch Emergency Services")
    if emergency_services:
        st.dataframe(pd.DataFrame(emergency_services), width="stretch", hide_index=True)
    else:
        st.info("No emergency service routing has been added yet.")


def _render_map(result: dict[str, Any]) -> None:
    verification = _extract_task_payload(result, 1)
    incidents = _incident_frame(verification)
    if incidents.empty:
        st.markdown('<div class="empty-state">No verified incident coordinates are available yet.</div>', unsafe_allow_html=True)
        return

    st.subheader("Verified Incident Map")
    st.caption("Points come from OpenStreetMap-verified coordinates produced by the verification agent.")
    map_points = _map_frame(incidents)
    if map_points.empty:
        st.info("No verified coordinates available to plot on the map.")
        return

    st.map(map_points, width="stretch")

    table = incidents[[
        "location",
        "incident_type",
        "severity",
        "people_affected",
        "medical_emergency",
        "weather_risk",
        "confidence",
    ]].copy()
    if "confidence" in table.columns:
        table["confidence"] = table["confidence"].round(2)
    st.dataframe(table, width="stretch", hide_index=True)


def _render_agent_trace(result: dict[str, Any]) -> None:
    scout = _extract_task_payload(result, 0)
    verification = _extract_task_payload(result, 1)
    plan = result.get("dispatch_plan") or _extract_task_payload(result, 2)
    task_outputs = result.get("task_outputs") or []

    tabs = st.tabs(["Scout", "Verification", "Orchestrator"])

    with tabs[0]:
        st.subheader("Scout Briefing")
        source_mix = scout.get("source_mix") or {}
        if source_mix:
            for source, count in source_mix.items():
                st.markdown(f'<span class="chip">{source}: {count}</span>', unsafe_allow_html=True)
        st.write(f"Total reports: {scout.get('total_reports', 0)}")
        st.write(f"Urgent reports: {scout.get('urgent_reports', 0)}")
        for note in scout.get("notes") or []:
            st.write(f"- {note}")
        if scout.get("incidents"):
            st.dataframe(
                pd.DataFrame(scout["incidents"])[
                    ["source", "location", "incident_type", "severity", "summary"]
                ],
                width="stretch",
                hide_index=True,
            )

    with tabs[1]:
        st.subheader("Verification Bundle")
        unmatched = verification.get("unmatched_reports") or []
        if unmatched:
            st.warning("Some reports were not matched or were considered weak.")
            for item in unmatched:
                st.write(f"- {item}")
        st.write(verification.get("map_summary", ""))
        if verification.get("verified_incidents"):
            verified_frame = pd.DataFrame(verification["verified_incidents"])
            display_columns = [column for column in ["source", "location", "verified_location", "severity", "weather_risk", "confidence"] if column in verified_frame.columns]
            st.dataframe(verified_frame[display_columns], width="stretch", hide_index=True)

    with tabs[2]:
        st.subheader("Dispatch Plan")
        priority = str(plan.get("priority", "Unknown"))
        st.markdown(
            f'<span class="chip {_status_class(priority)}">Priority: {priority}</span>',
            unsafe_allow_html=True,
        )
        st.write(plan.get("dispatch_summary", ""))
        st.write(f"Incident count: {plan.get('incident_count', 0)}")
        st.write(f"Weather overview: {plan.get('weather_overview', '')}")
        actions = plan.get("recommended_actions") or []
        if actions:
            st.write("Recommended actions:")
            for action in actions:
                st.write(f"- {action}")
        hotspots = plan.get("critical_hotspots") or []
        if hotspots:
            st.write("Critical hotspots:")
            for hotspot in hotspots:
                st.markdown(f'<span class="chip">{hotspot}</span>', unsafe_allow_html=True)
        assignments = _assignment_frame(plan)
        if not assignments.empty:
            st.dataframe(assignments, width="stretch", hide_index=True)


def _render_history() -> None:
    st.subheader("Recent Live Snapshots")
    snapshots = load_recent_live_snapshots(limit=8)
    snapshot_frame = pd.DataFrame(
        [
            {
                "snapshot_id": row.get("snapshot_id"),
                "created_at": row.get("created_at"),
                "region": (row.get("scenario") or {}).get("region"),
                "disaster_type": (row.get("scenario") or {}).get("disaster_type"),
                "incident_count": len((row.get("incident_bundle") or {}).get("incidents") or []),
                "source_count": len((row.get("incident_bundle") or {}).get("source_status") or []),
            }
            for row in snapshots
        ]
    )
    if snapshot_frame.empty:
        st.info("No live snapshots yet. Use the sidebar to fetch live data.")
    else:
        st.dataframe(snapshot_frame, width="stretch", hide_index=True)

    st.subheader("Recent Dispatch Runs")
    history_rows = load_recent_dispatch_runs(limit=8)
    history = _history_frame(history_rows)
    if history.empty:
        st.info("No dispatch runs stored yet. Run the AI dispatch step to populate this table.")
        return
    st.dataframe(history, width="stretch", hide_index=True)


def _render_sidebar() -> None:
    with st.sidebar:
        st.markdown("## Scenario Controls")
        st.caption("All controls are free and local-friendly. The LLM runs through your Ollama server.")

        # Country selector to scope searches and emergency services
        country = st.selectbox(
            "Country scope",
            [
                "Global",
                "India",
                "United States",
                "United Kingdom",
                "Europe",
                "Australia",
                "Canada",
                "Brazil",
                "South Africa",
            ],
            index=1,
            key="scenario_country",
        )

        search_only_country = st.checkbox("Search only selected country", value=True, key="search_only_country")

        disaster_type = st.selectbox(
            "Crisis focus",
            [
                "Any disaster",
                "Flood",
                "Wildfire",
                "Earthquake",
                "Cyclone",
                "Landslide",
                "Storm",
                "Fire",
                "Evacuation",
                "Mixed",
            ],
            key="scenario_disaster_type",
        )

        region = st.text_input(
            "Focus area (city / region, optional)",
            value="",
            placeholder="City, state, or leave blank to use country",
            key="scenario_region",
        )

        search_terms = st.text_input(
            "Extra search keywords (optional)",
            value="",
            placeholder="chemical spill, collapse, stampede, rail accident, protest fire",
            key="scenario_search_terms",
        )
        report_count = st.slider("Live signal cap", 1, 15, 6, key="scenario_report_count")
        seed = st.number_input("Scenario seed", min_value=0, value=7, step=1, key="scenario_seed")
        notes = st.text_area(
            "Operator notes",
            value="Focus on rescue routes, medical response, and resource bottlenecks.",
            height=120,
            key="scenario_notes",
        )

        run_clicked = st.button("Run live crisis monitor", use_container_width=True)
        st.caption("One click searches live crisis feeds and runs the dispatch crew.")

        # Build the region used for searching: prefer country if search_only_country is True
        effective_region = ""
        if search_only_country or not region.strip():
            effective_region = country if country and country != "Global" else ""
        else:
            effective_region = f"{region}, {country}" if country and country != "Global" else region

        scenario = DisasterScenario(
            disaster_type=disaster_type,
            region=effective_region,
            report_count=report_count,
            seed=int(seed),
            notes=notes,
            search_terms=search_terms,
        )

        if run_clicked:
            with st.spinner("Searching live crisis feeds and running CrewAI reasoning..."):
                try:
                    preview_result = build_ui_preview(scenario)
                    st.session_state["preview_result"] = preview_result
                    st.session_state["preview_error"] = None
                    st.session_state["dispatch_result"] = run_dispatch_scenario(
                        scenario,
                        preview=preview_result,
                    )
                    st.session_state["dispatch_error"] = None
                except Exception as exc:
                    st.session_state["dispatch_error"] = str(exc)

        st.markdown("---")

        # Emergency services quick view for selected country
        st.markdown("### Emergency Services")
        try:
            services = build_emergency_service_dispatches(
                location=country if country and country != "Global" else "",
                incident_type=disaster_type,
                severity="medium",
            )
        except Exception:
            services = []
        service_names = [svc.get("service") for svc in services]
        if service_names:
            svc_choice = st.selectbox("Show service details", options=service_names, key="svc_choice")
            chosen = next((s for s in services if s.get("service") == svc_choice), None)
            if chosen:
                st.markdown(f"**Number:** {chosen.get('number')}")
                st.markdown(f"**Purpose:** {chosen.get('purpose')}")
                st.markdown(f"**Notes:** {chosen.get('notes')}")
        else:
            st.info("No emergency service mapping available for the selected country.")

        st.markdown("---")
        st.markdown("### Stack")
        st.write("Ollama + Llama 3.x")
        st.write("CrewAI")
        st.write("OpenStreetMap")
        st.write("Open-Meteo")
        st.write("Streamlit")


def main() -> None:
    _inject_styles()
    _hero()
    # top-right resources button toggles a sidebar view for managing dispatch resources
    top_cols = st.columns([3,1])
    with top_cols[1]:
        if st.button("Dispatch Resources", key="open_resources", use_container_width=True):
            st.session_state["show_resources"] = not st.session_state.get("show_resources", False)
    if st.session_state.get("show_resources"):
        with st.sidebar:
            st.markdown("## Dispatch Resources")
            data_path = Path(__file__).resolve().parent / "src" / "crisis_dispatch_system" / "data" / "resources.json"
            try:
                resources = json.loads(data_path.read_text(encoding="utf-8"))
            except Exception as e:
                resources = []
                st.error("Could not load resources.json")
            resources_text = st.text_area("Resources JSON", value=json.dumps(resources, indent=2), height=300, key="resources_text")
            if st.button("Save resources", key="save_resources"):
                try:
                    data_path.write_text(resources_text, encoding="utf-8")
                    st.success("Saved resources.json")
                except Exception as e:
                    st.error(str(e))
    _render_sidebar()

    preview = st.session_state.get("preview_result")
    result = st.session_state.get("dispatch_result")
    preview_error = st.session_state.get("preview_error")
    error = st.session_state.get("dispatch_error")

    if preview_error:
        st.error(f"Preview failed: {preview_error}")
    if error:
        st.error(f"Dispatch run failed: {error}")

    if preview:
        st.markdown('<div class="section-card">', unsafe_allow_html=True)
        st.markdown('<div class="section-title">Live UI Preview</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="section-copy">This section searches live public crisis feeds first, then lets you inspect the reported locations, source proof, and dispatch options.</div>',
            unsafe_allow_html=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)
        _render_preview(preview)
        st.write("")
    if not preview and not result:
        st.markdown(
            """
            <div class="empty-state">
                <strong>Ready for live crisis discovery.</strong><br/>
                Use the sidebar to search live feeds, then inspect a reported crisis and dispatch help.
            </div>
            """,
            unsafe_allow_html=True,
        )

    if result:
        st.success(f"Dispatch run completed. Run ID: {result.get('run_id', 'unknown')}")
        if result.get("dispatch_mode") == "fallback":
            st.info(
                "CrewAI timed out or could not reach Ollama, so the dashboard returned a live-data fallback plan."
            )

        overview_tab, map_tab, agents_tab, history_tab = st.tabs(
            ["Overview", "Map", "Agent Trace", "History"]
        )

        with overview_tab:
            _render_overview(result)

        with map_tab:
            _render_map(result)

        with agents_tab:
            _render_agent_trace(result)

        with history_tab:
            _render_history()
    else:
        _render_history()


if __name__ == "__main__":
    main()
