from __future__ import annotations

import json
from typing import Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from crisis_dispatch_system.ingestion import collect_live_incidents
from crisis_dispatch_system.models import DisasterScenario


class LiveFeedInput(BaseModel):
    region: str = Field(default="Dehradun", description="Location to fetch live disaster signals for")
    disaster_type: str = Field(default="Any disaster", description="Any disaster, flood, wildfire, earthquake, cyclone, or custom crisis focus")
    search_terms: str = Field(default="", description="Optional extra search keywords for broader discovery")
    report_count: int = Field(default=5, ge=1, le=25)
    seed: int | None = Field(default=None)
    notes: str = Field(default="")


class LiveIncidentFeedTool(BaseTool):
    name: str = "Live Incident Feed Tool"
    description: str = (
        "Collects live public disaster signals from NDMA, Google News, GDACS, GDELT, "
        "and optional sources, then normalizes them into the incident schema."
    )
    args_schema: Type[BaseModel] = LiveFeedInput

    def _run(
        self,
        region: str = "Dehradun",
        disaster_type: str = "Any disaster",
        search_terms: str = "",
        report_count: int = 5,
        seed: int | None = None,
        notes: str = "",
    ) -> str:
        bundle = collect_live_incidents(
            DisasterScenario(
                region=region,
                disaster_type=disaster_type,
                report_count=report_count,
                seed=seed,
                notes=notes,
                search_terms=search_terms,
            )
        )
        return json.dumps(bundle.model_dump(), indent=2)
