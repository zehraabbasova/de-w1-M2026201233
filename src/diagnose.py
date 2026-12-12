"""Addım 2/3 üçün kəşfiyyat: sətir sayı, ölçü, ədədə çevrilməyən amount-lar və onların səbəbi.

İşə salın:  python src/diagnose.py <ID>
"""
import collections
import os
import re

from common import COL_AMOUNT, csv_path, float_ok, get_id, iter_rows, parse_amount


def shape_of(s: str) -> str:
    """Dəyərin 'formasını' çıxarır: rəqəm->9, hərf->a (səbəbləri qruplaşdırmaq üçün)."""
    s = re.sub(r"\d", "9", s)
    return re.sub(r"[A-Za-z]", "a", s)


def main():
    sid = get_id()
    path = csv_path(sid)
    size_mb = os.path.getsize(path) / 1024 / 1024
    total = naive_fail = unfixable = 0
    shapes = collections.Counter()
    examples = {}
    for row in iter_rows(sid):
        total += 1
        raw = row[COL_AMOUNT]
        if not float_ok(raw):                 # adi float() uğursuz
            naive_fail += 1
            sh = shape_of(raw or "")
            shapes[sh] += 1
            examples.setdefault(sh, []).append(raw)
            if parse_amount(raw) is None:     # təmizləmədən sonra da çevrilmir
                unfixable += 1
    print(f"Fayl: {path}")
    print(f"Ölçü: {size_mb:.2f} MB")
    print(f"Data sətirləri (başlıqsız): {total}")
    print(f"Adi float() ilə çevrilməyən amount: {naive_fail} ({naive_fail / total * 100:.3f}%)")
    print(f"Təmizləmədən sonra da çevrilməyən: {unfixable}")
    for sh, cnt in shapes.most_common(15):
        print(f"  forma {sh!r}: {cnt} sətir, nümunə: {examples[sh][:3]}")


if __name__ == "__main__":
    main()
