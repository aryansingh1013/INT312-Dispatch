"""Run from project root with python -m hadoop.news prepare or verify."""
import json
import sys
from pathlib import Path
from collections import Counter
from pipeline import collect, RULES

lab = Path("C:/INT312Lab")
raw = lab / "raw.json"
if sys.argv[1] == "prepare":
    rows = collect()
    if not rows:
        raise SystemExit("No live feeds available")
    raw.write_text(json.dumps(rows), encoding="utf8")
    with (lab / "news.tsv").open("w", encoding="utf8") as out:
        for r in rows:
            print(r["id"], r["hint"], r["title"], r["description"], sep="\t", file=out)
    with (lab / "rules.txt").open("w", encoding="utf8") as out:
        for category, words in RULES.items():
            print(category, words, file=out)
    print(len(rows), Counter(r["source"] for r in rows))
elif sys.argv[1] in ("verify", "publish"):
    publish = sys.argv[1] == "publish"
    rows = json.loads(raw.read_text(encoding="utf8"))
    result = {}
    output = lab / ("yarn-result.tsv" if publish else "result.tsv")
    for line in output.read_text(encoding="utf8").splitlines():
        category, key, *_ = line.split("\t")
        if key in result:
            raise ValueError("Duplicate output ID")
        result[key] = category
    if result != {r["id"]: r["category"] for r in rows}:
        raise ValueError("Missing, extra or misclassified records")
    for r in rows:
        r["category"] = result[r["id"]]
    target = Path("data/hadoop.json") if publish else lab / "hadoop.json"
    if publish:
        for r in rows:
            r.pop("hint", None)
            r["description"] = " ".join(r["description"].split()[:18])
    target.write_text(json.dumps(rows, indent=2), encoding="utf8")
    print(len(rows), "verified", Counter(result.values()))
