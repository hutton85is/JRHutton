# jrhutton.com

Personal site of J.R. Hutton, served by GitHub Pages at https://jrhutton.com.

It is plain HTML, CSS and JavaScript. Edit the files and push to `master`: the
`Publish site` workflow (`.github/workflows/pages.yml`) publishes it to GitHub Pages on every
push and again every hour, so the aurora map's forecast stays fresh. Pages must be set to
**Source: GitHub Actions** (Settings → Pages).

- `index.html` is the whole site: the Iceland aurora map, ported from the
  Raspberry Pi project `internal-pi-temperature-logging`. It reads `data/map.json`.
  `aurora-map.html` only redirects old links to `/`.
- `tools/build_map_data.py` builds `data/map.json` during the workflow: MET Norway forecasts for
  57 places, NOAA Kp and OVATION, and the Pi's viewing rating (Kp + cloud + darkness). Python
  standard library only; try it with `python3 tools/build_map_data.py /tmp/map.json`.
- Outside Iceland the page asks [Open-Meteo](https://open-meteo.com/) (CC BY 4.0) in the browser for
  the places in view. Places come from `assets/cities.json` (Natural Earth populated places, public
  domain): capitals and the biggest cities first, smaller places as you zoom in.
- `assets/leaflet/` is the Leaflet 1.9.4 map library (BSD-2-Clause).
- `CNAME` sets the custom domain.

Scheduled workflows stop after 60 days without a commit to the repo; GitHub emails a warning,
and any push (or "Enable workflow" in the Actions tab) starts them again.

Earlier versions of the site (projects, About page, the NOAA Kp card, and the 2019 Vue app) are in the git history.
