# Tool-Calling Personal Assistant

A chat assistant built on the Claude API. It checks the weather, reads and adds calendar events and searches the web, then streams the answer into a Streamlit page.

## Tools

| Tool | What it does | Runs where | Backed by |
|---|---|---|---|
| `get_weather` | Current weather for a city | Your machine | Open-Meteo (no key) |
| `list_events` | Events between two dates | Your machine | `calendar.json` |
| `add_event` | Saves an event | Your machine | `calendar.json` |
| `web_search` | Searches the web, returns sources | Anthropic's servers | Claude's built-in search |

Built with Python, the Anthropic SDK, Streamlit, httpx, python-dotenv, pytest and uv.

## Setup

```powershell
uv sync
copy .env.example .env   # then add ANTHROPIC_API_KEY
uv run streamlit run app.py
```

Terminal version: `uv run python chat.py`. Tests (offline): `uv run python -m pytest -q`.

Web search must be enabled in the Claude Console and is billed on top of tokens.

## How tool calling works: your first call

Claude never runs your Python. It asks for a tool, your code runs it and returns the result.

Ask: **"What's the weather in Pune?"**

1. **You send the question and the tool definitions.** Each has a name, a description and a JSON schema (see `assistant/weather.py`). Claude uses these to decide what to call.
2. **Claude replies with a request**, with `stop_reason: "tool_use"`:
   ```json
   {"type": "tool_use", "id": "toolu_123", "name": "get_weather", "input": {"city": "Pune"}}
   ```
3. **Your code runs the function.** `run_tool()` looks up the name in `HANDLERS` and calls `get_weather(city="Pune")`.
4. **You send the result back** in a `user` message, with the matching ID:
   ```json
   {"type": "tool_result", "tool_use_id": "toolu_123", "content": "{...weather data...}"}
   ```
5. **Claude writes the answer** from that data. If it needs more tools, the loop repeats (up to 5 turns).

```mermaid
sequenceDiagram
    You->>App: Weather in Pune?
    App->>Claude: question + tool definitions
    Claude-->>App: tool_use get_weather
    App->>Open-Meteo: fetch
    Open-Meteo-->>App: data
    App->>Claude: tool_result
    Claude-->>App: streamed answer
```

The loop is `stream_answer()` in `assistant/agent.py`.

## Design notes

- **Parallel calls:** tools requested in one turn run in a thread pool with a shared 15-second timeout.
- **Errors:** a failed tool is returned with `is_error`, so Claude can explain or retry.
- **History:** only completed turns are kept, so a failed request can't corrupt the chat.
- **Web search:** long turns may return `pause_turn`; the loop resends to continue.

## Project layout

```
app.py         Streamlit UI
chat.py        Terminal UI
hello.py       First streaming call
assistant/     config, agent loop, weather and calendar tools
tests/         Offline tests with a fake Claude client
```

## Demo script

1. "Compare the weather in Hyderabad and Pune." (parallel calls)
2. "Add a project review tomorrow at 3 pm."
3. "What's on tomorrow, and will the weather be an issue in Pune right now?"
4. "What's the latest Python release?" (web search with sources)

## Limits

Current weather only (no forecast), a single local calendar with no edit or delete, and no login.
