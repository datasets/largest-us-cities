"""Build data/*.csv from archive/ (Census Bureau city populations).
    python3 scripts/build.py        (standard library only)

census-top-100.csv     the 100 largest places at each census, 1790 to 2020 (fewer before 1840)
annual-estimates.csv   the Bureau's yearly estimates since 2020 for every city that was ever on that list
                       or is among the 100 largest now
cities.csv             one row per city: when it was on the list, its peak and its latest estimate

Checks, all fatal: number of places per census; ranks agree with the populations; every rank agrees with
the working paper's own table 1; every peak to 1990 agrees with its table 23; every place maps to one
city, and every city that still exists to one Census code; no repeated keys; no missing estimate.
"""
import collections, csv, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
ARCHIVE, DATA = ROOT / "archive", ROOT / "data"
SQ_M_PER_SQ_MILE = 2589988.110336
EXPECTED = {1790: 24, 1800: 33, 1810: 46, 1820: 61, 1830: 90}  # places of 2,500 or more; 100 from 1840

STATES = {n: (a, f) for n, a, f in (x.split("|") for x in """Alabama|AL|01;Alaska|AK|02;Arizona|AZ|04;Arkansas|AR|05
California|CA|06;Colorado|CO|08;Connecticut|CT|09;Delaware|DE|10;District of Columbia|DC|11;Florida|FL|12;Georgia|GA|13
Hawaii|HI|15;Idaho|ID|16;Illinois|IL|17;Indiana|IN|18;Iowa|IA|19;Kansas|KS|20;Kentucky|KY|21;Louisiana|LA|22;Maine|ME|23
Maryland|MD|24;Massachusetts|MA|25;Michigan|MI|26;Minnesota|MN|27;Mississippi|MS|28;Missouri|MO|29;Montana|MT|30
Nebraska|NE|31;Nevada|NV|32;New Hampshire|NH|33;New Jersey|NJ|34;New Mexico|NM|35;New York|NY|36;North Carolina|NC|37
North Dakota|ND|38;Ohio|OH|39;Oklahoma|OK|40;Oregon|OR|41;Pennsylvania|PA|42;Rhode Island|RI|44;South Carolina|SC|45
South Dakota|SD|46;Tennessee|TN|47;Texas|TX|48;Utah|UT|49;Vermont|VT|50;Virginia|VA|51;Washington|WA|53
West Virginia|WV|54;Wisconsin|WI|55;Wyoming|WY|56""".replace("\n", ";").split(";"))}
ABBR = {a: n for n, (a, f) in STATES.items()}
FIPS = {f: a for a, f in STATES.values()}

# Slips in the working paper's yearly tables; its own table 1 has the right state or spelling.
SLIPS = {("Lynn", "LA"): ("Lynn", "MA"), ("Harrisburg", "NJ"): ("Harrisburg", "PA"),
         ("Youngstown", "PA"): ("Youngstown", "OH"), ("Patterson", "NJ"): ("Paterson", "NJ")}
# Places that changed name or state.
RENAMED = {("Sherburne town (Nantucket)", "MA"): ("Nantucket", "MA"), ("West Troy town (Watervliet)", "NY"): ("Watervliet", "NY"),
           ("Alexandria", "DC"): ("Alexandria", "VA"), ("Wheeling", "VA"): ("Wheeling", "WV"),
           ("Lafayette city (old)", "LA"): ("Lafayette (old)", "LA"),
           ("Nashville-Davidson", "TN"): ("Nashville", "TN"), ("Lexington-Fayette", "KY"): ("Lexington", "KY"),
           ("Louisville/Jefferson County metro government (balance)", "KY"): ("Louisville", "KY"),
           ("Augusta-Richmond County consolidated government (balance)", "GA"): ("Augusta", "GA"),
           ("Urban Honolulu", "HI"): ("Honolulu", "HI"), ("Boise City", "ID"): ("Boise", "ID"),
           ("Barnstable Town", "MA"): ("Barnstable", "MA"),
           # as spelled in tables 1 and 23, and in the 2000 census file
           ("Nantucket (Sherburne)", "MA"): ("Nantucket", "MA"), ("Watervliet (West Troy)", "NY"): ("Watervliet", "NY"),
           ("West Troy (Watervliet)", "NY"): ("Watervliet", "NY"),
           ("Harrisburgh", "PA"): ("Harrisburg", "PA"), ("Nashville-Davidson (balance)", "TN"): ("Nashville", "TN"),
           ("Augusta-Richmond County (balance)", "GA"): ("Augusta", "GA")}
