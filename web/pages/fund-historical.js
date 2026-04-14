import { api, state, showToast, confirmModal, currency, pct, fmtDate, renderTable, buildFormFields, collectFormData, populateSelect } from "/static/app.js";

let selectedRecord = null;

const TABLE_COLS = [
  { key: "fund_name", label: "Fund" },
  { key: "reporting_quarter", label: "Quarter", format: (v) => fmtDate(v) },
  { key: "fund_nav", label: "NAV", format: (v) => currency(v) },
  { key: "fund_gav", label: "GAV", format: (v) => currency(v) },
  { key: "leverage_ltv_pct", label: "LTV", format: (v) => pct(v) },
  { key: "gross_twr_total", label: "Gross TWR", format: (v) => pct(v) },
  { key: "net_twr_total", label: "Net TWR", format: (v) => pct(v) },
];

function formSections() {
  return [
    { title: "Context", open: true, fields: [
      { key: "fund_id", label: "Fund", type: "select", options: "funds", required: true },
      { key: "reporting_quarter", label: "Quarter", type: "date", required: true },
    ]},
    { title: "Balance Sheet", open: true, fields: [
      { key: "fund_gav", label: "Fund GAV", type: "number" },
      { key: "fund_nav", label: "Fund NAV", type: "number" },
      { key: "re_investments_gmv", label: "RE Investments GMV", type: "number" },
      { key: "re_investments_nav", label: "RE Investments NAV", type: "number" },
      { key: "leverage_ltv_pct", label: "Leverage LTV %", type: "number" },
    ]},
    { title: "Income Statement", open: false, fields: [
      { key: "net_investment_income_bf", label: "Net Investment Income (BF)", type: "number" },
      { key: "mgmt_fees_accrued", label: "Mgmt Fees", type: "number" },
      { key: "appreciation_bf", label: "Appreciation (BF)", type: "number" },
      { key: "debt_appreciation_bf", label: "Debt Appreciation", type: "number" },
      { key: "re_appreciation_bf", label: "RE Appreciation", type: "number" },
      { key: "incentive_fees_accrued", label: "Incentive Fees", type: "number" },
      { key: "distributed_income", label: "Distributed Income", type: "number" },
    ]},
    { title: "Performance", open: false, fields: [
      { key: "weighted_avg_equity", label: "Weighted Avg Equity", type: "number" },
      { key: "gross_twr_total", label: "Gross TWR Total", type: "number" },
      { key: "gross_twr_total_prefx", label: "Gross TWR Pre-FX", type: "number" },
      { key: "gross_twr_income", label: "Gross TWR Income", type: "number" },
      { key: "gross_twr_income_prefx", label: "Gross TWR Income Pre-FX", type: "number" },
      { key: "gross_twr_appr", label: "Gross TWR Appr", type: "number" },
      { key: "gross_twr_appr_prefx", label: "Gross TWR Appr Pre-FX", type: "number" },
      { key: "gross_twr_appr_re", label: "Gross TWR RE Appr", type: "number" },
      { key: "gross_twr_appr_debt", label: "Gross TWR Debt Appr", type: "number" },
      { key: "net_twr_total", label: "Net TWR Total", type: "number" },
      { key: "net_twr_total_prefx", label: "Net TWR Pre-FX", type: "number" },
      { key: "net_twr_income", label: "Net TWR Income", type: "number" },
      { key: "net_twr_income_prefx", label: "Net TWR Income Pre-FX", type: "number" },
      { key: "net_twr_appr", label: "Net TWR Appr", type: "number" },
      { key: "net_twr_appr_prefx", label: "Net TWR Appr Pre-FX", type: "number" },
    ]},
    { title: "Valuation", open: false, fields: [
      { key: "going_in_cap_rate", label: "Going-in Cap Rate", type: "number" },
      { key: "discount_rate", label: "Discount Rate", type: "number" },
      { key: "terminal_cap_rate", label: "Terminal Cap Rate", type: "number" },
      { key: "stabilized_cap_rate", label: "Stabilized Cap Rate", type: "number" },
      { key: "net_initial_yield", label: "Net Initial Yield", type: "number" },
      { key: "reversionary_potential", label: "Reversionary Potential", type: "number" },
    ]},
    { title: "Operations & Capital", open: false, fields: [
      { key: "pct_leased_all", label: "% Leased (All)", type: "number" },
      { key: "pct_leased_operating", label: "% Leased (Operating)", type: "number" },
      { key: "contribution_queue", label: "Contribution Queue", type: "number" },
      { key: "redemption_queue", label: "Redemption Queue", type: "number" },
    ]},
  ];
}

