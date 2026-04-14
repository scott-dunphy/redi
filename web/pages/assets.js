import { api, state, showToast, confirmModal, currency, pct, fmtDate, renderTable, buildFormFields, collectFormData, populateSelect } from "/static/app.js";

let selectedRecord = null;

const TABLE_COLS = [
  { key: "asset_name", label: "Asset" },
  { key: "fund_name", label: "Fund" },
  { key: "manager_asset_id", label: "Manager ID" },
  { key: "property_type", label: "Type" },
  { key: "city", label: "City" },
  { key: "state_province", label: "State" },
  { key: "reporting_currency", label: "Ccy" },
  { key: "reporting_quarter", label: "Latest Qtr", format: (v) => fmtDate(v) },
  { key: "gross_market_value", label: "GMV", format: (v) => currency(v) },
  { key: "nav", label: "NAV", format: (v) => currency(v) },
  { key: "pct_leased", label: "% Leased", format: (v) => pct(v) },
];

function formSections() {
  return [
    { title: "Basic Information", open: true, fields: [
      { key: "fund_id", label: "Fund", type: "select", options: "funds", required: true },
      { key: "manager_asset_id", label: "Manager Asset ID", required: true },
      { key: "asset_name", label: "Asset Name", required: true },
      { key: "asset_description", label: "Description", type: "textarea" },
      { key: "is_portfolio_asset", label: "Is Portfolio Asset", type: "checkbox" },
      { key: "num_properties", label: "# Properties", type: "number", step: "1" },
      { key: "reporting_currency", label: "Currency", type: "select", options: "currencies" },
    ]},
    { title: "Ownership & Structure", open: true, fields: [
      { key: "legal_ownership_share", label: "Legal Ownership Share", type: "number" },
      { key: "jv_partner", label: "JV Partner" },
      { key: "ownership_type", label: "Ownership Type", type: "select", enum: "ownership_type" },
      { key: "investment_structure", label: "Investment Structure", type: "select", enum: "investment_structure" },
      { key: "property_type", label: "Property Type", type: "select", enum: "property_type" },
      { key: "property_subtype_id", label: "Property Subtype", type: "select", options: "property_subtypes" },
    ]},
    { title: "Location", open: true, fields: [
      { key: "street_address", label: "Street Address" },
      { key: "city", label: "City" },
      { key: "state_province", label: "State/Province" },
      { key: "zip_postal_code", label: "ZIP/Postal Code" },
      { key: "country_code", label: "Country", type: "select", options: "countries" },
    ]},
    { title: "Physical Characteristics", open: false, fields: [
      { key: "year_built", label: "Year Built", type: "number", step: "1" },
      { key: "last_renovated_year", label: "Last Renovated", type: "number", step: "1" },
      { key: "area_unit", label: "Area Unit", type: "select", enum: "area_unit" },
      { key: "gross_area", label: "Gross Area", type: "number" },
      { key: "net_rentable_area", label: "Net Rentable Area", type: "number" },
      { key: "num_units", label: "# Units", type: "number", step: "1" },
      { key: "other_area_unit", label: "Other Area Unit", type: "select", enum: "other_area_unit" },
      { key: "other_area", label: "Other Area", type: "number", step: "1" },
      { key: "clear_height", label: "Clear Height", type: "number", step: "1" },
      { key: "cross_dock", label: "Cross Dock", type: "checkbox" },
    ]},
    { title: "Transaction Details", open: false, fields: [
      { key: "strategy_at_entry", label: "Strategy at Entry", type: "select", enum: "strategy_at_entry" },
      { key: "entry_date", label: "Entry Date", type: "date" },
      { key: "gross_purchase_price", label: "Gross Purchase Price", type: "number" },
      { key: "net_purchase_price", label: "Net Purchase Price", type: "number" },
      { key: "initial_equity_balance", label: "Initial Equity Balance", type: "number" },
      { key: "exit_date", label: "Exit Date", type: "date" },
      { key: "gross_sales_price", label: "Gross Sales Price", type: "number" },
      { key: "net_sales_price", label: "Net Sales Price", type: "number" },
    ]},
  ];
}

export async function initAssets() {
  selectedRecord = null;
  const container = document.getElementById("page-container");
  container.innerHTML = `
    <div class="panel-header"><h1 class="page-title">Assets</h1><button class="button" id="new-btn">New Asset</button></div>
    <div class="filter-bar"><label>Fund <select id="filter-fund"></select></label></div>
    <div class="panel"><div id="data-table"></div></div>
    <div class="form-panel" id="form-panel" style="display:none">
      <div class="panel-header"><h2 id="form-title">Create Asset</h2><div class="inline-actions"><button class="button button-danger button-sm" id="delete-btn" style="display:none">Delete</button><button class="button button-secondary button-sm" id="cancel-btn">Cancel</button></div></div>
      <form id="record-form"><div id="form-fields"></div><div class="form-actions"><button class="button" type="submit">Save Asset</button></div></form>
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
    const url = filterFundId ? `/api/assets?fund_id=${filterFundId}` : "/api/assets";
    const rows = await api(url);
    renderTable("data-table", TABLE_COLS, rows, { onRowClick: selectRecord, idField: "asset_id" });
  }
  async function selectRecord(record) {
    const detail = await api(`/api/assets/${record.asset_id}`);
    selectedRecord = detail;
    showForm(detail);
  }
  function showForm(r = {}) {
    document.getElementById("form-panel").style.display = "block";
    document.getElementById("form-title").textContent = r.asset_id ? "Edit Asset" : "Create Asset";
    document.getElementById("delete-btn").style.display = r.asset_id ? "inline-block" : "none";
    document.getElementById("form-fields").innerHTML = buildFormFields(formSections(), r, state.enums, state.options);
  }
  function hideForm() { selectedRecord = null; document.getElementById("form-panel").style.display = "none"; }
  async function handleSubmit(e) {
    e.preventDefault();
    const data = collectFormData(document.getElementById("record-form"));
    try {
      if (selectedRecord?.asset_id) { await api(`/api/assets/${selectedRecord.asset_id}`, { method: "PUT", body: JSON.stringify(data) }); showToast("Asset updated"); }
      else { await api("/api/assets", { method: "POST", body: JSON.stringify(data) }); showToast("Asset created"); }
      hideForm(); await load();
    } catch (err) { showToast(err.message); }
  }
  async function handleDelete() {
    if (!selectedRecord) return;
    if (!(await confirmModal("Delete Asset", `Delete "${selectedRecord.asset_name}"?`))) return;
    try { await api(`/api/assets/${selectedRecord.asset_id}`, { method: "DELETE" }); showToast("Asset deleted"); hideForm(); await load(); } catch (err) { showToast(err.message); }
  }
  await load();
}
