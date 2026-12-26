from contextlib import nullcontext
from types import SimpleNamespace as NS


def fake_client(*replies):
    queue = iter(replies)

    def stream(**_):
        reply = next(queue)
        chunks = [b.text for b in reply.content if b.type == "text"]
        return nullcontext(NS(text_stream=chunks, get_final_message=lambda: reply))

    return NS(messages=NS(stream=stream))
