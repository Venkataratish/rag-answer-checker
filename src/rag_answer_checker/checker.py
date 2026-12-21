"""Small checks for RAG answers.

This is not a judge model. It only catches the easy, embarrassing
failures: no citation, a citation that does not exist, numbers that
are not in the source, answers that drift away from the source
words, and abstaining when the answer was right there (or the
other way round).
"""

import re

STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been",
    "to", "of", "in", "on", "for", "and", "or", "with", "at",
    "by", "from", "it", "its", "this", "that", "you", "your",
    "we", "our", "can", "will", "if", "so", "as", "do", "does",
}

ABSTAIN_PHRASES = (
    "i don't know",
    "i do not know",
    "not enough information",
    "cannot answer",
    "can't answer",
    "no information",
    "not mentioned",
    "does not say",
    "doesn't say",
)


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def content_words(text):
    return [w for w in words(text) if w not in STOP_WORDS]


def numbers_in(text):
    # Keep 1,000 and 1000 the same, and keep decimals as written.
    found = re.findall(r"\d[\d,]*(?:\.\d+)?", text)
    return {n.replace(",", "") for n in found}


def looks_like_abstention(answer):
    lowered = answer.lower().replace("’", "'")
    return any(phrase in lowered for phrase in ABSTAIN_PHRASES)


def _check(name, passed, detail):
    return {"name": name, "passed": bool(passed), "detail": detail}


def check_case(case, min_overlap=0.5):
    """Run every check on one case and return a plain report dict."""
    answer = case.get("answer", "")
    citations = case.get("citations", [])
    sources = {s["id"]: s["text"] for s in case.get("sources", [])}
    expected_abstain = bool(case.get("should_abstain", False))
    abstained = looks_like_abstention(answer)

    checks = []
    checks.append(_check(
        "abstention",
        abstained == expected_abstain,
        "abstained as expected" if abstained and expected_abstain
        else "answered as expected" if not abstained and not expected_abstain
        else "abstained but the sources had an answer" if abstained
        else "answered but should have abstained",
    ))

    if abstained:
        # No citation needed for an honest "I don't know", but a
        # made-up citation id is still a red flag.
        bad = [c for c in citations if c not in sources]
        checks.append(_check(
            "citations exist", not bad,
            "no bad citation ids" if not bad else f"unknown ids: {', '.join(bad)}",
        ))
        return _report(case, checks)

    checks.append(_check(
        "has citation", len(citations) > 0,
        f"{len(citations)} citation(s)" if citations else "answer cites nothing",
    ))

    bad = [c for c in citations if c not in sources]
    checks.append(_check(
        "citations exist", not bad and len(citations) > 0,
        "all cited ids are real sources" if citations and not bad
        else f"unknown ids: {', '.join(bad)}" if bad
        else "nothing to check",
    ))

    cited_text = " ".join(sources[c] for c in citations if c in sources)

    answer_words = content_words(answer)
    source_words = set(content_words(cited_text))
    if answer_words:
        covered = sum(1 for w in answer_words if w in source_words)
        overlap = covered / len(answer_words)
    else:
        overlap = 0.0
    checks.append(_check(
        "grounded in cited source",
        overlap >= min_overlap,
        f"{overlap:.0%} of answer words appear in the cited source "
        f"(need {min_overlap:.0%})",
    ))

    answer_numbers = numbers_in(answer)
    unsupported = answer_numbers - numbers_in(cited_text)
    checks.append(_check(
        "numbers supported",
        not unsupported,
        "every number is in the cited source" if not unsupported
        else f"not in source: {', '.join(sorted(unsupported))}",
    ))

    return _report(case, checks)


def _report(case, checks):
    return {
        "id": case.get("id", "?"),
        "question": case.get("question", ""),
        "passed": all(c["passed"] for c in checks),
        "checks": checks,
    }


def check_all(cases, min_overlap=0.5):
    reports = [check_case(case, min_overlap) for case in cases]
    passed = sum(1 for r in reports if r["passed"])
    return {"total": len(reports), "passed": passed, "reports": reports}
