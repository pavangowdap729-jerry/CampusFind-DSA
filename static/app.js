const state = { items: [], isReviewer: false };
const $ = (id) => document.getElementById(id);

function esc(val) {
  return String(val ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}
function showToast(msg, duration = 3200) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => el.classList.add("hidden"), duration);
}
async function api(url, opts = {}) {
  const res = await fetch(url, { headers: { "Content-Type": "application/json" }, ...opts });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Request failed");
  return data;
}
function badgeType(type) {
  return type === "lost" ? `<span class="badge badge-lost">LOST</span>` : `<span class="badge badge-found">FOUND</span>`;
}
function badgeStatus(status) {
  return status === "Returned" ? `<span class="badge badge-returned">Returned</span>` : `<span class="badge badge-muted">${esc(status)}</span>`;
}

document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    $(`tab-${btn.dataset.tab}`).classList.add("active");
    if (btn.dataset.tab === "claims") loadClaims();
    if (btn.dataset.tab === "undo") loadUndo();
    if (btn.dataset.tab === "perf") loadBenchmarks(false);
    if (btn.dataset.tab === "matches") populateMatchSelect();
  });
});

async function refreshSummary() {
  const s = await api("/api/summary");
  $("statTotal").textContent = s.total_items;
  $("statLost").textContent = s.lost_items;
  $("statFound").textContent = s.found_items;
  $("statClaims").textContent = s.pending_claims;
  $("statUndo").textContent = s.undo_stack_size;
  state.isReviewer = s.is_reviewer;
  const badge = $("reviewerBadge");
  const toggleBtn = $("reviewerToggleBtn");
  if (state.isReviewer) {
    badge.textContent = "Reviewer Signed In"; badge.className = "badge badge-found"; toggleBtn.textContent = "Sign Out";
  } else {
    badge.textContent = "Public View"; badge.className = "badge badge-muted"; toggleBtn.textContent = "Reviewer Login";
  }
  ["reviewerNote", "approveNextBtn", "rejectNextBtn"].forEach((id) => $(id).classList.toggle("hidden", !state.isReviewer));
}

$("reviewerToggleBtn").addEventListener("click", async () => {
  if (state.isReviewer) {
    await api("/api/reviewer/logout", { method: "POST" });
    showToast("Signed out of reviewer view.");
    await refreshSummary(); await loadClaims();
  } else {
    $("pinInput").value = ""; $("pinModal").classList.remove("hidden");
  }
});
$("pinCancelBtn").addEventListener("click", () => $("pinModal").classList.add("hidden"));
$("pinSubmitBtn").addEventListener("click", async () => {
  try {
    await api("/api/reviewer/login", { method: "POST", body: JSON.stringify({ pin: $("pinInput").value }) });
    $("pinModal").classList.add("hidden"); showToast("Reviewer authenticated.");
    await refreshSummary(); await loadClaims();
  } catch (err) { showToast(err.message); }
});

async function loadItems() {
  const filter = $("filterType").value;
  const data = await api(`/api/items${filter ? `?type=${encodeURIComponent(filter)}` : ""}`);
  state.items = data.items;
  const body = $("itemsTableBody");
  if (!data.items.length) {
    body.innerHTML = `<tr><td colspan="8" class="muted">No items found.</td></tr>`; return;
  }
  body.innerHTML = data.items.map((it) => `
    <tr>
      <td><code>${esc(it.id)}</code></td>
      <td><strong>${esc(it.name)}</strong><br><span class="muted">${esc(it.description)}</span></td>
      <td>${esc(it.category)}</td><td>${esc(it.location)}</td><td>${esc(it.date)}</td>
      <td>${badgeType(it.report_type)}</td><td>${badgeStatus(it.status)}</td>
      <td>
        <button class="btn btn-outline btn-sm" onclick="editItem('${esc(it.id)}')">Edit</button>
        <button class="btn btn-danger btn-sm" onclick="deleteItem('${esc(it.id)}')">Delete</button>
      </td>
    </tr>`).join("");
  populateMatchSelect(); populateClaimItemSelect();
}

