from __future__ import annotations

import json
from typing import Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from crisis_dispatch_system.geodata import geocode_location


class GeoLookupInput(BaseModel):
    location: str = Field(..., description="Location name to geocode")


class OpenStreetMapGeoTool(BaseTool):
    name: str = "OpenStreetMap Geo Tool"
    description: str = (
        "Resolves a place name against OpenStreetMap/Nominatim and returns coordinates."
    )
    args_schema: Type[BaseModel] = GeoLookupInput

    def _run(self, location: str) -> str:
        return json.dumps(geocode_location(location), indent=2)

