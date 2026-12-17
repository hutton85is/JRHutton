// Live aurora forecast for Iceland, built from NOAA SWPC public data.
(function () {
  var KP_URL = 'https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json';
  var OVATION_URL = 'https://services.swpc.noaa.gov/json/ovation_aurora_latest.json';
  var $ = function (id) { return document.getElementById(id); };
  var ovation = null;

  // Iceland is on UTC all year, so UTC hours are local hours.
  function fmtDay (d) {
    return d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short', timeZone: 'UTC' });
  }
  function kpClass (kp) {
    if (kp >= 7) return 'storm';
    if (kp >= 5) return 'high';
    if (kp >= 3) return 'mid';
    return 'low';
  }
  function kpWords (kp) {
    if (kp >= 7) return 'Strong storm, auroras likely all over Iceland';
    if (kp >= 5) return 'Geomagnetic storm, good chance of bright auroras';
    if (kp >= 3) return 'Active, good chance of auroras in dark skies';
    if (kp >= 2) return 'Fairly quiet, faint auroras possible';
    return 'Quiet, auroras unlikely to be strong';
  }
  function parseTime (s) {
    // NOAA gives "2026-12-17 18:00:00" in UTC (sometimes with a T or a trailing Z).
    s = String(s).replace(' ', 'T');
    if (!/Z$|[+-]\d\d:?\d\d$/.test(s)) s += 'Z';
    return new Date(s);
  }

  // Handles both the array-of-arrays format (with a header row) and an array of objects.
  function parseKp (json) {
    var rows = [];
    if (!Array.isArray(json) || !json.length) return rows;
    if (Array.isArray(json[0])) {
      var head = json[0].map(function (h) { return String(h).toLowerCase(); });
      var ti = head.indexOf('time_tag'), ki = head.indexOf('kp'), oi = head.indexOf('observed');
      json.slice(1).forEach(function (r) {
        rows.push({ time: parseTime(r[ti]), kp: parseFloat(r[ki]), kind: String(r[oi] || '') });
      });
    } else {
      json.forEach(function (r) {
        rows.push({ time: parseTime(r.time_tag), kp: parseFloat(r.kp != null ? r.kp : r.Kp), kind: String(r.observed || '') });
      });
    }
    return rows.filter(function (r) { return !isNaN(r.kp) && !isNaN(r.time); });
  }

  // The night that starts at 18:00 on the given UTC day and runs to 06:00 the next day.
  function nightOf (t) {
    var d = new Date(Date.UTC(t.getUTCFullYear(), t.getUTCMonth(), t.getUTCDate()));
    if (t.getUTCHours() < 12) d.setUTCDate(d.getUTCDate() - 1);
    return d;
  }
  function isNight (t) { var h = t.getUTCHours(); return h >= 18 || h < 6; }

  function renderKp (rows) {
    var now = new Date();
    var chart = $('aurora-chart'), days = $('aurora-days');
    chart.innerHTML = ''; days.innerHTML = '';
    var start = new Date(now.getTime() - 24 * 3600e3);
    var shown = rows.filter(function (r) { return r.time >= start; });
    shown.forEach(function (r) {
      var b = document.createElement('div');
      b.className = 'kp-bar' + (r.kind === 'observed' || r.kind === 'estimated' ? ' observed' : '');
      b.style.height = Math.max(2, (r.kp / 9) * 100) + '%';
      b.style.background = 'var(--' + kpClass(r.kp) + ')';
      b.title = r.time.toISOString().slice(0, 16).replace('T', ' ') + ' UTC · Kp ' + r.kp.toFixed(1) + (r.kind ? ' (' + r.kind + ')' : '');
      chart.appendChild(b);
    });
    var seen = {};
    shown.forEach(function (r) {
      var k = fmtDay(r.time);
      if (!seen[k]) { seen[k] = 1; var s = document.createElement('span'); s.textContent = k; days.appendChild(s); }
    });

    // Group night-time slots by night.
    var nights = {};
    rows.forEach(function (r) {
      if (!isNight(r.time)) return;
      var n = nightOf(r.time).getTime();
      (nights[n] = nights[n] || []).push(r);
    });
    var tonightKey = nightOf(now.getUTCHours() >= 6 && now.getUTCHours() < 12 ? new Date(now.getTime() + 12 * 3600e3) : now).getTime();
    var tonight = nights[tonightKey] || [];
    if (tonight.length) {
      var max = Math.max.apply(null, tonight.map(function (r) { return r.kp; }));
      $('aurora-kp-tonight').textContent = 'Kp ' + max.toFixed(1);
      $('aurora-kp-tonight').className = 'value chance-' + kpClass(max);
      $('aurora-kp-note').textContent = kpWords(max);
    } else {
      $('aurora-kp-tonight').textContent = 'n/a';
    }

    var best = null;
    Object.keys(nights).forEach(function (k) {
      if (+k < tonightKey) return;
      var m = Math.max.apply(null, nights[k].map(function (r) { return r.kp; }));
      if (!best || m > best.kp) best = { night: new Date(+k), kp: m };
    });
    if (best) {
      $('aurora-best').textContent = fmtDay(best.night);
      $('aurora-best').className = 'value chance-' + kpClass(best.kp);
      $('aurora-best-note').textContent = 'Peak Kp ' + best.kp.toFixed(1) + ' that evening or night';
    }
  }

  function renderNow () {
    if (!ovation) return;
    var parts = $('aurora-place').value.split(',');
    var lat = Math.round(parseFloat(parts[0]));
    var lon = Math.round(parseFloat(parts[1]));
    if (lon < 0) lon += 360;
    var hit = null;
    (ovation.coordinates || []).forEach(function (c) {
      if (c[0] === lon && c[1] === lat) hit = c[2];
    });
    if (hit == null) { $('aurora-now').textContent = 'n/a'; return; }
    var cls = hit >= 50 ? 'high' : hit >= 20 ? 'mid' : 'low';
    $('aurora-now').textContent = hit + '%';
    $('aurora-now').className = 'value chance-' + cls;
    var t = ovation['Forecast Time'] ? parseTime(ovation['Forecast Time']) : null;
    $('aurora-now-note').textContent = 'NOAA 30-minute forecast' + (t && !isNaN(t) ? ', valid ' + t.toISOString().slice(11, 16) + ' UTC' : '') +
      '. Daylight hides auroras, so this only matters after dark.';
  }

  function fail (ids) {
    ids.forEach(function (id) { $(id).textContent = 'n/a'; });
    $('aurora-now-note').textContent = 'Could not reach NOAA just now. Try reloading.';
  }

  fetch(KP_URL).then(function (r) { return r.json(); }).then(function (j) { renderKp(parseKp(j)); })
    .catch(function () { fail(['aurora-kp-tonight', 'aurora-best']); });
  fetch(OVATION_URL).then(function (r) { return r.json(); }).then(function (j) { ovation = j; renderNow(); })
    .catch(function () { fail(['aurora-now']); });
  $('aurora-place').addEventListener('change', renderNow);
})();
