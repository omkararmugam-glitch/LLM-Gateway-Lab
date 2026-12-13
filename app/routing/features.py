import re


def features(q):
    s = q.prompt.lower()
    return dict(
        length=len(s),
        tokens=q.tokens,
        turns=len(q.messages),
        numbers=len(re.findall(r"\d+", s)),
        math=int(bool(re.search(r"[+*/=%]|calculate|compute|solve|double|how many more", s))),
        programming=int(bool(re.search(r"python|function|algorithm|debug", s))),
        block=int(chr(96) * 3 in s),
        reasoning=int(
            bool(re.search(r"\b(if|infer|deduce|explain|why|qualif\w*|reason|summarize)\b", s))
        ),
        structured=int(q.response_format == "json" or "json" in s),
        questions=s.count("?"),
    )
