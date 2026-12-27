"""Turn the raw Airbnb search results into data.js for the page.

Usage: python3 scripts/build.py
Reads data/listings_raw.json (Presidents' Day weekend) and
data/listings_other.json (nearby weekends), writes data.js.
"""
import json, math, os, re, statistics

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAVENWORTH = (47.5962, -120.6615)
TOWNS = {
    "Leavenworth": (47.5962, -120.6615), "Peshastin": (47.5712, -120.6012),
    "Cashmere": (47.5223, -120.4698), "Wenatchee": (47.4235, -120.3103),
    "Plain": (47.7626, -120.6562), "Lake Wenatchee": (47.8090, -120.7290),
    "Stevens Pass": (47.7448, -121.0890), "Skykomish": (47.7093, -121.3601),
    "Index": (47.8207, -121.5551), "Gold Bar": (47.8568, -121.6968),
    "Cle Elum": (47.1954, -120.9392), "Roslyn": (47.2235, -120.9931),
    "Ronald": (47.2357, -121.0240), "Easton": (47.2371, -121.1787),
    "Snoqualmie Pass": (47.3923, -121.4001), "North Bend": (47.4957, -121.7868),
    "Winthrop": (48.4779, -120.1862), "Twisp": (48.3635, -120.1223),
    "Mazama": (48.5921, -120.4040), "Chelan": (47.8410, -120.0168),
    "Manson": (47.8849, -120.1584), "Entiat": (47.6760, -120.2084),
    "Ellensburg": (46.9965, -120.5478), "Blewett Pass": (47.335, -120.578),
    "Mission Ridge": (47.292, -120.398),
}
PD = ["2027-02-12_2027-02-15", "2027-02-12_2027-02-14", "2027-02-13_2027-02-15"]
OTHER = ["2027-01-29_2027-01-31", "2027-02-05_2027-02-07", "2027-02-19_2027-02-21",
         "2027-02-26_2027-02-28", "2027-03-05_2027-03-07"]


def miles(a, b):
    p = math.pi / 180
    x = (math.sin((a[0] - b[0]) * p / 2) ** 2
         + math.cos(a[0] * p) * math.cos(b[0] * p) * math.sin((a[1] - b[1]) * p / 2) ** 2)
    return 3958.8 * 2 * math.asin(math.sqrt(x))


def total(p):
    """Total price in dollars and number of nights from Airbnb's price label."""
    m = re.search(r"\$([\d,]+) for (\d+) nights?", p.get("label") or "")
    if not m:
        return None
    return int(m.group(1).replace(",", "")), int(m.group(2))


def load(name):
    path = os.path.join(ROOT, "data", name)
    return json.load(open(path)) if os.path.exists(path) else []


merged = {}
for src in (load("listings_raw.json"), load("listings_other.json")):
    for e in src:
        m = merged.setdefault(e["id"], dict(e, prices={}))
        m["prices"].update(e["prices"])
        for k in ("cancel_hint",):
            if e.get(k):
                m[k] = e[k]

rows = []
for e in merged.values():
    pos = (e["lat"], e["lon"])
    town, tdist = min(((t, miles(pos, c)) for t, c in TOWNS.items()), key=lambda x: x[1])
    per = {}
    notes = set()
    for k, p in e["prices"].items():
        t = total(p)
        if not t:
            continue
        per[k] = [t[0], round(t[0] / t[1])]
        if k in PD:
            for d, _ in p.get("items") or []:
                if d and "nights x" not in d and d != "Price after discount":
                    notes.add(d)
    pd_opts = [(per[k][1], k) for k in PD if k in per]
    if not pd_opts:
        continue  # only priced on other weekends
    best = min(pd_opts)
    oth = [(per[k][1], k) for k in OTHER if k in per]
    rt = e.get("rating") or ""
    m = re.match(r"([\d.]+) \(([\d,]+)\)", rt)
    kind = (e.get("type_loc") or "").split(" in ")[0]
    sub = e.get("subtitle") or ""
    if " in " not in (e.get("type_loc") or ""):  # hotels put the type in the subtitle
        kind = sub.split(" in ")[0] if " in " in sub else "Hotel"
        sub = ""
    rows.append({
        "id": e["id"], "name": e["name"], "type": kind,
        "sub": "" if sub == e["name"] else sub,
        "area": town if tdist < 1.5 else "Near " + town,
        "mi": round(miles(pos, LEAVENWORTH), 1),
        "beds": ", ".join(b for b in e.get("beds") or [] if b),
        "rating": float(m.group(1)) if m else None,
        "reviews": int(m.group(2).replace(",", "")) if m else None,
        "badges": e.get("badges") or [],
        "freeCancel": bool(e.get("cancel_hint")),
        "notes": sorted(notes),
        "best": best[0], "bestOpt": PD.index(best[1]),
        "p3": per.get(PD[0]), "pFS": per.get(PD[1]), "pSM": per.get(PD[2]),
        "other": min(oth)[0] if oth else None,
        "otherWk": min(oth)[1][:10] if oth else None,
    })
rows.sort(key=lambda r: (r["best"], r["mi"]))

# Like-for-like weekend comparison: listings within 15 miles of Leavenworth that
# have a Friday-to-Sunday price on both Presidents' Day weekend and the other one.
near = {r["id"] for r in rows if r["mi"] <= 15}
compare = []
ref = PD[1]
for wk in [ref] + OTHER:
    both = [m for i, m in merged.items()
            if i in near and total(m["prices"].get(ref, {})) and total(m["prices"].get(wk, {}))]
    allp = [total(m["prices"][wk])[0] / 2 for i, m in merged.items()
            if i in near and total(m["prices"].get(wk, {}))]
    if not allp:
        continue
    a = [total(m["prices"][ref])[0] / 2 for m in both]
    b = [total(m["prices"][wk])[0] / 2 for m in both]
    compare.append({
        "week": wk[:10], "listings": len(allp), "median": round(statistics.median(allp)),
        "matched": len(both),
        "matchedPD": round(statistics.median(a)) if a else None,
        "matchedThis": round(statistics.median(b)) if b else None,
        "cheaper": sum(1 for x, y in zip(a, b) if y < x),
        "same": sum(1 for x, y in zip(a, b) if y == x),
    })

with open(os.path.join(ROOT, "data.js"), "w") as f:
    f.write("window.LISTINGS = [\n")
    f.write(",\n".join(json.dumps(r, separators=(",", ":"), ensure_ascii=False) for r in rows))
    f.write("\n];\nwindow.WEEKENDS = " + json.dumps(compare) + ";\n")
print(len(rows), "listings")
for c in compare:
    print(c)
