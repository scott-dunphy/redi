import { api, currency } from "/static/app.js";

export async function initDashboard() {
  const container = document.getElementById("page-container");
  container.innerHTML = '<div class="empty-state">Loading...</div>';

  const data = await api("/api/dashboard");

  container.innerHTML = `
    <h1 class="page-title">Dashboard</h1>
    <div class="stats-grid">
      <div class="stat-card"><strong>${data.fund_count}</strong><span>Funds</span></div>
      <div class="stat-card"><strong>${data.asset_count}</strong><span>Assets</span></div>
      <div class="stat-card"><strong>${data.loan_count}</strong><span>Loan Investments</span></div>
      <div class="stat-card"><strong>${data.portfolio_asset_count}</strong><span>Portfolio Assets</span></div>
      <div class="stat-card"><strong>${currency(data.latest_nav_total)}</strong><span>Aggregate NAV</span></div>
      <div class="stat-card"><strong>${data.latest_quarter ? data.latest_quarter.substring(0, 10) : "N/A"}</strong><span>Latest Quarter</span></div>
    </div>

    <div class="panel">
      <div class="panel-header"><h2>Quick Links</h2></div>
      <div class="form-grid">
        <a href="#/funds" class="stat-card" style="text-decoration:none;color:inherit;">
          <strong style="font-size:16px">Manage Funds</strong>
          <span>Create, edit, and view fund records</span>
        </a>
        <a href="#/assets" class="stat-card" style="text-decoration:none;color:inherit;">
          <strong style="font-size:16px">Manage Assets</strong>
          <span>Create, edit, and view asset records</span>
        </a>
        <a href="#/fund-quarterly" class="stat-card" style="text-decoration:none;color:inherit;">
          <strong style="font-size:16px">Quarterly Data</strong>
          <span>Enter fund quarterly reporting data</span>
        </a>
        <a href="#/reference" class="stat-card" style="text-decoration:none;color:inherit;">
          <strong style="font-size:16px">Reference Data</strong>
          <span>Currencies, countries, property subtypes</span>
        </a>
      </div>
    </div>
  `;
}
