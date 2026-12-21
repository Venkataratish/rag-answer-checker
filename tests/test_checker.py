import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rag_answer_checker.checker import (  # noqa: E402
    check_all,
    check_case,
    content_words,
    looks_like_abstention,
    numbers_in,
)

BASE = {
    "id": "t1",
    "question": "How long to return an item?",
    "sources": [
        {"id": "policy-1",
         "text": "Customers can return unused items within 30 days "
                 "of delivery for a full refund."}
    ],
    "answer": "You can return unused items within 30 days of delivery "
              "for a full refund.",
    "citations": ["policy-1"],
    "should_abstain": False,
}


def check_named(report, name):
    return next(c for c in report["checks"] if c["name"] == name)


class CheckerTests(unittest.TestCase):
    def test_good_answer_passes(self):
        self.assertTrue(check_case(BASE)["passed"])

    def test_wrong_number_fails(self):
        case = dict(BASE, answer=BASE["answer"].replace("30", "90"))
        report = check_case(case)
        self.assertFalse(report["passed"])
        self.assertFalse(check_named(report, "numbers supported")["passed"])

    def test_missing_citation_fails(self):
        report = check_case(dict(BASE, citations=[]))
        self.assertFalse(check_named(report, "has citation")["passed"])
        self.assertFalse(report["passed"])

    def test_made_up_citation_fails(self):
        report = check_case(dict(BASE, citations=["policy-99"]))
        self.assertFalse(check_named(report, "citations exist")["passed"])

    def test_unsupported_claim_fails_grounding(self):
        case = dict(
            BASE,
            answer="Shipping is free worldwide with no minimum spend ever.",
        )
        report = check_case(case)
        self.assertFalse(
            check_named(report, "grounded in cited source")["passed"])

    def test_honest_abstention_passes(self):
        case = dict(BASE, answer="I don't know. The sources do not say.",
                    citations=[], should_abstain=True)
        self.assertTrue(check_case(case)["passed"])

    def test_abstaining_when_answer_exists_fails(self):
        case = dict(BASE, answer="I don't know.", citations=[])
        report = check_case(case)
        self.assertFalse(check_named(report, "abstention")["passed"])

    def test_answering_when_should_abstain_fails(self):
        report = check_case(dict(BASE, should_abstain=True))
        self.assertFalse(check_named(report, "abstention")["passed"])

    def test_abstention_with_bad_citation_fails(self):
        case = dict(BASE, answer="Not enough information.",
                    citations=["nope-1"], should_abstain=True)
        self.assertFalse(check_case(case)["passed"])

    def test_overlap_threshold_can_be_raised(self):
        # A partly reworded answer passes at 0.5 but not at 0.95.
        case = dict(BASE, answer="Unused items can go back within "
                                 "30 days for a refund, no questions asked.")
        self.assertTrue(check_case(case, min_overlap=0.5)["passed"])
        self.assertFalse(check_case(case, min_overlap=0.95)["passed"])

    def test_numbers_ignore_commas(self):
        self.assertEqual(numbers_in("limit is 1,000"), {"1000"})

    def test_content_words_drop_stop_words(self):
        self.assertEqual(content_words("The refund is full"),
                         ["refund", "full"])

    def test_abstention_phrases(self):
        self.assertTrue(looks_like_abstention("I do not know that."))
        self.assertFalse(looks_like_abstention("It is 30 days."))

    def test_sample_file_counts(self):
        path = Path(__file__).resolve().parents[1] / "data" / "sample_cases.json"
        cases = json.loads(path.read_text(encoding="utf-8"))["cases"]
        result = check_all(cases)
        self.assertEqual(result["total"], 6)
        # Only the good answer and the honest abstention pass. The
        # other four are wrong on purpose.
        self.assertEqual(result["passed"], 2)


if __name__ == "__main__":
    unittest.main()