# Places that no longer exist: (absorbed by, year). From the working paper's notes for individual places.
MERGED = {("Brooklyn", "NY"): ("New York", 1898), ("Williamsburgh", "NY"): ("Brooklyn", 1855),
          ("Allegheny", "PA"): ("Pittsburgh", 1907), ("Kensington", "PA"): ("Philadelphia", 1854),
          ("Moyamensing", "PA"): ("Philadelphia", 1854), ("Northern Liberties", "PA"): ("Philadelphia", 1854),
          ("Southwark", "PA"): ("Philadelphia", 1854), ("Spring Garden", "PA"): ("Philadelphia", 1854),
          ("Charlestown", "MA"): ("Boston", 1874), ("Dorchester", "MA"): ("Boston", 1869), ("Roxbury", "MA"): ("Boston", 1867),
          ("Lafayette (old)", "LA"): ("New Orleans", 1852), ("Georgetown", "DC"): ("Washington", 1895)}
# Cities whose Census name today is not simply the city's name.
CODES = {("Louisville", "KY"): "2148006", ("Nashville", "TN"): "4752006", ("Indianapolis", "IN"): "1836003",
         ("Lexington", "KY"): "2146027", ("Augusta", "GA"): "1304204", ("Honolulu", "HI"): "1571550",
         ("Boise", "ID"): "1608830"}
TYPE = re.compile(r" (city|town|borough|village|township|district|municipality|CDP|"
                  r"metropolitan government \(balance\)|urban county|city \(balance\))$")


def stop(msg):
    raise SystemExit(f"build: {msg}")


def modern(published, state):
    """City name and state today for a place as published."""
    name = published
    if (name, state) not in RENAMED:
        name = TYPE.sub("", name)
    key = SLIPS.get((name, state), (name, state))
    return RENAMED.get(key, key)


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def paper(n):
    return (ARCHIVE / "pop-twps0027" / f"tab{n:02}.txt").read_text(encoding="latin-1").splitlines()


# --- 1790 to 1990: working paper tables 2 to 22 -------------------------------------------------
ENTRY = re.compile(r"(?:^|(?<=\s))(\d{1,3})(?:-?[tT])?\s+([A-Z][^\d|]*?),?\s+([A-Z]{2})\s*\*?\s*(?:\d/)?\s*\.*\s+(\d[\d,]*)(?=\s|$)"
                   r"(?:\s+(\d[\d,]*\.\d)\s+[\d,]+(?=\s|$))?")
census = []
for n in range(2, 23):
    year = 1790 + 10 * (n - 2)
    found = []
    for line in paper(n)[6:]:
        if line.startswith(("*", "1/")):
            break
        for rank, name, state, pop, area in ENTRY.findall(line):
            found.append((int(rank), name.strip(), state, int(pop.replace(",", "")), area.replace(",", "")))
    if len(found) != EXPECTED.get(year, 100):
        stop(f"{year}: {len(found)} places, expected {EXPECTED.get(year, 100)}")
    if f"{year}" not in paper(n)[0]:
        stop(f"table {n} is not {year}: {paper(n)[0]}")
    for rank, name, state, pop, area in found:
        census.append(dict(year=year, rank=rank, published=name, pub_state=state, population=pop, area=area, geoid=""))

# --- 2000 to 2020: Census counts of every place --------------------------------------------------
places = {}
for year in (2000, 2010, 2020):
    rows = {(r["kind"], r["geoid"]): dict(r, population=int(r["population"]), area=int(r["land_area_sq_m"]))
            for r in read(ARCHIVE / f"census-{year}.csv")}
    if year == 2020:
        # The 2020 map layer splits Louisville into the pre-2003 city and the rest of the merged government;
        # the published 2020 count (633,045), like 2010's, is the two together.
        old, rest = rows.pop(("place", "2148000")), rows["place", "2148006"]
        rest["population"] += old["population"]
        rest["area"] += old["area"]
        if rest["population"] != 633045:
            stop(f"Louisville 2020 adds to {rest['population']}, not 633,045")
    places[year] = rows
    top = sorted((r for (kind, g), r in rows.items() if kind != "town"), key=lambda r: -r["population"])[:100]
    for r in top:
        rank = 1 + sum(1 for o in top if o["population"] > r["population"])
        census.append(dict(year=year, rank=rank, published=r["name"], pub_state=FIPS[r["geoid"][:2]], geoid=r["geoid"],
                           population=r["population"], area=f"{r['area'] / SQ_M_PER_SQ_MILE:.1f}"))

