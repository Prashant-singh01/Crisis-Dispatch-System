from __future__ import annotations

import json
from typing import Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from crisis_dispatch_system.crisis_intel import build_emergency_service_dispatches


class EmergencyDispatchInput(BaseModel):
    location: str = Field(..., description="Verified crisis location")
    incident_type: str = Field(default="incident", description="Flood, wildfire, landslide, etc.")
    severity: str = Field(default="medium", description="low, medium, high, or critical")
    medical_emergency: bool = Field(default=False, description="Whether medical response is urgent")


class EmergencyDispatchTool(BaseTool):
    name: str = "Emergency Dispatch Tool"
    description: str = (
        "Builds a dispatch-ready emergency services list with India-first numbers and "
        "global fallback guidance."
    )
    args_schema: Type[BaseModel] = EmergencyDispatchInput

    def _run(
        self,
        location: str,
        incident_type: str = "incident",
        severity: str = "medium",
        medical_emergency: bool = False,
    ) -> str:
        services = build_emergency_service_dispatches(
            location=location,
            incident_type=incident_type,
            severity=severity,
            medical_emergency=medical_emergency,
        )
        return json.dumps(
            {
                "location": location,
                "incident_type": incident_type,
                "severity": severity,
                "medical_emergency": medical_emergency,
                "emergency_services": services,
            },
            indent=2,
        )
