# Qərar jurnalı (ID: 2026201233)

## 1. CSV-ni `csv` modulu ilə oxumaq
- **Seçdim:** `csv.DictReader` (generator kimi).
- **Rədd etdim:** `line.split(",")`.
- **Niyə:** mənim datamda 291 003 sətirdə `store` dırnaqlı vergüllü dəyərdir (`"Bakı, Nərimanov"`). `csv` modulu ilə 5 sütunlu olmayan sətir 0, `split` ilə isə 293 500 idi, yəni split sütunları sürüşdürərdi.

## 2. Onluq vergüllü amount-lar
- **Seçdim:** vergülü nöqtə ilə əvəz edib sətri saxlamaq.
- **Rədd etdim:** sətri atmaq və ya `float()` xətası ilə dayandırmaq.
- **Niyə:** 3351 sətir (0.288%) belə idi və hamısında vergüldən sonra 1-2 rəqəm var, yəni onluq vergüldür. Onları atsaydım cəm 110 340.93 (0.286%) az çıxardı.

## 3. Saxlama formatı: Parquet zstd
- **Seçdim:** Parquet (zstd).
- **Rədd etdim:** JSON Lines və Parquet snappy.
- **Niyə:** zstd 6.79 MB, snappy 12.00 MB, JSON Lines 116.76 MB; tam oxuma 0.04 s vs 0.17 s vs 1.95 s. Mənim datamda zstd hətta yazmada da daha sürətli çıxdı (3.13 s vs 3.89 s).

## 4. Təkrar istifadə üçün aqreqasiya üsulu
- **Seçdim:** DuckDB (0.67 s).
- **Rədd etdim:** pandas chunksize (6.84 s, RSS 214.5 MB) və generator (11.10 s).
- **Niyə:** sürət baxımından DuckDB ən yaxşıdır. Amma yaddaş əsas məhdudiyyət olsaydı, generator (RSS 21.6 MB) daha uyğun olardı.

## 5. Üç üsulda eyni təmizləmə qaydası
- **Seçdim:** pandas-da `dtype=str`, DuckDB-də `all_varchar=true` ilə oxuyub eyni qaydanı tətbiq etmək.
- **Rədd etdim:** tipi avtomatik təxmin etdirmək.
- **Niyə:** DESCRIBE göstərdi ki, hər iki alət `amount`-u mətn kimi təxmin edir (VARCHAR / str), avtomatik təxmin etsəydim nəticələr müqayisə olunmazdı.
