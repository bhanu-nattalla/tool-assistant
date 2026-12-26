from anthropic import Anthropic, APIError

from assistant.agent import stream_answer
from assistant.config import load_settings


def main() -> None:
    settings = load_settings()
    client = Anthropic(api_key=settings.api_key)
    history: list = []
    while (question := input("\nYou: ").strip()) not in ("", "exit"):
        messages = [*history, {"role": "user", "content": question}]
        try:
            for kind, value in stream_answer(client, settings.model, messages):
                print(value if kind == "text" else f"\n[{value}]\n", end="", flush=True)
            history = messages  # keep only completed turns
        except (APIError, RuntimeError) as exc:
            print("Error:", exc)


if __name__ == "__main__":
    main()
