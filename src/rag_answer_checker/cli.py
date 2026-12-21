import json
import sys
from pathlib import Path

from .checker import check_all


def load_cases(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data["cases"] if isinstance(data, dict) else data


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    path = argv[0] if argv else "data/sample_cases.json"
    result = check_all(load_cases(path))

    for report in result["reports"]:
        mark = "PASS" if report["passed"] else "FAIL"
        print(f"\n[{mark}] {report['id']}: {report['question']}")
        for check in report["checks"]:
            tick = "ok " if check["passed"] else "BAD"
            print(f"  {tick} {check['name']}: {check['detail']}")

    print(f"\n{result['passed']}/{result['total']} sample cases passed.")
    print("Sample set is fictional and has wrong answers on purpose.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
