import json
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import datetime

from assistant.calendar_tool import CALENDAR_TOOLS, add_event, list_events
from assistant.weather import WEATHER_TOOL, get_weather

WEB_SEARCH_TOOL = {"type": "web_search_20250305", "name": "web_search", "max_uses": 3}
TOOLS = [WEATHER_TOOL, *CALENDAR_TOOLS, WEB_SEARCH_TOOL]
HANDLERS = {"get_weather": get_weather, "list_events": list_events, "add_event": add_event}


def run_tool(block) -> dict:
    result = {"type": "tool_result", "tool_use_id": block.id}
    try:
        result["content"] = json.dumps(HANDLERS[block.name](**block.input))
    except Exception as exc:  # report the failure to Claude instead of crashing
        result["content"] = f"Tool failed: {exc}"
        result["is_error"] = True
    return result


def run_tools(blocks: list, timeout: float = 15) -> list:
    pool = ThreadPoolExecutor(max_workers=4)
    futures = [pool.submit(run_tool, b) for b in blocks]
    done, _ = wait(futures, timeout=timeout)
    pool.shutdown(wait=False, cancel_futures=True)  # don't block on stuck tools
    return [
        f.result()
        if f in done
        else {
            "type": "tool_result",
            "tool_use_id": b.id,
            "content": "Tool timed out; it may or may not have completed.",
            "is_error": True,
        }
        for b, f in zip(blocks, futures)
    ]


def with_sources(text: str, sources: dict) -> str:
    if not sources:
        return text
    links = "\n".join(f"- {title}: {url}" for url, title in sources.items())
    return f"{text}\n\nSources:\n{links}"


def stream_answer(client, model: str, messages: list, max_turns: int = 5):
    """Yield ("text", chunk) and ("tool", name) events while answering."""
    system = f"Current local date and time: {datetime.now():%A, %Y-%m-%d %H:%M}."
    sources, wrote, new_turn = {}, False, False
    for _ in range(max_turns):
        with client.messages.stream(
            model=model, max_tokens=4096, system=system, tools=TOOLS, messages=messages
        ) as stream:
            for chunk in stream.text_stream:
                if new_turn and wrote:
                    yield "text", "\n\n"
                new_turn, wrote = False, True
                yield "text", chunk
            response = stream.get_final_message()
        messages.append({"role": "assistant", "content": response.content})
        for block in response.content:
            if block.type == "server_tool_use":
                yield "tool", block.name
            for cite in getattr(block, "citations", None) or []:
                sources[cite.url] = cite.title
        if response.stop_reason == "pause_turn":  # resend so Claude can continue
            continue
        if response.stop_reason != "tool_use":
            if sources:
                yield "text", with_sources("", sources)
            return
        calls = [b for b in response.content if b.type == "tool_use"]
        for call in calls:
            yield "tool", call.name
        messages.append({"role": "user", "content": run_tools(calls)})
        new_turn = True
    raise RuntimeError("Too many tool turns")
