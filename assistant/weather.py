import httpx

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

WEATHER_TOOL = {
    "name": "get_weather",
    "description": "Get the current weather for a city. Use for questions about present conditions.",
    "input_schema": {
        "type": "object",
        "properties": {"city": {"type": "string", "description": "City name only, e.g. Hyderabad"}},
        "required": ["city"],
    },
}


def get_weather(city: str, client: httpx.Client | None = None) -> dict:
    owned = client is None
    client = client or httpx.Client(timeout=10)
    try:
        geo = client.get(GEO_URL, params={"name": city, "count": 1})
        geo.raise_for_status()
        results = geo.json().get("results")
        if not results:
            raise ValueError(f"City not found: {city}")
        place = results[0]
        forecast = client.get(
            FORECAST_URL,
            params={
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
                "timezone": "auto",
            },
        )
        forecast.raise_for_status()
        data = forecast.json()
        return {
            "city": place["name"],
            "country": place.get("country"),
            "current": data["current"],
            "units": data["current_units"],
        }
    finally:
        if owned:
            client.close()
