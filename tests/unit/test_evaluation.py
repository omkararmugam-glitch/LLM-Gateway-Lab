import pytest

from app.services.cost_calculator import cost
from evaluation.checkers import check
from evaluation.evaluate_cache import pairs, score
from evaluation.generate_dataset import load
from evaluation.statistics import bootstrap, savings, wilson
from scripts.check_repository import verify


def test_integrity():
    verify()


def test_statistics():
    assert wilson(0, 0) == bootstrap([]) == [None, None]
    assert wilson(5, 10) == pytest.approx([0.2366, 0.7634], abs=0.001)
    assert bootstrap([1, 2], [2, 3]) == [-1, -1]
    assert savings(1, 2) == 50 and savings(1, 0) is None
    assert cost("cheap", 1000000, 0) == 0.2


def test_pairs():
    a, b = [list(pairs(k)) for k in ["validation", "test"]]
    assert not {r["family"] for r in a} & {r["family"] for r in b}
    result = score([dict(r, score=-1, cost=1, latency=1, lookup=0) for r in a], 0.7)
    assert result["wrong_matches"] == 0 and result["bad_source"] == 1


@pytest.mark.parametrize("name", ["train", "validation", "test"])
def test_checkers(name):
    for r in load(name):
        ok = check(r, r["expected_answer"])
        if r["checker_type"] == "code":
            assert ok is None
        else:
            assert ok and not check(r, "invalid answer")
