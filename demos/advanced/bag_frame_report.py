"""BagLab 100. Python 3.9+, standard library. Input: one continuous run per CSV."""
import argparse
import csv
import math
import sys
from io import StringIO


def summarize(stream, fps):
    if not math.isfinite(fps) or fps <= 0:
        raise ValueError("fps must be positive and finite")
    reader = csv.DictReader(stream)
    if reader.fieldnames != ["frame", "ms"]:
        raise ValueError("expected header frame,ms")
    values = []
    previous = None
    longest = run = slow = 0
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f"malformed row {reader.line_num}")
        frame = int(row["frame"])
        ms = float(row["ms"])
        if frame < 0 or (previous is not None and frame != previous + 1):
            raise ValueError(f"frame gap or duplicate at {frame}")
        if not math.isfinite(ms) or ms <= 0:
            raise ValueError(f"invalid time at {frame}")
        previous = frame
        run = run + 1 if ms > 1000 / fps else 0
        longest = max(longest, run)
        slow += int(run > 0)
        values.append(ms)
    if not values:
        raise ValueError("no samples")
    values.sort()
    n = len(values)
    return dict(frames=n, fps=round(1000 * n / math.fsum(values), 2),
                p99_ms=values[(99 * n + 99) // 100 - 1], max_ms=values[-1],
                over_budget=slow, longest_run=longest)


def self_test():
    def sample(values):
        data = "frame,ms\n" + "".join(f"{i},{x}\n" for i, x in enumerate(values))
        return summarize(StringIO(data), 60)
    assert sample([12] * 99 + [42]) == dict(
        frames=100, fps=81.3, p99_ms=12, max_ms=42, over_budget=1, longest_run=1)
    assert sample([42, 42] + [12] * 98)["p99_ms"] == 42
    assert sample([42, 12, 42])["longest_run"] == 1
    assert sample([12, 42, 42])["longest_run"] == 2
    for text in ("", "0,0", "1,nan", "0,12\n2,12", "1,9\n1,9", "1,2,3", "1", "0,inf"):
        try:
            summarize(StringIO("frame,ms\n" + text), 60)
        except ValueError:
            continue
        raise AssertionError(text)
    print("12 checks passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?")
    parser.add_argument("--fps", type=float, default=60)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        if not __debug__:
            sys.exit("Run tests without -O")
        self_test()
    elif args.file:
        try:
            with open(args.file, newline="", encoding="utf-8-sig") as handle:
                print(summarize(handle, args.fps))
        except (OSError, ValueError, csv.Error, OverflowError) as error:
            sys.exit(f"invalid run: {error}")
    else:
        parser.error("provide one CSV file or --self-test")
