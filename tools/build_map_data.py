#!/usr/bin/env python3
"""Builds data/map.json for the Iceland aurora map on jrhutton.com.

Ported from the Raspberry Pi project (internal-pi-temperature-logging, tempmon.py):
the same places, MET Norway forecasts, NOAA Kp and OVATION data, and the same
aurora viewing rating (Kp + cloud cover + darkness). GitHub Actions runs this
every hour and publishes the result with the site, so visitors' browsers never
call MET Norway themselves.

Only the Python standard library is used.

    python3 tools/build_map_data.py OUTPUT.json
"""
import json
import math
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime

USER_AGENT = "jrhutton.com-aurora-map/1.0 (+https://jrhutton.com)"
NOAA = "https://services.swpc.noaa.gov"
KP_URL = NOAA + "/products/noaa-planetary-k-index-forecast.json"
OVATION_URL = NOAA + "/json/ovation_aurora_latest.json"
MET_URL = "https://api.met.no/weatherapi/locationforecast/2.0/compact?lat={lat:.2f}&lon={lon:.2f}"
MAP_DAYS = 5
STEP = 3600            # one map time every hour (in between MET's 6-hourly times later on)
KP_BLOCK = 3 * 3600
DARK_SUN = -10           # sun this far below the horizon: dark enough for aurora
RATINGS = ["Poor", "Possible", "Good", "Great"]

# (name, lat, lon, major): major places are labelled when zoomed out.
PLACES = [
    ("Innri-Njarðvík", 63.98, -22.51, 1), ("Reykjavík", 64.15, -21.94, 1), ("Grindavík", 63.84, -22.43, 0),
    ("Akranes", 64.32, -22.08, 0), ("Borgarnes", 64.54, -21.92, 1), ("Reykholt", 64.66, -21.29, 0),
    ("Selfoss", 63.93, -21.00, 1), ("Þingvellir", 64.26, -21.13, 0), ("Geysir", 64.31, -20.30, 0),
    ("Hella", 63.83, -20.40, 0), ("Vestmannaeyjar", 63.44, -20.27, 0), ("Vík", 63.42, -19.01, 1),
    ("Þórsmörk", 63.68, -19.52, 0), ("Kirkjubæjarklaustur", 63.79, -18.05, 0), ("Skaftafell", 64.02, -16.97, 1),
    ("Jökulsárlón", 64.05, -16.18, 0), ("Höfn", 64.25, -15.21, 1), ("Djúpivogur", 64.66, -14.28, 0),
    ("Breiðdalsvík", 64.79, -14.02, 0), ("Neskaupstaður", 65.15, -13.69, 0), ("Seyðisfjörður", 65.26, -14.01, 0),
    ("Egilsstaðir", 65.27, -14.40, 1), ("Möðrudalur", 65.37, -15.88, 0), ("Vopnafjörður", 65.76, -14.83, 0),
    ("Þórshöfn", 66.20, -15.33, 1), ("Raufarhöfn", 66.45, -15.95, 0), ("Ásbyrgi", 66.01, -16.50, 0),
    ("Húsavík", 66.04, -17.34, 1), ("Mývatn", 65.60, -17.00, 1), ("Grímsey", 66.54, -18.00, 0),
    ("Akureyri", 65.68, -18.09, 1), ("Dalvík", 65.97, -18.53, 0), ("Siglufjörður", 66.15, -18.91, 0),
    ("Sauðárkrókur", 65.75, -19.64, 1), ("Blönduós", 65.66, -20.29, 0), ("Hvammstangi", 65.40, -20.94, 0),
    ("Hólmavík", 65.71, -21.68, 1), ("Ísafjörður", 66.07, -23.13, 1), ("Bolungarvík", 66.16, -23.25, 0),
    ("Bíldudalur", 65.69, -23.60, 0), ("Patreksfjörður", 65.60, -23.99, 1), ("Búðardalur", 65.11, -21.77, 0),
    ("Stykkishólmur", 65.07, -22.73, 1), ("Ólafsvík", 64.89, -23.71, 0),
    # Highlands and glaciers
    ("Arnarvatnsheiði", 64.90, -20.50, 0), ("Langjökull", 64.65, -20.15, 0), ("Hveravellir", 64.87, -19.56, 1),
    ("Kerlingarfjöll", 64.68, -19.28, 0), ("Hofsjökull", 64.80, -18.85, 0), ("Hrauneyjar", 64.20, -19.27, 0),
    ("Landmannalaugar", 63.99, -19.06, 1), ("Mýrdalsjökull", 63.65, -19.10, 0), ("Laki", 64.06, -18.23, 0),
    ("Nýidalur", 64.73, -18.07, 1), ("Grímsvötn", 64.42, -17.33, 0), ("Askja", 65.05, -16.75, 1),
    ("Kárahnjúkar", 64.93, -15.80, 0),
]


def log(msg):
    print(msg, file=sys.stderr, flush=True)


def parse_time(s):
    s = str(s).replace(" ", "T")
    if not (s.endswith("Z") or "+" in s[10:]):
        s += "Z"
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