for r in census:
    r["city"], r["state"] = modern(r["published"], r["pub_state"])
keys = collections.Counter((r["year"], r["city"], r["state"]) for r in census)
if [k for k, c in keys.items() if c > 1]:
    stop(f"repeated: {[k for k, c in keys.items() if c > 1]}")
for year in sorted({r["year"] for r in census}):
    rows = [r for r in census if r["year"] == year]
    for r in rows:
        want = 1 + sum(1 for o in rows if o["population"] > r["population"])
        if r["rank"] != want:
            stop(f"{year} {r['published']}: rank {r['rank']}, but {want} by population")

# --- check against the working paper's own table 1 (ranks) and table 23 (peaks) ------------------
def by_state(n):
    """Rows of a table laid out under state headings: (state, place, rest of the line)."""
    state, half = None, ""
    for line in paper(n)[6:]:
        if line.strip() in ("Nantucket", "West Troy"):  # name continues on the next line
            half = line.strip()
            continue
        if half:
            line, half = f"{half} {line.strip()}", ""
        head = re.match(r"\s*([A-Z][A-Z ]+[A-Z])(?= \(|\s*$)", line)
        if head:  # "DISTRICT OF" and "COLUMBIA" are on two lines
            state = "DC" if head[1] in ("DISTRICT OF", "COLUMBIA") else STATES[head[1].title()][0]
            continue
        m = re.match(r"([A-Z][^|]*?)\s*\*?\s*(?:1/)?(?:\.+\s*|\s{2,})(?=[-\d(])(\S.*)", line)
        if m and state and not line.startswith(("State and", "Table ", "Source:", "Internet")):
            yield state, m[1], m[2]


mine = {(r["year"], r["city"], r["state"]): r["rank"] for r in census if r["year"] <= 1990}
theirs = {}
for state, name, rest in by_state(1):
    cells = rest.split()
    if len(cells) != 21:
        stop(f"table 1: {state} {name}: {rest}")
    for year, c in zip(range(1790, 2000, 10), cells):
        if c != "-" and not c.startswith("("):
            theirs[(year, *modern(name, state))] = int(re.sub(r"-?[tT]$", "", c))
if mine != theirs:
    stop(f"ranks differ from table 1: {sorted(set(mine.items()) ^ set(theirs.items()))}")

listed = collections.defaultdict(list)
for r in census:
    listed[r["city"], r["state"]].append(r)
peaks = {}  # highest census count up to 1990, at any census, whether or not the city was on the list then
for state, name, rest in by_state(23):
    m = re.search(r"\s(1\d{3})\s+(\d[\d,]*)\s*$", " " + rest)
    if not m:
        stop(f"table 23: {state} {name}: {rest}")
    key = modern(name, state)
    peaks[key] = max(peaks.get(key, (0, 0)), (int(m[2].replace(",", "")), int(m[1])))
for key, rows in listed.items():
    old = [(r["population"], r["year"]) for r in rows if r["year"] <= 1990]
    if old and (key not in peaks or peaks[key][0] < max(old)[0]):
        stop(f"{key}: table 23 peak {peaks.get(key)}, yearly tables {max(old)}")
    if old and peaks[key][1] in [y for _, y in old] and peaks[key] not in old:
        stop(f"{key}: table 23 peak {peaks[key]} not in the yearly tables")
if set(peaks) - set(listed):
    stop(f"only in table 23: {set(peaks) - set(listed)}")

# --- one Census code per city that still exists --------------------------------------------------
by_name = {y: collections.defaultdict(dict) for y in places}
for year, rows in places.items():
    for (kind, geoid), r in rows.items():
        by_name[year][modern(r["name"], FIPS[geoid[:2]])].setdefault(kind, r)
latest_rows = read(ARCHIVE / "estimates.csv")
years = [int(c) for c in latest_rows[0] if c.isdigit()]
if years != list(range(2020, years[-1] + 1)):
    stop(f"estimate years {years}")
