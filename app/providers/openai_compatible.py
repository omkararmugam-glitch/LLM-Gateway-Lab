"""Explicitly authorized, checkpointed evaluation only."""

import json
import math
from datetime import UTC, date, datetime
from pathlib import Path

import httpx
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.config import cfg, digest, prices
from app.services.cost_calculator import cost

from .base import Answer, Failure


class Credentials(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    real_provider_base_url: str = ""
    real_provider_api_key: SecretStr = SecretStr("")
    cheap_model_name: str = ""
    strong_model_name: str = ""
    real_run_max_requests: int = 0
    real_run_max_tokens: int = 0
    real_run_max_cost_usd: float = 0


class Real:
    def __init__(self, authorized=False, *, transport=None, root=Path("artifacts/real")):
        if authorized is not True or not cfg.allow_real_api_calls or cfg.backend_mode != "real":
            raise PermissionError("Real access disabled")
        s = self.settings = Credentials()
        url = httpx.URL(s.real_provider_base_url)
        self.models = dict(cheap=s.cheap_model_name, strong=s.strong_model_name)
        self.table = prices["real"]
        self.caps = [s.real_run_max_requests, s.real_run_max_tokens, s.real_run_max_cost_usd]
        if (
            url.scheme != "https"
            or not url.host
            or url.userinfo
            or url.query
            or url.fragment
            or not s.real_provider_api_key.get_secret_value()
            or not all(self.models.values())
            or not all(math.isfinite(x) and x > 0 for x in self.caps)
        ):
            raise ValueError("Invalid real provider configuration")
        if not self.table.get("source") or not self.table.get("version"):
            raise ValueError("Pricing provenance required")
        date.fromisoformat(str(self.table["effective_date"]))
        for tier in self.models:
            rates = self.table[tier]
            if (
                len(rates) != 2
                or not all(math.isfinite(x) and x > 0 for x in rates)
                or int(self.table["context_tokens"][tier]) <= 0
            ):
                raise ValueError("Invalid pricing or context bound")
        self.transport = transport
        root.mkdir(exist_ok=True, parents=True)
        self.path = root / "checkpoint.json"
        self.identity = digest([str(url), self.models, self.table])

    def read(self):
        return json.loads(self.path.read_text()) if self.path.exists() else []

    def write(self, rows):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(rows, allow_nan=False))
        tmp.replace(self.path)

    async def complete(self, q, tier, attempt=0):
        from filelock import FileLock

        with FileLock(str(self.path) + ".lock", timeout=0):
            rows = self.read()
            key = digest([self.identity, tier, q.model_dump()])
            for row in rows:
                if row["key"] == key and "answer" in row:
                    return Answer(**row["answer"])
            bound = int(self.table["context_tokens"][tier])
            charge = bound * max(self.table[tier]) / 1e6
            if (
                len(rows) + 1 > self.caps[0]
                or sum(r["tokens"] for r in rows) + bound > self.caps[1]
                or sum(r["charge"] for r in rows) + charge > self.caps[2]
            ):
                raise PermissionError("Real run cap")
            row = dict(
                key=key,
                tier=tier,
                model=self.models[tier],
                tokens=bound,
                charge=charge,
                status="uncertain",
                date=datetime.now(UTC).isoformat(),
            )
            rows.append(row)
            self.write(rows)
            s = self.settings
            async with httpx.AsyncClient(
                transport=self.transport, trust_env=False, timeout=30
            ) as client:
                r = await client.post(
                    s.real_provider_base_url.rstrip("/") + "/chat/completions",
                    headers={
                        "Authorization": "Bearer " + s.real_provider_api_key.get_secret_value()
                    },
                    json=dict(
                        model=self.models[tier],
                        messages=q.history,
                        temperature=q.temperature,
                        max_tokens=q.max_tokens,
                    ),
                )
            if r.status_code == 429:
                row.update(status="rate limited", retry_after=r.headers.get("Retry-After"))
                self.write(rows)
                raise Failure("rate limited, stop and resume later")
            r.raise_for_status()
            obj = r.json()
            usage = obj["usage"]
            i, o = int(usage["prompt_tokens"]), int(usage["completion_tokens"])
            billed = usage.get("billed_cost_usd")
            if min(i, o) < 0 or i + o > bound or (billed is not None and not 0 <= billed <= charge):
                raise Failure("provider outside configured bounds")
            ans = Answer(
                obj["choices"][0]["message"]["content"], i, o, simulated=False, billed=billed
            )
            estimate = cost(tier, i, o, self.table)
            row.update(
                status="complete",
                answer=vars(ans),
                tokens=i + o,
                estimated=estimate,
                charge=max(estimate, billed or 0),
            )
            self.write(rows)
            return ans
