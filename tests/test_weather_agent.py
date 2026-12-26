from types import SimpleNamespace as NS

import httpx
import pytest

from assistant import agent
from assistant.weather import get_weather
from tests.fakes import fake_client


def fake_http(results):
    def handler(request):
        if "geocoding" in request.url.host:
            return httpx.Response(200, json={"results": results})
        return httpx.Response(200, json={"current": {"temperature_2m": 25}, "current_units": {}})

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_get_weather():
    place = {"name": "Hyderabad", "latitude": 17.4, "longitude": 78.5}
    assert get_weather("Hyderabad", fake_http([place]))["current"]["temperature_2m"] == 25


def test_unknown_city():
    with pytest.raises(ValueError):
        get_weather("Nowhere", fake_http([]))


def test_tool_loop(monkeypatch):
    monkeypatch.setitem(agent.HANDLERS, "get_weather", lambda city: {"city": city})
    call = NS(type="tool_use", id="t1", name="get_weather", input={"city": "Pune"})
    client = fake_client(
        NS(stop_reason="tool_use", content=[call]),
        NS(stop_reason="end_turn", content=[NS(type="text", text="Done")]),
    )
    messages = [{"role": "user", "content": "Weather in Pune?"}]
    events = list(agent.stream_answer(client, "m", messages))
    assert events == [("tool", "get_weather"), ("text", "Done")]
    assert messages[2]["content"][0]["tool_use_id"] == "t1"


def test_tool_error():
    block = NS(id="t2", name="missing", input={})
    assert agent.run_tool(block)["is_error"]
