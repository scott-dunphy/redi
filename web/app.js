/* ============================================================================
   REDI SPA - Main Application
   ============================================================================ */

// ---- State ----
const state = {
  enums: {},
  options: null,
  currentPage: null,
};

// ---- API Client ----
async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error || "Request failed");
  return payload;
}

// ---- Toast ----
let toastTimer;
function showToast(message) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("show"), 2500);
}

// ---- Modal (confirm delete) ----
function confirmModal(title, message) {
  return new Promise((resolve) => {
    const overlay = document.getElementById("modal-overlay");
    document.getElementById("modal-title").textContent = title;
    document.getElementById("modal-message").textContent = message;
    overlay.style.display = "flex";
    const onConfirm = () => { cleanup(); resolve(true); };
    const onCancel = () => { cleanup(); resolve(false); };
    function cleanup() {
      overlay.style.display = "none";
      document.getElementById("modal-confirm").removeEventListener("click", onConfirm);
      document.getElementById("modal-cancel").removeEventListener("click", onCancel);
    }
    document.getElementById("modal-confirm").addEventListener("click", onConfirm);
    document.getElementById("modal-cancel").addEventListener("click", onCancel);
  });
}

// ---- Formatters ----
function currency(value, currencyCode = "USD") {
  if (value === null || value === undefined || value === "") return "";
  return new Intl.NumberFormat("en-US", { style: "currency", currency: currencyCode, maximumFractionDigits: 0 }).format(Number(value));
}

function pct(value) {
  if (value === null || value === undefined || value === "") return "";
  return `${(Number(value) * 100).toFixed(2)}%`;
}

function fmtDate(value) {
  if (!value) return "";
  return value.substring(0, 10);
}

function fmtNum(value, decimals = 2) {
  if (value === null || value === undefined || value === "") return "";
  return Number(value).toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}

// ---- Generic Table Component ----
function renderTable(containerId, columns, rows, { onRowClick, selectedId, idField } = {}) {
  const container = document.getElementById(containerId);
  if (!rows.length) {
    container.innerHTML = '<div class="empty-state">No records found.</div>';
    return;
  }
  let html = '<div class="table-wrap"><table><thead><tr>';
  for (const col of columns) {
    html += `<th>${col.label}</th>`;
  }
  html += "</tr></thead><tbody>";
  for (const row of rows) {
    const isSelected = selectedId && row[idField] === selectedId;
    html += `<tr data-id="${row[idField] || ""}" class="${isSelected ? "selected" : ""}">`;
    for (const col of columns) {
      const val = row[col.key];
      const formatted = col.format ? col.format(val, row) : (val ?? "");
      html += `<td>${formatted}</td>`;
    }
    html += "</tr>";
  }
  html += "</tbody></table></div>";
  container.innerHTML = html;

  if (onRowClick) {
    container.querySelectorAll("tbody tr").forEach((tr) => {
      tr.addEventListener("click", () => {
        const id = tr.dataset.id;
        const record = rows.find((r) => String(r[idField]) === id);
        if (record) onRowClick(record);
      });
    });
  }
}

// ---- Generic Form Builder ----
function buildFormFields(sections, record = {}, enums = {}, options = {}) {
  let html = "";
  for (const section of sections) {
    const isOpen = section.open !== false;
    html += `<details class="form-section" ${isOpen ? "open" : ""}>`;
    html += `<summary>${section.title}</summary>`;
    html += '<div class="form-grid">';
    for (const field of section.fields) {
      const val = record[field.key] ?? field.default ?? "";
      html += buildField(field, val, enums, options);
    }
    html += "</div></details>";
  }
  return html;
}

function buildField(field, value, enums, options) {
  const id = `field-${field.key}`;
  const req = field.required ? "required" : "";
  let input;

  if (field.type === "select" && field.enum) {
    const enumValues = enums[field.enum] || [];
    const opts = enumValues.map((v) => `<option value="${v}" ${v === value ? "selected" : ""}>${v}</option>`).join("");
    input = `<select id="${id}" name="${field.key}" ${req}><option value="">--</option>${opts}</select>`;
  } else if (field.type === "select" && field.options) {
    const optsList = typeof field.options === "string" ? (options[field.options] || []) : field.options;
    const opts = optsList.map((o) => `<option value="${o.value}" ${String(o.value) === String(value) ? "selected" : ""}>${o.label}</option>`).join("");
    input = `<select id="${id}" name="${field.key}" ${req}><option value="">--</option>${opts}</select>`;
  } else if (field.type === "textarea") {
    input = `<textarea id="${id}" name="${field.key}" ${req}>${value}</textarea>`;
  } else if (field.type === "checkbox") {
    const checked = value === true || value === "true" ? "checked" : "";
    input = `<input type="checkbox" id="${id}" name="${field.key}" ${checked} style="width:auto" />`;
  } else if (field.type === "date") {
    input = `<input type="date" id="${id}" name="${field.key}" value="${fmtDate(value)}" ${req} />`;
  } else if (field.type === "number") {
    const step = field.step || "any";
    input = `<input type="number" step="${step}" id="${id}" name="${field.key}" value="${value}" ${req} />`;
  } else {
    input = `<input type="text" id="${id}" name="${field.key}" value="${escHtml(String(value))}" ${req} />`;
  }
  return `<label>${field.label}${input}</label>`;
}

