from __future__ import annotations

import json
from pathlib import Path
from typing import Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from crisis_dispatch_system.geodata import distance_km, geocode_location


class ResourceAllocationInput(BaseModel):
    location: str = Field(..., description="Incident location")
    disaster_type: str = Field(default="Flood", description="Flood or wildfire")


class ResourceAllocationTool(BaseTool):
    name: str = "Resource Allocation Tool"
    description: str = (
        "Matches nearby available emergency resources to the verified incident location."
    )
    args_schema: Type[BaseModel] = ResourceAllocationInput

    def _run(self, location: str, disaster_type: str = "Flood") -> str:
        data_file = Path(__file__).parent.parent / "data" / "resources.json"
        with data_file.open("r", encoding="utf-8") as handle:
            resources = json.load(handle)

        incident = geocode_location(location)
        if not incident.get("found"):
            return json.dumps(
                {
                    "location": location,
                    "found": False,
                    "error": "Incident location could not be geocoded",
                },
                indent=2,
            )

        demand_map = {
            "flood": ["Rescue Boat", "Ambulance", "Water Tanker", "Medical Team"],
            "wildfire": ["Fire Tender", "Ambulance", "Water Tanker", "Medical Team"],
            "earthquake": ["Ambulance", "Medical Team", "Fire Tender", "Rescue Boat"],
            "cyclone": ["Ambulance", "Water Tanker", "Rescue Boat", "Medical Team"],
            "landslide": ["Rescue Boat", "Ambulance", "Medical Team", "Fire Tender"],
            "storm": ["Ambulance", "Water Tanker", "Medical Team", "Fire Tender"],
            "any disaster": ["Ambulance", "Fire Tender", "Medical Team", "Rescue Boat"],
            "mixed": ["Ambulance", "Fire Tender", "Medical Team", "Rescue Boat"],
            "any": ["Ambulance", "Fire Tender", "Medical Team", "Rescue Boat"],
        }
        required_types = demand_map.get(disaster_type.lower(), ["Ambulance", "Fire Tender", "Medical Team"])

        allocated = []
        shortages = []

        for required_type in required_types:
            matches = [
                resource
                for resource in resources
                if resource.get("available", False)
                and resource.get("type", "").lower() == required_type.lower()
            ]

            if not matches:
                shortages.append(required_type)
                continue

            scored_matches = []
            for resource in matches:
                resource_location = geocode_location(resource.get("location", ""))
                distance = None
                if resource_location.get("found"):
                    distance = distance_km(
                        (incident["latitude"], incident["longitude"]),
                        (resource_location["latitude"], resource_location["longitude"]),
                    )
                scored_matches.append((distance if distance is not None else 9999, resource))

            scored_matches.sort(key=lambda item: item[0])
            distance, resource = scored_matches[0]
            allocated.append(
                {
                    "resource_id": resource.get("resource_id", ""),
                    "resource_type": resource.get("type", required_type),
                    "location": resource.get("location", ""),
                    "distance_km": round(distance, 2) if distance != 9999 else None,
                    "status": "assigned",
                    "assigned_to": location,
                }
            )

        return json.dumps(
            {
                "incident_location": location,
                "incident_coordinates": {
                    "latitude": incident["latitude"],
                    "longitude": incident["longitude"],
                },
                "required_types": required_types,
                "allocated_resources": allocated,
                "shortages": shortages,
            },
            indent=2,
        )
