import { api, state, showToast, confirmModal, renderTable, buildFormFields, collectFormData, populateSelect } from "/static/app.js";

let selectedRecord = null;

const TABLE_COLS = [
  { key: "portfolio_asset_name", label: "Name" },
  { key: "parent_asset_name", label: "Parent Asset" },
  { key: "fund_name", label: "Fund" },
  { key: "property_type", label: "Type" },
  { key: "city", label: "City" },
  { key: "state_province", label: "State" },
];

function formSections() {
  return [
    { title: "Basic Information", open: true, fields: [
      { key: "parent_asset_id", label: "Parent Asset", type: "select", options: "assets", required: true },
      { key: "fund_id", label: "Fund", type: "select", options: "funds", required: true },
      { key: "manager_portfolio_asset_id", label: "Manager Portfolio Asset ID", required: true },
      { key: "portfolio_asset_name", label: "Name", required: true },
      { key: "reporting_currency", label: "Currency", type: "select", options: "currencies" },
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
    { title: "Physical & Transaction", open: false, fields: [
      { key: "area_unit", label: "Area Unit", type: "select", enum: "area_unit" },
      { key: "gross_area", label: "Gross Area", type: "number" },
      { key: "num_units", label: "# Units", type: "number" },
      { key: "other_area_unit", label: "Other Area Unit", type: "select", enum: "other_area_unit" },
      { key: "other_area", label: "Other Area", type: "number" },
      { key: "entry_date", label: "Entry Date", type: "date" },
      { key: "gross_purchase_price", label: "Gross Purchase Price", type: "number" },
      { key: "exit_date", label: "Exit Date", type: "date" },
      { key: "gross_sales_price", label: "Gross Sales Price", type: "number" },
    ]},
  ];
}

export async function initPortfolioAssets() {
  selectedRecord = null;
  const container = document.getElementById("page-container");
  container.innerHTML = `
    <div class="panel-header"><h1 class="page-title">Portfolio Assets</h1><button class="button" id="new-btn">New Portfolio Asset</button></div>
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
    const url = filterFundId ? `/api/portfolio-assets?fund_id=${filterFundId}` : "/api/portfolio-assets";
    const rows = await api(url);
    renderTable("data-table", TABLE_COLS, rows, { onRowClick: async (r) => { selectedRecord = await api(`/api/portfolio-assets/${r.portfolio_asset_id}`); showForm(selectedRecord); }, idField: "portfolio_asset_id" });
  }
  function showForm(r = {}) {
    document.getElementById("form-panel").style.display = "block";
    document.getElementById("form-title").textContent = r.portfolio_asset_id ? "Edit" : "Create";
    document.getElementById("delete-btn").style.display = r.portfolio_asset_id ? "inline-block" : "none";
    document.getElementById("form-fields").innerHTML = buildFormFields(formSections(), r, state.enums, state.options);
  }
  function hideForm() { selectedRecord = null; document.getElementById("form-panel").style.display = "none"; }
  async function handleSubmit(e) {
    e.preventDefault(); const data = collectFormData(document.getElementById("record-form"));
    try {
      if (selectedRecord?.portfolio_asset_id) { await api(`/api/portfolio-assets/${selectedRecord.portfolio_asset_id}`, { method: "PUT", body: JSON.stringify(data) }); showToast("Updated"); }
      else { await api("/api/portfolio-assets", { method: "POST", body: JSON.stringify(data) }); showToast("Created"); }
      hideForm(); await load();
    } catch (err) { showToast(err.message); }
  }
  async function handleDelete() {
    if (!selectedRecord) return;
    if (!(await confirmModal("Delete", `Delete "${selectedRecord.portfolio_asset_name}"?`))) return;
    try { await api(`/api/portfolio-assets/${selectedRecord.portfolio_asset_id}`, { method: "DELETE" }); showToast("Deleted"); hideForm(); await load(); } catch (err) { showToast(err.message); }
  }
  await load();
}
