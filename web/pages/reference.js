import { api, state, showToast, confirmModal } from "/static/app.js";

let activeTab = "currencies";

export async function initReference() {
  const container = document.getElementById("page-container");
  container.innerHTML = `
    <h1 class="page-title">Reference Data</h1>
    <div class="tabs">
      <button class="tab active" data-tab="currencies">Currencies</button>
      <button class="tab" data-tab="countries">Countries</button>
      <button class="tab" data-tab="subtypes">Property Subtypes</button>
    </div>
    <div id="ref-content"></div>
  `;

  container.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      container.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      activeTab = tab.dataset.tab;
      loadTab();
    });
  });

  await loadTab();
}

async function loadTab() {
  if (activeTab === "currencies") await loadCurrencies();
  else if (activeTab === "countries") await loadCountries();
  else await loadSubtypes();
}

async function loadCurrencies() {
  const rows = await api("/api/reference/currencies");
  const content = document.getElementById("ref-content");
  content.innerHTML = `
    <div class="panel">
      <div class="panel-header"><h2>Currencies</h2><button class="button" id="add-currency">Add Currency</button></div>
      <div class="table-wrap"><table><thead><tr><th>Code</th><th>Name</th><th>Numeric</th><th>Active</th><th></th></tr></thead><tbody>
        ${rows.map((r) => `<tr>
          <td>${r.currency_code}</td><td>${r.currency_name}</td><td>${r.numeric_code || ""}</td>
          <td>${r.is_active ? "Yes" : "No"}</td>
          <td><button class="button button-sm button-secondary edit-currency" data-code="${r.currency_code}">Edit</button>
              <button class="button button-sm button-danger del-currency" data-code="${r.currency_code}">Del</button></td>
        </tr>`).join("")}
      </tbody></table></div>
    </div>
    <div class="form-panel" id="currency-form-panel" style="display:none">
      <h3 id="currency-form-title">Add Currency</h3>
      <form id="currency-form" class="form-grid">
        <label>Code <input name="currency_code" required maxlength="3" /></label>
        <label>Name <input name="currency_name" required /></label>
        <label>Numeric Code <input name="numeric_code" maxlength="3" /></label>
        <label>Active <input type="checkbox" name="is_active" checked style="width:auto" /></label>
        <div class="form-actions"><button class="button" type="submit">Save</button><button type="button" class="button button-secondary" id="cancel-currency">Cancel</button></div>
      </form>
    </div>
  `;

  document.getElementById("add-currency").addEventListener("click", () => {
    document.getElementById("currency-form-panel").style.display = "block";
    document.getElementById("currency-form-title").textContent = "Add Currency";
    document.getElementById("currency-form").reset();
    document.getElementById("currency-form").dataset.editCode = "";
    document.querySelector('[name="currency_code"]').readOnly = false;
  });
  document.getElementById("cancel-currency").addEventListener("click", () => {
    document.getElementById("currency-form-panel").style.display = "none";
  });

  content.querySelectorAll(".edit-currency").forEach((btn) => {
    btn.addEventListener("click", () => {
      const row = rows.find((r) => r.currency_code === btn.dataset.code);
      document.getElementById("currency-form-panel").style.display = "block";
      document.getElementById("currency-form-title").textContent = "Edit Currency";
      const form = document.getElementById("currency-form");
      form.dataset.editCode = row.currency_code;
      form.querySelector('[name="currency_code"]').value = row.currency_code;
      form.querySelector('[name="currency_code"]').readOnly = true;
      form.querySelector('[name="currency_name"]').value = row.currency_name;
      form.querySelector('[name="numeric_code"]').value = row.numeric_code || "";
      form.querySelector('[name="is_active"]').checked = row.is_active;
    });
  });

  content.querySelectorAll(".del-currency").forEach((btn) => {
    btn.addEventListener("click", async () => {
      if (!(await confirmModal("Delete", `Delete currency ${btn.dataset.code}?`))) return;
      try { await api(`/api/reference/currencies/${btn.dataset.code}`, { method: "DELETE" }); showToast("Deleted"); await loadCurrencies(); } catch (e) { showToast(e.message); }
    });
  });

  document.getElementById("currency-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = e.target;
    const data = { currency_code: form.querySelector('[name="currency_code"]').value, currency_name: form.querySelector('[name="currency_name"]').value, numeric_code: form.querySelector('[name="numeric_code"]').value, is_active: form.querySelector('[name="is_active"]').checked };
    try {
      if (form.dataset.editCode) { await api(`/api/reference/currencies/${form.dataset.editCode}`, { method: "PUT", body: JSON.stringify(data) }); showToast("Updated"); }
      else { await api("/api/reference/currencies", { method: "POST", body: JSON.stringify(data) }); showToast("Created"); }
      document.getElementById("currency-form-panel").style.display = "none";
      await loadCurrencies();
    } catch (err) { showToast(err.message); }
  });
}

