"""Addım 3: generator ilə sətir-sətir emal (pandas yoxdur).
kateqoriya x mağaza üzrə cəm; pozuq amount-ları say; tracemalloc ilə maksimum yaddaş.

İşə salın:  python src/step3_stream.py <ID>
"""
import collections
import json
import os
import time
import tracemalloc

from common import COL_AMOUNT, COL_CATEGORY, COL_STORE, DATA_DIR, float_ok, get_id, iter_rows, parse_amount


def aggregate(sid: str):
    totals = collections.defaultdict(float)
    bad = 0            # təmizləmədən sonra da çevrilməyən
    n = 0
    stats = {"naive_fail": 0, "repaired_sum": 0.0, "total_sum": 0.0}
    for row in iter_rows(sid):
        n += 1
        raw = row[COL_AMOUNT]
        amt = parse_amount(raw)
        if amt is None:
            bad += 1
            continue
        if not float_ok(raw):          # adi float() uğursuz idi, parse_amount düzəltdi
            stats["naive_fail"] += 1
            stats["repaired_sum"] += amt
        stats["total_sum"] += amt
        totals[(row[COL_CATEGORY], row[COL_STORE])] += amt
    return dict(totals), bad, n, stats


def main():
    sid = get_id()
    tracemalloc.start()
    t0 = time.perf_counter()
    totals, bad, n, stats = aggregate(sid)
    elapsed = time.perf_counter() - t0
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    print(f"sətir: {n}, qrup (kateqoriya x mağaza): {len(totals)}, çevrilməyən: {bad}")
    nf = stats["naive_fail"]
    print(f"adi float() ilə çevrilməyən: {nf} ({nf / n * 100:.3f}%), düzəldildi; hələ də çevrilməyən: {bad}")
    print(f"düzəldilən sətirlərin cəmi: {stats['repaired_sum']:.2f} / ümumi cəm {stats['total_sum']:.2f} "
          f"({stats['repaired_sum'] / stats['total_sum'] * 100:.3f}%) -> bu sətirləri atsaydıq cəm bu qədər az çıxardı")
    print(f"müddət: {elapsed:.2f} s (tracemalloc ilə, yavaşlama var), tracemalloc peak: {peak/1024/1024:.2f} MB")
    for k, v in sorted(totals.items())[:5]:
        print(" ", k, round(v, 2))

    with open(os.path.join(DATA_DIR, f"result_stream_{sid}.json"), "w", encoding="utf-8") as f:
        json.dump({f"{c}||{s}": round(v, 2) for (c, s), v in sorted(totals.items())},
                  f, ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main()
