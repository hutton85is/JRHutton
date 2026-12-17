# jrhutton.com

Personal site of J.R. Hutton, served by GitHub Pages at https://jrhutton.com.

It is plain HTML, CSS and JavaScript. Edit the files and push to `master`: the
`Publish site` workflow (`.github/workflows/pages.yml`) publishes it to GitHub Pages on every
push and again every hour, so the aurora map's forecast stays fresh. Pages must be set to
**Source: GitHub Actions** (Settings → Pages).

- `index.html` is the home page, with the live aurora forecast, projects and about sections.
- `assets/aurora.js` loads the aurora forecast in the visitor's browser from NOAA's public
  [Kp index forecast](https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json) and
  [OVATION 30-minute forecast](https://services.swpc.noaa.gov/json/ovation_aurora_latest.json).
- `aurora-map.html` is the Iceland aurora map (also embedded on the home page), ported from the
  Raspberry Pi project `internal-pi-temperature-logging`. It reads `data/map.json`.
- `tools/build_map_data.py` builds `data/map.json` during the workflow: MET Norway forecasts for
  57 places, NOAA Kp and OVATION, and the Pi's viewing rating (Kp + cloud + darkness). Python
  standard library only; try it with `python3 tools/build_map_data.py /tmp/map.json`.
- `assets/leaflet/` is the Leaflet 1.9.4 map library (BSD-2-Clause).
- `projects/` holds one page per project.
- `CNAME` sets the custom domain.

Scheduled workflows stop after 60 days without a commit to the repo; GitHub emails a warning,
and any push (or "Enable workflow" in the Actions tab) starts them again.

The previous Vue version of the site is in the git history.
