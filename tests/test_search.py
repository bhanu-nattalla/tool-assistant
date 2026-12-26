from types import SimpleNamespace as NS

from assistant import agent
from tests.fakes import fake_client


def test_pause_turn_and_sources():
    cite = NS(url="https://example.com", title="Example")
    client = fake_client(
        NS(stop_reason="pause_turn", content=[]),
        NS(stop_reason="end_turn", content=[NS(type="text", text="Found it", citations=[cite])]),
    )
    events = agent.stream_answer(client, "m", [{"role": "user", "content": "news?"}])
    answer = "".join(value for kind, value in events if kind == "text")
    assert answer == "Found it\n\nSources:\n- Example: https://example.com"