async function loadCountries() {
  const rows = await api("/api/reference/countries");
  const content = document.getElementById("ref-content");
  content.innerHTML = `
    <div class="panel">
      <div class="panel-header"><h2>Countries</h2><button class="button" id="add-country">Add Country</button></div>
      <div class="table-wrap"><table><thead><tr><th>Code</th><th>Name</th><th>Alpha-3</th><th>Numeric</th><th>Active</th><th></th></tr></thead><tbody>
        ${rows.map((r) => `<tr>
          <td>${r.country_code}</td><td>${r.country_name}</td><td>${r.alpha_3 || ""}</td><td>${r.numeric_code || ""}</td>
          <td>${r.is_active ? "Yes" : "No"}</td>
          <td><button class="button button-sm button-secondary edit-country" data-code="${r.country_code}">Edit</button>
              <button class="button button-sm button-danger del-country" data-code="${r.country_code}">Del</button></td>
        </tr>`).join("")}
      </tbody></table></div>
    </div>
    <div class="form-panel" id="country-form-panel" style="display:none">
      <h3 id="country-form-title">Add Country</h3>
      <form id="country-form" class="form-grid">
        <label>Code (2-letter) <input name="country_code" required maxlength="2" /></label>
        <label>Name <input name="country_name" required /></label>
        <label>Alpha-3 <input name="alpha_3" maxlength="3" /></label>
        <label>Numeric Code <input name="numeric_code" maxlength="3" /></label>
        <label>Active <input type="checkbox" name="is_active" checked style="width:auto" /></label>
        <div class="form-actions"><button class="button" type="submit">Save</button><button type="button" class="button button-secondary" id="cancel-country">Cancel</button></div>
      </form>
    </div>
  `;

  document.getElementById("add-country").addEventListener("click", () => {
    document.getElementById("country-form-panel").style.display = "block";
    document.getElementById("country-form-title").textContent = "Add Country";
    document.getElementById("country-form").reset();
    document.getElementById("country-form").dataset.editCode = "";
    document.querySelector('#country-form [name="country_code"]').readOnly = false;
  });
  document.getElementById("cancel-country").addEventListener("click", () => {
    document.getElementById("country-form-panel").style.display = "none";
  });

  content.querySelectorAll(".edit-country").forEach((btn) => {
    btn.addEventListener("click", () => {
      const row = rows.find((r) => r.country_code === btn.dataset.code);
      document.getElementById("country-form-panel").style.display = "block";
      document.getElementById("country-form-title").textContent = "Edit Country";
      const form = document.getElementById("country-form");
      form.dataset.editCode = row.country_code;
      form.querySelector('[name="country_code"]').value = row.country_code;
      form.querySelector('[name="country_code"]').readOnly = true;
      form.querySelector('[name="country_name"]').value = row.country_name;
      form.querySelector('[name="alpha_3"]').value = row.alpha_3 || "";
      form.querySelector('[name="numeric_code"]').value = row.numeric_code || "";
      form.querySelector('[name="is_active"]').checked = row.is_active;
    });
  });

  content.querySelectorAll(".del-country").forEach((btn) => {
    btn.addEventListener("click", async () => {
      if (!(await confirmModal("Delete", `Delete country ${btn.dataset.code}?`))) return;
      try { await api(`/api/reference/countries/${btn.dataset.code}`, { method: "DELETE" }); showToast("Deleted"); await loadCountries(); } catch (e) { showToast(e.message); }
    });
  });

  document.getElementById("country-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = e.target;
    const data = { country_code: form.querySelector('[name="country_code"]').value, country_name: form.querySelector('[name="country_name"]').value, alpha_3: form.querySelector('[name="alpha_3"]').value, numeric_code: form.querySelector('[name="numeric_code"]').value, is_active: form.querySelector('[name="is_active"]').checked };
    try {
      if (form.dataset.editCode) { await api(`/api/reference/countries/${form.dataset.editCode}`, { method: "PUT", body: JSON.stringify(data) }); showToast("Updated"); }
      else { await api("/api/reference/countries", { method: "POST", body: JSON.stringify(data) }); showToast("Created"); }
      document.getElementById("country-form-panel").style.display = "none";
      await loadCountries();
    } catch (err) { showToast(err.message); }
  });
}

