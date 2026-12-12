"""Ortaq köməkçilər: fayl yolu, sütun adları, amount təmizləmə qaydası, benchmark.

ID-ni mühit dəyişəni ilə verin:  export STUDENT_ID=12345
(və ya hər skripti:  python src/step3_stream.py 12345 )
"""
import csv
import os
import re
import statistics
import sys
import time

DATA_DIR = os.environ.get("DATA_DIR", "data")


def get_id() -> str:
    if len(sys.argv) > 1 and not sys.argv[1].startswith("--"):
        return sys.argv[1]
    sid = os.environ.get("STUDENT_ID")
    if not sid:
        sys.exit("Tələbə ID verilməyib: STUDENT_ID=<ID> və ya arqument kimi ötürün")
    return sid


def csv_path(sid: str) -> str:
    return os.path.join(DATA_DIR, f"sales_{sid}.csv")


# Sütun adları: generatorun başlığına uyğun dəyişin (diagnose.py başlığı göstərir)
COL_CATEGORY = "category"
COL_STORE = "store"
COL_AMOUNT = "amount"

_AMOUNT_NOISE = re.compile(r"[^\d,.\-]")          # valyuta işarəsi, boşluq və s.
_DECIMAL_COMMA = re.compile(r"^-?\d+,\d{1,2}$")   # 12,5  /  1234,50


def parse_amount(raw):
    """Xam mətni float-a çevirir. Alınmırsa None qaytarır (sətir 'pozuq' sayılır).

    QAYDA diagnose.py-nin tapdığı real səbəblərə görə dəqiqləşdirilməlidir.
    Hazırkı qayda: boş/N-A -> None; valyuta/boşluq təmizlənir;
    '12,5' kimi onluq vergül -> nöqtə; '1,234.50' kimi minlik vergül -> silinir.
    """
    if raw is None:
        return None
    s = raw.strip()
    if s == "" or s.lower() in {"na", "n/a", "nan", "null", "none", "-"}:
        return None
    s = _AMOUNT_NOISE.sub("", s)
    if _DECIMAL_COMMA.match(s):
        s = s.replace(",", ".")
    else:
        s = s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        return None


def float_ok(raw) -> bool:
    """Adi float() bu dəyəri çevirə bilirmi?"""
    try:
        float(raw)
        return True
    except (TypeError, ValueError):
        return False


def iter_rows(sid: str):
    """Fayldan sətir-sətir dict generatoru (pandas yoxdur). csv modulu dırnaqlı
    vergülü düzgün emal edir."""
    with open(csv_path(sid), newline="", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def bench(fn, repeats: int = 3):
    """fn-i 3 dəfə işlədir, (orta, hər ölçmə, son nəticə) qaytarır."""
    times, result = [], None
    for _ in range(repeats):
        t0 = time.perf_counter()
        result = fn()
        times.append(time.perf_counter() - t0)
    return statistics.mean(times), times, result