$("filterType").addEventListener("change", loadItems);
$("openReportBtn").addEventListener("click", () => {
  $("editItemId").value = ""; $("formTitle").textContent = "Report Lost or Found Item";
  $("itemForm").reset(); $("itemDate").value = new Date().toISOString().slice(0, 10);
  $("itemForm").classList.remove("hidden");
});
$("cancelFormBtn").addEventListener("click", () => $("itemForm").classList.add("hidden"));

window.editItem = function (id) {
  const it = state.items.find((x) => x.id === id);
  if (!it) return;
  $("editItemId").value = it.id; $("formTitle").textContent = `Edit Item (${it.id})`;
  $("itemType").value = it.report_type; $("itemName").value = it.name;
  $("itemCategory").value = it.category; $("itemLocation").value = it.location;
  $("itemDate").value = it.date; $("itemDesc").value = it.description;
  $("itemForm").classList.remove("hidden"); window.scrollTo({ top: 0, behavior: "smooth" });
};

window.deleteItem = async function (id) {
  try {
    await api(`/api/items/${encodeURIComponent(id)}`, { method: "DELETE" });
    showToast(`Deleted ${id} and pushed to Undo Stack (LIFO).`);
    await refreshSummary(); await loadItems();
  } catch (err) { showToast(err.message); }
};

$("itemForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const editId = $("editItemId").value;
  const payload = {
    report_type: $("itemType").value, name: $("itemName").value,
    category: $("itemCategory").value, location: $("itemLocation").value,
    date: $("itemDate").value, description: $("itemDesc").value,
  };
  try {
    if (editId) {
      await api(`/api/items/${encodeURIComponent(editId)}`, { method: "PUT", body: JSON.stringify(payload) });
      showToast(`Updated ${editId}.`);
    } else {
      const res = await api("/api/items", { method: "POST", body: JSON.stringify(payload) });
      const count = res.match_suggestions?.suggestions?.length || 0;
      showToast(count > 0 ? `Added ${res.item.id}! Found ${count} potential match(es) in F4.` : `Added ${res.item.id} to Linked List & Hash Tables.`);
    }
    $("itemForm").classList.add("hidden"); await refreshSummary(); await loadItems();
  } catch (err) { showToast(err.message); }
});

$("searchForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const q = $("searchQuery").value.trim();
  const mode = $("searchMode").value;
  try {
    const res = await api(`/api/search?q=${encodeURIComponent(q)}&mode=${encodeURIComponent(mode)}`);
    const metrics = $("searchMetrics"); metrics.classList.remove("hidden");
    const items = res.matches || (res.result ? [res.result] : []);
    metrics.innerHTML = `<strong>${esc(res.algorithm)}</strong> · Query: <code>${esc(q)}</code> · Comparisons: <strong>${res.comparisons}</strong> · Time: <strong>${res.elapsed_ms} ms</strong> · Matches: <strong>${items.length}</strong>` +
      (res.table_stats ? ` · Collisions: <strong>${res.table_stats.collisions}</strong> (load factor ${res.table_stats.load_factor})` : "");
    const container = $("searchResults");
    if (!items.length) { container.innerHTML = `<div class="list-item muted">No matching records found for "${esc(q)}".</div>`; return; }
    container.innerHTML = items.map((it) => `
      <div class="list-item">
        <div class="list-item-head"><div><code>${esc(it.id)}</code> <strong>${esc(it.name)}</strong></div><div>${badgeType(it.report_type)} ${badgeStatus(it.status)}</div></div>
        <div class="muted">${esc(it.category)} · ${esc(it.location)} · ${esc(it.date)} — ${esc(it.description)}</div>
      </div>`).join("");
  } catch (err) { showToast(err.message); }
});

