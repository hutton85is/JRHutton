# jrhutton.com

Personal site of J.R. Hutton, served by GitHub Pages at https://jrhutton.com.

It is plain HTML, CSS and JavaScript with no build step. Edit the files and push to `master`.

- `index.html` is the home page, with the live aurora forecast, projects and about sections.
- `assets/aurora.js` loads the aurora forecast in the visitor's browser from NOAA's public
  [Kp index forecast](https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json) and
  [OVATION 30-minute forecast](https://services.swpc.noaa.gov/json/ovation_aurora_latest.json).
- `projects/` holds one page per project.
- `CNAME` sets the custom domain.

The previous Vue version of the site is in the git history.