export async function initFundHistorical() {
  selectedRecord = null;
  const container = document.getElementById("page-container");
  container.innerHTML = `
    <div class="panel-header"><h1 class="page-title">Fund Historical Data</h1><button class="button" id="new-btn">New Record</button></div>
    <div class="filter-bar"><label>Fund <select id="filter-fund"></select></label></div>
    <div class="panel"><div id="data-table"></div></div>
    <div class="form-panel" id="form-panel" style="display:none">
      <div class="panel-header"><h2 id="form-title">Create</h2><div class="inline-actions"><button class="button button-danger button-sm" id="delete-btn" style="display:none">Delete</button><button class="button button-secondary button-sm" id="cancel-btn">Cancel</button></div></div>
      <form id="record-form"><div id="form-fields"></div><div class="form-actions"><button class="button" type="submit">Save</button></div></form>
    </div>
  `;
  const fundSelect = document.getElementById("filter-fund");
  populateSelect(fundSelect, state.options.funds, true, "All Funds");
  let filterFundId = "";
  fundSelect.addEventListener("change", () => { filterFundId = fundSelect.value; load(); });
  document.getElementById("new-btn").addEventListener("click", () => { selectedRecord = null; showForm(); });
  document.getElementById("cancel-btn").addEventListener("click", hideForm);
  document.getElementById("record-form").addEventListener("submit", handleSubmit);
  document.getElementById("delete-btn").addEventListener("click", handleDelete);

  async function load() {
    const url = filterFundId ? `/api/fund-historical?fund_id=${filterFundId}` : "/api/fund-historical";
    const rows = await api(url);
    renderTable("data-table", TABLE_COLS, rows, { onRowClick: (r) => { selectedRecord = r; showForm(r); }, idField: "fund_historical_id" });
  }
  function showForm(r = {}) {
    document.getElementById("form-panel").style.display = "block";
    document.getElementById("form-title").textContent = r.fund_historical_id ? "Edit" : "Create";
    document.getElementById("delete-btn").style.display = r.fund_historical_id ? "inline-block" : "none";
    document.getElementById("form-fields").innerHTML = buildFormFields(formSections(), r, state.enums, state.options);
  }
  function hideForm() { selectedRecord = null; document.getElementById("form-panel").style.display = "none"; }
  async function handleSubmit(e) {
    e.preventDefault();
    const data = collectFormData(document.getElementById("record-form"));
    try {
      if (selectedRecord?.fund_historical_id) { await api(`/api/fund-historical/${selectedRecord.fund_historical_id}`, { method: "PUT", body: JSON.stringify(data) }); showToast("Updated"); }
      else { await api("/api/fund-historical", { method: "POST", body: JSON.stringify(data) }); showToast("Created"); }
      hideForm(); await load();
    } catch (err) { showToast(err.message); }
  }
  async function handleDelete() {
    if (!selectedRecord) return;
    if (!(await confirmModal("Delete", "Delete this record?"))) return;
    try { await api(`/api/fund-historical/${selectedRecord.fund_historical_id}`, { method: "DELETE" }); showToast("Deleted"); hideForm(); await load(); } catch (err) { showToast(err.message); }
  }
  await load();
}
