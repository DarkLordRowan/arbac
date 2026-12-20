"""Summarize per-worker numerical diagnostics without reading trajectories."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    totals = Counter()
    files = sorted(args.directory.glob("events-*.jsonl"))
    if not files:
        parser.error("no events-*.jsonl logs in directory")
    for filename in files:
        with filename.open(encoding="utf8") as stream:
            for line in stream:
                row = json.loads(line)
                group = (
                    row["method"],
                    json.dumps(row["params"], sort_keys=True),
                    row["backend"],
                    row["precision"],
                    row["status"],
                )
                for operation, kind, module, function, location, count in row["events"]:
                    totals[group + (operation, kind, module, function, location)] += count
                if not row["events"]:
                    totals[group + ("status_only", "", "", "", 0)] += 1
    path = args.directory / "by_site.csv"
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            "method params backend precision status operation kind module function line count".split()
        )
        for key, count in sorted(totals.items()):
            writer.writerow((*key, count))
    print(path)


if __name__ == "__main__":
    main()
