"""Draw the stratified validation sample and score the dictionary against human-style codes.

  python 04_validation_sample.py draw    -> validation/sample.jsonl (title+abstract, no dictionary tags)
                                            split into validation/batch_*.jsonl for coders
  python 04_validation_sample.py score   -> reads validation/codes_*.csv, writes
                                            ../../data/journal-taste/validation_metrics.csv

Sample: 40 research articles with an abstract per field group, drawn from 2000-2026
with seed 20261210, stratified equally across three periods so that recent
methods vocabulary is represented.
"""
import csv, gzip, json, os, random, sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from taxonomy import TYPES, classify

HERE = os.path.dirname(os.path.abspath(__file__))
VAL = os.path.join(HERE, "validation"); os.makedirs(VAL, exist_ok=True)
OUTD = os.path.normpath(os.path.join(HERE, "..", "..", "data", "journal-taste"))
CODE_TYPES = [t for t in TYPES if t not in ("methods", "design_science")] + ["methods", "design_science"]


def load_abstracts(ids):
    bf = {}
    p = os.path.join(HERE, "cache", "abstracts_backfill.jsonl.gz")
    if os.path.exists(p):
        try:
            for line in gzip.open(p, "rt", encoding="utf-8"):
                try:
                    r = json.loads(line); bf[r["doi"]] = r["abstract"]
                except json.JSONDecodeError:
                    break
        except EOFError:  # backfill still appending
            pass
    out = {}
    oa = os.path.join(HERE, "cache", "openalex")
    for f in os.listdir(oa):
        for line in gzip.open(os.path.join(oa, f), "rt", encoding="utf-8"):
            try:
                w = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(w, dict) and w.get("id") in ids:
                aii = w.get("aii") or {}
                ab = " ".join(x for _, x in sorted((i, k) for k, v in aii.items() for i in v))
                doi = (w.get("doi") or "").lower().replace("https://doi.org/", "")
                if len(ab.split()) < 40:
                    ab = bf.get(doi, "")
                out[w["id"]] = {"title": w.get("title"), "abstract": ab, "journal": f.split(".")[0], "year": w["year"]}
    return out


def draw():
    rng = random.Random(20261210)
    by = defaultdict(list)
    for r in csv.DictReader(gzip.open(os.path.join(HERE, "cache", "features.csv.gz"), "rt", encoding="utf-8")):
        if r["abs_src"] == "none" or r["field"] == "Practitioner":
            continue
        y = int(r["year"]); per = 0 if y < 2009 else (1 if y < 2018 else 2)
        by[(r["field"], per)].append(r["id"])
    pick = []
    for k in sorted(by):
        n = 14 if k[1] == 2 else 13
        pick += rng.sample(by[k], min(n, len(by[k])))
    ab = load_abstracts(set(pick))
    rows = [{"id": i, **ab[i]} for i in pick if i in ab]
    rng.shuffle(rows)
    with open(os.path.join(VAL, "sample.jsonl"), "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    for b in range(4):
        with open(os.path.join(VAL, f"batch_{b+1}.jsonl"), "w", encoding="utf-8") as fh:
            for r in rows[b::4]:
                fh.write(json.dumps({"id": r["id"], "title": r["title"], "abstract": r["abstract"]}, ensure_ascii=False) + "\n")
    print(len(rows), "papers drawn")


def score():
    sample = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(VAL, "sample.jsonl"), encoding="utf-8")}
    gold, split = {}, {}
    for f in sorted(os.listdir(VAL)):
        if f.startswith("codes_") and f.endswith(".csv"):
            # batches 1-2 were used to revise the dictionary (dev); batches 3-4 are held out (test)
            sp = "dev" if f in ("codes_1.csv", "codes_2.csv") else "test"
            for r in csv.DictReader(open(os.path.join(VAL, f), encoding="utf-8")):
                gold[r["id"]] = set(t.strip() for t in r["types"].split(";") if t.strip())
                split[r["id"]] = sp
    rows = []
    all_gold = gold
    pred = {i: classify(sample[i]["title"], sample[i]["abstract"])[0] for i in all_gold}
    for sp in ("test", "dev", "all"):
      gold = {i: g for i, g in all_gold.items() if sp == "all" or split[i] == sp}
      n = len(gold)
      for t in CODE_TYPES:
          tp = fp = fn = tn = 0
          for i, g in gold.items():
              tags = pred[i]
              p, a = tags[t], t in g
              tp += p and a; fp += p and not a; fn += (not p) and a; tn += (not p) and (not a)
          prec = tp / (tp + fp) if tp + fp else float("nan")
          rec = tp / (tp + fn) if tp + fn else float("nan")
          f1 = 2 * prec * rec / (prec + rec) if tp else float("nan")
          rows.append({"split": sp, "type": t, "n_coded": n, "gold_prev": round((tp + fn) / n, 4), "dict_prev": round((tp + fp) / n, 4),
                       "tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": round(prec, 3), "recall": round(rec, 3),
                       "f1": round(f1, 3) if f1 == f1 else "",
                       "fpr": round(fp / (fp + tn), 4) if fp + tn else ""})
    with open(os.path.join(OUTD, "validation_metrics.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    # inter-coder reliability on the double-coded batch
    rp = os.path.join(VAL, "reliability", "codes_1_coder2.csv")
    if os.path.exists(rp):
        A = {r["id"]: set(t for t in r["types"].split(";") if t) for r in csv.DictReader(open(os.path.join(VAL, "codes_1.csv"), encoding="utf-8"))}
        B = {r["id"]: set(t for t in r["types"].split(";") if t) for r in csv.DictReader(open(rp, encoding="utf-8"))}
        ids = sorted(set(A) & set(B)); rel = []
        for t in CODE_TYPES:
            x = [t in A[i] for i in ids]; y = [t in B[i] for i in ids]; n = len(ids)
            po = sum(a == b for a, b in zip(x, y)) / n; pa = sum(x) / n; pb = sum(y) / n
            pe = pa * pb + (1 - pa) * (1 - pb)
            rel.append({"type": t, "n": n, "coder1": sum(x), "coder2": sum(y), "agreement": round(po, 3),
                        "kappa": round((po - pe) / (1 - pe), 3) if pe < 1 else ""})
        with open(os.path.join(OUTD, "validation_reliability.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, list(rel[0]), lineterminator="\n"); w.writeheader(); w.writerows(rel)
    for r in rows:
        if r["split"] == "all":
            continue
        print(f"{r['split']:5s} {r['type']:18s} gold {r['gold_prev']:.3f} dict {r['dict_prev']:.3f}  P {r['precision']}  R {r['recall']}  F1 {r['f1']}")


if __name__ == "__main__":
    {"draw": draw, "score": score}[sys.argv[1]]()
