import json
import math
import re

import jsonschema


def check(row, text):
    expected = row["expected_answer"]
    options = row["checker_configuration"]

    def normal(s):
        return " ".join(s.casefold().split())

    try:
        match row["checker_type"]:
            case "exact":
                return text == expected
            case "normalized":
                return normal(text) == normal(expected)
            case "number":
                return math.isclose(float(text), float(expected), abs_tol=1e-5)
            case "json":
                jsonschema.validate(json.loads(text), options["schema"])
                return True
            case "facts":
                return all(
                    re.search(r"\b" + re.escape(normal(f)) + r"\b", normal(text))
                    for f in options["facts"]
                )
            case _:
                return None  # No verified isolation for code execution
    except (ValueError, TypeError, jsonschema.ValidationError):
        return False
