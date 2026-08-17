"""Builds a single self-contained HTML file for browsing the dataset:
seed conversations, synthetic expansions (once expand_dataset.py has run),
and rejected examples with their rejection reasons.

No server needed — the data is embedded directly in the HTML. Reads
whichever of these files currently exist:
    data/train.jsonl              (always — hand-written seeds)
    data/test.jsonl                (always — hand-written seeds)
    data/train_full.jsonl            (after expand_dataset.py --split train)
    data/test_full.jsonl              (after expand_dataset.py --split test)
    data/train_rejected.jsonl          (after expand_dataset.py --split train)
    data/test_rejected.jsonl            (after expand_dataset.py --split test)

Usage:
    python scripts/build_viewer.py
    open viewer.html
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUTPUT_PATH = ROOT / "viewer.html"


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


def function_names(messages: list[dict]) -> list[str]:
    return [
        m["tool_calls"][0]["function"]["name"]
        for m in messages
        if m["role"] == "assistant"
    ]


def user_turns(messages: list[dict]) -> list[str]:
    return [m["content"] for m in messages if m["role"] == "user"]


def build_records(rows: list[dict], split: str, default_source: str) -> list[dict]:
    records = []
    for index, row in enumerate(rows):
        messages = row["messages"]
        records.append(
            {
                "split": split,
                "index": index,  # position in data/{split}_full.jsonl — used to target accept/reject/delete
                "source": row.get("source", default_source),
                "functions": function_names(messages),
                "user_turns": user_turns(messages),
                "messages": messages,
                # Generation-batch provenance — absent/None on seed, manual, and
                # pre-batch-metadata legacy rows. Frontend should treat missing
                # batch_id as "ungrouped" rather than erroring.
                "batch_id": row.get("batch_id"),
                "generated_at": row.get("generated_at"),
                "gen_function_name": row.get("function_name"),
                "provider": row.get("provider"),
                "gen_model": row.get("gen_model"),
                "judge_model": row.get("judge_model"),
            }
        )
    return records


def build_rejected_records(rows: list[dict], split: str) -> list[dict]:
    records = []
    for index, row in enumerate(rows):
        messages = row["messages"]
        records.append(
            {
                "split": split,
                "index": index,  # position in data/{split}_rejected.jsonl
                "stage": row.get("stage", "unknown"),
                "reason": row.get("reason", ""),
                "functions": function_names(messages),
                "user_turns": user_turns(messages),
                "messages": messages,
                "batch_id": row.get("batch_id"),
                "generated_at": row.get("generated_at"),
                "gen_function_name": row.get("function_name"),
                "provider": row.get("provider"),
                "gen_model": row.get("gen_model"),
                "judge_model": row.get("judge_model"),
            }
        )
    return records


def main() -> None:
    records = []
    rejected_records = []

    for split in ("train", "test"):
        full_path = DATA_DIR / f"{split}_full.jsonl"
        if full_path.exists():
            records.extend(build_records(load_jsonl(full_path), split, "synthetic"))
        else:
            seed_path = DATA_DIR / f"{split}.jsonl"
            records.extend(build_records(load_jsonl(seed_path), split, "seed"))

        rejected_path = DATA_DIR / f"{split}_rejected.jsonl"
        rejected_records.extend(build_rejected_records(load_jsonl(rejected_path), split))

    data_json = json.dumps({"records": records, "rejected": rejected_records})

    html = HTML_TEMPLATE.replace("__DATA_JSON__", data_json)
    OUTPUT_PATH.write_text(html)

    n_seed = sum(1 for r in records if r["source"] == "seed")
    n_synth = sum(1 for r in records if r["source"] == "synthetic")
    print(f"{len(records)} conversations ({n_seed} seed, {n_synth} synthetic), {len(rejected_records)} rejected")
    print(f"Wrote {OUTPUT_PATH}")
    print(f"Open with: open {OUTPUT_PATH}")


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>BankCo Dataset Viewer</title>
<style>
  :root {
    --bg: #f8fafc; --panel: #ffffff; --border: #e2e8f0; --text: #0f172a;
    --muted: #64748b; --accent: #1d4ed8; --seed: #0369a1; --synthetic: #7c3aed;
    --rejected: #dc2626; --code-bg: #f1f5f9;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #0b1120; --panel: #111827; --border: #1f2937; --text: #e5e7eb;
      --muted: #9ca3af; --accent: #60a5fa; --seed: #38bdf8; --synthetic: #c084fc;
      --rejected: #f87171; --code-bg: #0f172a;
    }
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; font-family: -apple-system, "Segoe UI", Roboto, sans-serif;
    background: var(--bg); color: var(--text); display: flex; height: 100vh; overflow: hidden;
  }
  #sidebar {
    width: 340px; flex-shrink: 0; border-right: 1px solid var(--border);
    display: flex; flex-direction: column; background: var(--panel);
  }
  #sidebar-header { padding: 16px; border-bottom: 1px solid var(--border); }
  #sidebar-header h1 { font-size: 15px; margin: 0 0 10px; }
  #stats { font-size: 12px; color: var(--muted); display: flex; gap: 10px; flex-wrap: wrap; }
  .stat-pill { background: var(--code-bg); border-radius: 6px; padding: 3px 8px; }
  #controls { padding: 10px 16px; border-bottom: 1px solid var(--border); display: flex; flex-direction: column; gap: 8px; }
  #search { width: 100%; padding: 7px 10px; border: 1px solid var(--border); border-radius: 6px; background: var(--bg); color: var(--text); font-size: 13px; }
  .filter-row { display: flex; gap: 6px; flex-wrap: wrap; }
  .filter-btn {
    font-size: 11px; padding: 4px 9px; border-radius: 999px; border: 1px solid var(--border);
    background: var(--bg); color: var(--muted); cursor: pointer; user-select: none;
  }
  .filter-btn.active { background: var(--accent); color: white; border-color: var(--accent); }
  #fn-select { width: 100%; padding: 6px; border: 1px solid var(--border); border-radius: 6px; background: var(--bg); color: var(--text); font-size: 12px; }
  #list { flex: 1; overflow-y: auto; padding: 6px; }
  .item {
    padding: 9px 10px; border-radius: 8px; cursor: pointer; margin-bottom: 3px; font-size: 12.5px;
  }
  .item:hover { background: var(--code-bg); }
  .item.selected { background: var(--accent); color: white; }
  .item.selected .item-fns { color: rgba(255,255,255,0.85); }
  .item-preview { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin-bottom: 3px; }
  .item-fns { font-size: 10.5px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .badge { display: inline-block; font-size: 9.5px; font-weight: 600; padding: 1px 6px; border-radius: 4px; margin-right: 5px; text-transform: uppercase; letter-spacing: 0.02em; }
  .badge-seed { background: color-mix(in srgb, var(--seed) 18%, transparent); color: var(--seed); }
  .badge-synthetic { background: color-mix(in srgb, var(--synthetic) 18%, transparent); color: var(--synthetic); }
  .badge-rejected { background: color-mix(in srgb, var(--rejected) 18%, transparent); color: var(--rejected); }
  #main { flex: 1; overflow-y: auto; padding: 32px 40px; }
  #empty-state { color: var(--muted); font-size: 14px; margin-top: 60px; text-align: center; }
  #transcript { max-width: 640px; margin: 0 auto; }
  .turn { margin-bottom: 14px; display: flex; }
  .turn.user { justify-content: flex-end; }
  .bubble { max-width: 80%; padding: 10px 14px; border-radius: 12px; font-size: 14px; line-height: 1.5; overflow-wrap: anywhere; }
  .turn.user .bubble { background: var(--accent); color: white; border-bottom-right-radius: 3px; }
  .turn.assistant .bubble { background: var(--panel); border: 1px solid var(--border); border-bottom-left-radius: 3px; font-family: ui-monospace, monospace; font-size: 12.5px; white-space: pre-wrap; }
  .fn-name { color: var(--accent); font-weight: 600; }
  .reject-banner {
    background: color-mix(in srgb, var(--rejected) 12%, transparent); border: 1px solid var(--rejected);
    color: var(--rejected); border-radius: 8px; padding: 12px 16px; font-size: 13px; margin-bottom: 20px;
  }
  .reject-banner b { text-transform: capitalize; }
</style>
</head>
<body>
<div id="sidebar">
  <div id="sidebar-header">
    <h1>BankCo Dataset Viewer</h1>
    <div id="stats"></div>
  </div>
  <div id="controls">
    <input id="search" type="text" placeholder="Search user turns...">
    <div class="filter-row" id="split-filters"></div>
    <div class="filter-row" id="source-filters"></div>
    <select id="fn-select"><option value="">All functions</option></select>
  </div>
  <div id="list"></div>
</div>
<div id="main">
  <div id="empty-state">Select a conversation from the list</div>
  <div id="transcript" style="display:none"></div>
</div>
<script>
const DATA = __DATA_JSON__;

let state = { split: 'all', source: 'all', fn: '', query: '' };
let selectedIndex = null;
let currentPool = [];

function allItems() {
  const items = DATA.records.map((r, i) => ({ ...r, kind: 'kept', _id: 'k' + i }));
  const rejected = DATA.rejected.map((r, i) => ({ ...r, kind: 'rejected', source: 'rejected', _id: 'r' + i }));
  return items.concat(rejected);
}
const ITEMS = allItems();

function functionSet() {
  const s = new Set();
  ITEMS.forEach(it => it.functions.forEach(f => s.add(f)));
  return [...s].sort();
}

function renderStats() {
  const nSeed = DATA.records.filter(r => r.source === 'seed').length;
  const nSynth = DATA.records.filter(r => r.source === 'synthetic').length;
  const nRej = DATA.rejected.length;
  document.getElementById('stats').innerHTML = `
    <span class="stat-pill">${nSeed} seed</span>
    <span class="stat-pill">${nSynth} synthetic</span>
    <span class="stat-pill">${nRej} rejected</span>
  `;
}

function renderFilterButtons(containerId, options, key) {
  const el = document.getElementById(containerId);
  el.innerHTML = options.map(([value, label]) =>
    `<button class="filter-btn${state[key] === value ? ' active' : ''}" data-key="${key}" data-value="${value}">${label}</button>`
  ).join('');
  el.querySelectorAll('.filter-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      state[btn.dataset.key] = btn.dataset.value;
      render();
    });
  });
}

function populateFnSelect() {
  const sel = document.getElementById('fn-select');
  const current = sel.value;
  sel.innerHTML = '<option value="">All functions</option>' +
    functionSet().map(f => `<option value="${f}">${f}</option>`).join('');
  sel.value = current;
}

function badgeFor(item) {
  if (item.kind === 'rejected') return '<span class="badge badge-rejected">rejected</span>';
  if (item.source === 'seed') return '<span class="badge badge-seed">seed</span>';
  return '<span class="badge badge-synthetic">synthetic</span>';
}

function filterItems() {
  return ITEMS.filter(it => {
    if (state.split !== 'all' && it.split !== state.split) return false;
    if (state.source !== 'all') {
      if (state.source === 'rejected' && it.kind !== 'rejected') return false;
      if (state.source !== 'rejected' && (it.kind === 'rejected' || it.source !== state.source)) return false;
    }
    if (state.fn && !it.functions.includes(state.fn)) return false;
    if (state.query) {
      const q = state.query.toLowerCase();
      const hay = it.user_turns.join(' ').toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

function renderList() {
  currentPool = filterItems();
  const listEl = document.getElementById('list');
  if (currentPool.length === 0) {
    listEl.innerHTML = '<div style="padding:16px;color:var(--muted);font-size:13px;">No conversations match these filters</div>';
    return;
  }
  listEl.innerHTML = currentPool.map((it, idx) => {
    const preview = it.user_turns[0] || '(no user turn)';
    const fns = it.functions.filter(f => !['greeting','goodbye','thank_you'].includes(f));
    return `<div class="item" data-idx="${idx}">
      <div class="item-preview">${badgeFor(it)}${escapeHtml(preview)}</div>
      <div class="item-fns">${fns.join(', ') || '(dialogue control only)'}</div>
    </div>`;
  }).join('');
  listEl.querySelectorAll('.item').forEach(el => {
    el.addEventListener('click', () => {
      selectedIndex = parseInt(el.dataset.idx, 10);
      renderTranscript();
      listEl.querySelectorAll('.item').forEach(e => e.classList.remove('selected'));
      el.classList.add('selected');
    });
  });
}

function escapeHtml(s) {
  const div = document.createElement('div');
  div.textContent = s;
  return div.innerHTML;
}

function renderTranscript() {
  const item = currentPool[selectedIndex];
  const emptyEl = document.getElementById('empty-state');
  const transcriptEl = document.getElementById('transcript');
  if (!item) { emptyEl.style.display = 'block'; transcriptEl.style.display = 'none'; return; }
  emptyEl.style.display = 'none';
  transcriptEl.style.display = 'block';

  let html = '';
  if (item.kind === 'rejected') {
    html += `<div class="reject-banner"><b>${item.stage}</b> rejection: ${escapeHtml(item.reason)}</div>`;
  }
  for (const m of item.messages) {
    if (m.role === 'system') continue;
    if (m.role === 'user') {
      html += `<div class="turn user"><div class="bubble">${escapeHtml(m.content)}</div></div>`;
    } else if (m.role === 'assistant') {
      const fn = m.tool_calls[0].function;
      const argsStr = JSON.stringify(fn.arguments).replace(/,"/g, ', "').replace(/":/g, '": ');
      html += `<div class="turn assistant"><div class="bubble"><span class="fn-name">${fn.name}</span>(${escapeHtml(argsStr)})</div></div>`;
    }
  }
  transcriptEl.innerHTML = html;
}

function render() {
  renderStats();
  populateFnSelect();
  renderFilterButtons('split-filters', [['all','All splits'],['train','Train'],['test','Test']], 'split');
  renderFilterButtons('source-filters', [['all','All'],['seed','Seed'],['synthetic','Synthetic'],['rejected','Rejected']], 'source');
  renderList();
  selectedIndex = null;
  renderTranscript();
}

document.getElementById('search').addEventListener('input', (e) => {
  state.query = e.target.value;
  renderList();
});
document.getElementById('fn-select').addEventListener('change', (e) => {
  state.fn = e.target.value;
  renderList();
});

render();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
