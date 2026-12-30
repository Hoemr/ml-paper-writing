# Adapted from gulucaptain/Best-Paper-Writing-Skill b9eff99 (CC BY 4.0).
# Local changes: bundled resource paths and diagnostic scope notice.
# See references/bestpaper/README.md and LICENSE-CC-BY-4.0.
#!/usr/bin/env python3
"""Retrieve award-paper exemplars.

  python3 scripts/find_exemplars.py intro.gap              # sentence moves (moves.jsonl); no argument lists moves
  python3 scripts/find_exemplars.py --para contrast --type L1   # paragraphs by main function (paragraphs.jsonl)
  python3 scripts/find_exemplars.py --para list             # list paragraph functions
  python3 scripts/find_exemplars.py --phrases insight -n 5  # sentence frames (phrasebank.csv)
"""
import argparse, csv, json, random
from collections import Counter
from pathlib import Path

EX = Path(__file__).resolve().parents[2] / "references/bestpaper/exemplars"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("move", nargs="?", default="", help="move prefix; empty lists all moves")
    ap.add_argument("--para", help="paragraph function (or 'list')")
    ap.add_argument("--phrases", help="sentence-frame function (or 'list')")
    ap.add_argument("-n", type=int, default=0, help="max examples (random sample); 0 = all")
    ap.add_argument("--type", help="paper type filter, e.g. L1")
    ap.add_argument("--motivation", help="motivation type filter, e.g. failure")
    a = ap.parse_args()
    if a.n < 0:
        ap.error("-n must be nonnegative")

    def sample(recs):
        if not recs:
            ap.error("no matching examples")
        return random.sample(recs, a.n) if a.n and len(recs) > a.n else recs

    if a.para:
        recs = [json.loads(l) for l in (EX / "paragraphs.jsonl").open(encoding="utf-8")]
        if a.para == "list":
            for k, v in sorted(Counter(r["function"] for r in recs).items()):
                print(f"{k:16s} {v}")
            return
        pool = [r for r in recs if r["function"] == a.para
                and (not a.motivation or r.get("motivation_type") == a.motivation)]
        sel = [r for r in pool if not a.type or r["paper_type"] == a.type]
        if a.type and len(sel) < 2 and a.n >= 2:
            others = [r for r in pool if r["paper_type"] != a.type]
            random.shuffle(others)
            seen = {r["paper"] for r in sel}
            fresh, repeat = [], []
            for r in others:
                (repeat if r["paper"] in seen else fresh).append(r)
                seen.add(r["paper"])
            print(f"({len(sel)} matching {a.type} paragraph(s); expanding to other types for {a.para})")
            sel += (fresh + repeat)[:a.n - len(sel)]
        elif a.type and not sel and a.n == 0:
            print(f"(no {a.para} paragraph for {a.type}; showing all types)")
            sel = pool
        chosen = sample(sel)
        print(f"(showing {len(chosen)} paragraph(s); requested {a.n or 'all'})")
        for r in chosen:
            print(f"[{r['function']} · {r['paper_type']} · {r.get('motivation_type')}] {r['paper']} · {r['venue']} {r['year']} · p.{r['page']}")
            print(f"  why: {r['why_good']}\n  {r['text']}\n")
        return
    if a.phrases:
        rows = list(csv.DictReader((EX / "phrasebank.csv").open(encoding="utf-8")))
        if a.phrases == "list":
            for k, v in sorted(Counter(r["function"] for r in rows).items()):
                print(f"{k:16s} {v}")
            return
        for r in sample([r for r in rows if r["function"] == a.phrases]):
            print(f"{r['pattern']}   (papers: {r['n_papers']})\n  e.g. {r['example']} — {r['paper']} · {r['venue']} {r['year']}\n")
        return
    recs = [json.loads(l) for l in (EX / "moves.jsonl").open(encoding="utf-8")]
    if not a.move:
        for k, v in sorted(Counter(r["move"] for r in recs).items()):
            print(f"{k:45s} {v}")
        return
    recs = [r for r in recs if r["move"].startswith(a.move)
            and (not a.type or r["paper_type"] == a.type)
            and (not a.motivation or r["motivation_type"] == a.motivation)]
    for r in sample(recs):
        print(f"[{r['move']}] {r['quote']}\n    — {r['paper']} · {r['venue']} {r['year']} · p.{r['page']}\n")


if __name__ == "__main__":
    main()