def get_json(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def sun_elevation(ts, lat, lon):
    """Sun elevation in degrees (accurate to a fraction of a degree)."""
    d = ts / 86400 + 2440587.5 - 2451545.0
    g = math.radians((357.529 + 0.98560028 * d) % 360)
    q = (280.459 + 0.98564736 * d) % 360
    lam = math.radians((q + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g)) % 360)
    eps = math.radians(23.439 - 0.00000036 * d)
    ra = math.atan2(math.cos(eps) * math.sin(lam), math.cos(lam))
    dec = math.asin(math.sin(eps) * math.sin(lam))
    lst = math.radians(((18.697374558 + 24.06570982441908 * d) % 24) * 15 + lon)
    la = math.radians(lat)
    return math.degrees(math.asin(math.sin(la) * math.sin(dec) + math.cos(la) * math.cos(dec) * math.cos(lst - ra)))


def rate(kp, cloud, sun):
    """Viewing chance for one moment at about 64 N: score -1 (too light) to 3 (great)."""
    if sun > DARK_SUN:
        return -1
    if cloud is not None and cloud >= 85:
        return 0
    score = 0 if kp < 1 else 1 if kp < 2.33 else 2 if kp < 4 else 3
    if cloud is not None and cloud >= 60:
        score = max(0, score - 1)
    return score


def parse_kp(rows):
    """NOAA's Kp forecast, as a list of objects or as rows with a header row."""
    out = []
    if rows and isinstance(rows[0], list):
        head = [str(h).lower() for h in rows[0]]
        rows = [dict(zip(head, r)) for r in rows[1:]]
    for r in rows:
        if r.get("kp") is None:
            continue
        out.append((parse_time(r["time_tag"]), float(r["kp"]), r.get("observed")))
    return out


def kp_at(kp, ts):
    for start, value, _ in kp:
        if start <= ts < start + KP_BLOCK:
            return value
    return None


def fetch_place(lat, lon):
    """MET Norway's forecast: hourly for about 2.5 days, then every 6 hours."""
    data = get_json(MET_URL.format(lat=lat, lon=lon), timeout=20)
    hours = []
    for t in data["properties"]["timeseries"]:
        d = t["data"]
        nxt, span = (d.get("next_1_hours"), 1) if d.get("next_1_hours") else (d.get("next_6_hours"), 6)
        if not nxt:
            break
        i = d["instant"]["details"]
        rain = nxt.get("details", {}).get("precipitation_amount")
        hours.append([parse_time(t["time"]), i.get("air_temperature"), i.get("cloud_area_fraction"),
                      i.get("wind_speed"), i.get("wind_from_direction"),
                      None if rain is None else round(rain / span, 2),      # mm per hour
                      nxt.get("summary", {}).get("symbol_code")])
    return hours


def at_time(raw, ts):
    """The forecast at ts: exact, or in between two forecast times (wind direction and
    weather symbol from the nearest one)."""
    for k, row in enumerate(raw):
        if row[0] == ts:
            return row[1:]
        if row[0] > ts:
            if k == 0:
                return None
            a, b = raw[k - 1], row
            f = (ts - a[0]) / (b[0] - a[0])
            near = a if f < 0.5 else b
            mix = lambda x, y: None if x is None or y is None else round(x + (y - x) * f, 1)
            return [mix(a[1], b[1]), mix(a[2], b[2]), mix(a[3], b[3]), near[4], a[5], near[6]]
    return None


def main(out_path):
    now = time.time()
    errors = []
    try:
        kp = parse_kp(get_json(KP_URL))
    except Exception as e:
        log(f"Kp fetch failed: {e}")
        kp, _ = [], errors.append("Kp")
    aurora = {"grid": None, "time": None}
    try:
        d = get_json(OVATION_URL, timeout=60)
        # Every cell in the world with some chance: [lon (-180..180), lat, probability]
        aurora = {"grid": [[p[0] - 360 if p[0] > 180 else p[0], p[1], p[2]] for p in d["coordinates"] if p[2] >= 1],
                  "time": parse_time(d["Forecast Time"])}
    except Exception as e:
        log(f"OVATION fetch failed: {e}")
        errors.append("aurora nowcast")

    places, failed = [], 0
    for name, lat, lon, major in PLACES:
        try:
            raw = fetch_place(lat, lon)
        except Exception as e:
            log(f"Forecast for {name} failed: {e}")
            failed += 1
            continue
        finally:
            time.sleep(1)  # be gentle with MET Norway
        hours = []
        for ts in range(int(now // STEP) * STEP, int(now) + MAP_DAYS * 86400 + 1, STEP):
            row = at_time(raw, ts)
            if row is None:
                continue
            temp, cloud, wind, wdir, rain, symbol = row
            k = kp_at(kp, ts)
            score = rate(k, cloud, sun_elevation(ts, lat, lon)) if k is not None else None
            hours.append([ts, temp, cloud, wind, wdir, rain, symbol, score])
        places.append({"name": name, "lat": lat, "lon": lon, "major": major, "hours": hours})

    if failed:
        errors.append(f"{failed} of {len(PLACES)} places")
    if not places:
        log("No forecasts at all: not writing the file.")
        return 1
    out = {"places": places, "fetched": int(now), "ratings": RATINGS, "aurora": aurora,
           "kp": [[t, v] for t, v, _ in kp],
           "error": ("Couldn't update: " + ", ".join(errors)) if errors else None}
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    log(f"Wrote {out_path}: {len(places)} places" + (f" ({out['error']})" if errors else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "map.json"))
