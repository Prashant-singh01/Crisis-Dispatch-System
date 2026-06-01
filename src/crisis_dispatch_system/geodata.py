from __future__ import annotations

import math
from functools import lru_cache
from typing import Any

import requests
from geopy.distance import geodesic


KNOWN_LOCATIONS: dict[str, tuple[float, float, str]] = {
    "dehradun": (30.3255646, 78.0436813, "Dehradun, Uttarakhand, India"),
    "rishikesh": (30.086928, 78.267611, "Rishikesh, Uttarakhand, India"),
    "mussoorie": (30.45463, 78.07046, "Mussoorie, Uttarakhand, India"),
    "haridwar": (29.9457, 78.1642, "Haridwar, Uttarakhand, India"),
    "delhi": (28.6139391, 77.2090212, "Delhi, India"),
    "new delhi": (28.6139391, 77.2090212, "New Delhi, India"),
    "mumbai": (19.0760, 72.8777, "Mumbai, Maharashtra, India"),
    "chennai": (13.0827, 80.2707, "Chennai, Tamil Nadu, India"),
    "kolkata": (22.5726, 88.3639, "Kolkata, West Bengal, India"),
    "bengaluru": (12.9716, 77.5946, "Bengaluru, Karnataka, India"),
    "bangalore": (12.9716, 77.5946, "Bengaluru, Karnataka, India"),
    "hyderabad": (17.3850, 78.4867, "Hyderabad, Telangana, India"),
    "jaipur": (26.9124, 75.7873, "Jaipur, Rajasthan, India"),
    "ahmedabad": (23.0225, 72.5714, "Ahmedabad, Gujarat, India"),
    "lucknow": (26.8467, 80.9462, "Lucknow, Uttar Pradesh, India"),
    "patna": (25.5941, 85.1376, "Patna, Bihar, India"),
    "bhopal": (23.2599, 77.4126, "Bhopal, Madhya Pradesh, India"),
    "chandigarh": (30.7333, 76.7794, "Chandigarh, India"),
    "shimla": (31.1048, 77.1734, "Shimla, Himachal Pradesh, India"),
    "srinagar": (34.0837, 74.7973, "Srinagar, Jammu and Kashmir, India"),
}


@lru_cache(maxsize=256)
def geocode_location(location: str) -> dict[str, Any]:
    normalized = location.strip().lower()
    for key, (latitude, longitude, display_name) in KNOWN_LOCATIONS.items():
        if key in normalized:
            return {
                "found": True,
                "location": location,
                "display_name": display_name,
                "latitude": latitude,
                "longitude": longitude,
            }

    response = requests.get(
        "https://nominatim.openstreetmap.org/search",
        params={
            "q": location,
            "format": "jsonv2",
            "limit": 1,
        },
        headers={"User-Agent": "crisis-dispatch-system/1.0"},
        timeout=5,
    )
    response.raise_for_status()
    payload = response.json() or []
    if not payload:
        return {
            "found": False,
            "location": location,
        }

    match = payload[0]
    return {
        "found": True,
        "location": location,
        "display_name": match.get("display_name", location),
        "latitude": float(match["lat"]),
        "longitude": float(match["lon"]),
    }


def distance_km(origin: tuple[float, float], destination: tuple[float, float]) -> float:
    return float(geodesic(origin, destination).km)


def open_meteo_current_weather(latitude: float, longitude: float) -> dict[str, Any]:
    response = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,precipitation,wind_speed_10m,weather_code",
            "timezone": "auto",
        },
        timeout=8,
    )
    response.raise_for_status()
    payload = response.json()
    current = payload.get("current", {})

    temperature = float(current.get("temperature_2m", 0.0))
    precipitation = float(current.get("precipitation", 0.0))
    wind_speed = float(current.get("wind_speed_10m", 0.0))
    weather_code = current.get("weather_code", 0)

    risk = "Low"
    if precipitation >= 15 or wind_speed >= 50:
        risk = "High"
    elif precipitation >= 4 or wind_speed >= 25:
        risk = "Medium"

    return {
        "temperature_c": temperature,
        "precipitation_mm": precipitation,
        "wind_speed_kmh": wind_speed,
        "weather_code": weather_code,
        "risk": risk,
    }


def score_weather_risk(disaster_type: str, weather: dict[str, Any]) -> str:
    temperature = float(weather.get("temperature_c", 0.0))
    precipitation = float(weather.get("precipitation_mm", 0.0))
    wind_speed = float(weather.get("wind_speed_kmh", 0.0))
    base_risk = weather.get("risk", "Low")

    if disaster_type.lower() == "wildfire":
        if wind_speed >= 35 or temperature >= 35:
            return "High"
        if wind_speed >= 20 or temperature >= 30:
            return "Medium"

    if disaster_type.lower() == "flood":
        if precipitation >= 20:
            return "High"
        if precipitation >= 6:
            return "Medium"

    return base_risk
