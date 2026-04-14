import { api, state, showToast, confirmModal, currency, pct, fmtDate, fmtNum, renderTable, buildFormFields, collectFormData, populateSelect } from "/static/app.js";

let selectedRecord = null;
let filterFundId = "";
let filterQuarter = "";

const TABLE_COLS = [
  { key: "fund_name", label: "Fund" },
  { key: "reporting_quarter", label: "Quarter", format: (v) => fmtDate(v) },
  { key: "fund_nav", label: "Fund NAV", format: (v) => currency(v) },
  { key: "fund_gav", label: "Fund GAV", format: (v) => currency(v) },
  { key: "leverage_ltv_pct", label: "LTV", format: (v) => pct(v) },
  { key: "gross_twr_total", label: "Gross TWR", format: (v) => pct(v) },
  { key: "net_twr_total", label: "Net TWR", format: (v) => pct(v) },
  { key: "active_investments", label: "Active Inv." },
];

function formSections() {
  return [
    {
      title: "Context", open: true,
      fields: [
        { key: "fund_id", label: "Fund", type: "select", options: "funds", required: true },
        { key: "reporting_quarter", label: "Reporting Quarter", type: "date", required: true },
        { key: "reporting_currency", label: "Reporting Currency", type: "select", options: "currencies" },
      ],
    },
    {
      title: "Informational", open: true,
      fields: [
        { key: "num_investors", label: "# Investors", type: "number", step: "1" },
        { key: "num_shares_units", label: "# Shares/Units", type: "number", step: "1" },
        { key: "committed_capital", label: "Committed Capital", type: "number" },
        { key: "paid_in_capital", label: "Paid-in Capital", type: "number" },
        { key: "unfunded_commitments", label: "Unfunded Commitments", type: "number" },
        { key: "total_distributions", label: "Total Distributions", type: "number" },
        { key: "total_investments", label: "Total Investments", type: "number", step: "1" },
        { key: "active_investments", label: "Active Investments", type: "number", step: "1" },
        { key: "gresb_score", label: "GRESB Score", type: "number" },
      ],
    },
    {
      title: "Balance Sheet", open: false,
      fields: [
        { key: "fund_gav", label: "Fund GAV", type: "number" },
        { key: "fund_nav", label: "Fund NAV", type: "number" },
        { key: "nav_per_share", label: "NAV/Share", type: "number" },
        { key: "inrev_nav", label: "INREV NAV", type: "number" },
        { key: "issuance_trading_nav", label: "Issuance/Trading NAV", type: "number" },
        { key: "redemption_trading_nav", label: "Redemption/Trading NAV", type: "number" },
        { key: "re_investments_gmv", label: "RE Investments GMV", type: "number" },
        { key: "re_investments_nav", label: "RE Investments NAV", type: "number" },
        { key: "asset_debt_book_value", label: "Asset Debt (Book)", type: "number" },
        { key: "asset_debt_market_value", label: "Asset Debt (Market)", type: "number" },
        { key: "fund_debt_book_value", label: "Fund Debt (Book)", type: "number" },
        { key: "fund_debt_market_value", label: "Fund Debt (Market)", type: "number" },
        { key: "cash_equivalents", label: "Cash & Equivalents", type: "number" },
        { key: "other_assets", label: "Other Assets", type: "number" },
        { key: "other_liabilities", label: "Other Liabilities", type: "number" },
        { key: "derivatives_notional", label: "Derivatives Notional", type: "number" },
        { key: "leverage_ltv_pct", label: "Leverage LTV %", type: "number" },
      ],
    },
    {
      title: "Income Statement", open: false,
      fields: [
        { key: "net_investment_income_bf", label: "Net Investment Income (BF)", type: "number" },
        { key: "mgmt_fees_accrued", label: "Mgmt Fees Accrued", type: "number" },
        { key: "appreciation_bf", label: "Appreciation (BF)", type: "number" },
        { key: "re_appreciation_bf", label: "RE Appreciation (BF)", type: "number" },
        { key: "debt_appreciation_bf", label: "Debt Appreciation (BF)", type: "number" },
        { key: "incentive_fees_accrued", label: "Incentive Fees Accrued", type: "number" },
        { key: "incentive_fees_paid", label: "Incentive Fees Paid", type: "number" },
        { key: "accrued_incentive_bop", label: "Accrued Incentive BOP", type: "number" },
        { key: "accrued_incentive_eop", label: "Accrued Incentive EOP", type: "number" },
        { key: "distributed_income", label: "Distributed Income", type: "number" },
        { key: "distributed_income_reinvested", label: "Income Reinvested", type: "number" },
        { key: "tax_expenses", label: "Tax Expenses", type: "number" },
      ],
    },
    {
      title: "Performance", open: false,
      fields: [
        { key: "weighted_avg_equity", label: "Weighted Avg Equity", type: "number" },
        { key: "gross_twr_total", label: "Gross TWR (Total)", type: "number" },
        { key: "gross_twr_total_prefx", label: "Gross TWR (Total, Pre-FX)", type: "number" },
        { key: "gross_twr_income", label: "Gross TWR (Income)", type: "number" },
        { key: "gross_twr_income_prefx", label: "Gross TWR (Income, Pre-FX)", type: "number" },
        { key: "gross_twr_appr", label: "Gross TWR (Appr)", type: "number" },
        { key: "gross_twr_appr_prefx", label: "Gross TWR (Appr, Pre-FX)", type: "number" },
        { key: "gross_twr_appr_re", label: "Gross TWR (RE Appr)", type: "number" },
        { key: "gross_twr_appr_debt", label: "Gross TWR (Debt Appr)", type: "number" },
        { key: "net_twr_total", label: "Net TWR (Total)", type: "number" },
        { key: "net_twr_total_prefx", label: "Net TWR (Total, Pre-FX)", type: "number" },
        { key: "net_twr_income", label: "Net TWR (Income)", type: "number" },
        { key: "net_twr_income_prefx", label: "Net TWR (Income, Pre-FX)", type: "number" },
        { key: "net_twr_appr", label: "Net TWR (Appr)", type: "number" },
        { key: "net_twr_appr_prefx", label: "Net TWR (Appr, Pre-FX)", type: "number" },
        { key: "unlev_prop_total_return", label: "Unlev Prop Total Return", type: "number" },
        { key: "unlev_prop_income_return", label: "Unlev Prop Income Return", type: "number" },
        { key: "unlev_prop_appr_return", label: "Unlev Prop Appr Return", type: "number" },
        { key: "gross_irr_si", label: "Gross IRR SI", type: "number" },
        { key: "net_irr_si", label: "Net IRR SI", type: "number" },
        { key: "gross_tvpi_si", label: "Gross TVPI SI", type: "number" },
        { key: "net_tvpi_si", label: "Net TVPI SI", type: "number" },
        { key: "pic_si", label: "PIC SI", type: "number" },
        { key: "dpi_si", label: "DPI SI", type: "number" },
        { key: "rvpi_si", label: "RVPI SI", type: "number" },
      ],
    },
    {
      title: "Operations & Financing", open: false,
      fields: [
        { key: "pct_leased_all", label: "% Leased (All)", type: "number" },
        { key: "pct_leased_operating", label: "% Leased (Operating)", type: "number" },
        { key: "wa_cost_of_debt", label: "WA Cost of Debt", type: "number" },
        { key: "wa_years_to_maturity", label: "WA Years to Maturity", type: "number" },
      ],
    },
    {
      title: "Capital Flows", open: false,
      fields: [
        { key: "new_commitments", label: "New Commitments", type: "number" },
        { key: "cancelled_commitments", label: "Cancelled Commitments", type: "number" },
        { key: "capital_contributions", label: "Capital Contributions", type: "number" },
        { key: "contribution_queue", label: "Contribution Queue", type: "number" },
        { key: "contribution_queue_period", label: "Queue Period", type: "select", enum: "queue_period" },
        { key: "contribution_gate", label: "Contribution Gate", type: "checkbox" },
        { key: "new_redemption_requests", label: "New Redemption Requests", type: "number" },
        { key: "cancelled_redemptions", label: "Cancelled Redemptions", type: "number" },
        { key: "redemptions_paid", label: "Redemptions Paid", type: "number" },
        { key: "redemption_queue", label: "Redemption Queue", type: "number" },
        { key: "redemption_queue_period", label: "Queue Period", type: "select", enum: "queue_period" },
        { key: "redemption_gate", label: "Redemption Gate", type: "checkbox" },
        { key: "secondary_market_trades", label: "Secondary Market Trades", type: "checkbox" },
      ],
    },
    {
      title: "Business Plan", open: false,
      fields: [
        { key: "projected_gross_irr", label: "Projected Gross IRR", type: "number" },
        { key: "projected_net_irr", label: "Projected Net IRR", type: "number" },
        { key: "projected_net_tvpi", label: "Projected Net TVPI", type: "number" },
        { key: "projected_gross_tvpi", label: "Projected Gross TVPI", type: "number" },
      ],
    },
  ];
}

