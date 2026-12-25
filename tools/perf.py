"""동일 문항을 섞어 색인 시작 시간, RSS, 첫 검색과 반복 검색 시간을 기록한다."""

import argparse
import json
import random
import statistics
import sys
from datetime import date
from pathlib import Path
from time import perf_counter

import psutil

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from kyurag.search import Search


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("keyword", "hybrid"), default="keyword")
    parser.add_argument("--rounds", type=int, default=5)
    args = parser.parse_args()
    questions = []
    for group in ("benchmark", "validation", "holdout"):
        questions.extend(
            case[1]
            for case in json.loads(
                (ROOT / "tests" / (group + ".json")).read_text(encoding="utf8")
            )
        )
    rng = random.Random(42)
    today = date(2026, 12, 25)
    start = perf_counter()
    engine = Search(args.mode)
    init = perf_counter() - start

    def measure(q):
        start = perf_counter()
        engine.answer(q, "all", today)
        return (perf_counter() - start) * 1000

    first = [measure(q) for q in questions]
    times = []
    for _ in range(args.rounds):
        rng.shuffle(questions)
        times.extend(measure(q) for q in questions)
    result = {
        "mode": args.mode,
        "init_s": round(init, 3),
        "rss_mib": round(psutil.Process().memory_info().rss / 2**20, 1),
        "first_med_ms": round(statistics.median(first), 3),
        "p50_ms": round(statistics.median(times), 3),
        "p95_ms": round(statistics.quantiles(times, n=100)[94], 3),
        "count": len(times),
    }
    print(json.dumps(result))


if __name__ == "__main__":
    main()
