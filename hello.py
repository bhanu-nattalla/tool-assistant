from anthropic import Anthropic

from assistant.config import load_settings


def main() -> None:
    settings = load_settings()
    client = Anthropic(api_key=settings.api_key)
    with client.messages.stream(
        model=settings.model,
        max_tokens=1024,
        messages=[{"role": "user", "content": "Say hello in one sentence."}],
    ) as stream:
        for text in stream.text_stream:
            print(text, end="", flush=True)
    print()


if __name__ == "__main__":
    main()
