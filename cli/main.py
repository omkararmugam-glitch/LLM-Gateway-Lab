import asyncio
import json
from typing import get_args

import httpx
import typer
from rich.console import Console
from rich.progress import track
from rich.table import Table
from rich.text import Text

from app.config import cfg, out
from app.schemas.request import routers

app = typer.Typer(no_args_is_help=True, pretty_exceptions_show_locals=False)
console = Console()


def client():
    return httpx.Client(
        base_url="http://127.0.0.1:8000",
        trust_env=False,
        timeout=60,
        headers={"Authorization": "Bearer " + cfg.gateway_key.get_secret_value()},
    )


def show(data):
    t = Table("Field", "Value", title="SIMULATED • LLM Gateway Lab")
    for k, v in data.items():
        t.add_row(k, Text("N/A" if v is None else str(v)))
    console.print(t)


def get(path):
    try:
        with client() as c:
            r = c.get("/v1/" + path)
            r.raise_for_status()
            show(r.json())
    except httpx.HTTPError as exc:
        console.print("[red]Gateway unavailable or request denied[/]", str(exc))


@app.command()
def status():
    get("status")


@app.command()
def usage():
    get("usage")


@app.command()
def models():
    get("models")


def ask(c, data):
    with c.stream("POST", "/v1/chat/completions", json=data) as r:
        if r.is_error:
            console.print(r.read().decode(), markup=False)
            return
        if not data["stream"]:
            r.read()
            obj = r.json()
            answer = obj["choices"][0]["message"]["content"]
            console.print(answer, markup=False)
            show(obj["gateway"])
            return answer
        answer = ""
        meta = {}
        for line in r.iter_lines():
            if line == "data: [DONE]":
                console.print()
                show(meta)
                return answer
            if line.startswith("data: "):
                chunk = json.loads(line[6:])
                part = chunk["choices"][0]["delta"].get("content", "")
                answer += part
                console.print(part, end="", markup=False, highlight=False)
                meta = chunk.get("gateway")


@app.command()
def chat(
    system: str = "",
    router: str = cfg.default_router,
    cache: bool = True,
    temperature: float = 0,
    max_tokens: int = 256,
    stream: bool = False,
):
    console.print("[bold yellow]SIMULATED • /help for commands[/]")
    initial = [dict(role="system", content=system)] if system else []
    history = initial.copy()
    with client() as c:
        while True:
            try:
                s = console.input("[bold cyan]You > [/]").strip()
                if not s:
                    continue
                cmd, _, v = s.partition(" ")
                if cmd == "/exit":
                    break
                if cmd == "/help":
                    console.print(
                        "/router NAME  /cache  /stream  /temperature NUMBER  /max NUMBER  /reset  /usage  /status  /exit"
                    )
                    continue
                if cmd == "/reset":
                    history = initial.copy()
                    continue
                if cmd in ("/usage", "/status"):
                    get(cmd[1:])
                    continue
                if cmd == "/router":
                    if v in get_args(routers):
                        router = v
                    console.print(router, get_args(routers))
                    continue
                if cmd == "/cache":
                    cache = not cache
                    console.print("Cache", cache)
                    continue
                if cmd == "/stream":
                    stream = not stream
                    console.print("Stream", stream)
                    continue
                if cmd == "/temperature":
                    temperature = float(v)
                    continue
                if cmd == "/max":
                    max_tokens = int(v)
                    continue
                messages = history + [dict(role="user", content=s)]
                result = ask(
                    c,
                    dict(
                        messages=messages,
                        router=router,
                        temperature=temperature,
                        max_tokens=max_tokens,
                        cache=cache,
                        stream=stream,
                    ),
                )
                if result:
                    history = messages + [dict(role="assistant", content=result)]
            except (EOFError, KeyboardInterrupt):
                break
            except (httpx.HTTPError, ValueError) as e:
                console.print("[red]Request failed[/]", str(e))


@app.command()
def train_router():
    from evaluation.train_router import train

    with console.status("Training on simulated answers"):
        result = train()
    show(result)


@app.command()
def summary():
    path = out / "routing.json"
    if not path.exists():
        console.print("Not evaluated")
        return
    t = Table(
        "Router",
        "Scored",
        "Quality",
        "95% CI",
        "Mean USD",
        "Savings",
        "Mean ms",
        "Escalation",
        title="SIMULATED",
    )
    for r in json.loads(path.read_text())["results"]:
        t.add_row(
            r["router"],
            str(r["scored"]),
            f"{r['quality']:.1%}",
            "–".join(f"{x:.1%}" for x in r["quality_ci"]),
            f"{r['mean_cost']:.7f}",
            f"{r['savings_pct']:.1f}%",
            f"{r['mean_ms']:.2f}",
            f"{r['escalated']:.1%}",
        )
    console.print(t)


@app.command()
def evaluate_routers():
    from evaluation.evaluate_routers import evaluate

    with console.status("Simulated routing evaluation"):
        asyncio.run(evaluate())
    summary()


@app.command()
def evaluate_cache():
    from evaluation.evaluate_cache import evaluate

    with console.status("Simulated cache replay"):
        result = asyncio.run(evaluate())
    show(result.iloc[0].to_dict())


@app.command()
def benchmark(count: int = 100, duration: float = 0, warmup: float = 0):
    from load_testing.async_load_test import benchmark as run

    for _ in track([1], description="Simulated load"):
        console.print(asyncio.run(run(count, duration, warmup)).to_string(index=False))


@app.command()
def test_failures():
    from load_testing.failure_test import failures

    console.print("SIMULATED", asyncio.run(failures()).to_string(index=False))


@app.command()
def generate_report():
    from evaluation.generate_report import report

    console.print("SIMULATED", report())


if __name__ == "__main__":
    app()
