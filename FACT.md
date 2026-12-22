# Fact sheet (excluded from DataHub sync)

St. Louis 575,238 (1900, rank 4), 856,796 (1950), 278,144 (2025): -67.5%. Detroit 1,849,568 (1950) to 649,095: -64.9%. Cleveland 914,808 to 363,608: -60.3%. Pittsburgh 676,806 to 307,632: -54.5%. Buffalo 580,132 to 274,613: -52.7%. Next: New Orleans -42.3% (peak 1960). Land area 1950 to 2020, square miles: St. Louis 61.0/61.7, Detroit 139.6/138.7, Cleveland 75.0/77.7, Pittsburgh 54.2/55.4, Buffalo 39.4/40.4. Detroit yearly: 634,219 (2022, the low), 637,452, 644,035, 649,095 (2025).

Top ten 1900: New York, Chicago, Philadelphia, St. Louis, Boston, Baltimore, Cleveland, Buffalo, San Francisco, Cincinnati. Top ten 2020: New York, Los Angeles, Chicago, Houston, Phoenix, Philadelphia, San Antonio, San Diego, Dallas, San Jose.

Over a million: 5 at the 1950 census, 10 at 2020, 12 in the 2025 estimates. Fort Worth 918,915 (2020) and 1,028,117 (2025); Jacksonville 949,611 and 1,017,689; Austin 961,855 and 1,002,632; San Jose 1,013,240 and 989,814.

On the list at all 24 censuses: Baltimore, Boston, New York, Norfolk, Philadelphia. Houston 17.4 square miles (1910), 640.4 (2020); St. Louis 61.4 and 61.7. New York 1,515,301 (1890), 3,437,202 (1900); Brooklyn 806,343, rank 4 (1890). Honolulu 371,657 on 85.8 square miles (2000), 337,256 on 60.5 (2010).

Checks: every rank 1790 to 1990 matches the working paper's table 1 and every peak its table 23 (in build.py). Compared once by hand on 22 December 2026: 2000 counts match Census table PHC-T-5, except Indianapolis, Nashville and Augusta, where that table gives the whole consolidated government and we use the "balance", as the working paper does; 2010 counts match the 2010 Gazetteer. Louisville 2020: the map service splits it into 246,161 and 386,884, which add to the published 633,045.

Print the values:

```
python3 - <<'P'
import csv
R = lambda n: list(csv.DictReader(open(f"data/{n}.csv")))
c, a, k = R("census-top-100"), R("annual-estimates"), R("cities")
last = max(r["year"] for r in a)
print("fallen:", [(r["city"], r["peak_census"], r["peak_population"], r["latest_population"], r["change_from_peak_pct"]) for r in sorted((r for r in k if r["change_from_peak_pct"] and int(r["peak_population"]) >= 500000), key=lambda r: float(r["change_from_peak_pct"]))[:14]])
for y in ("1900", "2020"): print(y, [r["city"] for r in c if r["year"] == y][:10])
for y in ("1950", "2020"): print(y, "over a million:", sum(int(r["population"]) >= 1000000 for r in c if r["year"] == y))
print(last, "over a million:", [(r["city"], r["population"]) for r in a if r["year"] == last and int(r["population"]) >= 950000])
print("all 24 censuses:", [r["city"] for r in k if r["censuses_on_list"] == "24"])
for n in ("St. Louis", "Detroit", "Cleveland", "Pittsburgh", "Buffalo", "Houston", "New York", "Brooklyn", "Honolulu"): print(n, [(r["year"], r["rank"], r["population"], r["land_area_sq_miles"]) for r in c if r["city"] == n and r["year"] in ("1890", "1900", "1910", "1950", "2000", "2010", "2020")])
print("Detroit yearly:", [(r["year"], r["population"]) for r in a if r["city"] == "Detroit"])
P
```
