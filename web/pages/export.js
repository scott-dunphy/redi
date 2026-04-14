import { api, showToast, fmtDate } from "/static/app.js";

export async function initExport() {
  const container = document.getElementById("page-container");
  container.innerHTML = `
    <h1 class="page-title">Import / Export</h1>

    <!-- ======== EXPORT SECTION ======== -->
    <div class="panel">
      <div class="panel-header"><h2>Export to Excel</h2></div>
      <p class="text-muted" style="margin:0 0 20px">
        Download all REDI data as an Excel workbook. Each database table is placed on its own tab.
        You can export data for a specific reporting quarter or export everything at once.
      </p>

      <div class="filter-bar">
        <label>
          Reporting Quarter
          <select id="export-quarter">
            <option value="all">All Quarters</option>
          </select>
        </label>
        <button class="button" id="export-btn">Download Export</button>
      </div>

      <div id="export-status" class="text-muted" style="margin-top:12px"></div>
    </div>

    <div class="panel">
      <div class="panel-header"><h2>What's Included in Export</h2></div>
      <div class="form-grid">
        <div class="stat-card">
          <strong style="font-size:16px">Master Data</strong>
          <span>Funds, Assets, Loan Investments, Portfolio Assets &mdash; always exported in full</span>
        </div>
        <div class="stat-card">
          <strong style="font-size:16px">Quarterly Data</strong>
          <span>Fund Quarterly, Asset Quarterly, Loan Quarterly, Portfolio Quarterly &mdash; filtered by selected quarter</span>
        </div>
        <div class="stat-card">
          <strong style="font-size:16px">Debt Data</strong>
          <span>Fund Level Debt, Asset Debt, Loan Debt &mdash; filtered by selected quarter</span>
        </div>
        <div class="stat-card">
          <strong style="font-size:16px">Reference Data</strong>
          <span>Currencies, Countries, Property Subtypes &mdash; always exported in full</span>
        </div>
      </div>
    </div>

    <!-- ======== IMPORT SECTION ======== -->
    <div class="panel">
      <div class="panel-header"><h2>Import from Excel</h2></div>
      <p class="text-muted" style="margin:0 0 20px">
        Import data into REDI from a filled-in Excel template. Download the template first,
        fill in your data, then upload it below.
      </p>

      <div class="filter-bar" style="margin-bottom:20px">
        <button class="button button-secondary" id="template-btn">Download Template</button>
      </div>

      <div style="border:2px dashed var(--border); border-radius:16px; padding:32px; text-align:center; margin-bottom:16px"
           id="drop-zone">
        <p class="text-muted" style="margin:0 0 12px">Drag and drop your filled-in template here, or click to select a file.</p>
        <input type="file" id="import-file" accept=".xlsx,.xlsm" style="display:none" />
        <button class="button button-secondary" id="browse-btn">Browse Files</button>
        <div id="file-name" class="text-muted" style="margin-top:12px"></div>
      </div>

      <div class="filter-bar">
        <button class="button" id="import-btn" disabled>Upload & Import</button>
      </div>

      <div id="import-status" style="margin-top:16px"></div>
    </div>
  `;

  // ---- Export: load quarters ----
  try {
    const quarters = await api("/api/export/quarters");
    const select = document.getElementById("export-quarter");
    for (const q of quarters) {
      const opt = document.createElement("option");
      opt.value = q;
      opt.textContent = fmtDate(q);
      select.appendChild(opt);
    }
  } catch (err) {
    showToast("Could not load quarters: " + err.message);
  }

  // ---- Export: download handler ----
  document.getElementById("export-btn").addEventListener("click", async () => {
    const quarter = document.getElementById("export-quarter").value;
    const status = document.getElementById("export-status");
    const btn = document.getElementById("export-btn");

    btn.disabled = true;
    btn.textContent = "Generating...";
    status.textContent = "Preparing export, please wait...";

    try {
      const url = `/api/export/download?quarter=${encodeURIComponent(quarter)}`;
      const resp = await fetch(url);
      if (!resp.ok) {
        const err = await resp.json();
        throw new Error(err.error || "Export failed");
      }

      const blob = await resp.blob();
      triggerDownload(blob, resp);
      status.textContent = "Export downloaded successfully.";
      showToast("Export complete");
    } catch (err) {
      status.textContent = "Export failed: " + err.message;
      showToast(err.message);
    } finally {
      btn.disabled = false;
      btn.textContent = "Download Export";
    }
  });

  // ---- Import: template download ----
  document.getElementById("template-btn").addEventListener("click", async () => {
    const btn = document.getElementById("template-btn");
    btn.disabled = true;
    btn.textContent = "Generating...";

    try {
      const resp = await fetch("/api/import/template");
      if (!resp.ok) throw new Error("Template download failed");
      const blob = await resp.blob();
      triggerDownload(blob, resp, "REDI_Import_Template.xlsx");
      showToast("Template downloaded");
    } catch (err) {
      showToast(err.message);
    } finally {
      btn.disabled = false;
      btn.textContent = "Download Template";
    }
  });

  // ---- Import: file selection ----
  const fileInput = document.getElementById("import-file");
  const fileNameEl = document.getElementById("file-name");
  const importBtn = document.getElementById("import-btn");
  const dropZone = document.getElementById("drop-zone");

  document.getElementById("browse-btn").addEventListener("click", () => fileInput.click());

  fileInput.addEventListener("change", () => {
    if (fileInput.files.length > 0) {
      fileNameEl.textContent = fileInput.files[0].name;
      importBtn.disabled = false;
    }
  });

  // Drag-and-drop
  dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZone.style.borderColor = "var(--accent)";
    dropZone.style.background = "var(--accent-light)";
  });

  dropZone.addEventListener("dragleave", () => {
    dropZone.style.borderColor = "var(--border)";
    dropZone.style.background = "";
  });

  dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.style.borderColor = "var(--border)";
    dropZone.style.background = "";
    if (e.dataTransfer.files.length > 0) {
      fileInput.files = e.dataTransfer.files;
      fileNameEl.textContent = e.dataTransfer.files[0].name;
      importBtn.disabled = false;
    }
  });

  // ---- Import: upload handler ----
  importBtn.addEventListener("click", async () => {
    const file = fileInput.files[0];
    if (!file) return;

    const statusEl = document.getElementById("import-status");
    importBtn.disabled = true;
    importBtn.textContent = "Importing...";
    statusEl.innerHTML = '<div class="text-muted">Uploading and processing, please wait...</div>';

    const formData = new FormData();
    formData.append("file", file);

    try {
      const resp = await fetch("/api/import/upload", {
        method: "POST",
        body: formData,
      });
      const result = await resp.json();

      if (!resp.ok) {
        throw new Error(result.error || "Import failed");
      }

      // Build results display
      let html = '<div class="panel" style="margin:0;box-shadow:none;border:none;padding:0">';
      html += `<div style="margin-bottom:16px">
        <strong>Total inserted:</strong> ${result.total_inserted} &nbsp;
        <strong>Total errors:</strong> ${result.total_errors}
      </div>`;

      for (const sheet of result.sheets) {
        const hasErrors = sheet.errors && sheet.errors.length > 0;
        const statusColor = hasErrors ? "var(--danger)" : "var(--success)";
        html += `<details class="form-section" ${hasErrors ? "open" : ""}>
          <summary style="border-color:${statusColor}">
            ${sheet.sheet} &mdash; ${sheet.inserted} inserted${hasErrors ? `, ${sheet.errors.length} errors` : ""}
          </summary>`;

        if (sheet.warnings) {
          html += `<div class="text-muted" style="margin-bottom:8px">${sheet.warnings.join("<br>")}</div>`;
        }

        if (hasErrors) {
          html += '<div style="max-height:200px;overflow-y:auto;font-size:12px;background:#fef2f2;padding:12px;border-radius:10px">';
          for (const err of sheet.errors) {
            html += `<div style="margin-bottom:4px;color:var(--danger)">${escHtml(err)}</div>`;
          }
          html += "</div>";
        } else if (sheet.inserted > 0) {
          html += '<div style="color:var(--success);font-size:13px">All rows imported successfully.</div>';
        } else {
          html += '<div class="text-muted" style="font-size:13px">No data rows found in this sheet.</div>';
        }

        html += "</details>";
      }

      if (result.sheets.length === 0) {
        html += '<div class="text-muted">No matching sheets found in the uploaded file. Make sure sheet names match the template.</div>';
      }

      html += "</div>";
      statusEl.innerHTML = html;

      if (result.total_errors === 0 && result.total_inserted > 0) {
        showToast(`Imported ${result.total_inserted} records`);
      } else if (result.total_errors > 0) {
        showToast(`Imported ${result.total_inserted} records with ${result.total_errors} errors`);
      }
    } catch (err) {
      statusEl.innerHTML = `<div style="color:var(--danger)">${escHtml(err.message)}</div>`;
      showToast(err.message);
    } finally {
      importBtn.disabled = false;
      importBtn.textContent = "Upload & Import";
    }
  });
}

function triggerDownload(blob, resp, fallbackName = "REDI_Export.xlsx") {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  const disposition = resp.headers.get("Content-Disposition");
  const match = disposition && disposition.match(/filename="?([^"]+)"?/);
  a.download = match ? match[1] : fallbackName;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(a.href);
}

function escHtml(str) {
  return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}
