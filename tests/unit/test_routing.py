import pytest

from app.providers.base import Answer
from app.routing.features import features
from app.routing.router_manager import Router
from app.schemas.request import Chat
from app.services.gateway_service import Manager, infer
from app.services.runtime_checker import acceptable
from evaluation.generate_dataset import load
from evaluation.train_router import request


def test_features():
    r = load("validation")[0]
    q = request(r)
    assert features(q) == features(
        request(dict(r, expected_answer="no", difficulty="hard", category="x"))
    )
    assert "expected_answer" not in features(q)


def test_router(tmp_path):
    q = request(load("validation")[1], router="learned")
    assert "fallback" in Router(tmp_path / "none").decide(q)[1]
    router = Router()
    assert router.model is not None
    p = router.decide(q)[2]
    router.threshold = p
    assert router.decide(q)[0] == "strong"
    router.threshold = 0
    assert router.decide(q)[0] == "cheap"


@pytest.mark.parametrize(
    "strategy", ["always_cheap", "always_strong", "rule_based", "learned", "cascade"]
)
async def test_strategies(strategy):
    q = Chat(router=strategy, messages=[dict(role="user", content="Calculate 3*4")])
    result = await infer(q, "a", Router(), Manager())
    assert result["model"] in ("mock-cheap", "mock-strong") and result["cost"] > 0


async def test_cascade():
    q = Chat(router="cascade", messages=[dict(role="user", content="JSON array")])
    assert not acceptable(q, "{}")

    async def complete(q, tier, attempt):
        return Answer("{}" if tier == "cheap" else "[]", 5, 1)

    m = Manager()
    m.provider.complete = complete
    p = await infer(q, "u", Router(), m)
    assert p["calls"] == ["cheap", "strong"] and p["input_tokens"] == 10 and p["text"] == "[]"
