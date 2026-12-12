# Həftə 1 — Hesabat

Zəhra Abbasova · Tələbə ID: 2026201233 · Qrup: M656tr3

**Data:** `sales_2026201233.csv` — 1 164 127 data sətri (başlıqla 1 164 128, `wc -l`), 48.49 MB; 6 kateqoriya × 4 mağaza = 24 qrup. Bütün müddətlər öz kompüterimdə (Windows, Python 3.13.17) 3 ölçmənin ortasıdır.

## (a) Ən səmərəli format

| Format | Ölçü (MB) | Yazma (s) | Tam oxuma (s) | Yalnız amount (s) |
|---|---:|---:|---:|---:|
| CSV | 48.49 | - | - | - |
| JSON Lines | 116.76 | 5.44 | 1.95 | 1.92 |
| Parquet snappy | 12.00 | 3.89 | 0.17 | < 0.01 |
| Parquet zstd | 6.79 | 3.13 | 0.04 | < 0.01 |

Mənim datamda **Parquet zstd** ən səmərəlidir: CSV-dən 7.1 dəfə, snappy-dən 43% kiçikdir (6.79 vs 12.00 MB), tam oxunması JSON Lines-dan təxminən 49 dəfə sürətlidir (0.04 vs 1.95 s). JSON Lines CSV-dən 2.4 dəfə böyükdür (116.76 vs 48.49 MB), çünki hər sətirdə bütün sütun adları təkrar yazılır. Parquet isə sütunlu saxlayır: metadata-ya görə fayl 12 row group-dan ibarətdir, `amount` sütunu ZSTD ilə sıxılıb və RLE_DICTIONARY kodlaşdırmasından istifadə edir; `amount` birinci row group-da cəmi 282 462 baytdan 217 438 bayta (77%) düşüb, yəni əsas qazanc, çox güman ki, təkrarlanan mətn sütunlarından gəlir (bunu sütun-sütun ölçməmişəm). Yalnız `amount` oxunması Parquet-də saniyənin yüzdə birindən azdır, JSON Lines-da isə 1.92 s, çünki JSON-da hər sətir tam parse olunmalıdır.

## (b) `store`-da vergül

Xam sətir: `5,geyim,"Bakı, Nərimanov",10.95,2026-11-14`. Vergül ehtiva edən sahə dırnaq içinə alınır (CSV standartı), oxuyucu dırnaq daxilindəki vergülü ayırıcı yox, məzmun sayır. Belə sətirlər 291 003 ədəddir. Yoxlama: `csv` modulu ilə 5 sütunlu olmayan sətir **0**, sadə `split(",")` ilə isə **293 500** (291 003-ü mağaza adı, qalan 2 497-si vergüllü amount üzündən), yəni sütunlar sürüşmür, çünki dırnaq oxuyucuya sahənin sərhədini göstərir.

## (c) Ədədə çevrilməyən sətirlər

Adi `float()` **3351** sətirdə (0.288%) uğursuz oldu. Səbəb: `amount` onluq nöqtə əvəzinə vergüllə yazılıb (`18,45`, `7,02`, `28,2`, `104,68`). Bütün formalarda vergüldən sonra 1 və ya 2 rəqəm var (məs. `99,99`: 2161, `9,99`: 693, `99,9`: 238, `999,99`: 163, `9,9`: 81, `999,9`: 15), deməli bu minlik ayırıcı yox, onluq vergüldür. Emal: vergül nöqtə ilə əvəz edilib, hamısı çevrilib (təmizləmədən sonra çevrilməyən: 0). Təsir: bu sətirlərin cəmi 110 340.93-dür, ümumi cəm 38 582 739.86 (0.286%). Onları atsaydım cəm bu qədər az çıxardı; `float()` ilə birbaşa oxusaydım proqram `ValueError` ilə dayanardı.

## Üç üsulun müqayisəsi

| Üsul | Müddət (s) | tracemalloc peak (MB) | RSS peak (MB) |
|---|---:|---:|---:|
| Generator (csv) | 11.10 | 0.5 | 21.6 |
| pandas chunksize | 6.84 | 62.0 | 214.5 |
| DuckDB | 0.67 | 7.2 | 116.4 |

Üç üsulun nəticələri eynidir (24 qrupun hamısı üst-üstə düşür, çevrilməyən sətir 0). Eyni nəticə üçün hər üç üsulda amount mətn kimi oxunub və eyni təmizləmə qaydası tətbiq olunub. DuckDB generatordan 16.6, pandas-dan 10.2 dəfə sürətlidir; generator isə ən az yaddaş istifadə edir (RSS 21.6 MB). Qeyd: generatorun müddəti `tracemalloc` aktiv olarkən ölçülüb, bu Python kodunu yavaşladır; tracemalloc DuckDB-nin native yaddaşını görmür, ona görə RSS-i də verdim. Generatorun Addım 3-dəki tracemalloc peak-i 0.07 MB idi (yalnız 24 qrupun cəmi yaddaşda saxlanır).

## Sınadığım əlavə alətlər

1. `wc -l`, `head -5`, `du -h`: faylı Excel-də açmadan sətir sayını (1 164 128), quruluşunu və ölçüsünü gördüm.
2. `ParquetFile(...).metadata`: faylın 12 row group-dan ibarət olduğunu və `amount` sütunu üçün min (0.2) / max (1423.6) statistikasının faylda saxlandığını gördüm.
3. DuckDB `DESCRIBE`: DuckDB də, pandas da `amount`-u mətn (`VARCHAR` / `str`) təxmin etdi, yəni onluq vergüllü sətirlər tip təxminini pozur; `sold_at`-ı isə yalnız DuckDB `DATE` kimi tanıdı.
