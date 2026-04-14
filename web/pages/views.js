import { api } from "/static/app.js";

const VIEW_OPTIONS = [
  { key: "fund-latest", label: "Fund Latest Snapshot" },
  { key: "asset-detail", label: "Asset Detail" },
  { key: "fund-performance", label: "Fund Performance Time Series" },
  { key: "debt-maturity", label: "Debt Maturity Schedule" },
];

export async function initViews() {
  const container = document.getElementById("page-container");
  container.innerHTML = `
    <h1 class="page-title">Database Views</h1>
    <div class="tabs">
      ${VIEW_OPTIONS.map((v, i) => `<button class="tab ${i === 0 ? "active" : ""}" data-view="${v.key}">${v.label}</button>`).join("")}
    </div>
    <div class="panel"><div id="view-table"><div class="empty-state">Loading...</div></div></div>
  `;

  container.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      container.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      loadView(tab.dataset.view);
    });
  });

  await loadView(VIEW_OPTIONS[0].key);
}

async function loadView(viewName) {
  const tableEl = document.getElementById("view-table");
  tableEl.innerHTML = '<div class="empty-state">Loading...</div>';

  try {
    const rows = await api(`/api/views/${viewName}`);
    if (!rows.length) {
      tableEl.innerHTML = '<div class="empty-state">No data.</div>';
      return;
    }
    const cols = Object.keys(rows[0]);
    tableEl.innerHTML = `
      <div class="table-wrap"><table><thead><tr>
        ${cols.map((c) => `<th>${c.replace(/_/g, " ")}</th>`).join("")}
      </tr></thead><tbody>
        ${rows.map((r) => `<tr>${cols.map((c) => `<td>${r[c] ?? ""}</td>`).join("")}</tr>`).join("")}
      </tbody></table></div>
    `;
  } catch (err) {
    tableEl.innerHTML = `<div class="empty-state">Error: ${err.message}</div>`;
  }
}
