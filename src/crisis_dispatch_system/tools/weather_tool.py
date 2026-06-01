from __future__ import annotations

import json
from typing import Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from crisis_dispatch_system.geodata import geocode_location, open_meteo_current_weather, score_weather_risk


class WeatherToolInput(BaseModel):
    location: str = Field(..., description="Location name to check weather")
    disaster_type: str = Field(default="Flood", description="Flood, wildfire, or mixed")


class WeatherTool(BaseTool):
    name: str = "Open-Meteo Weather Tool"
    description: str = (
        "Resolves a location with OpenStreetMap and fetches current weather from Open-Meteo."
    )
    args_schema: Type[BaseModel] = WeatherToolInput

    def _run(self, location: str, disaster_type: str = "Flood") -> str:
        location_data = geocode_location(location)
        if not location_data.get("found"):
            return json.dumps(
                {
                    "location": location,
                    "found": False,
                    "error": "Location not found",
                },
                indent=2,
            )

        weather = open_meteo_current_weather(
            location_data["latitude"],
            location_data["longitude"],
        )
        weather["risk"] = score_weather_risk(disaster_type, weather)

        return json.dumps(
            {
                "location": location_data["location"],
                "display_name": location_data["display_name"],
                "latitude": location_data["latitude"],
                "longitude": location_data["longitude"],
                "found": True,
                "weather": weather,
            },
            indent=2,
        )