function escHtml(str) {
  return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function collectFormData(formEl) {
  const data = {};
  formEl.querySelectorAll("input, select, textarea").forEach((el) => {
    if (!el.name) return;
    if (el.type === "checkbox") {
      data[el.name] = el.checked;
    } else {
      data[el.name] = el.value;
    }
  });
  return data;
}

// ---- Populate select helper ----
function populateSelect(selectEl, items, includeBlank = true, blankLabel = "All") {
  selectEl.innerHTML = "";
  if (includeBlank) {
    const opt = document.createElement("option");
    opt.value = "";
    opt.textContent = blankLabel;
    selectEl.appendChild(opt);
  }
  for (const item of items) {
    const opt = document.createElement("option");
    opt.value = item.value;
    opt.textContent = item.label || item.value;
    selectEl.appendChild(opt);
  }
}

// ---- Router ----
const routes = {};

function registerPage(path, loadFn) {
  routes[path] = loadFn;
}

async function navigate() {
  const hash = window.location.hash || "#/";
  const path = hash.replace("#", "");

  // Update active nav link
  document.querySelectorAll(".nav-link").forEach((link) => {
    const href = link.getAttribute("href");
    link.classList.toggle("active", href === hash || (hash === "" && href === "#/"));
  });

  // Find matching route
  const loadFn = routes[path];
  if (loadFn) {
    state.currentPage = path;
    try {
      await loadFn();
    } catch (err) {
      showToast(err.message);
    }
  } else {
    document.getElementById("page-container").innerHTML =
      '<div class="empty-state">Page not found.</div>';
  }
}

// ---- Load Metadata ----
async function loadMeta() {
  const [enums, options] = await Promise.all([
    api("/api/meta/enums"),
    api("/api/meta/options"),
  ]);
  state.enums = enums;
  state.options = options;
}

// ---- Page imports ----
import { initDashboard } from "/static/pages/dashboard.js";
import { initFunds } from "/static/pages/funds.js";
import { initFundQuarterly } from "/static/pages/fund-quarterly.js";
import { initFundLevelDebt } from "/static/pages/fund-level-debt.js";
import { initFundHistorical } from "/static/pages/fund-historical.js";
import { initAssets } from "/static/pages/assets.js";
import { initAssetQuarterly } from "/static/pages/asset-quarterly.js";
import { initAssetDebt } from "/static/pages/asset-debt.js";
import { initLoanInvestments } from "/static/pages/loan-investments.js";
import { initLoanInvestmentQuarterly } from "/static/pages/loan-investment-quarterly.js";
import { initLoanInvestmentDebt } from "/static/pages/loan-investment-debt.js";
import { initPortfolioAssets } from "/static/pages/portfolio-assets.js";
import { initPortfolioAssetQuarterly } from "/static/pages/portfolio-asset-quarterly.js";
import { initReference } from "/static/pages/reference.js";
import { initFieldRegistry } from "/static/pages/field-registry.js";
import { initViews } from "/static/pages/views.js";
import { initExport } from "/static/pages/export.js";

// ---- Register routes ----
function setupRoutes() {
  registerPage("/", initDashboard);
  registerPage("/funds", initFunds);
  registerPage("/fund-quarterly", initFundQuarterly);
  registerPage("/fund-level-debt", initFundLevelDebt);
  registerPage("/fund-historical", initFundHistorical);
  registerPage("/assets", initAssets);
  registerPage("/asset-quarterly", initAssetQuarterly);
  registerPage("/asset-debt", initAssetDebt);
  registerPage("/loan-investments", initLoanInvestments);
  registerPage("/loan-investment-quarterly", initLoanInvestmentQuarterly);
  registerPage("/loan-investment-debt", initLoanInvestmentDebt);
  registerPage("/portfolio-assets", initPortfolioAssets);
  registerPage("/portfolio-asset-quarterly", initPortfolioAssetQuarterly);
  registerPage("/reference", initReference);
  registerPage("/field-registry", initFieldRegistry);
  registerPage("/views", initViews);
  registerPage("/export", initExport);
}

// ---- Init ----
async function init() {
  await loadMeta();
  setupRoutes();
  window.addEventListener("hashchange", navigate);
  await navigate();
}

init().catch((err) => showToast(err.message));

// Export shared utilities for page modules
export { api, state, showToast, confirmModal, currency, pct, fmtDate, fmtNum, renderTable, buildFormFields, collectFormData, populateSelect };
