import { api, state, showToast, confirmModal, currency, pct, fmtDate, renderTable, buildFormFields, collectFormData, populateSelect } from "/static/app.js";

let selectedRecord = null;

const TABLE_COLS = [
  { key: "asset_name", label: "Asset" },
  { key: "fund_name", label: "Fund" },
  { key: "reporting_quarter", label: "Quarter", format: (v) => fmtDate(v) },
  { key: "gross_market_value", label: "GMV", format: (v) => currency(v) },
  { key: "nav", label: "NAV", format: (v) => currency(v) },
  { key: "noi", label: "NOI", format: (v) => currency(v) },
  { key: "pct_leased", label: "% Leased", format: (v) => pct(v) },
  { key: "lifecycle", label: "Lifecycle" },
];

function formSections() {
  return [
    { title: "Context", open: true, fields: [
      { key: "asset_id", label: "Asset", type: "select", options: "assets", required: true },
      { key: "fund_id", label: "Fund", type: "select", options: "funds", required: true },
      { key: "reporting_quarter", label: "Quarter", type: "date", required: true },
      { key: "is_new_asset", label: "New Asset", type: "checkbox" },
    ]},
    { title: "Financial (Vehicle Share)", open: true, fields: [
      { key: "effective_ownership_share", label: "Effective Ownership %", type: "number" },
      { key: "committed_capital", label: "Committed Capital", type: "number" },
      { key: "paid_in_capital", label: "Paid-in Capital", type: "number" },
      { key: "total_distributions", label: "Total Distributions", type: "number" },
      { key: "nav", label: "NAV", type: "number" },
    ]},
    { title: "Performance", open: false, fields: [
      { key: "unlev_total_return_qtr", label: "Unlev Total Return (Qtr)", type: "number" },
      { key: "unlev_total_return_si", label: "Unlev Total Return (SI)", type: "number" },
      { key: "leveraged_gross_irr_si", label: "Leveraged Gross IRR (SI)", type: "number" },
      { key: "gross_tvpi_si", label: "Gross TVPI (SI)", type: "number" },
    ]},
    { title: "Financial (100% Share)", open: false, fields: [
      { key: "gross_market_value", label: "Gross Market Value", type: "number" },
      { key: "gross_cost_basis", label: "Gross Cost Basis", type: "number" },
      { key: "capital_expenditures", label: "Capital Expenditures", type: "number" },
      { key: "noi", label: "NOI", type: "number" },
      { key: "contract_rent_qtr", label: "Contract Rent (Qtr)", type: "number" },
      { key: "market_rent_qtr", label: "Market Rent (Qtr)", type: "number" },
    ]},
    { title: "Valuation", open: false, fields: [
      { key: "appraisal_type", label: "Appraisal Type", type: "select", enum: "appraisal_type" },
      { key: "appraisal_date", label: "Appraisal Date", type: "date" },
      { key: "contract_rent_next12", label: "Contract Rent (Next 12m)", type: "number" },
      { key: "market_rent_next12", label: "Market Rent (Next 12m)", type: "number" },
      { key: "going_in_cap_rate", label: "Going-in Cap Rate", type: "number" },
      { key: "discount_rate", label: "Discount Rate", type: "number" },
      { key: "terminal_cap_rate", label: "Terminal Cap Rate", type: "number" },
      { key: "stabilized_cap_rate", label: "Stabilized Cap Rate", type: "number" },
      { key: "rent_growth_3yr", label: "Rent Growth (3yr)", type: "number" },
      { key: "rent_growth_10yr", label: "Rent Growth (10yr)", type: "number" },
      { key: "net_initial_yield", label: "Net Initial Yield", type: "number" },
      { key: "reversionary_potential", label: "Reversionary Potential", type: "number" },
    ]},
    { title: "Operations", open: false, fields: [
      { key: "lifecycle", label: "Lifecycle", type: "select", enum: "lifecycle" },
      { key: "pct_leased", label: "% Leased", type: "number" },
      { key: "lease_roll_next12", label: "Lease Roll (Next 12m)", type: "number" },
      { key: "wa_lease_term_yrs", label: "WA Lease Term (Yrs)", type: "number" },
      { key: "wa_lease_to_break_yrs", label: "WA Lease to Break (Yrs)", type: "number" },
    ]},
    { title: "Business Plan", open: false, fields: [
      { key: "projected_delivery_date", label: "Projected Delivery", type: "date" },
      { key: "projected_stabilized_date", label: "Projected Stabilized", type: "date" },
      { key: "projected_gmv_at_stab", label: "Projected GMV at Stab", type: "number" },
      { key: "projected_cost_at_stab", label: "Projected Cost at Stab", type: "number" },
      { key: "projected_exit_date", label: "Projected Exit Date", type: "date" },
      { key: "projected_gross_sales", label: "Projected Gross Sales", type: "number" },
      { key: "projected_gross_irr", label: "Projected Gross IRR", type: "number" },
      { key: "projected_gross_tvpi", label: "Projected Gross TVPI", type: "number" },
    ]},
  ];
}

