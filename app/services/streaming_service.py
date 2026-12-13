import asyncio
import json


def envelope(p, stream=False):
    return dict(
        id=p["id"],
        model=p["model"],
        object="chat.completion.chunk" if stream else "chat.completion",
    )


def packet(data):
    return "data: " + json.dumps(data) + "\n\n"


async def chunks(g, u, q, p):
    base = envelope(p, True)
    for i in range(0, len(p["text"]), 8):
        await asyncio.sleep(0.003)
        yield packet(
            dict(
                base,
                choices=[
                    dict(index=0, delta=dict(content=p["text"][i : i + 8]), finish_reason=None)
                ],
            )
        )
    yield packet(
        dict(
            base,
            choices=[dict(index=0, delta={}, finish_reason=p["finish_reason"])],
            gateway={k: v for k, v in p.items() if k != "text"},
        )
    )
    yield "data: [DONE]\n\n"
    if p["cache"] == "miss":
        await g.commit(u, q, p)
