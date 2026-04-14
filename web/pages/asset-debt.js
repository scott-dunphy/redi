import { api, state, showToast, confirmModal, currency, fmtDate, renderTable, buildFormFields, collectFormData, populateSelect } from "/static/app.js";

let selectedRecord = null;

const TABLE_COLS = [
  { key: "asset_name", label: "Asset" },
  { key: "fund_name", label: "Fund" },
  { key: "reporting_quarter", label: "Quarter", format: (v) => fmtDate(v) },
  { key: "lender", label: "Lender" },
  { key: "loan_type", label: "Loan Type" },
  { key: "interest_rate", label: "Rate", format: (v) => v ? `${(Number(v)*100).toFixed(2)}%` : "" },
  { key: "book_value", label: "Book Value", format: (v) => currency(v) },
  { key: "maturity_date", label: "Maturity", format: (v) => fmtDate(v) },
];

function formSections() {
  return [{ title: "Debt Details", open: true, fields: [
    { key: "asset_id", label: "Asset", type: "select", options: "assets", required: true },
    { key: "fund_id", label: "Fund", type: "select", options: "funds", required: true },
    { key: "reporting_quarter", label: "Quarter", type: "date", required: true },
    { key: "lender", label: "Lender" },
    { key: "loan_type", label: "Loan Type", type: "select", enum: "loan_rate_type" },
    { key: "paydown_type", label: "Paydown Type", type: "select", enum: "paydown_type" },
    { key: "loan_rate", label: "Loan Rate", type: "number" },
    { key: "interest_rate", label: "Interest Rate", type: "number" },
    { key: "origination_date", label: "Origination Date", type: "date" },
    { key: "maturity_date", label: "Maturity Date", type: "date" },
    { key: "fully_extended_maturity", label: "Fully Extended Maturity", type: "date" },
    { key: "derivative_maturity", label: "Derivative Maturity", type: "date" },
    { key: "book_value", label: "Book Value", type: "number" },
    { key: "market_value", label: "Market Value", type: "number" },
    { key: "principal_payment", label: "Principal Payment", type: "number" },
    { key: "interest_expense", label: "Interest Expense", type: "number" },
    { key: "debt_service", label: "Debt Service", type: "number" },
  ]}];
}

export async function initAssetDebt() {
  selectedRecord = null;
  const container = document.getElementById("page-container");
  container.innerHTML = `
    <div class="panel-header"><h1 class="page-title">Asset-Level Debt</h1><button class="button" id="new-btn">New Record</button></div>
    <div class="filter-bar"><label>Fund <select id="filter-fund"></select></label><label>Asset <select id="filter-asset"></select></label></div>
    <div class="panel"><div id="data-table"></div></div>
    <div class="form-panel" id="form-panel" style="display:none">
      <div class="panel-header"><h2 id="form-title">Create</h2><div class="inline-actions"><button class="button button-danger button-sm" id="delete-btn" style="display:none">Delete</button><button class="button button-secondary button-sm" id="cancel-btn">Cancel</button></div></div>
      <form id="record-form"><div id="form-fields"></div><div class="form-actions"><button class="button" type="submit">Save</button></div></form>
    </div>
  `;
  populateSelect(document.getElementById("filter-fund"), state.options.funds, true, "All Funds");
  populateSelect(document.getElementById("filter-asset"), state.options.assets, true, "All Assets");
  let filterFundId = "", filterAssetId = "";
  document.getElementById("filter-fund").addEventListener("change", (e) => { filterFundId = e.target.value; load(); });
  document.getElementById("filter-asset").addEventListener("change", (e) => { filterAssetId = e.target.value; load(); });
  document.getElementById("new-btn").addEventListener("click", () => { selectedRecord = null; showForm(); });
  document.getElementById("cancel-btn").addEventListener("click", hideForm);
  document.getElementById("record-form").addEventListener("submit", handleSubmit);
  document.getElementById("delete-btn").addEventListener("click", handleDelete);

  async function load() {
    const p = []; if (filterFundId) p.push(`fund_id=${filterFundId}`); if (filterAssetId) p.push(`asset_id=${filterAssetId}`);
    const rows = await api("/api/asset-debt" + (p.length ? "?" + p.join("&") : ""));
    renderTable("data-table", TABLE_COLS, rows, { onRowClick: (r) => { selectedRecord = r; showForm(r); }, idField: "asset_debt_id" });
  }
  function showForm(r = {}) {
    document.getElementById("form-panel").style.display = "block";
    document.getElementById("form-title").textContent = r.asset_debt_id ? "Edit" : "Create";
    document.getElementById("delete-btn").style.display = r.asset_debt_id ? "inline-block" : "none";
    document.getElementById("form-fields").innerHTML = buildFormFields(formSections(), r, state.enums, state.options);
  }
  function hideForm() { selectedRecord = null; document.getElementById("form-panel").style.display = "none"; }
  async function handleSubmit(e) {
    e.preventDefault(); const data = collectFormData(document.getElementById("record-form"));
    try {
      if (selectedRecord?.asset_debt_id) { await api(`/api/asset-debt/${selectedRecord.asset_debt_id}`, { method: "PUT", body: JSON.stringify(data) }); showToast("Updated"); }
      else { await api("/api/asset-debt", { method: "POST", body: JSON.stringify(data) }); showToast("Created"); }
      hideForm(); await load();
    } catch (err) { showToast(err.message); }
  }
  async function handleDelete() {
    if (!selectedRecord) return;
    if (!(await confirmModal("Delete", "Delete this debt record?"))) return;
    try { await api(`/api/asset-debt/${selectedRecord.asset_debt_id}`, { method: "DELETE" }); showToast("Deleted"); hideForm(); await load(); } catch (err) { showToast(err.message); }
  }
  await load();
}