estimates = {(r["kind"], r["geoid"]): r for r in latest_rows}


def code(key):
    """(kind, geoid) today. A New England town is its town, not the village that shares its name."""
    if key in CODES:
        return ("cdp" if key == ("Honolulu", "HI") else "place"), CODES[key]
    found = by_name[2020].get(key, {})
    for kind in ("place", "town", "cdp"):
        if kind in found:
            return kind, found[kind]["geoid"]
    stop(f"no 2020 Census code for {key}")


ranks = {}
for y in years:
    pops = sorted((int(r[str(y)]) for r in latest_rows if r["kind"] == "place"), reverse=True)
    ranks[y] = {p: i for i, p in reversed(list(enumerate(pops, 1)))}
extra = {modern(r["name"], STATES[r["state"]][0]) for r in latest_rows if r["kind"] == "place"
         for y in years if ranks[y][int(r[str(y)])] <= 100}
codes = {k: code(k) for k in set(listed) | extra if k not in MERGED}
if len(set(codes.values())) != len(codes):
    stop("two cities share a Census code")
for r in census:
    if not r["geoid"]:
        r["geoid"] = codes[r["city"], r["state"]][1] if (r["city"], r["state"]) in codes else ""
    elif (r["city"], r["state"]) in codes and r["year"] == 2020 and r["geoid"] != codes[r["city"], r["state"]][1]:
        stop(f"code mismatch {r}")

annual = []
for key, (kind, geoid) in sorted(codes.items()):
    # Arlington, Virginia is estimated as a county, which covers the same ground as the census place.
    row = estimates.get(("county", "51013") if geoid == "5103000" else ("place" if kind == "cdp" else kind, geoid))
    if row is None:
        print("no yearly estimate:", key)  # unincorporated places other than Honolulu
        continue
    for y in years:
        pop = int(row[str(y)])
        annual.append([y, *key, geoid, row["name"], pop, ranks[y][pop] if row["kind"] == "place" else ""])
got = {(r[1], r[2]) for r in annual}
if (gap := set(codes) - got - {("Metairie", "LA"), ("Paradise", "NV")}):
    stop(f"no estimate for {gap}")
for y in years:
    if sum(1 for r in annual if r[0] == y and r[6] != "" and r[6] <= 100) != 100:
        stop(f"estimates {y}: not 100 cities ranked 1 to 100")

# --- one row per city ----------------------------------------------------------------------------
now = {(r[1], r[2]): r[5] for r in annual if r[0] == years[-1]}
cities = []
for key, rows in sorted(listed.items()):
    peak = [peaks[key]] if key in peaks else []
    if key in codes:
        for y in places:
            found = by_name[y].get(key, {})
            r = found.get(codes[key][0]) or found.get("place") or found.get("cdp")
            if r:
                peak.append((r["population"], y))
    pop, year = max(peak)
    merged = MERGED.get(key, ("", ""))
    cities.append([*key, codes.get(key, ("", ""))[1], rows[0]["year"], rows[-1]["year"], len(rows),
                   min(r["rank"] for r in rows), year, pop, now.get(key, ""), years[-1] if key in now else "",
                   f"{100 * (now[key] / pop - 1):.1f}" if key in now else "", *merged])


def write(name, header, rows):
    with open(DATA / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print(f"{name}: {len(rows)} rows")


census.sort(key=lambda r: (r["year"], r["rank"], r["city"]))
write("census-top-100.csv", ["year", "rank", "city", "state", "population", "land_area_sq_miles", "name_as_published", "fips"],
      [[r["year"], r["rank"], r["city"], r["state"], r["population"], r["area"], f"{r['published']}, {r['pub_state']}", r["geoid"]]
       for r in census])
annual.sort(key=lambda r: (r[0], -r[5], r[1]))
write("annual-estimates.csv", ["year", "city", "state", "population", "rank", "name_as_published", "fips"],
      [[r[0], r[1], r[2], r[5], r[6], r[4], r[3]] for r in annual])
write("cities.csv", ["city", "state", "fips", "first_census", "last_census", "censuses_on_list", "best_rank", "peak_census",
                     "peak_population", "latest_population", "latest_year", "change_from_peak_pct", "merged_into", "merged_year"], cities)