$("runSortBtn").addEventListener("click", async () => {
  try {
    const res = await api(`/api/sort?by=${$("sortBy").value}&order=${$("sortOrder").value}`);
    const b = res.bubble_sort, i = res.insertion_sort;
    $("sortComparison").innerHTML = `
      <div class="card"><h3>Bubble Sort (early-exit)</h3><p class="muted">n = ${b.input_size} · Comparisons: <strong>${b.comparisons}</strong> · Swaps: <strong>${b.swaps}</strong> · Time: <strong>${b.elapsed_ms} ms</strong></p><span class="badge badge-muted">O(n²) avg/worst · O(n) best</span></div>
      <div class="card"><h3>Insertion Sort</h3><p class="muted">n = ${i.input_size} · Comparisons: <strong>${i.comparisons}</strong> · Shifts: <strong>${i.shifts}</strong> · Time: <strong>${i.elapsed_ms} ms</strong></p><span class="badge badge-found">Identical output: ${res.results_identical ? "Yes ✓" : "No"}</span></div>`;
    $("sortTableBody").innerHTML = res.items.map((it) => `
      <tr><td><code>${esc(it.id)}</code></td><td><strong>${esc(it.name)}</strong></td><td>${esc(it.category)}</td><td>${esc(it.location)}</td><td>${esc(it.date)}</td><td>${badgeType(it.report_type)}</td></tr>`).join("");
  } catch (err) { showToast(err.message); }
});

function populateMatchSelect() {
  const lost = state.items.filter((x) => x.report_type === "lost");
  $("matchLostSelect").innerHTML = lost.length
    ? lost.map((it) => `<option value="${esc(it.id)}">${esc(it.id)} — ${esc(it.name)} (${esc(it.category)})</option>`).join("")
    : `<option value="">No lost items available</option>`;
}

$("findMatchesBtn").addEventListener("click", async () => {
  const id = $("matchLostSelect").value;
  if (!id) return;
  try {
    const res = await api(`/api/matches/${encodeURIComponent(id)}`);
    const meta = $("matchMeta"); meta.classList.remove("hidden");
    meta.innerHTML = `Category Bucket: <strong>${esc(res.category)}</strong> · Candidates: <strong>${res.candidates_checked}</strong> · Hash comps: <strong>${res.hash_comparisons}</strong> · Rule checks: <strong>${res.rule_comparisons}</strong> · Time: <strong>${res.elapsed_ms} ms</strong>`;
    const list = $("matchResults");
    if (!res.suggestions.length) { list.innerHTML = `<div class="list-item muted">No matching found candidates met the similarity rules.</div>`; return; }
    list.innerHTML = res.suggestions.map((s) => `
      <div class="list-item">
        <div class="list-item-head"><div><code>${esc(s.candidate.id)}</code> <strong>${esc(s.candidate.name)}</strong> (${esc(s.candidate.location)}, ${esc(s.candidate.date)})</div><span class="badge badge-found">Score: ${s.score}/100</span></div>
        <ul class="reasons">${s.reasons.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>
        <p class="disclaimer">${esc(s.disclaimer)}</p>
      </div>`).join("");
  } catch (err) { showToast(err.message); }
});

function populateClaimItemSelect() {
  const found = state.items.filter((x) => x.report_type === "found" && x.status !== "Returned");
  $("claimItemSelect").innerHTML = found.map((it) => `<option value="${esc(it.id)}">${esc(it.id)} — ${esc(it.name)}</option>`).join("");
}

async function loadClaims() {
  const data = await api("/api/claims");
  $("claimQueueList").innerHTML = data.queue_fifo.length
    ? data.queue_fifo.map((c, idx) => `
      <div class="list-item">
        <div class="list-item-head"><div>${idx === 0 ? `<span class="badge badge-returned">FRONT (NEXT)</span> ` : ""}<code>${esc(c.claim_id)}</code> → Item <code>${esc(c.item_id)}</code></div><span class="badge badge-muted">${esc(c.submitted_at)}</span></div>
        <div class="muted">Claimant: ${esc(c.claimant_label)} · Verification: ${esc(c.verification_note)}</div>
      </div>`).join("")
    : `<div class="list-item muted">Queue is empty — no pending claims.</div>`;
  $("claimHistoryList").innerHTML = data.history.length
    ? data.history.map((c) => `
      <div class="list-item">
        <div class="list-item-head"><div><code>${esc(c.claim_id)}</code> → Item <code>${esc(c.item_id)}</code></div><span class="badge ${c.status === "Approved" ? "badge-found" : "badge-lost"}">${esc(c.status)}</span></div>
        <div class="muted">Claimant: ${esc(c.claimant_label)}${c.reviewer_note ? ` · Reviewer note: ${esc(c.reviewer_note)}` : ""}</div>
      </div>`).join("")
    : `<div class="list-item muted">No processed claims yet.</div>`;
}

