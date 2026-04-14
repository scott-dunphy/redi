import { api, state, showToast, confirmModal, currency, renderTable, buildFormFields, collectFormData } from "/static/app.js";

let selectedFund = null;

const TABLE_COLS = [
  { key: "fund_name", label: "Name" },
  { key: "fund_sponsor", label: "Sponsor" },
  { key: "vehicle_structure", label: "Structure" },
  { key: "risk_profile", label: "Risk" },
  { key: "region", label: "Region" },
  { key: "reporting_currency", label: "Currency" },
  { key: "reporting_quarter", label: "Latest Qtr", format: (v) => v ? v.substring(0, 10) : "" },
  { key: "fund_nav", label: "Latest NAV", format: (v) => currency(v) },
  { key: "active_investments", label: "Active Inv." },
];

function formSections() {
  return [
    {
      title: "Basic Information", open: true,
      fields: [
        { key: "fund_name", label: "Fund Name", required: true },
        { key: "fund_sponsor", label: "Fund Sponsor" },
        { key: "portfolio_manager", label: "Portfolio Manager" },
        { key: "deputy_pm", label: "Deputy PM" },
        { key: "contact_name", label: "Contact Name" },
        { key: "contact_email", label: "Contact Email" },
        { key: "dedicated_professionals", label: "Dedicated Professionals", type: "number", step: "1" },
        { key: "investment_strategy", label: "Investment Strategy", type: "textarea" },
      ],
    },
    {
      title: "Structure & Classification", open: true,
      fields: [
        { key: "vehicle_structure", label: "Vehicle Structure", type: "select", enum: "vehicle_structure" },
        { key: "investment_type", label: "Investment Type", type: "select", enum: "investment_type" },
        { key: "risk_profile", label: "Risk Profile", type: "select", enum: "risk_profile" },
        { key: "region", label: "Region", type: "select", enum: "region" },
        { key: "fund_jurisdiction", label: "Jurisdiction" },
        { key: "reporting_currency", label: "Reporting Currency", type: "select", options: "currencies" },
      ],
    },
    {
      title: "Valuation & Accounting", open: false,
      fields: [
        { key: "valuation_policy_desc", label: "Valuation Policy", type: "textarea" },
        { key: "property_valuation_standard", label: "Valuation Standard", type: "select", enum: "valuation_standard" },
        { key: "third_party_val_reviewer", label: "Third-Party Reviewer" },
        { key: "accounting_standard", label: "Accounting Standard", type: "select", enum: "accounting_standard" },
        { key: "fund_benchmark", label: "Fund Benchmark" },
        { key: "asset_twr_methodology", label: "TWR Methodology", type: "select", enum: "twr_methodology" },
      ],
    },
    {
      title: "Leverage Limits", open: false,
      fields: [
        { key: "fund_leverage_limit", label: "Fund Leverage Limit (%)", type: "number" },
        { key: "deal_leverage_limit", label: "Deal Leverage Limit (%)", type: "number" },
        { key: "derivative_instruments", label: "Derivative Instruments", type: "select", enum: "derivative_usage" },
        { key: "inrev_sdds_submitted", label: "INREV SDDS Submitted", type: "checkbox" },
      ],
    },
    {
      title: "Key Dates", open: false,
      fields: [
        { key: "vintage_year", label: "Vintage Year", type: "number", step: "1" },
        { key: "initial_closing_date", label: "Initial Closing", type: "date" },
        { key: "final_closing_date", label: "Final Closing", type: "date" },
        { key: "investment_period_start", label: "Investment Period Start", type: "date" },
        { key: "investment_period_end", label: "Investment Period End", type: "date" },
        { key: "max_extendable_term_end", label: "Max Extendable Term End", type: "date" },
      ],
    },
    {
      title: "Targets (Marketing)", open: false,
      fields: [
        { key: "target_fund_size", label: "Target Fund Size" },
        { key: "target_gross_twr", label: "Target Gross TWR" },
        { key: "target_net_twr", label: "Target Net TWR" },
        { key: "target_gross_irr", label: "Target Gross IRR" },
        { key: "target_net_irr", label: "Target Net IRR" },
        { key: "target_distributed_income", label: "Target Distributed Income" },
        { key: "target_pct_non_income", label: "Target % Non-Income" },
        { key: "target_leverage", label: "Target Leverage" },
      ],
    },
    {
      title: "Terms", open: false,
      fields: [
        { key: "mgmt_fee_formula", label: "Management Fee Formula", type: "textarea" },
        { key: "incentive_fee_formula", label: "Incentive Fee Formula", type: "textarea" },
        { key: "contribution_price_basis", label: "Contribution Price Basis", type: "select", enum: "price_basis" },
        { key: "contribution_policy_type", label: "Contribution Policy Type", type: "select", enum: "policy_type" },
        { key: "contribution_notification", label: "Contribution Notification", type: "select", enum: "notification_period" },
        { key: "redemption_price_basis", label: "Redemption Price Basis", type: "select", enum: "price_basis" },
        { key: "redemption_policy_type", label: "Redemption Policy Type", type: "select", enum: "policy_type" },
        { key: "redemption_notification_days", label: "Redemption Notice (days)", type: "number", step: "1" },
        { key: "redemption_realization_req", label: "Redemption Realization Req", type: "select", enum: "notification_period" },
        { key: "redemption_process_desc", label: "Redemption Process", type: "textarea" },
        { key: "redemption_policy_limits", label: "Redemption Policy Limits", type: "checkbox" },
        { key: "fund_redemption_amt_limits", label: "Fund Redemption Amt Limits", type: "checkbox" },
        { key: "investor_redemption_limits", label: "Investor Redemption Limits", type: "checkbox" },
      ],
    },
    {
      title: "ESG", open: false,
      fields: [
        { key: "gresb_reporting", label: "GRESB Reporting", type: "checkbox" },
        { key: "sfdr_categorization", label: "SFDR Categorization", type: "select", enum: "sfdr_category" },
        { key: "esg_categorization", label: "ESG Categorization", type: "select", enum: "esg_category" },
        { key: "inrev_esg_sdds_submitted", label: "INREV ESG SDDS Submitted", type: "checkbox" },
      ],
    },
  ];
}

