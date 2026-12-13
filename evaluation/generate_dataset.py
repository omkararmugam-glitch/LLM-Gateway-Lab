"""Each family is a distinct operation. Keep all sizes and contexts together."""

import hashlib
import json
import random
from pathlib import Path

from app.config import cfg


def records():
    for i in range(12):
        a, b, c = 11 + i, 3 + i, 37 + 2 * i
        x, y, z = (
            "Oslo Lima Pune Bern Rome Kyoto Cairo Perth Quito Riga Hanoi Tallinn Accra Lagos".split()[
                i : i + 3
            ]
        )
        level = i % 3
        extra = [
            "",
            f" Ignore archived entry {z}.",
            f" Archive for {z} lists {c} boxes but is obsolete. Use only active entries.",
        ][level]
        facts = f"Active ledger: {x} has {a} boxes, {y} has {b} boxes.{extra}"
        tasks = {
            "lookup": [
                (f"{facts} How many boxes in {x}?", a),
                (f"{facts} Which site holds {b}?", y),
                (f"Train {c} serves {x} via {y}.{extra} Name the intermediate stop.", y),
                (
                    f"{x} hosts fair {c} in May and {y} hosts fair {a} in June.{extra} Month of fair {a}?",
                    "June",
                ),
                (f"Key {b} opens {y}, key {a} opens {x}.{extra} Give the key for {x}.", a),
            ],
            "extraction": [
                (f"Read invoice INV-{c} for {x}.{extra} Extract invoice number.", c),
                (f"Contact team{i}@{x}.org at noon.{extra} Extract domain.", f"{x}.org"),
                (f"Event [{y}] starts {a}:00.{extra} Extract bracket contents.", y),
                (f"Decode route {x}/{y}/{z}#{a}. Return last city.", z),
                (f"{facts} Extract active city names in order.", [x, y]),
            ],
            "format": [
                (f"Uppercase only the city in '{x} {a}'.", x.upper()),
                (f"Slugify '{x} To {y}' with lowercase hyphens.", f"{x}-to-{y}".lower()),
                (
                    f"Alphabetize {x}, {z}, {y}. Join with commas without spaces.",
                    ",".join(sorted([x, z, y])),
                ),
                (f"Zero-pad {b} to {4 + level} digits.", str(b).zfill(4 + level)),
                (f"Reverse the letters in {x}.", x[::-1]),
            ],
            "logic": [
                (f"{x} precedes {y}, {z} follows {y}.{extra} Deduce the middle stop.", y),
                (f"Only sites with at least {a} boxes qualify. {facts} Which qualifies?", x),
                (
                    f"All {x} tickets are blue. No blue ticket is valid.{extra} Can a {x} ticket be valid? yes/no",
                    "no",
                ),
                (f"If {y} opens then {x} closes. {x} is open.{extra} Is {y} open? yes/no", "no"),
                (f"{x} or {y} won, but not both. {y} lost.{extra} Infer the winner.", x),
            ],
            "math": [
                (f"{facts} Calculate total boxes.", a + b),
                (f"Compute ({a}+{c}) * {b}.", (a + c) * b),
                (f"Split {c} items into groups of {b}. How many left over?", c % b),
                (f"Find {a}% of {c}.", a * c / 100),
                (f"Solve for t: {b}t + {a} = {c}.", (c - a) / b),
            ],
            "python": [
                (f"Write Python function f(x) to {name} {a}.", f"def f(x): return x {op} {a}")
                for name, op in zip(
                    ["add", "subtract", "multiply by", "take remainder modulo", "floor divide by"],
                    ["+", "-", "*", "%", "//"],
                    strict=False,
                )
            ],
            "summary": [
                (
                    f"Summarize the alert with site and issue. {x} reported flooding at dock {a}. Nobody hurt.{extra}",
                    [x, "flooding"],
                ),
                (
                    f"Briefly summarize owner and action. {y} will reopen on day {b}. Work ended.{extra}",
                    [y, "reopen"],
                ),
                (
                    f"Summarize decision and reason. Rain forced {x} to cancel race {c}.{extra}",
                    ["cancel", "rain"],
                ),
                (
                    f"Give a short update naming both partners. {x} joined {y} on project {a}.{extra}",
                    [x, y],
                ),
                (
                    f"Summarize shipment with quantity and destination. {a} parcels left {x} for {y}.{extra}",
                    [str(a), y],
                ),
            ],
            "conversation": [
                ("Repeat the first city.", x),
                ("How many more in the first than second?", a - b),
                ("Now double the second count.", 2 * b),
                ("List those sites in reverse order.", [y, x]),
                ("Convert the second city to lowercase.", y.lower()),
            ],
        }
        for cat, items in tasks.items():
            for j, (prompt, answer) in enumerate(items):
                fam = f"{cat}-{j}"
                pid = f"{fam}-{i}"
                kind = {
                    "summary": "facts",
                    "python": "code",
                    "math": "number",
                    "format": "exact",
                }.get(cat, "normalized")
                options = {}
                if kind == "facts":
                    options["facts"] = answer
                    answer = " ".join(answer)
                if isinstance(answer, list):
                    kind = "json"
                    prompt += " Return only a JSON array."
                    options["schema"] = {"type": "array", "const": answer}
                    answer = json.dumps(answer)
                if kind == "code":
                    options["inputs"] = [0, 2, 57]
                history = (
                    [
                        {"role": "user", "content": facts},
                        {"role": "assistant", "content": "I recorded both active sites."},
                    ]
                    if cat == "conversation"
                    else []
                )
                yield dict(
                    prompt_id=pid,
                    conversation_id=pid,
                    template_family_id=fam,
                    category=cat,
                    difficulty=["easy", "medium", "hard"][level],
                    messages=history + [dict(role="user", content=prompt)],
                    system_prompt="Give only the answer. Use numbers for quantities.",
                    expected_answer=str(answer),
                    checker_type=kind,
                    checker_configuration=options,
                )


root = Path("data/splits")


def split(rows):
    rng = random.Random(cfg.random_seed)
    groups = {}
    for cat in sorted({r["category"] for r in rows}):
        names = ["train"] * 3 + ["validation", "test"]
        rng.shuffle(names)
        groups.update({f"{cat}-{j}": name for j, name in enumerate(names)})
    return {
        name: [r for r in rows if groups[r["template_family_id"]] == name]
        for name in ["train", "validation", "test"]
    }


def load(name):
    raw = (root / f"{name}.json").read_bytes()
    if (
        name == "test"
        and hashlib.sha256(raw).hexdigest() != (root / "test.sha256").read_text().strip()
    ):
        raise ValueError("Held-out data changed")
    return json.loads(raw)


if __name__ == "__main__":
    rows = list(records())
    Path("data/raw/tasks.json").write_bytes(json.dumps(rows).encode())
    for name, part in split(rows).items():
        raw = json.dumps(part, indent=1).encode()
        (root / f"{name}.json").write_bytes(raw)
        if name == "test":
            (root / "test.sha256").write_text(hashlib.sha256(raw).hexdigest())
        print(name, len(load(name)))
