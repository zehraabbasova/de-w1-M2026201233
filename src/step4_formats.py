"""Addım 4: CSV -> JSON Lines, Parquet (snappy), Parquet (zstd).
Cədvəl: fayl ölçüsü, yazma müddəti, tam oxunma, yalnız amount oxunması (hər biri 3 ölçmənin ortası).

İşə salın:  python src/step4_formats.py <ID>
Nəticə: data/formats_<ID>.md  (markdown cədvəl, REPORT.md-yə köçürün)
"""
import json
import os

import pyarrow as pa
import pyarrow.parquet as pq

from common import COL_AMOUNT, DATA_DIR, bench, csv_path, get_id, iter_rows, parse_amount

BATCH = 100_000


def cleaned_rows(sid):
    for row in iter_rows(sid):
        row[COL_AMOUNT] = parse_amount(row[COL_AMOUNT])  # pozuq -> None (null)
        yield row


def write_jsonl(sid, out):
    with open(out, "w", encoding="utf-8") as f:
        for row in cleaned_rows(sid):
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_parquet(sid, out, codec):
    writer = None
    batch = []

    def flush():
        nonlocal writer, batch
        if not batch:
            return
        cols = {k: [r[k] for r in batch] for k in batch[0]}
        cols[COL_AMOUNT] = pa.array(cols[COL_AMOUNT], type=pa.float64())
        table = pa.table(cols)
        if writer is None:
            writer = pq.ParquetWriter(out, table.schema, compression=codec)
        writer.write_table(table)
        batch = []

    for row in cleaned_rows(sid):
        batch.append(row)
        if len(batch) >= BATCH:
            flush()
    flush()
    if writer:
        writer.close()


def read_jsonl_full(path):
    n = 0
    with open(path, encoding="utf-8") as f:
        for line in f:
            json.loads(line)
            n += 1
    return n


def read_jsonl_amount(path):
    s = 0.0
    with open(path, encoding="utf-8") as f:
        for line in f:           # JSONL-də sütun seçmək olmur: hər sətir tam parse olunur
            a = json.loads(line)[COL_AMOUNT]
            if a is not None:
                s += a
    return s


def main():
    sid = get_id()
    os.makedirs(DATA_DIR, exist_ok=True)
    targets = {
        "JSON Lines": (os.path.join(DATA_DIR, f"sales_{sid}.jsonl"),
                       lambda p: write_jsonl(sid, p), read_jsonl_full, read_jsonl_amount),
        "Parquet snappy": (os.path.join(DATA_DIR, f"sales_{sid}_snappy.parquet"),
                           lambda p: write_parquet(sid, p, "snappy"),
                           lambda p: pq.read_table(p).num_rows,
                           lambda p: pq.read_table(p, columns=[COL_AMOUNT]).num_rows),
        "Parquet zstd": (os.path.join(DATA_DIR, f"sales_{sid}_zstd.parquet"),
                         lambda p: write_parquet(sid, p, "zstd"),
                         lambda p: pq.read_table(p).num_rows,
                         lambda p: pq.read_table(p, columns=[COL_AMOUNT]).num_rows),
    }

    csv_mb = os.path.getsize(csv_path(sid)) / 1024 / 1024
    rows = [("CSV (başlanğıc)", csv_mb, None, None, None)]
    for name, (path, writer, full, only) in targets.items():
        w, _, _ = bench(lambda: writer(path))
        f_, _, _ = bench(lambda: full(path))
        a, _, _ = bench(lambda: only(path))
        rows.append((name, os.path.getsize(path) / 1024 / 1024, w, f_, a))
        print(f"{name} hazırdır")

    def fmt(x):
        return "-" if x is None else f"{x:.2f}"

    lines = ["| Format | Ölçü (MB) | Yazma (s) | Tam oxuma (s) | Yalnız amount (s) |",
             "|---|---:|---:|---:|---:|"]
    for n, mb, w, f_, a in rows:
        lines.append(f"| {n} | {mb:.2f} | {fmt(w)} | {fmt(f_)} | {fmt(a)} |")
    out = "\n".join(lines)
    print(out)
    with open(os.path.join(DATA_DIR, f"formats_{sid}.md"), "w", encoding="utf-8") as f:
        f.write(out + "\n")


if __name__ == "__main__":
    main()