export async function initFunds() {
  selectedFund = null;
  const container = document.getElementById("page-container");
  container.innerHTML = `
    <div class="panel-header">
      <h1 class="page-title">Funds</h1>
      <button class="button" id="new-fund-btn">New Fund</button>
    </div>
    <div class="panel" id="funds-table-panel">
      <div id="funds-table"></div>
    </div>
    <div class="form-panel" id="fund-form-panel" style="display:none">
      <div class="panel-header">
        <h2 id="fund-form-title">Create Fund</h2>
        <div class="inline-actions">
          <button class="button button-danger button-sm" id="delete-fund-btn" style="display:none">Delete</button>
          <button class="button button-secondary button-sm" id="cancel-fund-btn">Cancel</button>
        </div>
      </div>
      <form id="fund-form">
        <div id="fund-form-fields"></div>
        <div class="form-actions">
          <button class="button" type="submit">Save Fund</button>
        </div>
      </form>
    </div>
  `;

  await loadFunds();

  document.getElementById("new-fund-btn").addEventListener("click", () => {
    selectedFund = null;
    showForm();
  });
  document.getElementById("cancel-fund-btn").addEventListener("click", hideForm);
  document.getElementById("fund-form").addEventListener("submit", handleSubmit);
  document.getElementById("delete-fund-btn").addEventListener("click", handleDelete);
}

async function loadFunds() {
  const rows = await api("/api/funds");
  renderTable("funds-table", TABLE_COLS, rows, {
    onRowClick: (fund) => selectFund(fund),
    idField: "fund_id",
    selectedId: selectedFund?.fund_id,
  });
}

async function selectFund(fund) {
  const detail = await api(`/api/funds/${fund.fund_id}`);
  selectedFund = detail;
  showForm(detail);
}

function showForm(record = {}) {
  document.getElementById("fund-form-panel").style.display = "block";
  document.getElementById("fund-form-title").textContent = record.fund_id ? "Edit Fund" : "Create Fund";
  document.getElementById("delete-fund-btn").style.display = record.fund_id ? "inline-block" : "none";
  document.getElementById("fund-form-fields").innerHTML = buildFormFields(
    formSections(), record, state.enums, state.options
  );
}

function hideForm() {
  selectedFund = null;
  document.getElementById("fund-form-panel").style.display = "none";
  document.getElementById("fund-form").reset();
}

async function handleSubmit(e) {
  e.preventDefault();
  const data = collectFormData(document.getElementById("fund-form"));
  if (selectedFund?.fund_id) {
    await api(`/api/funds/${selectedFund.fund_id}`, { method: "PUT", body: JSON.stringify(data) });
    showToast("Fund updated");
  } else {
    await api("/api/funds", { method: "POST", body: JSON.stringify(data) });
    showToast("Fund created");
  }
  hideForm();
  await loadFunds();
}

async function handleDelete() {
  if (!selectedFund) return;
  const ok = await confirmModal("Delete Fund", `Delete "${selectedFund.fund_name}"? This cannot be undone.`);
  if (!ok) return;
  try {
    await api(`/api/funds/${selectedFund.fund_id}`, { method: "DELETE" });
    showToast("Fund deleted");
    hideForm();
    await loadFunds();
  } catch (err) {
    showToast("Delete failed: " + err.message);
  }
}
