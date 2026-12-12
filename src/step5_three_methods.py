"""Addım 5: eyni aqreqasiya 3 üsulla: generator, pandas chunksize, DuckDB.

İşə salın:  python src/step5_three_methods.py <ID>
Hər üsul ayrı proses kimi 3 dəfə işləyir (düzgün yaddaş ölçüsü üçün):
müddət = 3 ölçmənin ortası, yaddaş = tracemalloc peak və proses RSS peak.
Daxili rejim:  python src/step5_three_methods.py <ID> --method stream|pandas|duckdb
"""
import collections
import json
import statistics
import subprocess
import sys
import time
import tracemalloc

from common import COL_AMOUNT, COL_CATEGORY, COL_STORE, csv_path, get_id, parse_amount


def peak_rss_mb():
    """Prosesin maksimum RAM-ı (MB). Linux/Mac: resource, Windows: psutil."""
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    except ImportError:
        import psutil
        return psutil.Process().memory_info().peak_wset / 1024 / 1024


def m_stream(sid):
    from step3_stream import aggregate
    totals, bad, _, _ = aggregate(sid)
    return totals, bad


def m_pandas(sid):
    import pandas as pd
    totals = collections.defaultdict(float)
    bad = 0
    # amount-u mətn kimi oxuyuruq ki, EYNİ parse_amount qaydası tətbiq olunsun
    for chunk in pd.read_csv(csv_path(sid), chunksize=200_000, dtype=str, keep_default_na=False):
        amt = chunk[COL_AMOUNT].map(parse_amount)
        bad += int(amt.isna().sum())
        chunk = chunk.assign(_a=amt).dropna(subset=["_a"])
        g = chunk.groupby([COL_CATEGORY, COL_STORE])["_a"].sum()
        for k, v in g.items():
            totals[k] += float(v)
    return dict(totals), bad


def m_duckdb(sid):
    import duckdb
    # Eyni qayda SQL-də: valyuta/boşluq sil, onluq vergül -> nöqtə, minlik vergül sil, TRY_CAST
    cleaned = f"""
    WITH raw AS (
      SELECT {COL_CATEGORY} AS c, {COL_STORE} AS s,
             regexp_replace(trim({COL_AMOUNT}), '[^0-9,.\\-]', '', 'g') AS a
      FROM read_csv('{csv_path(sid)}', header=true, all_varchar=true)
    ), fixed AS (
      SELECT c, s,
        TRY_CAST(CASE WHEN regexp_matches(a, '^-?[0-9]+,[0-9]{{1,2}}$')
                      THEN replace(a, ',', '.') ELSE replace(a, ',', '') END AS DOUBLE) AS v
      FROM raw
    )
    """
    con = duckdb.connect()
    rows = con.execute(cleaned + "SELECT c, s, SUM(v) FROM fixed WHERE v IS NOT NULL GROUP BY c, s").fetchall()
    bad = con.execute(cleaned + "SELECT COUNT(*) FROM fixed WHERE v IS NULL").fetchone()[0]
    return {(c, s): v for c, s, v in rows}, bad


METHODS = {"stream": m_stream, "pandas": m_pandas, "duckdb": m_duckdb}


def run_child(sid, method):
    tracemalloc.start()
    t0 = time.perf_counter()
    totals, bad = METHODS[method](sid)
    elapsed = time.perf_counter() - t0
    _, peak = tracemalloc.get_traced_memory()
    rss_mb = peak_rss_mb()
    out = {c + "||" + s: round(v, 2) for (c, s), v in totals.items()}
    print(json.dumps({"time": elapsed, "tracemalloc_mb": peak / 1024 / 1024,
                      "rss_mb": rss_mb, "bad": bad, "result": out}))


def main():
    sid = get_id()
    if "--method" in sys.argv:
        run_child(sid, sys.argv[sys.argv.index("--method") + 1])
        return
    summary, results = {}, {}
    for m in METHODS:
        runs = []
        for _ in range(3):
            p = subprocess.run([sys.executable, __file__, sid, "--method", m],
                               capture_output=True, text=True, encoding="utf-8", check=True)
            runs.append(json.loads(p.stdout.strip().splitlines()[-1]))
        results[m] = runs[-1]
        summary[m] = (statistics.mean(r["time"] for r in runs),
                      max(r["tracemalloc_mb"] for r in runs),
                      max(r["rss_mb"] for r in runs))
        print(f"{m} bitdi")

    print("\n| Üsul | Müddət (s, 3 ölçmə ortası) | tracemalloc peak (MB) | RSS peak (MB) | Pozuq sətir |")
    print("|---|---:|---:|---:|---:|")
    for m, (t, tm, rss) in summary.items():
        print(f"| {m} | {t:.2f} | {tm:.1f} | {rss:.1f} | {results[m]['bad']} |")
    print("\nQeyd: tracemalloc DuckDB-nin native (C++) yaddaşını görmür; RSS daha dürüst müqayisədir.")

    # Nəticələrin eyniliyi (qəpiyədək)
    base = results["stream"]["result"]
    for m in ("pandas", "duckdb"):
        other = results[m]["result"]
        keys = set(base) | set(other)
        diffs = [(k, base.get(k), other.get(k)) for k in keys
                 if base.get(k) is None or other.get(k) is None
                 or abs(base[k] - other[k]) > 0.01]
        print(f"stream vs {m}: fərqli qrup sayı = {len(diffs)}; pozuq sətir fərqi = "
              f"{results['stream']['bad'] - results[m]['bad']}")
        for d in diffs[:10]:
            print("   ", d)
    print("Fərq varsa: səbəbi (float toplama sırası, parse qaydası) tapıb REPORT.md-də izah edin.")


if __name__ == "__main__":
    main()