export async function initAssetQuarterly() {
  selectedRecord = null;
  const container = document.getElementById("page-container");
  container.innerHTML = `
    <div class="panel-header"><h1 class="page-title">Asset Quarterly Data</h1><button class="button" id="new-btn">New Record</button></div>
    <div class="filter-bar">
      <label>Fund <select id="filter-fund"></select></label>
      <label>Asset <select id="filter-asset"></select></label>
    </div>
    <div class="panel"><div id="data-table"></div></div>
    <div class="form-panel" id="form-panel" style="display:none">
      <div class="panel-header"><h2 id="form-title">Create</h2><div class="inline-actions"><button class="button button-danger button-sm" id="delete-btn" style="display:none">Delete</button><button class="button button-secondary button-sm" id="cancel-btn">Cancel</button></div></div>
      <form id="record-form"><div id="form-fields"></div><div class="form-actions"><button class="button" type="submit">Save</button></div></form>
    </div>
  `;
  const fundSelect = document.getElementById("filter-fund");
  const assetSelect = document.getElementById("filter-asset");
  populateSelect(fundSelect, state.options.funds, true, "All Funds");
  populateSelect(assetSelect, state.options.assets, true, "All Assets");
  let filterFundId = "", filterAssetId = "";
  fundSelect.addEventListener("change", () => { filterFundId = fundSelect.value; load(); });
  assetSelect.addEventListener("change", () => { filterAssetId = assetSelect.value; load(); });
  document.getElementById("new-btn").addEventListener("click", () => { selectedRecord = null; showForm(); });
  document.getElementById("cancel-btn").addEventListener("click", hideForm);
  document.getElementById("record-form").addEventListener("submit", handleSubmit);
  document.getElementById("delete-btn").addEventListener("click", handleDelete);

  async function load() {
    const params = [];
    if (filterFundId) params.push(`fund_id=${filterFundId}`);
    if (filterAssetId) params.push(`asset_id=${filterAssetId}`);
    const url = "/api/asset-quarterly" + (params.length ? "?" + params.join("&") : "");
    const rows = await api(url);
    renderTable("data-table", TABLE_COLS, rows, { onRowClick: (r) => { selectedRecord = r; showForm(r); }, idField: "asset_quarterly_id" });
  }
  function showForm(r = {}) {
    document.getElementById("form-panel").style.display = "block";
    document.getElementById("form-title").textContent = r.asset_quarterly_id ? "Edit" : "Create";
    document.getElementById("delete-btn").style.display = r.asset_quarterly_id ? "inline-block" : "none";
    document.getElementById("form-fields").innerHTML = buildFormFields(formSections(), r, state.enums, state.options);
  }
  function hideForm() { selectedRecord = null; document.getElementById("form-panel").style.display = "none"; }
  async function handleSubmit(e) {
    e.preventDefault();
    const data = collectFormData(document.getElementById("record-form"));
    try {
      if (selectedRecord?.asset_quarterly_id) { await api(`/api/asset-quarterly/${selectedRecord.asset_quarterly_id}`, { method: "PUT", body: JSON.stringify(data) }); showToast("Updated"); }
      else { await api("/api/asset-quarterly", { method: "POST", body: JSON.stringify(data) }); showToast("Created"); }
      hideForm(); await load();
    } catch (err) { showToast(err.message); }
  }
  async function handleDelete() {
    if (!selectedRecord) return;
    if (!(await confirmModal("Delete", "Delete this record?"))) return;
    try { await api(`/api/asset-quarterly/${selectedRecord.asset_quarterly_id}`, { method: "DELETE" }); showToast("Deleted"); hideForm(); await load(); } catch (err) { showToast(err.message); }
  }
  await load();
}
