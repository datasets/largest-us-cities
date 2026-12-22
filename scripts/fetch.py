"""Download the Census Bureau's city population tables into archive/.
    python3 scripts/fetch.py          (standard library only)
    python3 scripts/fetch.py --all    (also re-download the census files, which no longer change)

archive/pop-twps0027/tabNN.txt   Working Paper 27, tables 1 to 23: 1790 to 1990, as downloaded
archive/census-YYYY.csv          2000, 2010 and 2020 census counts of every city, town and census
                                 designated place of 2,500 people or more in the states and DC, from the Bureau's TIGERweb map
                                 service, plus the New England towns
archive/estimates.csv            the newest yearly city estimates, cut down to whole places, New England
                                 towns and Arlington County (the full file is about 7 MB)
archive/sources.json             URL, bytes, sha256 and date of every download
"""
import csv, datetime, hashlib, io, json, pathlib, sys, time, urllib.error, urllib.parse, urllib.request

ARCHIVE = pathlib.Path(__file__).resolve().parent.parent / "archive"
UA = "datahub-commons-refresh/1.0 (+https://github.com/datasets; hello@datahub.io)"
PAPER = "https://www2.census.gov/library/working-papers/1998/demographics/pop-twps0027/tab{:02}.txt"
TIGER = "https://tigerweb.geo.census.gov/arcgis/rest/services/Census2020/Places_CouSub_ConCity_SubMCD/MapServer"
LAYERS = {2020: (4, 5, 1), 2010: (11, 12, 8), 2000: (17, 18, 14)}  # incorporated places, CDPs, county subdivisions
ESTIMATES = "https://www2.census.gov/programs-surveys/popest/datasets/2020-{0}/cities/totals/sub-est{0}.csv"
NEW_ENGLAND = ("09", "23", "25", "33", "44", "50")
TODAY = datetime.date.today()
FORCE = "--all" in sys.argv


def get(url, missing_ok=False):
    for attempt in range(1, 6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=90) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404 and missing_ok:
                return None
            err = e
        except Exception as e:  # noqa: BLE001 - retry network errors, then fail loudly
            err = e
        if attempt == 5:
            raise SystemExit(f"fetch: {url}: {err}")
        time.sleep(5 * attempt)


log_path = ARCHIVE / "sources.json"
log = {f["name"]: f for f in json.loads(log_path.read_text())["files"]} if log_path.exists() else {}


def record(name, url, body):
    log[name] = {"name": name, "url": url, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
                 "retrieved": TODAY.isoformat()}
    print(f"{name}: {len(body)} bytes")


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


(ARCHIVE / "pop-twps0027").mkdir(parents=True, exist_ok=True)
for n in range(1, 24):
    path = ARCHIVE / "pop-twps0027" / f"tab{n:02}.txt"
    if FORCE or not path.exists():
        body = get(PAPER.format(n))
        path.write_bytes(body)
        record(f"pop-twps0027/{path.name}", PAPER.format(n), body)
        time.sleep(0.3)

for year, layers in LAYERS.items():
    path = ARCHIVE / f"census-{year}.csv"
    if path.exists() and not FORCE:
        continue
    rows = []
    for kind, layer in zip(("place", "cdp", "town"), layers):
        where = "POP100>=2500 AND STATE" + (f" IN ({','.join(repr(s) for s in NEW_ENGLAND)})" if kind == "town" else "<'60'")
        url = f"{TIGER}/{layer}/query?" + urllib.parse.urlencode({
            "where": where, "outFields": "GEOID,NAME,BASENAME,STATE,POP100,AREALAND", "returnGeometry": "false",
            "orderByFields": "GEOID", "f": "json"})
        body = get(url)
        reply = json.loads(body)
        if "error" in reply or reply.get("exceededTransferLimit") or not reply.get("features"):
            raise SystemExit(f"fetch: {url}: {str(reply)[:300]}")
        record(f"census-{year}.csv ({kind})", url, body)
        for a in (f["attributes"] for f in reply["features"]):
            rows.append([kind, a["GEOID"], a["NAME"], a["BASENAME"], int(a["POP100"]), int(a["AREALAND"])])
        time.sleep(0.5)
    write_csv(path, ["kind", "geoid", "name", "basename", "population", "land_area_sq_m"], rows)

# The newest yearly estimates: the file for year Y comes out in the May after it.
for vintage in range(TODAY.year, 2024, -1):
    body = get(ESTIMATES.format(vintage), missing_ok=True)
    if body:
        break
else:
    raise SystemExit("fetch: no estimates file found")
name = f"estimates.csv (cut from sub-est{vintage}.csv)"
for old in [k for k in log if k.startswith("estimates.csv")]:
    del log[old]
record(name, ESTIMATES.format(vintage), body)
table = csv.DictReader(io.StringIO(body.decode("latin-1")))
years = list(range(2020, vintage + 1))
need = {"SUMLEV", "STATE", "COUNTY", "PLACE", "COUSUB", "NAME", "STNAME", *(f"POPESTIMATE{y}" for y in years)}
if need - set(table.fieldnames):
    raise SystemExit(f"fetch: estimates columns changed: missing {sorted(need - set(table.fieldnames))}")
rows = []
for r in table:
    s = r["SUMLEV"]
    if s == "162":
        kind, geoid = "place", r["STATE"] + r["PLACE"]
    elif s == "061" and r["STATE"] in NEW_ENGLAND:
        kind, geoid = "town", r["STATE"] + r["COUNTY"] + r["COUSUB"]
    elif s == "050" and r["STATE"] + r["COUNTY"] == "51013":  # same area as the Arlington CDP
        kind, geoid = "county", "51013"
    else:
        continue
    rows.append([kind, geoid, r["NAME"], r["STNAME"], *(r[f"POPESTIMATE{y}"] for y in years)])
write_csv(ARCHIVE / "estimates.csv", ["kind", "geoid", "name", "state", *years], rows)

log_path.write_text(json.dumps({"userAgent": UA, "files": [log[k] for k in sorted(log)]}, indent=2) + "\n")