export async function initFundQuarterly() {
  selectedRecord = null;
  const container = document.getElementById("page-container");
  container.innerHTML = `
    <div class="panel-header">
      <h1 class="page-title">Fund Quarterly Data</h1>
      <button class="button" id="new-btn">New Record</button>
    </div>
    <div class="filter-bar">
      <label>Fund <select id="filter-fund"></select></label>
    </div>
    <div class="panel"><div id="data-table"></div></div>
    <div class="form-panel" id="form-panel" style="display:none">
      <div class="panel-header">
        <h2 id="form-title">Create Fund Quarterly</h2>
        <div class="inline-actions">
          <button class="button button-danger button-sm" id="delete-btn" style="display:none">Delete</button>
          <button class="button button-secondary button-sm" id="cancel-btn">Cancel</button>
        </div>
      </div>
      <form id="record-form">
        <div id="form-fields"></div>
        <div class="form-actions"><button class="button" type="submit">Save</button></div>
      </form>
    </div>
  `;

  const fundSelect = document.getElementById("filter-fund");
  populateSelect(fundSelect, state.options.funds, true, "All Funds");
  fundSelect.addEventListener("change", () => { filterFundId = fundSelect.value; loadData(); });

  document.getElementById("new-btn").addEventListener("click", () => { selectedRecord = null; showForm(); });
  document.getElementById("cancel-btn").addEventListener("click", hideForm);
  document.getElementById("record-form").addEventListener("submit", handleSubmit);
  document.getElementById("delete-btn").addEventListener("click", handleDelete);

  await loadData();
}

