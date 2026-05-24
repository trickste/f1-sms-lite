DASHBOARD_HTML = """
<!doctype html>
<html>
<head>
  <title>F1-SMS-Lite MLOps Dashboard</title>
  <style>
    body { font-family: Inter, Arial, sans-serif; margin: 28px; background: #f5f6f8; color: #181818; }
    h1 { margin-bottom: 4px; }
    h2 { margin-top: 28px; }
    .sub { color: #666; margin-bottom: 22px; }
    .grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 18px; }
    .grid3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-bottom: 18px; }
    .card { background: white; border-radius: 16px; padding: 16px; box-shadow: 0 1px 8px rgba(0,0,0,0.08); }
    .metric { font-size: 26px; font-weight: 750; margin-top: 8px; }
    .label { color: #777; font-size: 13px; }
    .small { color: #666; font-size: 12px; }
    pre { background: #101114; color: #e8e8e8; padding: 16px; border-radius: 16px; overflow: auto; max-height: 480px; }
    button { padding: 10px 14px; border: 0; border-radius: 10px; background: #181818; color: white; cursor: pointer; margin-right: 8px; }
    table { border-collapse: collapse; width: 100%; background: white; border-radius: 16px; overflow: hidden; box-shadow: 0 1px 8px rgba(0,0,0,0.08); }
    th, td { text-align: left; padding: 10px 12px; border-bottom: 1px solid #eee; font-size: 13px; }
    th { background: #181818; color: white; }
    tr.active { background: #eaf7ea; }
    tr.recommended { outline: 2px solid #222; }
    .pill { display: inline-block; padding: 3px 8px; border-radius: 999px; background: #eee; font-size: 12px; }
    .ok { background: #dff5e1; }
    .warn { background: #fff1cc; }
  </style>
</head>
<body>
  <h1>F1-SMS-Lite MLOps Dashboard</h1>
  <div class="sub">Demo dashboard for cost-aware transaction categorisation, routing, and model selection.</div>
  <button onclick="loadAll()">Refresh</button>
  <button onclick="resetMetrics()">Reset Request Metrics</button>

  <h2>Runtime Observability</h2>
  <div class="grid">
    <div class="card"><div class="label">Total Requests</div><div id="total" class="metric">-</div></div>
    <div class="card"><div class="label">Total Cost Units</div><div id="cost" class="metric">-</div></div>
    <div class="card"><div class="label">Avg Latency</div><div id="latency" class="metric">-</div></div>
    <div class="card"><div class="label">Avoided Model Call Rate</div><div id="avoid" class="metric">-</div></div>
  </div>
  <div class="grid3">
    <div class="card"><div class="label">Low Confidence Rate</div><div id="lowconf" class="metric">-</div></div>
    <div class="card"><div class="label">Model/Fallback Calls</div><div id="modelcalls" class="metric">-</div></div>
    <div class="card"><div class="label">Most Common Source</div><div id="commonsource" class="metric">-</div></div>
  </div>

  <h2>Model Selection</h2>
  <div class="grid3">
    <div class="card"><div class="label">Active Model</div><div id="activeModel" class="metric">-</div><div id="activeDetail" class="small"></div></div>
    <div class="card"><div class="label">Recommended Model</div><div id="recommendedModel" class="metric">-</div><div id="recommendedDetail" class="small"></div></div>
    <div class="card"><div class="label">Registered Runs</div><div id="runCount" class="metric">-</div><div class="small">Train variants to compare choices.</div></div>
  </div>

  <table id="runsTable">
    <thead>
      <tr>
        <th>Run</th>
        <th>Active</th>
        <th>Score</th>
        <th>Accuracy</th>
        <th>Macro F1</th>
        <th>Weighted F1</th>
        <th>Latency ms</th>
        <th>Size MB</th>
        <th>Cost / 1k</th>
        <th>Action</th>
      </tr>
    </thead>
    <tbody><tr><td colspan="10">No model registry loaded.</td></tr></tbody>
  </table>

  <h2>Raw Runtime Metrics</h2>
  <pre id="rawMetrics">Call /sms/categorize a few times, then refresh.</pre>

  <h2>Raw Model Comparison</h2>
  <pre id="rawModels">Train model variants, then refresh.</pre>

<script>
function pct(value) {
  return value !== undefined && value !== null ? `${Math.round(value * 100)}%` : '-';
}
function topKey(obj) {
  if (!obj) return '-';
  const entries = Object.entries(obj);
  if (!entries.length) return '-';
  entries.sort((a,b) => b[1] - a[1]);
  return `${entries[0][0]} (${entries[0][1]})`;
}
async function resetMetrics() {
  await fetch('/metrics/reset', { method: 'POST' });
  await loadAll();
}
async function activate(runId) {
  await fetch(`/model/activate/${encodeURIComponent(runId)}`, { method: 'POST' });
  await loadAll();
}
async function loadMetrics() {
  const res = await fetch('/metrics/summary');
  const data = await res.json();
  document.getElementById('total').innerText = data.total_requests ?? 0;
  document.getElementById('cost').innerText = data.cost_units?.total ?? '-';
  document.getElementById('latency').innerText = data.latency_ms ? `${data.latency_ms.avg} ms` : '-';
  document.getElementById('avoid').innerText = pct(data.cost_aware_routing?.avoided_model_call_rate);
  document.getElementById('lowconf').innerText = pct(data.confidence?.low_confidence_rate);
  document.getElementById('modelcalls').innerText = data.cost_aware_routing?.model_calls ?? '-';
  document.getElementById('commonsource').innerText = topKey(data.source_distribution);
  document.getElementById('rawMetrics').innerText = JSON.stringify(data, null, 2);
}
async function loadModels() {
  const res = await fetch('/model/compare');
  const data = await res.json();
  const active = data.active_model || {};
  const recommended = data.recommended_model || {};
  const runs = data.runs || [];
  document.getElementById('activeModel').innerText = active.run_id || '-';
  document.getElementById('activeDetail').innerText = active.model_type || active.model_version || '';
  document.getElementById('recommendedModel').innerText = recommended.run_id || '-';
  document.getElementById('recommendedDetail').innerText = recommended.recommendation_score !== undefined ? `score ${recommended.recommendation_score}` : '';
  document.getElementById('runCount').innerText = runs.length;
  const tbody = document.querySelector('#runsTable tbody');
  tbody.innerHTML = '';
  if (!runs.length) {
    tbody.innerHTML = '<tr><td colspan="10">No registered model runs yet. Run training/train.py or training/train_variants.py.</td></tr>';
  } else {
    for (const run of runs) {
      const tr = document.createElement('tr');
      if (run.is_active) tr.classList.add('active');
      if (recommended.run_id && run.run_id === recommended.run_id) tr.classList.add('recommended');
      const metrics = run.metrics || {};
      const bench = run.benchmark || {};
      const artifacts = run.artifacts || {};
      tr.innerHTML = `
        <td><strong>${run.run_name || run.run_id}</strong><br><span class="small">${run.run_id}</span></td>
        <td>${run.is_active ? '<span class="pill ok">active</span>' : ''}</td>
        <td>${run.recommendation_score ?? '-'}</td>
        <td>${metrics.accuracy ?? '-'}</td>
        <td>${metrics.macro_f1 ?? '-'}</td>
        <td>${metrics.weighted_f1 ?? '-'}</td>
        <td>${bench.avg_latency_ms ?? '-'}</td>
        <td>${artifacts.total_size_mb ?? '-'}</td>
        <td>${bench.estimated_cost_per_1000_predictions ?? '-'}</td>
        <td><button onclick="activate('${run.run_id}')">Activate</button></td>`;
      tbody.appendChild(tr);
    }
  }
  document.getElementById('rawModels').innerText = JSON.stringify(data, null, 2);
}
async function loadAll() {
  await loadMetrics();
  await loadModels();
}
loadAll();
</script>
</body>
</html>
"""
