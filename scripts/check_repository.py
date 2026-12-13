import json
from pathlib import Path

from evaluation.generate_dataset import load, records, split


def verify():
    rows = list(records())
    assert len(rows) >= 400 and len({str(r["messages"]) for r in rows}) == len(rows)
    assert json.loads(Path("data/raw/tasks.json").read_bytes()) == rows
    seen = set()
    for k, v in split(rows).items():
        assert load(k) == v
        ids = {
            r[field] for r in v for field in ["template_family_id", "conversation_id", "prompt_id"]
        }
        assert not seen & ids
        seen.update(ids)
        assert len({r["category"] for r in v}) == 8
    print("Dataset OK", len(rows))


if __name__ == "__main__":
    verify()