async function loadData() {
  let url = "/api/fund-quarterly";
  const params = [];
  if (filterFundId) params.push(`fund_id=${filterFundId}`);
  if (filterQuarter) params.push(`quarter=${filterQuarter}`);
  if (params.length) url += "?" + params.join("&");

  const rows = await api(url);
  renderTable("data-table", TABLE_COLS, rows, {
    onRowClick: selectRecord,
    idField: "fund_quarterly_id",
    selectedId: selectedRecord?.fund_quarterly_id,
  });
}

async function selectRecord(record) {
  selectedRecord = record;
  showForm(record);
}

function showForm(record = {}) {
  document.getElementById("form-panel").style.display = "block";
  document.getElementById("form-title").textContent = record.fund_quarterly_id ? "Edit Fund Quarterly" : "Create Fund Quarterly";
  document.getElementById("delete-btn").style.display = record.fund_quarterly_id ? "inline-block" : "none";
  document.getElementById("form-fields").innerHTML = buildFormFields(formSections(), record, state.enums, state.options);
}

function hideForm() {
  selectedRecord = null;
  document.getElementById("form-panel").style.display = "none";
}

async function handleSubmit(e) {
  e.preventDefault();
  const data = collectFormData(document.getElementById("record-form"));
  try {
    if (selectedRecord?.fund_quarterly_id) {
      await api(`/api/fund-quarterly/${selectedRecord.fund_quarterly_id}`, { method: "PUT", body: JSON.stringify(data) });
      showToast("Record updated");
    } else {
      await api("/api/fund-quarterly", { method: "POST", body: JSON.stringify(data) });
      showToast("Record created");
    }
    hideForm();
    await loadData();
  } catch (err) { showToast(err.message); }
}

async function handleDelete() {
  if (!selectedRecord) return;
  const ok = await confirmModal("Delete Record", "Delete this quarterly record? This cannot be undone.");
  if (!ok) return;
  try {
    await api(`/api/fund-quarterly/${selectedRecord.fund_quarterly_id}`, { method: "DELETE" });
    showToast("Record deleted");
    hideForm();
    await loadData();
  } catch (err) { showToast(err.message); }
}
