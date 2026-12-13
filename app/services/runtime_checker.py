import json


def acceptable(q, text):
    if not text.strip() or any(
        x in text.lower() for x in ["cannot answer", "unknown", "unable to"]
    ):
        return False
    if q.response_format == "json" or "json" in q.prompt.lower():
        try:
            obj = json.loads(text)
            if "json array" in q.prompt.lower() and not isinstance(obj, list):
                return False
        except ValueError:
            return False
    return True
