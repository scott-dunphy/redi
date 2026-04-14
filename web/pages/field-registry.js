import { api, showToast } from "/static/app.js";

export async function initFieldRegistry() {
  const container = document.getElementById("page-container");
  container.innerHTML = `
    <h1 class="page-title">Field Registry</h1>
    <div class="filter-bar">
      <label>Search <input id="field-search" type="text" placeholder="Search fields..." style="width:300px" /></label>
    </div>
    <div class="panel"><div id="data-table"></div></div>
  `;

  let allRows = [];

  async function load() {
    allRows = await api("/api/field-registry");
    renderFiltered();
  }

  function renderFiltered() {
    const search = (document.getElementById("field-search").value || "").toLowerCase();
    const filtered = search
      ? allRows.filter((r) =>
          (r.redi_field_code || "").toLowerCase().includes(search) ||
          (r.redi_field_name || "").toLowerCase().includes(search) ||
          (r.redi_domain || "").toLowerCase().includes(search) ||
          (r.db_table || "").toLowerCase().includes(search) ||
          (r.db_column || "").toLowerCase().includes(search)
        )
      : allRows;

    const table = document.getElementById("data-table");
    if (!filtered.length) {
      table.innerHTML = '<div class="empty-state">No fields found.</div>';
      return;
    }
    table.innerHTML = `
      <div class="table-wrap"><table><thead><tr>
        <th>Code</th><th>Name</th><th>Domain</th><th>Sub-Domain</th>
        <th>Type</th><th>Data Type</th><th>DB Table</th><th>DB Column</th>
        <th>OEF-NA</th><th>OEF-EU</th><th>SMA</th><th>CEF</th>
      </tr></thead><tbody>
        ${filtered.map((r) => `<tr>
          <td>${r.redi_field_code || ""}</td>
          <td>${r.redi_field_name || ""}</td>
          <td>${r.redi_domain || ""}</td>
          <td>${r.redi_sub_domain || ""}</td>
          <td>${r.redi_field_type || ""}</td>
          <td>${r.redi_data_type || ""}</td>
          <td>${r.db_table || ""}</td>
          <td>${r.db_column || ""}</td>
          <td>${r.scope_oef_na ? "Y" : ""}</td>
          <td>${r.scope_oef_eu ? "Y" : ""}</td>
          <td>${r.scope_sma_global ? "Y" : ""}</td>
          <td>${r.scope_cef_global ? "Y" : ""}</td>
        </tr>`).join("")}
      </tbody></table></div>
    `;
  }

  document.getElementById("field-search").addEventListener("input", renderFiltered);
  await load();
}
