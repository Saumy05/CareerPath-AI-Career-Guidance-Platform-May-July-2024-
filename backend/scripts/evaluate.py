"""Print the matcher-vs-baseline evaluation as a Markdown table:   python scripts/evaluate.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.evaluation import evaluate  # noqa: E402

r = evaluate()
print(f"{r['personas']} synthetic personas, {r['jobs']} synthetic jobs\n")
print("| Method | Precision@5 | MRR | NDCG@10 |")
print("|---|---|---|---|")
for key, label in (("baseline", "Keyword-overlap baseline"), ("matcher", "CareerPath matcher")):
    m = r[key]
    print(f"| {label} | {m['precision@5']:.3f} | {m['mrr']:.3f} | {m['ndcg@10']:.3f} |")
b, m = r["baseline"], r["matcher"]
print(f"\nChange: precision@5 {m['precision@5'] - b['precision@5']:+.3f} ({(m['precision@5'] / b['precision@5'] - 1) * 100:+.1f}%), "
      f"NDCG@10 {m['ndcg@10'] - b['ndcg@10']:+.3f} ({(m['ndcg@10'] / b['ndcg@10'] - 1) * 100:+.1f}%)")
worse = [p["persona"] for p in r["per_persona"] if p["matcher"]["ndcg@10"] < p["baseline"]["ndcg@10"]]
print(f"Personas where the matcher is worse than the baseline: {', '.join(worse) or 'none'}")
