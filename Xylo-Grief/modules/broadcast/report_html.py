#!/usr/bin/env python3
"""Self-contained HTML report for multi-target broadcast."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jinja2 import Template

HTML_TMPL = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Xylo-Grief Broadcast Report</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<style>
  body { font-family: ui-sans-serif, system-ui, sans-serif; margin: 2rem; background: #0f1115; color: #e6e6e6; }
  h1, h2 { color: #7dd3fc; }
  table { border-collapse: collapse; width: 100%; margin: 1rem 0; }
  th, td { border: 1px solid #333; padding: 0.5rem 0.75rem; text-align: left; }
  th { background: #1a1d24; cursor: pointer; }
  tr:nth-child(even) { background: #161a20; }
  .ok { color: #4ade80; }
  .fail { color: #f87171; }
  .card { background: #1a1d24; padding: 1rem 1.25rem; border-radius: 8px; margin-bottom: 1rem; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
  canvas { max-height: 280px; }
</style>
</head>
<body>
<h1>Xylo-Grief Broadcast Report</h1>
<p>Generated {{ generated }} · Duration {{ duration_s }}s</p>

<div class="card">
  <h2>Executive Summary</h2>
  <p>Targets: <strong>{{ stats.total_targets }}</strong></p>
  <p>Outcomes: {{ stats.outcomes }}</p>
  <p>Vector effectiveness: {{ stats.vector_effectiveness }}</p>
</div>

<div class="grid">
  <div class="card"><canvas id="outcomePie"></canvas></div>
  <div class="card"><canvas id="vectorBar"></canvas></div>
</div>

<h2>Per-target results</h2>
<table id="results">
  <thead>
    <tr>
      <th onclick="sortTable(0)">Host</th>
      <th onclick="sortTable(1)">Port</th>
      <th onclick="sortTable(2)">Vectors</th>
      <th onclick="sortTable(3)">Outcome</th>
      <th onclick="sortTable(4)">Bots</th>
    </tr>
  </thead>
  <tbody>
  {% for r in results %}
    <tr>
      <td>{{ r.host }}</td>
      <td>{{ r.port }}</td>
      <td>{{ r.vectors | join(', ') }}</td>
      <td class="{{ 'ok' if r.outcome in ['down','crashed','success'] else 'fail' }}">{{ r.outcome }}</td>
      <td>{{ r.bots }}</td>
    </tr>
  {% endfor %}
  </tbody>
</table>

<script>
const outcomes = {{ stats.outcomes | tojson }};
const vectors = {{ stats.vector_effectiveness | tojson }};
new Chart(document.getElementById('outcomePie'), {
  type: 'pie',
  data: { labels: Object.keys(outcomes), datasets: [{ data: Object.values(outcomes), backgroundColor: ['#4ade80','#f87171','#fbbf24','#60a5fa','#c084fc'] }] },
  options: { plugins: { title: { display: true, text: 'Outcomes', color: '#e6e6e6' } } }
});
new Chart(document.getElementById('vectorBar'), {
  type: 'bar',
  data: { labels: Object.keys(vectors), datasets: [{ label: 'Hits', data: Object.values(vectors), backgroundColor: '#38bdf8' }] },
  options: { plugins: { title: { display: true, text: 'Vector effectiveness', color: '#e6e6e6' } }, scales: { y: { beginAtZero: true } } }
});
function sortTable(n) {
  const table = document.getElementById('results');
  let switching = true, dir = 'asc', switchcount = 0;
  while (switching) {
    switching = false;
    const rows = table.rows;
    for (let i = 1; i < rows.length - 1; i++) {
      let should = false;
      const x = rows[i].getElementsByTagName('TD')[n];
      const y = rows[i+1].getElementsByTagName('TD')[n];
      if (dir === 'asc' ? x.innerHTML.toLowerCase() > y.innerHTML.toLowerCase()
                       : x.innerHTML.toLowerCase() < y.innerHTML.toLowerCase()) {
        should = true; break;
      }
    }
    if (should) {
      rows[i].parentNode.insertBefore(rows[i+1], rows[i]);
      switching = true; switchcount++;
    } else if (switchcount === 0 && dir === 'asc') {
      dir = 'desc'; switching = true;
    }
  }
}
</script>
</body>
</html>
"""


class HtmlReport:
    def __init__(self, aggregator: Any):
        self.agg = aggregator

    def render(self, out_path: Path) -> Path:
        tmpl = Template(HTML_TMPL)
        html = tmpl.render(
            generated=datetime.now(timezone.utc).isoformat(),
            duration_s=round(self.agg.duration_s, 1),
            stats=self.agg.stats,
            results=self.agg.results,
        )
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(html)
        return out_path