$("claimForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const res = await api("/api/claims", { method: "POST", body: JSON.stringify({ item_id: $("claimItemSelect").value, claimant_label: $("claimantLabel").value, verification_note: $("claimNote").value }) });
    $("claimForm").reset(); showToast(`Claim ${res.claim.claim_id} added to rear of FIFO queue.`);
    await refreshSummary(); await loadClaims();
  } catch (err) { showToast(err.message); }
});

async function processFront(decision) {
  try {
    const res = await api("/api/claims/process", { method: "POST", body: JSON.stringify({ decision, reviewer_note: $("reviewerNote").value }) });
    $("reviewerNote").value = ""; showToast(`${res.processed_claim.claim_id} ${res.processed_claim.status}.`);
    await refreshSummary(); await loadClaims(); await loadItems();
  } catch (err) { showToast(err.message); }
}
$("approveNextBtn").addEventListener("click", () => processFront("approve"));
$("rejectNextBtn").addEventListener("click", () => processFront("reject"));

async function loadUndo() {
  const data = await api("/api/undo");
  $("undoStackList").innerHTML = data.stack_lifo.length
    ? data.stack_lifo.map((it, idx) => `
      <div class="list-item">
        <div class="list-item-head"><div>${idx === 0 ? `<span class="badge badge-returned">TOP (LIFO)</span> ` : ""}<code>${esc(it.id)}</code> <strong>${esc(it.name)}</strong></div><div>${badgeType(it.report_type)}</div></div>
        <div class="muted">${esc(it.category)} · ${esc(it.location)} · ${esc(it.date)}</div>
      </div>`).join("")
    : `<div class="list-item muted">Undo stack is empty. Delete an item in F1 to push it here.</div>`;
}

$("undoBtn").addEventListener("click", async () => {
  try {
    const res = await api("/api/undo", { method: "POST" });
    showToast(`Restored ${res.restored.id} (${res.restored.name}) and re-indexed!`);
    await refreshSummary(); await loadItems(); await loadUndo();
  } catch (err) { showToast(err.message); }
});

async function loadBenchmarks(refresh) {
  const data = await api(`/api/benchmarks${refresh ? "?refresh=1" : ""}`);
  const rows = [
    ["Linear Search (hit)", "linear_search_hit"], ["Linear Search (miss)", "linear_search_miss"],
    ["Hash Lookup (hit)", "hash_lookup_hit"], ["Hash Lookup (miss)", "hash_lookup_miss"],
    ["Bubble Sort (name)", "bubble_sort_name"], ["Insertion Sort (name)", "insertion_sort_name"],
    ["Bubble Sort (date)", "bubble_sort_date"], ["Insertion Sort (date)", "insertion_sort_date"],
  ];
  $("perfTableBody").innerHTML = rows.map(([label, key]) => {
    const r = data.results[key];
    return `<tr><td><strong>${esc(label)}</strong></td><td>${r[0].comparisons} / ${r[0].elapsed_ms} ms</td><td>${r[1].comparisons} / ${r[1].elapsed_ms} ms</td><td>${r[2].comparisons} / ${r[2].elapsed_ms} ms</td><td><code>${esc(r[0].time_complexity)}</code> · Space <code>${esc(r[0].space_complexity)}</code></td></tr>`;
  }).join("");
  const htStats = data.results.hash_table_stats || [];
  $("hashStatsCard").innerHTML = `<h3>Chained Hash Table Collision Analysis</h3><p class="muted">${htStats.map((s) => `n=${s.input_size}: cap=${s.capacity}, collisions=${s.collisions}, max chain=${s.max_chain_length}, load factor=${s.load_factor}`).join(" · ")}</p>`;
}
$("refreshBenchBtn").addEventListener("click", () => loadBenchmarks(true));

(async function init() { await refreshSummary(); await loadItems(); })();
