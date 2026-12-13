import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import JSONResponse, RedirectResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from swagger_ui_bundle import swagger_ui_path

from app.config import cfg
from app.core.authentication import user
from app.database.connection import Store
from app.monitoring.logger import event
from app.schemas.request import Chat
from app.services.gateway_service import Gateway
from app.services.streaming_service import chunks, envelope

requests = Counter("lab_requests", "Requests", ["router", "model", "cache"])
latency = Histogram("lab_seconds", "Time to answer")


@asynccontextmanager
async def lifespan(app):
    store = Store()
    await store.init()
    app.state.g = Gateway(store)
    try:
        yield
    finally:
        await store.engine.dispose()


app = FastAPI(title="LLM Gateway Lab (simulated)", lifespan=lifespan, redoc_url=None, docs_url=None)
app.mount("/_swagger", StaticFiles(directory=swagger_ui_path), name="swagger")


@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/docs")


@app.get("/docs", include_in_schema=False)
async def docs():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title,
        swagger_js_url="/_swagger/swagger-ui-bundle.js",
        swagger_css_url="/_swagger/swagger-ui.css",
        swagger_favicon_url="/_swagger/favicon-32x32.png",
        swagger_ui_parameters={"validatorUrl": None},
    )


@app.exception_handler(HTTPException)
@app.exception_handler(RequestValidationError)
async def error(request, exc):
    code = getattr(exc, "status_code", 422)
    rid = uuid.uuid4().hex
    event(id=rid, error=code)
    return JSONResponse(
        {
            "error": {
                "id": rid,
                "code": code,
                "message": getattr(
                    exc, "detail", "Invalid input or unsupported field (tools unsupported)"
                ),
            }
        },
        code,
        headers=getattr(exc, "headers", None),
    )


@app.get("/health")
async def health():
    return {"simulated": True, "alive": True}


@app.get("/ready")
async def ready():
    if len(cfg.gateway_key.get_secret_value()) < 24 or all(
        b.state == "open" for b in app.state.g.manager.circuits.values()
    ):
        raise HTTPException(503, "not ready")
    return {"ready": True, "simulated": True}


@app.get("/v1/models")
async def models(u=Depends(user)):
    return {"simulated": True, "data": [{"id": "mock-" + k} for k in ["cheap", "strong"]]}


@app.get("/v1/usage")
async def usage(u=Depends(user)):
    g = app.state.g
    return dict(
        simulated=True,
        **await g.manager.budget.usage(u),
        activity=g.stats[u],
        similarity=g.cache.sim.method,
        threshold=g.cache.threshold,
    )


@app.get("/v1/status")
async def status(u=Depends(user)):
    data = await usage(u)
    if u == "admin":
        m = app.state.g.manager
        data.update(
            backends={
                k: dict(state=b.state, available=b.state != "open", failures=b.failures)
                for k, b in m.circuits.items()
            },
            counts={k: m.counts[k] for k in ["calls", "failure", "retry", "fallback"]},
        )
    return data


@app.delete("/v1/cache")
async def clear(u=Depends(user)):
    await app.state.g.cache.clear(u)
    return {"cleared": True, "simulated": True}


@app.get("/metrics")
async def metrics(u=Depends(user)):
    if u != "admin":
        raise HTTPException(403, "admin only")
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/v1/chat/completions")
async def chat(q: Chat, request: Request, u=Depends(user)):
    g = app.state.g
    p = await g.run(u, q)
    p["finish_reason"] = "length" if len(p["text"]) >= 4 * q.max_tokens else "stop"
    requests.labels(p["router"], p["model"], p["cache"]).inc()
    latency.observe(p["latency_ms"] / 1000)
    event(**p, error=",".join(p["errors"]) or None)
    headers = {"X-Request-ID": p["id"], "Cache-Control": "no-store"}
    if q.stream:
        return StreamingResponse(
            chunks(g, u, q, p), media_type="text/event-stream", headers=headers
        )
    content = p.pop("text")
    return JSONResponse(
        dict(
            envelope(p),
            choices=[
                dict(
                    index=0,
                    message=dict(role="assistant", content=content),
                    finish_reason=p["finish_reason"],
                )
            ],
            usage=dict(
                prompt_tokens=p["input_tokens"],
                completion_tokens=p["output_tokens"],
                total_tokens=p["input_tokens"] + p["output_tokens"],
            ),
            gateway=p,
        ),
        headers=headers,
    )
