import streamlit as st
from anthropic import Anthropic, APIError

from assistant.agent import stream_answer
from assistant.config import load_settings

st.title("Personal Assistant")
st.caption("Weather, calendar and web search, powered by Claude")

try:
    settings = load_settings()
except RuntimeError as exc:
    st.error(str(exc))
    st.stop()

state = st.session_state
state.setdefault("history", [])  # what Claude sees
state.setdefault("shown", [])  # what the page shows

if st.sidebar.button("Clear chat"):
    state.history, state.shown = [], []

for role, text in state.shown:
    st.chat_message(role).markdown(text)

if question := st.chat_input("Ask me something"):
    st.chat_message("user").markdown(question)
    messages = [*state.history, {"role": "user", "content": question}]
    with st.chat_message("assistant"):
        status = st.empty()

        def text_chunks():
            client = Anthropic(api_key=settings.api_key)
            for kind, value in stream_answer(client, settings.model, messages):
                if kind == "tool":
                    status.caption(f"Used tool: {value}")
                else:
                    yield value

        try:
            answer = st.write_stream(text_chunks())
        except (APIError, RuntimeError) as exc:
            st.error(f"Request failed: {exc}")
        else:
            state.history = messages
            state.shown += [("user", question), ("assistant", answer)]