async function loadSubtypes() {
  const rows = await api("/api/reference/property-subtypes");
  const content = document.getElementById("ref-content");
  content.innerHTML = `
    <div class="panel">
      <div class="panel-header"><h2>Property Subtypes</h2><button class="button" id="add-subtype">Add Subtype</button></div>
      <div class="table-wrap"><table><thead><tr><th>ID</th><th>Parent Type</th><th>Subtype Code</th><th>Description</th><th>Active</th><th></th></tr></thead><tbody>
        ${rows.map((r) => `<tr>
          <td>${r.subtype_id}</td><td>${r.parent_type}</td><td>${r.subtype_code}</td>
          <td>${r.description || ""}</td><td>${r.is_active ? "Yes" : "No"}</td>
          <td><button class="button button-sm button-secondary edit-subtype" data-id="${r.subtype_id}">Edit</button>
              <button class="button button-sm button-danger del-subtype" data-id="${r.subtype_id}">Del</button></td>
        </tr>`).join("")}
      </tbody></table></div>
    </div>
    <div class="form-panel" id="subtype-form-panel" style="display:none">
      <h3 id="subtype-form-title">Add Property Subtype</h3>
      <form id="subtype-form" class="form-grid">
        <label>Parent Type <select name="parent_type" required>
          ${(state.enums.property_type || []).map((v) => `<option value="${v}">${v}</option>`).join("")}
        </select></label>
        <label>Subtype Code <input name="subtype_code" required /></label>
        <label>Description <input name="description" /></label>
        <label>Active <input type="checkbox" name="is_active" checked style="width:auto" /></label>
        <div class="form-actions"><button class="button" type="submit">Save</button><button type="button" class="button button-secondary" id="cancel-subtype">Cancel</button></div>
      </form>
    </div>
  `;

  document.getElementById("add-subtype").addEventListener("click", () => {
    document.getElementById("subtype-form-panel").style.display = "block";
    document.getElementById("subtype-form-title").textContent = "Add Property Subtype";
    document.getElementById("subtype-form").reset();
    document.getElementById("subtype-form").dataset.editId = "";
  });
  document.getElementById("cancel-subtype").addEventListener("click", () => {
    document.getElementById("subtype-form-panel").style.display = "none";
  });

  content.querySelectorAll(".edit-subtype").forEach((btn) => {
    btn.addEventListener("click", () => {
      const row = rows.find((r) => String(r.subtype_id) === btn.dataset.id);
      document.getElementById("subtype-form-panel").style.display = "block";
      document.getElementById("subtype-form-title").textContent = "Edit Property Subtype";
      const form = document.getElementById("subtype-form");
      form.dataset.editId = row.subtype_id;
      form.querySelector('[name="parent_type"]').value = row.parent_type;
      form.querySelector('[name="subtype_code"]').value = row.subtype_code;
      form.querySelector('[name="description"]').value = row.description || "";
      form.querySelector('[name="is_active"]').checked = row.is_active;
    });
  });

  content.querySelectorAll(".del-subtype").forEach((btn) => {
    btn.addEventListener("click", async () => {
      if (!(await confirmModal("Delete", "Delete this property subtype?"))) return;
      try { await api(`/api/reference/property-subtypes/${btn.dataset.id}`, { method: "DELETE" }); showToast("Deleted"); await loadSubtypes(); } catch (e) { showToast(e.message); }
    });
  });

  document.getElementById("subtype-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = e.target;
    const data = { parent_type: form.querySelector('[name="parent_type"]').value, subtype_code: form.querySelector('[name="subtype_code"]').value, description: form.querySelector('[name="description"]').value, is_active: form.querySelector('[name="is_active"]').checked };
    try {
      if (form.dataset.editId) { await api(`/api/reference/property-subtypes/${form.dataset.editId}`, { method: "PUT", body: JSON.stringify(data) }); showToast("Updated"); }
      else { await api("/api/reference/property-subtypes", { method: "POST", body: JSON.stringify(data) }); showToast("Created"); }
      document.getElementById("subtype-form-panel").style.display = "none";
      await loadSubtypes();
    } catch (err) { showToast(err.message); }
  });
}
