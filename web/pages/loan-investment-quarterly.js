import { api, state, showToast, confirmModal, currency, pct, fmtDate, renderTable, buildFormFields, collectFormData, populateSelect } from "/static/app.js";

let selectedRecord = null;

const TABLE_COLS = [
  { key: "asset_name", label: "Loan" },
  { key: "fund_name", label: "Fund" },
  { key: "reporting_quarter", label: "Quarter", format: (v) => fmtDate(v) },
  { key: "nav", label: "NAV", format: (v) => currency(v) },
  { key: "book_value", label: "Book Value", format: (v) => currency(v) },
  { key: "loan_lifecycle", label: "Lifecycle" },
  { key: "event_of_default", label: "Default Status" },
];

function formSections() {
  return [
    { title: "Context", open: true, fields: [
      { key: "loan_investment_id", label: "Loan Investment", type: "select", options: "loan_investments", required: true },
      { key: "fund_id", label: "Fund", type: "select", options: "funds", required: true },
      { key: "reporting_quarter", label: "Quarter", type: "date", required: true },
      { key: "is_new_asset", label: "New Asset", type: "checkbox" },
    ]},
    { title: "Financial", open: true, fields: [
      { key: "effective_ownership_share", label: "Effective Ownership %", type: "number" },
      { key: "committed_capital", label: "Committed Capital", type: "number" },
      { key: "paid_in_capital", label: "Paid-in Capital", type: "number" },
      { key: "total_distributions", label: "Total Distributions", type: "number" },
      { key: "nav", label: "NAV", type: "number" },
    ]},
    { title: "Performance", open: false, fields: [
      { key: "unlev_total_return_qtr", label: "Unlev Return (Qtr)", type: "number" },
      { key: "unlev_total_return_si", label: "Unlev Return (SI)", type: "number" },
      { key: "leveraged_gross_irr_si", label: "Lev Gross IRR (SI)", type: "number" },
      { key: "gross_tvpi_si", label: "Gross TVPI (SI)", type: "number" },
    ]},
    { title: "Loan Details", open: false, fields: [
      { key: "loan_lifecycle", label: "Lifecycle", type: "select", enum: "loan_lifecycle" },
      { key: "event_of_default", label: "Default Status", type: "select", enum: "default_status" },
      { key: "loan_type", label: "Loan Type", type: "select", enum: "loan_rate_type" },
      { key: "paydown_type", label: "Paydown Type", type: "select", enum: "paydown_type" },
      { key: "loan_rate", label: "Loan Rate", type: "number" },
      { key: "interest_rate", label: "Interest Rate", type: "number" },
      { key: "origination_date", label: "Origination", type: "date" },
      { key: "maturity_date", label: "Maturity", type: "date" },
      { key: "fully_extended_maturity", label: "Fully Extended", type: "date" },
      { key: "book_value", label: "Book Value", type: "number" },
      { key: "market_value", label: "Market Value", type: "number" },
      { key: "principal_receipt", label: "Principal Receipt", type: "number" },
      { key: "interest_income", label: "Interest Income", type: "number" },
      { key: "debt_service_received", label: "Debt Service Received", type: "number" },
      { key: "first_dollar_ltv", label: "First Dollar LTV", type: "number" },
      { key: "last_dollar_ltv", label: "Last Dollar LTV", type: "number" },
    ]},
    { title: "Business Plan", open: false, fields: [
      { key: "projected_gross_irr", label: "Projected Gross IRR", type: "number" },
      { key: "projected_gross_tvpi", label: "Projected Gross TVPI", type: "number" },
    ]},
    { title: "Collateral", open: false, fields: [
      { key: "collateral_gmv", label: "Collateral GMV", type: "number" },
      { key: "collateral_noi", label: "Collateral NOI", type: "number" },
      { key: "collateral_pct_leased", label: "Collateral % Leased", type: "number" },
    ]},
  ];
}

export async function initLoanInvestmentQuarterly() {
  selectedRecord = null;
  const container = document.getElementById("page-container");
  container.innerHTML = `
    <div class="panel-header"><h1 class="page-title">Loan Investment Quarterly</h1><button class="button" id="new-btn">New Record</button></div>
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
    const url = filterFundId ? `/api/loan-investment-quarterly?fund_id=${filterFundId}` : "/api/loan-investment-quarterly";
    const rows = await api(url);
    renderTable("data-table", TABLE_COLS, rows, { onRowClick: (r) => { selectedRecord = r; showForm(r); }, idField: "loan_inv_quarterly_id" });
  }
  function showForm(r = {}) {
    document.getElementById("form-panel").style.display = "block";
    document.getElementById("form-title").textContent = r.loan_inv_quarterly_id ? "Edit" : "Create";
    document.getElementById("delete-btn").style.display = r.loan_inv_quarterly_id ? "inline-block" : "none";
    document.getElementById("form-fields").innerHTML = buildFormFields(formSections(), r, state.enums, state.options);
  }
  function hideForm() { selectedRecord = null; document.getElementById("form-panel").style.display = "none"; }
  async function handleSubmit(e) {
    e.preventDefault(); const data = collectFormData(document.getElementById("record-form"));
    try {
      if (selectedRecord?.loan_inv_quarterly_id) { await api(`/api/loan-investment-quarterly/${selectedRecord.loan_inv_quarterly_id}`, { method: "PUT", body: JSON.stringify(data) }); showToast("Updated"); }
      else { await api("/api/loan-investment-quarterly", { method: "POST", body: JSON.stringify(data) }); showToast("Created"); }
      hideForm(); await load();
    } catch (err) { showToast(err.message); }
  }
  async function handleDelete() {
    if (!selectedRecord) return;
    if (!(await confirmModal("Delete", "Delete this record?"))) return;
    try { await api(`/api/loan-investment-quarterly/${selectedRecord.loan_inv_quarterly_id}`, { method: "DELETE" }); showToast("Deleted"); hideForm(); await load(); } catch (err) { showToast(err.message); }
  }
  await load();
}
