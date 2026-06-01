from __future__ import annotations

from pydantic import BaseModel, Field


class DisasterScenario(BaseModel):
    disaster_type: str = Field(default="Flood")
    region: str = Field(default="Dehradun")
    report_count: int = Field(default=5, ge=1, le=25)
    seed: int | None = Field(default=None)
    notes: str = Field(default="")
    search_terms: str = Field(default="")


class IncidentSignal(BaseModel):
    incident_id: int
    source: str
    incident_type: str
    location: str
    summary: str
    severity: str
    people_affected: int
    medical_emergency: bool
    timestamp: str
    latitude: float | None = None
    longitude: float | None = None
    confidence: float = 0.5
    evidence_url: str | None = None


class SourceStatus(BaseModel):
    source: str
    status: str
    count: int = 0
    note: str = ""


class LiveIncidentBundle(BaseModel):
    region: str
    disaster_type: str
    fetched_at: str
    incidents: list[IncidentSignal]
    source_status: list[SourceStatus] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class ScoutBrief(BaseModel):
    region: str
    disaster_type: str
    total_reports: int
    urgent_reports: int
    source_mix: dict[str, int]
    source_status: list[SourceStatus] = Field(default_factory=list)
    incidents: list[IncidentSignal]
    notes: list[str] = Field(default_factory=list)
    crisis_clusters: list[dict[str, object]] = Field(default_factory=list)
    selected_crisis: dict[str, object] = Field(default_factory=dict)


class VerifiedIncident(BaseModel):
    incident_id: int
    source: str
    incident_type: str
    location: str
    verified_location: str
    latitude: float
    longitude: float
    confidence: float
    severity: str
    people_affected: int
    medical_emergency: bool
    weather_risk: str
    gis_notes: list[str] = Field(default_factory=list)


class VerificationBundle(BaseModel):
    region: str
    verified_incidents: list[VerifiedIncident]
    unmatched_reports: list[str] = Field(default_factory=list)
    map_summary: str
    proof_notes: list[str] = Field(default_factory=list)


class ResourceAssignment(BaseModel):
    resource_id: str
    resource_type: str
    location: str
    distance_km: float | None = None
    status: str
    assigned_to: str | None = None


class EmergencyServiceDispatch(BaseModel):
    profile: str
    service: str
    number: str
    purpose: str
    priority: str
    notes: str = ""
    recommended_for: str = "incident"


class DispatchPlan(BaseModel):
    region: str
    disaster_type: str
    priority: str
    incident_count: int
    resource_shortages: list[str]
    recommended_actions: list[str]
    critical_hotspots: list[str]
    dispatch_summary: str
    weather_overview: str
    resource_assignments: list[ResourceAssignment] = Field(default_factory=list)
    emergency_services: list[EmergencyServiceDispatch] = Field(default_factory=list)
