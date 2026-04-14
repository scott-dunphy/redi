import { api, state, showToast, confirmModal, currency, fmtDate, renderTable, buildFormFields, collectFormData, populateSelect } from "/static/app.js";

let selectedRecord = null;

const TABLE_COLS = [
  { key: "portfolio_asset_name", label: "Portfolio Asset" },
  { key: "fund_name", label: "Fund" },
  { key: "reporting_quarter", label: "Quarter", format: (v) => fmtDate(v) },
  { key: "gross_market_value", label: "GMV", format: (v) => currency(v) },
  { key: "nav", label: "NAV", format: (v) => currency(v) },
  { key: "lifecycle", label: "Lifecycle" },
];

function formSections() {
  return [{ title: "Portfolio Asset Quarterly", open: true, fields: [
    { key: "portfolio_asset_id", label: "Portfolio Asset", type: "select", options: "portfolio_assets", required: true },
    { key: "fund_id", label: "Fund", type: "select", options: "funds", required: true },
    { key: "reporting_quarter", label: "Quarter", type: "date", required: true },
    { key: "is_new_asset", label: "New Asset", type: "checkbox" },
    { key: "effective_ownership_share", label: "Effective Ownership %", type: "number" },
    { key: "nav", label: "NAV", type: "number" },
    { key: "gross_market_value", label: "Gross Market Value", type: "number" },
    { key: "lifecycle", label: "Lifecycle", type: "select", enum: "lifecycle" },
  ]}];
}

export async function initPortfolioAssetQuarterly() {
  selectedRecord = null;
  const container = document.getElementById("page-container");
  container.innerHTML = `
    <div class="panel-header"><h1 class="page-title">Portfolio Asset Quarterly</h1><button class="button" id="new-btn">New Record</button></div>
    <div class="filter-bar"><label>Fund <select id="filter-fund"></select></label></div>
    <div class="panel"><div id="data-table"></div></div>
    <div class="form-panel" id="form-panel" style="display:none">
      <div class="panel-header"><h2 id="form-title">Create</h2><div class="inline-actions"><button class="button button-danger button-sm" id="delete-btn" style="display:none">Delete</button><button class="button button-secondary button-sm" id="cancel-btn">Cancel</button></div></div>
      <form id="record-form"><div id="form-fields"></div><div class="form-actions"><button class="button" type="submit">Save</button></div></form>
    </div>
  `;
  populateSelect(document.getElementById("filter-fund"), state.options.funds, true, "All Funds");
  let filterFundId = "";
  document.getElementById("filter-fund").addEventListener("change", (e) => { filterFundId = e.target.value; load(); });
  document.getElementById("new-btn").addEventListener("click", () => { selectedRecord = null; showForm(); });
  document.getElementById("cancel-btn").addEventListener("click", hideForm);
  document.getElementById("record-form").addEventListener("submit", handleSubmit);
  document.getElementById("delete-btn").addEventListener("click", handleDelete);

  async function load() {
    const url = filterFundId ? `/api/portfolio-asset-quarterly?fund_id=${filterFundId}` : "/api/portfolio-asset-quarterly";
    const rows = await api(url);
    renderTable("data-table", TABLE_COLS, rows, { onRowClick: (r) => { selectedRecord = r; showForm(r); }, idField: "pa_quarterly_id" });
  }
  function showForm(r = {}) {
    document.getElementById("form-panel").style.display = "block";
    document.getElementById("form-title").textContent = r.pa_quarterly_id ? "Edit" : "Create";
    document.getElementById("delete-btn").style.display = r.pa_quarterly_id ? "inline-block" : "none";
    document.getElementById("form-fields").innerHTML = buildFormFields(formSections(), r, state.enums, state.options);
  }
  function hideForm() { selectedRecord = null; document.getElementById("form-panel").style.display = "none"; }
  async function handleSubmit(e) {
    e.preventDefault(); const data = collectFormData(document.getElementById("record-form"));
    try {
      if (selectedRecord?.pa_quarterly_id) { await api(`/api/portfolio-asset-quarterly/${selectedRecord.pa_quarterly_id}`, { method: "PUT", body: JSON.stringify(data) }); showToast("Updated"); }
      else { await api("/api/portfolio-asset-quarterly", { method: "POST", body: JSON.stringify(data) }); showToast("Created"); }
      hideForm(); await load();
    } catch (err) { showToast(err.message); }
  }
  async function handleDelete() {
    if (!selectedRecord) return;
    if (!(await confirmModal("Delete", "Delete this record?"))) return;
    try { await api(`/api/portfolio-asset-quarterly/${selectedRecord.pa_quarterly_id}`, { method: "DELETE" }); showToast("Deleted"); hideForm(); await load(); } catch (err) { showToast(err.message); }
  }
  await load();
}
