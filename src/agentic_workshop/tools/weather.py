from __future__ import annotations

from typing import Any

import requests


WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow fall",
    73: "Moderate snow fall",
    75: "Heavy snow fall",
    80: "Rain showers",
    81: "Rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
}


class WeatherError(RuntimeError):
    pass


def get_weather(location: str) -> dict[str, Any]:
    """Fetch current weather for a city name using the free Open-Meteo APIs."""

    geo_response = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": location, "count": 1, "language": "en", "format": "json"},
        timeout=30,
    )
    if not geo_response.ok:
        raise WeatherError(f"Geocoding request failed: {geo_response.status_code} {geo_response.text}")

    geo_data = geo_response.json()
    results = geo_data.get("results") or []
    if not results:
        raise WeatherError(f"No geocoding result found for {location!r}.")

    place = results[0]
    forecast_response = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
            "timezone": "auto",
        },
        timeout=30,
    )
    if not forecast_response.ok:
        raise WeatherError(f"Forecast request failed: {forecast_response.status_code} {forecast_response.text}")

    forecast = forecast_response.json().get("current") or {}
    code = forecast.get("weather_code")
    return {
        "location": place.get("name", location),
        "country": place.get("country"),
        "latitude": place.get("latitude"),
        "longitude": place.get("longitude"),
        "temperature_c": forecast.get("temperature_2m"),
        "humidity_percent": forecast.get("relative_humidity_2m"),
        "wind_speed_kmh": forecast.get("wind_speed_10m"),
        "weather_code": code,
        "weather_label": WEATHER_CODES.get(code, "Unknown"),
    }
