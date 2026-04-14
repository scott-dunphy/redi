"""Import REDI data from an Excel workbook.

Provides:
  GET  /api/import/template   – download a blank Excel template with headers,
                                 enum dropdowns, and a reference sheet
  POST /api/import/upload     – upload a filled-in template and insert rows
"""

import io
import datetime
from flask import Blueprint, request, send_file, jsonify
from openpyxl import Workbook, load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter
from api.crud import build_insert, ENUM_COLUMNS
import db

bp = Blueprint("import_data", __name__, url_prefix="/api/import")

# ---- Styling (matches export) ----
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
HEADER_FILL = PatternFill(start_color="1F2933", end_color="1F2933", fill_type="solid")
HEADER_ALIGNMENT = Alignment(horizontal="center", wrap_text=True)
HEADER_BORDER = Side(border_style="thin", color="D5C8B7")
EXAMPLE_FILL = PatternFill(start_color="FFF8E7", end_color="FFF8E7", fill_type="solid")
NOTE_FONT = Font(italic=True, color="6B7280", size=10)

# ---- Field descriptions from REDI Data Model 1.0 ----
# Maps (table_name, column_name) -> comment string for the import template.
# Source: "REDI Data Model 1.0.xlsx" – REDI Data Fields tab.

FIELD_COMMENTS = {
    # ===================== FUND (Static Data) =====================
    ("fund", "fund_name"): "The name of the fund or single client account.",
    ("fund", "fund_sponsor"): "The organization responsible for the overall governance and oversight of the real estate investment fund.",
    ("fund", "portfolio_manager"): "The name of the fund's portfolio manager.",
    ("fund", "deputy_pm"): "The name of the fund's deputy portfolio manager.",
    ("fund", "contact_name"): "The name of the person responsible for template submission and resolution of any queries (if applicable).",
    ("fund", "contact_email"): "The email address associated with the listed contact.",
    ("fund", "dedicated_professionals"): "The number of employees dedicated to the fund.",
    ("fund", "investment_strategy"): "Insert the fund's strategy description used in the fund's marketing materials.",
    ("fund", "vehicle_structure"): "The vehicle's investment structure, as described in the fund's agreements/documentation (e.g., Closed-End Fund, Open-End Fund, SMA, JV, Co-Investment, Other).",
    ("fund", "investment_type"): "The predominant investable investment type for the fund (greater than 50% of gross assets). Select 'Multiple' if no dominant classification exists.",
    ("fund", "risk_profile"): "The fund's risk profile, as described in the fund's agreements/documentation (Core, Core-Plus, Value-Add, Opportunistic).",
    ("fund", "region"): "The predominant investable region for the fund (greater than 50% of gross assets). Select 'Global' if no dominant classification exists.",
    ("fund", "fund_jurisdiction"): "The fund's country or other jurisdiction (e.g., Luxembourg).",
    ("fund", "reporting_currency"): "The reporting currency for the fund/asset. Use ISO 4217 currency code.",
    ("fund", "valuation_policy_desc"): "The valuation policy of the fund. Should address frequency of valuations, whether completed internally or externally, and if phased, what percentage is completed externally each year.",
    ("fund", "property_valuation_standard"): "The valuation standards (e.g., RICS) used in arriving at an opinion of value for the fund.",
    ("fund", "third_party_val_reviewer"): "The name of the organization responsible for reviewing the fund's property valuations/appraisals. Enter 'Internal' if there isn't a third party review.",
    ("fund", "accounting_standard"): "The accounting standards used for the underlying fund (e.g., US GAAP, IFRS-EU).",
    ("fund", "fund_benchmark"): "The name or description of the fund's benchmark (e.g., INREV ODCE, MSCI PEPFI, CPI margin, absolute return percentage).",
    ("fund", "asset_twr_methodology"): "The methodology used to calculate the unleveraged property level total returns (e.g., NCREIF, INREV, MSCI, Other).",
    ("fund", "fund_leverage_limit"): "The maximum loan-to-value ratio allowed by the fund, as described in the fund's agreements/documentation.",
    ("fund", "deal_leverage_limit"): "The maximum loan-to-value ratio permissible by the fund for individual asset investments.",
    ("fund", "derivative_instruments"): "Does the fund utilize any derivative financial instruments at the fund or asset level?",
    ("fund", "inrev_sdds_submitted"): "Does the fund share the INREV reporting template with investors?",
    ("fund", "vintage_year"): "The year in which the fund first called capital from its limited partners. Format: YYYY.",
    ("fund", "initial_closing_date"): "The date on which the conditions for the operating agreement are met for the initial closing. Format: YYYY-MM-DD.",
    ("fund", "final_closing_date"): "The date of the final closing at the end of the equity raising period. Format: YYYY-MM-DD.",
    ("fund", "investment_period_start"): "The beginning of the period during which the vehicle can acquire assets. Format: YYYY-MM-DD.",
    ("fund", "investment_period_end"): "The end of the period during which the vehicle can acquire assets. Format: YYYY-MM-DD.",
    ("fund", "max_extendable_term_end"): "The maximum vehicle termination date based on pre-determined extensions or extensions with advisory board/investor vote. Format: YYYY-MM-DD.",
    ("fund", "target_fund_size"): "The fund's target capital commitments from all limited partners, as described in the fund's marketing materials.",
    ("fund", "target_gross_twr"): "The fund's target gross of fees time-weighted total return, as described in the fund's marketing materials.",
    ("fund", "target_net_twr"): "The fund's target net of fees time-weighted total return, as described in the fund's marketing materials.",
    ("fund", "target_gross_irr"): "The fund's target gross of fees since inception internal rate of return, as described in the fund's marketing materials.",
    ("fund", "target_net_irr"): "The fund's target net of fees since inception internal rate of return, as described in the fund's marketing materials.",
    ("fund", "target_distributed_income"): "The fund's target distributed income return (dividend yield), as described in the fund's marketing materials.",
    ("fund", "target_pct_non_income"): "The target percentage of investments in non-income producing investments with the aim to generate future income.",
    ("fund", "target_leverage"): "The fund's target loan-to-value ratio, as described in the fund's marketing materials.",
    ("fund", "mgmt_fee_formula"): "The fund's management fee formula/description, as described in the fund's agreements/documentation.",
    ("fund", "incentive_fee_formula"): "The fund's incentive/carried interest fee formula/description, as described in the fund's agreements/documentation.",
    ("fund", "contribution_price_basis"): "The price basis for contributions (Fund NAV, INREV NAV, Adjusted (Trading) NAV, Other).",
    ("fund", "contribution_policy_type"): "The fund's policy for fulfilling outstanding contribution requests (Pro-rata, Pooled).",
    ("fund", "contribution_notification"): "The number of days required for contribution requests (for issuance quarter).",
    ("fund", "redemption_price_basis"): "The price basis for redemptions (Fund NAV, INREV NAV, Adjusted (Trading) NAV, Other).",
    ("fund", "redemption_policy_type"): "The fund's policy for fulfilling outstanding redemption requests (Pro-rata, Pooled).",
    ("fund", "redemption_notification_days"): "The number of days prior to quarter-end a LP is required to submit their formal redemption request.",
    ("fund", "redemption_realization_req"): "The number of days required for redemptions to be realized after the notification period.",
    ("fund", "redemption_process_desc"): "Summary of the fund's redemption process, including deferment or suspension options.",
    ("fund", "redemption_policy_limits"): "Limitations to using commitments in contribution queue or new capital to pay out redemptions.",
    ("fund", "fund_redemption_amt_limits"): "Limitations to the amount of redemptions the fund may fulfill in a single quarter.",
    ("fund", "investor_redemption_limits"): "Limitations to the amount of a redemption an investor may request.",
    ("fund", "gresb_reporting"): "Does the fund report to (participate in) the GRESB assessment?",
    ("fund", "sfdr_categorization"): "The fund's SFDR categorization (Article 6, Article 8, Article 9, Not marketing in the EU).",
    ("fund", "esg_categorization"): "The fund's ESG/responsible investment categorization (Financial Only, Thematic, Impact Fund).",
    ("fund", "inrev_esg_sdds_submitted"): "Does the fund share the INREV ESG reporting template with investors?",

    # ===================== FUND QUARTERLY (Dynamic Data) =====================
    ("fund_quarterly", "fund_id"): "The UUID of the fund this quarterly record belongs to. See 'Existing Records' tab.",
    ("fund_quarterly", "reporting_quarter"): "The three-month period ending with the associated date. Format: YYYY-MM-DD (e.g., 2024-12-31).",
    ("fund_quarterly", "reporting_currency"): "The reporting currency for the fund. Use ISO 4217 currency code.",
    ("fund_quarterly", "num_investors"): "The total number of limited partner entities invested in the fund.",
    ("fund_quarterly", "num_shares_units"): "The total number of shares/units in issue (outstanding) as of the end of the reporting period. Enter whole number without scaling.",
    ("fund_quarterly", "committed_capital"): "Cumulative fund paid-in capital plus unfunded capital commitments. Enter whole number without scaling.",
    ("fund_quarterly", "paid_in_capital"): "All capital drawn down including the amount recalled. Enter whole number without scaling.",
    ("fund_quarterly", "unfunded_commitments"): "The difference between aggregate capital commitments and aggregate paid-in capital, increased by capital returned to investors which can be reinvested. Enter whole number without scaling.",
    ("fund_quarterly", "total_distributions"): "The aggregate fund distributions paid to investors since inception. Enter whole number without scaling.",
    ("fund_quarterly", "total_investments"): "The total number of investments made by the fund since inception (including both realized and unrealized).",
    ("fund_quarterly", "active_investments"): "The total number of unrealized investments made by the fund as of the end of the reporting period.",
    ("fund_quarterly", "gresb_score"): "The GRESB score (Management and Performance) expressed as a percentage of the maximum score. Leave blank if fund doesn't report to GRESB.",
    ("fund_quarterly", "fund_gav"): "Fund Total Assets (Gross Asset Value). Enter whole number without scaling. Report at economic ownership %.",
    ("fund_quarterly", "fund_nav"): "Fund Net Assets (Net Asset Value). The fair value of real estate and all other assets less total liabilities. Enter whole number without scaling. Report at economic ownership %.",
    ("fund_quarterly", "nav_per_share"): "Fund Net Asset Value divided by total number of shares/units in issue.",
    ("fund_quarterly", "inrev_nav"): "Fund INREV Net Assets (NAV) — fund NAV adjusted for INREV required items and fair value concepts. Enter whole number without scaling.",
    ("fund_quarterly", "issuance_trading_nav"): "Fund Issuance Trading/Adjusted NAV for issuance pricing purposes. Enter whole number without scaling.",
    ("fund_quarterly", "redemption_trading_nav"): "Fund Redemption Trading/Adjusted NAV for redemption pricing purposes. Enter whole number without scaling.",
    ("fund_quarterly", "re_investments_gmv"): "Real Estate/Investments Gross Market Value (Fair Value) — sum of all RE/investments GMVs at the fund's economic ownership share. Enter whole number without scaling.",
    ("fund_quarterly", "re_investments_nav"): "Real Estate/Investments Net Assets (NAV) — excess of fair value of fund's RE/investments over liabilities. Enter whole number without scaling.",
    ("fund_quarterly", "asset_debt_book_value"): "Real Estate/Investments Asset-level Debt Payable Book Value (principal balance outstanding). Enter whole number without scaling. Report at economic ownership %.",
    ("fund_quarterly", "asset_debt_market_value"): "Real Estate/Investments Asset-level Debt Payable Market Value (Fair Value). Enter whole number without scaling. Report at economic ownership %.",
    ("fund_quarterly", "fund_debt_book_value"): "Fund-level Debt/Other Financing Facilities Debt Payable Book Value (outstanding principal). Enter whole number without scaling.",
    ("fund_quarterly", "fund_debt_market_value"): "Fund-level Debt/Other Financing Facilities Debt Payable Market Value (Fair Value). Enter whole number without scaling.",
    ("fund_quarterly", "cash_equivalents"): "Cash & Cash Equivalents — highly liquid short-term investments with maturity of 90 days or less. Enter whole number without scaling.",
    ("fund_quarterly", "other_assets"): "Other Assets (prepaid expenses, supplies inventory, equipment, etc.). Enter whole number without scaling. Report at economic ownership %.",
    ("fund_quarterly", "other_liabilities"): "Other Liabilities (fees payable, distributions payable, accrued expenses, etc.). Enter whole number without scaling. Report at economic ownership %.",
    ("fund_quarterly", "derivatives_notional"): "Notional Amount of Derivatives of Currency Hedging — gross nominal amount of foreign currency hedging instruments. Enter whole number without scaling.",
    ("fund_quarterly", "leverage_ltv_pct"): "Leverage (LTV %) — total debt divided by total assets at fair value. Report at economic ownership %.",
    ("fund_quarterly", "net_investment_income_bf"): "Net Investment Income (Before Fees, Qtr.) — after interest expense and fund expenses, but before management/advisory and incentive/performance fees. Enter whole number without scaling.",
    ("fund_quarterly", "mgmt_fees_accrued"): "Management/Advisory Fees Accrued/Earned (Qtr.). Enter whole number without scaling. Only the amount accrued/earned during the reporting period.",
    ("fund_quarterly", "appreciation_bf"): "Appreciation (Gain/Loss, Before Fees, Qtr.) — change in the fund's fair value including both realized and unrealized asset and debt appreciation. Enter whole number without scaling.",
    ("fund_quarterly", "re_appreciation_bf"): "Real Estate Appreciation (Gain/Loss, Before Fees, Qtr.) — realized and unrealized asset appreciation. Enter whole number without scaling. Report at economic ownership %.",
    ("fund_quarterly", "debt_appreciation_bf"): "Debt Appreciation (Gain/Loss, Before Fees, Qtr.) — realized and unrealized debt appreciation. Enter whole number without scaling. Only applicable if debt liabilities are marked to market.",
    ("fund_quarterly", "incentive_fees_accrued"): "Incentive Fees Accrued/Earned (Qtr.) — performance fees/promotes charged after predetermined performance attained (- for accrued / + for credit). Enter whole number without scaling.",
    ("fund_quarterly", "incentive_fees_paid"): "Incentive Fees Paid (Qtr.) — performance fees/promotes paid (+ for paid / - for refund). Enter whole number without scaling.",
    ("fund_quarterly", "accrued_incentive_bop"): "Accrued Incentive Fees Allocation — Starting Period Balance. GP's expected share of unrealized profits (- for LP payable / + for clawback). Enter whole number without scaling.",
    ("fund_quarterly", "accrued_incentive_eop"): "Accrued Incentive Fees Allocation — Ending Period Balance. GP's expected share of unrealized profits (- for LP payable / + for clawback). Enter whole number without scaling.",
    ("fund_quarterly", "distributed_income"): "Distributed Income (Qtr.) — investment income derived from operations that is actually distributed or credited to investors. Enter whole number without scaling.",
    ("fund_quarterly", "distributed_income_reinvested"): "Distributed Income Reinvested (Qtr.) — amount credited to investors in fund dividend/income reinvestment programs. Enter whole number without scaling.",
    ("fund_quarterly", "tax_expenses"): "Tax Expenses — income taxes incurred by the fund including current, deferred, and other tax charges. Enter whole number without scaling.",
    ("fund_quarterly", "weighted_avg_equity"): "Weighted Average Equity (TWR Denominator, Qtr.) — beginning NAV adjusted for time-weighted contributions and distributions. Enter whole number without scaling.",
    ("fund_quarterly", "gross_twr_total"): "Fund Gross Time-Weighted Total Return (Qtr.) — quarterly gross of (before) fees.",
    ("fund_quarterly", "gross_twr_total_prefx"): "Fund Gross Time-Weighted Total Return (Qtr.) — PRE-FX.",
    ("fund_quarterly", "gross_twr_income"): "Fund Gross Time-Weighted Income Return (Qtr.).",
    ("fund_quarterly", "gross_twr_income_prefx"): "Fund Gross Time-Weighted Income Return (Qtr.) — PRE-FX.",
    ("fund_quarterly", "gross_twr_appr"): "Fund Gross Time-Weighted Appreciation Return (Qtr.).",
    ("fund_quarterly", "gross_twr_appr_prefx"): "Fund Gross Time-Weighted Appreciation Return (Qtr.) — PRE-FX.",
    ("fund_quarterly", "gross_twr_appr_re"): "Fund Gross Time-Weighted Appreciation Real Estate Return (Qtr.) — appreciation of real estate.",
    ("fund_quarterly", "gross_twr_appr_debt"): "Fund Gross Time-Weighted Appreciation Debt Return (Qtr.) — appreciation of mortgage liabilities. Only applicable if debt liabilities are marked to market.",
    ("fund_quarterly", "net_twr_total"): "Fund Net Time-Weighted Total Return (Qtr.) — quarterly net of (after) fees.",
    ("fund_quarterly", "net_twr_total_prefx"): "Fund Net Time-Weighted Total Return (Qtr.) — PRE-FX.",
    ("fund_quarterly", "net_twr_income"): "Fund Net Time-Weighted Income Return (Qtr.).",
    ("fund_quarterly", "net_twr_income_prefx"): "Fund Net Time-Weighted Income Return (Qtr.) — PRE-FX.",
    ("fund_quarterly", "net_twr_appr"): "Fund Net Time-Weighted Appreciation Return (Qtr.).",
    ("fund_quarterly", "net_twr_appr_prefx"): "Fund Net Time-Weighted Appreciation Return (Qtr.) — PRE-FX.",
    ("fund_quarterly", "unlev_prop_total_return"): "Fund Unleveraged Property Level Total Return (Qtr.) — absolute unleveraged return before vehicle-level costs.",
    ("fund_quarterly", "unlev_prop_income_return"): "Fund Unleveraged Property Level Income Return (Qtr.) — before vehicle-level costs.",
    ("fund_quarterly", "unlev_prop_appr_return"): "Fund Unleveraged Property Level Appreciation Return (Qtr.) — before vehicle-level costs.",
    ("fund_quarterly", "gross_irr_si"): "Fund Leveraged Gross IRR (Since Inception) — after fund costs, before manager fees and promotes.",
    ("fund_quarterly", "net_irr_si"): "Fund Leveraged Net IRR (Since Inception) — after fund costs, manager fees and promotes.",
    ("fund_quarterly", "gross_tvpi_si"): "Fund Gross Total Value to Paid-in Capital Multiple (TVPI, Since Inception).",
    ("fund_quarterly", "net_tvpi_si"): "Fund Net Total Value to Paid-in Capital Multiple (TVPI, Since Inception).",
    ("fund_quarterly", "pic_si"): "Fund Paid-in Capital to Committed Capital Multiple (PIC, Since Inception).",
    ("fund_quarterly", "dpi_si"): "Fund Cumulative Distributions to Paid-in Capital Multiple (DPI, Since Inception).",
    ("fund_quarterly", "rvpi_si"): "Fund Residual Value to Paid-in Capital Multiple (RVPI, Since Inception).",
    ("fund_quarterly", "pct_leased_all"): "Fund Percent Leased (All Assets) — percentage of net rentable area under lease obligation at quarter-end.",
    ("fund_quarterly", "pct_leased_operating"): "Fund Percent Leased (Operating Assets Only) — percentage of net rentable area under lease obligation for operating portfolio only.",
    ("fund_quarterly", "wa_cost_of_debt"): "Weighted Average Cost of Debt — interest rate on each external debt instrument weighted by size. Excludes shareholders' loans and lease liabilities.",
    ("fund_quarterly", "wa_years_to_maturity"): "Weighted Average Years to Maturity of Debt — maturity weighted by nominal value. Excludes shareholders' loans & lease liabilities.",
    ("fund_quarterly", "new_commitments"): "New Commitments (Qtr.) — total new commitments during the reporting period. Enter whole number without scaling.",
    ("fund_quarterly", "cancelled_commitments"): "Cancelled Commitments (Qtr.) — total cancelled commitments during the reporting period. Enter whole number without scaling.",
    ("fund_quarterly", "capital_contributions"): "Capital Contributions Made (Qtr.) — capital called or drawn down from investor(s) during the reporting period. Enter whole number without scaling.",
    ("fund_quarterly", "contribution_queue"): "Contribution Queue — amount of unfunded capital commitments as of the end of the reporting period. Enter whole number without scaling.",
    ("fund_quarterly", "contribution_queue_period"): "Contribution Queue Deployment Period — expected number of quarters required to call all unfunded capital commitments.",
    ("fund_quarterly", "contribution_gate"): "Contribution Gate — did the fund decline to accept any contributions during the reporting period?",
    ("fund_quarterly", "new_redemption_requests"): "New Redemption Requests (Qtr.) — total new redemption requests during the reporting period. Enter whole number without scaling.",
    ("fund_quarterly", "cancelled_redemptions"): "Cancelled Redemption Requests (Qtr.) — total cancelled redemption requests during the reporting period. Enter whole number without scaling.",
    ("fund_quarterly", "redemptions_paid"): "Redemptions Paid Out (Qtr.) — investor equity returned at the investor's request during the reporting period. Enter whole number without scaling.",
    ("fund_quarterly", "redemption_queue"): "Redemption Queue — amount of outstanding redemption requests as of the end of the reporting period. Enter whole number without scaling.",
    ("fund_quarterly", "redemption_queue_period"): "Redemption Queue Fulfillment Period — expected number of quarters required to fulfill all outstanding redemption requests.",
    ("fund_quarterly", "redemption_gate"): "Redemption Gate — did the fund decline to make any distributions to fund redemptions during the reporting period?",
    ("fund_quarterly", "secondary_market_trades"): "Secondary Market Trades — have any units or shares been traded on a secondary market during the reporting period?",
    ("fund_quarterly", "projected_gross_irr"): "Fund Projected Leveraged Gross IRR (After Realization) — anticipated gross IRR after full realization.",
    ("fund_quarterly", "projected_net_irr"): "Fund Projected Leveraged Net IRR (After Realization) — anticipated net IRR after full realization.",
    ("fund_quarterly", "projected_net_tvpi"): "Fund Projected Net Total Value to Paid-in Capital Multiple (TVPI, After Realization).",
    ("fund_quarterly", "projected_gross_tvpi"): "Fund Projected Gross Total Value to Paid-in Capital Multiple (TVPI, After Realization).",

    # ===================== FUND LEVEL DEBT =====================
    ("fund_level_debt", "fund_id"): "The UUID of the fund. See 'Existing Records' tab.",
    ("fund_level_debt", "reporting_quarter"): "The reporting quarter end date. Format: YYYY-MM-DD.",
    ("fund_level_debt", "loan_name"): "The name of the loan used by the sponsor/general partner.",
    ("fund_level_debt", "lender"): "The name of the firm originating the loan (if syndicated, use the lead arranger).",
    ("fund_level_debt", "reporting_currency"): "The reporting currency. Use ISO 4217 currency code.",
    ("fund_level_debt", "facility_type"): "The type of fund-level debt (credit) facility (Subscription Facility, Unsecured Facility, Private Placement Note, Other Debt, Green Bond, Other Bond).",
    ("fund_level_debt", "loan_type"): "Debt Payable Loan Type — the type of interest rate associated with the loan (e.g., Fixed - No Hedging, Floating - IR Swap, etc.).",
    ("fund_level_debt", "paydown_type"): "Debt Payable Paydown — the type of paydown (Amortization, Interest Only).",
    ("fund_level_debt", "loan_rate"): "Debt Payable Loan Rate — if fixed, provide the rate. If floating, provide reference rate + margin (exclude hedging impact).",
    ("fund_level_debt", "interest_rate"): "Debt Payable Interest Rate — the actual interest rate for the period (including any impact from hedging).",
    ("fund_level_debt", "origination_date"): "Debt Payable Origination Date. Format: YYYY-MM-DD.",
    ("fund_level_debt", "maturity_date"): "Debt Payable Maturity Date — excluding elective extensions. Format: YYYY-MM-DD.",
    ("fund_level_debt", "fully_extended_maturity"): "Debt Payable Fully Extended Maturity Date — including all available/elective extensions. Enter maturity date if unknown. Format: YYYY-MM-DD.",
    ("fund_level_debt", "derivative_maturity"): "Debt Payable Fully Extended Derivative Maturity Date — for the related derivative (Cap, Swap, etc.). Format: YYYY-MM-DD.",
    ("fund_level_debt", "facility_size"): "Fund-level Debt Facility Size — total amount of debt financing available (drawn and undrawn). Enter whole number without scaling.",
    ("fund_level_debt", "book_value"): "Debt Payable Book Value (Principal Balance Outstanding). Enter whole number without scaling. Report at 100% ownership.",
    ("fund_level_debt", "market_value"): "Debt Payable Market Value (Fair Value). Enter whole number without scaling. Report at 100% ownership.",
    ("fund_level_debt", "principal_payment"): "Debt Payable Principal Payment (Qtr.) — scheduled amortization payments during the reporting period. Enter whole number without scaling. Report at 100% ownership.",
    ("fund_level_debt", "interest_expense"): "Debt Payable Interest Expense (Qtr.) — accrual basis interest expense. Enter whole number without scaling. Report at 100% ownership.",
    ("fund_level_debt", "debt_service"): "Debt Payable Debt Service (Paid, Qtr.) — accrual basis interest expense plus scheduled principal payments. Enter whole number without scaling. Report at 100% ownership.",

    # ===================== FUND HISTORICAL =====================
    ("fund_historical", "fund_id"): "The UUID of the fund. See 'Existing Records' tab.",
    ("fund_historical", "reporting_quarter"): "The reporting quarter end date. Format: YYYY-MM-DD.",
    ("fund_historical", "fund_gav"): "Fund Total Assets (Gross Asset Value). Enter whole number without scaling. Report at economic ownership %. As of quarter-end.",
    ("fund_historical", "fund_nav"): "Fund Net Assets (Net Asset Value). Enter whole number without scaling. Report at economic ownership %. As of quarter-end.",
    ("fund_historical", "re_investments_gmv"): "Real Estate/Investments Gross Market Value (Fair Value). Enter whole number without scaling. Report at economic ownership %. As of quarter-end.",
    ("fund_historical", "re_investments_nav"): "Real Estate/Investments Net Assets (NAV). Enter whole number without scaling. Report at economic ownership %. As of quarter-end.",
    ("fund_historical", "leverage_ltv_pct"): "Leverage (LTV %) — total debt / total assets at fair value. Report at economic ownership %. As of quarter-end.",
    ("fund_historical", "net_investment_income_bf"): "Net Investment Income (Before Fees, Qtr.). Enter whole number without scaling.",
    ("fund_historical", "mgmt_fees_accrued"): "Management/Advisory Fees Accrued/Earned (Qtr.). Enter whole number without scaling.",
    ("fund_historical", "appreciation_bf"): "Appreciation (Gain/Loss, Before Fees, Qtr.). Enter whole number without scaling.",
    ("fund_historical", "debt_appreciation_bf"): "Debt Appreciation (Gain/Loss, Before Fees, Qtr.). Enter whole number without scaling. Report at economic ownership %.",
    ("fund_historical", "re_appreciation_bf"): "Real Estate Appreciation (Gain/Loss, Before Fees, Qtr.). Enter whole number without scaling. Report at economic ownership %.",
    ("fund_historical", "incentive_fees_accrued"): "Incentive Fees Accrued/Earned (Qtr.). Enter whole number without scaling.",
    ("fund_historical", "distributed_income"): "Distributed Income (Qtr.). Enter whole number without scaling.",
    ("fund_historical", "weighted_avg_equity"): "Weighted Average Equity (TWR Denominator, Qtr.). Enter whole number without scaling.",
    ("fund_historical", "gross_twr_total"): "Fund Gross Time-Weighted Total Return (Qtr.) — hard-coded input matching fund's internally calculated/stated returns.",
    ("fund_historical", "gross_twr_total_prefx"): "Fund Gross Time-Weighted Total Return (Qtr.) — PRE-FX.",
    ("fund_historical", "gross_twr_income"): "Fund Gross Time-Weighted Income Return (Qtr.).",
    ("fund_historical", "gross_twr_income_prefx"): "Fund Gross Time-Weighted Income Return (Qtr.) — PRE-FX.",
    ("fund_historical", "gross_twr_appr"): "Fund Gross Time-Weighted Appreciation Return (Qtr.).",
    ("fund_historical", "gross_twr_appr_prefx"): "Fund Gross Time-Weighted Appreciation Return (Qtr.) — PRE-FX.",
    ("fund_historical", "gross_twr_appr_re"): "Fund Gross Time-Weighted Appreciation Real Estate Return (Qtr.).",
    ("fund_historical", "gross_twr_appr_debt"): "Fund Gross Time-Weighted Appreciation Debt Return (Qtr.).",
    ("fund_historical", "net_twr_total"): "Fund Net Time-Weighted Total Return (Qtr.).",
    ("fund_historical", "net_twr_total_prefx"): "Fund Net Time-Weighted Total Return (Qtr.) — PRE-FX.",
    ("fund_historical", "net_twr_income"): "Fund Net Time-Weighted Income Return (Qtr.).",
    ("fund_historical", "net_twr_income_prefx"): "Fund Net Time-Weighted Income Return (Qtr.) — PRE-FX.",
    ("fund_historical", "net_twr_appr"): "Fund Net Time-Weighted Appreciation Return (Qtr.).",
    ("fund_historical", "net_twr_appr_prefx"): "Fund Net Time-Weighted Appreciation Return (Qtr.) — PRE-FX.",
    ("fund_historical", "going_in_cap_rate"): "Going-in Cap Rate — cap rate applied to estimated first-year NOI resulting in estimated GMV.",
    ("fund_historical", "discount_rate"): "Discount Rate — rate used to discount all cash flows to calculate gross market value.",
    ("fund_historical", "terminal_cap_rate"): "Terminal Cap Rate — cap rate applied to NOI one year after sale to determine resale price.",
    ("fund_historical", "stabilized_cap_rate"): "Stabilized Cap Rate — cap rate applied to 'stabilized' first year NOI.",
    ("fund_historical", "net_initial_yield"): "Net Initial Yield — current passing rent (net of operating costs) over GMV (including notional acquisition costs).",
    ("fund_historical", "reversionary_potential"): "Reversionary Potential — estimated rental value as a percentage of gross market value.",
    ("fund_historical", "pct_leased_all"): "Fund Percent Leased (All Assets) — percentage of net rentable area under lease obligation.",
    ("fund_historical", "pct_leased_operating"): "Fund Percent Leased (Operating Assets Only).",
    ("fund_historical", "contribution_queue"): "Contribution Queue — amount of unfunded capital commitments. Enter whole number without scaling.",
    ("fund_historical", "redemption_queue"): "Redemption Queue — amount of outstanding redemption requests. Enter whole number without scaling.",

    # ===================== ASSET (Static Data) =====================
    ("asset", "fund_id"): "The UUID of the fund this asset belongs to. See 'Existing Records' tab.",
    ("asset", "manager_asset_id"): "The unique ID used by the sponsor/general partner to identify the asset.",
    ("asset", "asset_name"): "The name of the asset used by the sponsor/general partner.",
    ("asset", "is_portfolio_asset"): "Does this asset record represent multiple assets (e.g., portfolio of assets, operating company, fund)? If 'Yes', Portfolio Assets Data must be completed for each portfolio asset.",
    ("asset", "num_properties"): "The number of properties, assets or entities reported for this single asset ID.",
    ("asset", "asset_description"): "A brief description of the asset.",
    ("asset", "reporting_currency"): "The reporting currency. Use ISO 4217 currency code.",
    ("asset", "legal_ownership_share"): "The fund's legal ownership share (contract share) of the asset, as a percentage.",
    ("asset", "jv_partner"): "If the asset is held in a JV structure, the name of the JV partner. If minority interest, enter majority JV partner name.",
    ("asset", "ownership_type"): "Ownership type of the asset (Freehold, Leasehold). If part leasehold/freehold, define based on majority share of market rent.",
    ("asset", "investment_structure"): "The investment structure of the asset (Wholly-owned Asset, Joint Venture Asset, Forward Commitment, etc.).",
    ("asset", "property_type"): "The property/asset type (Industrial, Office, Residential, Retail, Hotel, Senior Housing, Data Center, Self Storage, Land, Other Real Estate, Real Assets, Infrastructure).",
    ("asset", "property_subtype_id"): "The property/asset subtype ID. See 'Existing Records' tab for valid subtype IDs.",
    ("asset", "street_address"): "The full street address. If multiple addresses, enter the street address of the largest asset.",
    ("asset", "city"): "The city or town where the asset is located.",
    ("asset", "zip_postal_code"): "The zip or postal code where the asset is located.",
    ("asset", "state_province"): "The state or province where the asset is located.",
    ("asset", "country_code"): "The country where the asset is located. Use ISO 3166 country code.",
    ("asset", "year_built"): "Four-digit year construction was completed. For multi-building assets, enter year of oldest building. Format: YYYY.",
    ("asset", "last_renovated_year"): "Four-digit year of last major upgrade/renovation. Leave blank if not renovated or unknown. Format: YYYY.",
    ("asset", "area_unit"): "Unit of measurement for area/size (Square Foot, Square Meter). Required where a physical structure exists.",
    ("asset", "gross_area"): "Total square foot/meter area for entire asset (including common areas). Report at 100% ownership.",
    ("asset", "net_rentable_area"): "Total area that may be leased or rented. Report at 100% ownership.",
    ("asset", "num_units"): "Number of units that may be leased or rented. Required for residential and senior housing. Report at 100% ownership.",
    ("asset", "other_area_unit"): "Other unit of measurement (Beds, Keys, Acres, MW, Homes, Lots, Pads, Sites, Spaces, Dock Doors).",
    ("asset", "other_area"): "The number associated with the other area/size unit of measurement. Report at 100% ownership.",
    ("asset", "clear_height"): "Clear height — distance from floor to lowest hanging ceiling member. Use majority height for multi-height buildings.",
    ("asset", "cross_dock"): "Is the building cross dock (balanced dock doors on opposite sides)? For multi-building, Yes if majority is cross dock.",
    ("asset", "strategy_at_entry"): "Strategy/business case at time of purchase (Conversion, Development, Lease-up, Redevelopment, Stabilized).",
    ("asset", "entry_date"): "Date the original asset investment was made (first acquisition date if multiple). Format: YYYY-MM-DD.",
    ("asset", "gross_purchase_price"): "Gross purchase price before inclusion of purchase costs and expenses. Enter whole number without scaling. Report at 100% ownership.",
    ("asset", "net_purchase_price"): "Net purchase price after purchasing costs and expenses, before debt. Enter whole number without scaling. Report at 100% ownership.",
    ("asset", "initial_equity_balance"): "Asset's purchase price less initial debt balance. Enter whole number without scaling. Report at 100% ownership.",
    ("asset", "exit_date"): "Date the asset was fully realized (final disposition date if multiple). Format: YYYY-MM-DD.",
    ("asset", "gross_sales_price"): "Gross sales price before deduction of costs and expenses. Enter whole number without scaling. Report at 100% ownership.",
    ("asset", "net_sales_price"): "Net sales price after selling costs and expenses, before debt. Enter whole number without scaling. Report at 100% ownership.",

    # ===================== ASSET QUARTERLY =====================
    ("asset_quarterly", "asset_id"): "The UUID of the asset. See 'Existing Records' tab.",
    ("asset_quarterly", "fund_id"): "The UUID of the fund. See 'Existing Records' tab.",
    ("asset_quarterly", "reporting_quarter"): "The reporting quarter end date. Format: YYYY-MM-DD.",
    ("asset_quarterly", "is_new_asset"): "Is the asset new to the fund this reporting period? TRUE or FALSE.",
    ("asset_quarterly", "effective_ownership_share"): "Effective Ownership Share (Economic Share) — the fund's interest based on current period hypothetical liquidation (waterfall) calculation.",
    ("asset_quarterly", "committed_capital"): "Cumulative asset paid-in capital plus unfunded commitments from all owners. Enter whole number without scaling. Report at economic ownership %.",
    ("asset_quarterly", "paid_in_capital"): "Cumulative drawdown amount or aggregate committed capital transferred to the asset. Enter whole number without scaling. Report at economic ownership %.",
    ("asset_quarterly", "total_distributions"): "Aggregate asset distributions paid since inception. Enter whole number without scaling. Report at economic ownership %.",
    ("asset_quarterly", "nav"): "Net Asset Value (Unrealized Value) — fair value of RE and all other assets less total liabilities. Enter whole number without scaling. Report at economic ownership %.",
    ("asset_quarterly", "unlev_total_return_qtr"): "Asset Unleveraged Property Level Total Return (Qtr.) — time-weighted, unleveraged, before vehicle-level costs.",
    ("asset_quarterly", "unlev_total_return_si"): "Asset Unleveraged Property Level Total Return (Since Inception).",
    ("asset_quarterly", "leveraged_gross_irr_si"): "Leveraged Gross IRR (Since Inception) — before fund fees and costs.",
    ("asset_quarterly", "gross_tvpi_si"): "Gross Total Value to Paid-in Capital Multiple (TVPI, Since Inception).",
    ("asset_quarterly", "gross_market_value"): "Gross Market Value (Fair Value) — ASC 820 fair value. Enter whole number without scaling. Report at 100% ownership.",
    ("asset_quarterly", "gross_cost_basis"): "Gross Cost Basis — initial cost plus additional capital costs minus capital receipts. Enter whole number without scaling. Report at 100% ownership.",
    ("asset_quarterly", "capital_expenditures"): "Capital Expenditures (Qtr.) — all expenditures capitalized to the property. Enter whole number without scaling. Report at 100% ownership.",
    ("asset_quarterly", "noi"): "Net Operating Income (Qtr.) — consistent with asset operations, on accrual basis. Enter whole number without scaling. Report at 100% ownership.",
    ("asset_quarterly", "contract_rent_qtr"): "Contract Rent (Qtr.) — total contract rent under existing leases. Enter whole number without scaling. Report at 100% ownership.",
    ("asset_quarterly", "market_rent_qtr"): "Market Rent (Qtr.) — total market rent under existing leases. Enter whole number without scaling. Report at 100% ownership.",
    ("asset_quarterly", "appraisal_type"): "Appraisal/Valuation Type — the type of appraisal performed during the reporting period (External, Internal, None).",
    ("asset_quarterly", "appraisal_date"): "Appraisal/Valuation Date — date associated with the valuation data submitted. Format: YYYY-MM-DD.",
    ("asset_quarterly", "contract_rent_next12"): "Contract Rent (Next 12 Months) — total annual contract rent for year one of DCF analysis. Enter whole number without scaling. Report at 100% ownership.",
    ("asset_quarterly", "market_rent_next12"): "Market Rent (Next 12 Months) — total annual market rent for year one of DCF analysis. Enter whole number without scaling. Report at 100% ownership.",
    ("asset_quarterly", "going_in_cap_rate"): "Going-in Cap Rate — cap rate applied to estimated first-year NOI resulting in estimated GMV.",
    ("asset_quarterly", "discount_rate"): "Discount Rate — rate used to discount all cash flows to calculate GMV.",
    ("asset_quarterly", "terminal_cap_rate"): "Terminal Cap Rate — cap rate applied to NOI one year after sale to determine projected resale price.",
    ("asset_quarterly", "stabilized_cap_rate"): "Stabilized Cap Rate — cap rate applied to 'stabilized' first year NOI.",
    ("asset_quarterly", "rent_growth_3yr"): "Three Year Average Rent Growth — average annual compound rate of growth projected for market rents over next 3 years.",
    ("asset_quarterly", "rent_growth_10yr"): "Ten Year Average Rent Growth — average annual compound rate of growth projected for market rents over next 10 years.",
    ("asset_quarterly", "net_initial_yield"): "Net Initial Yield — current passing rent (net of operating costs) over GMV (including notional acquisition costs).",
    ("asset_quarterly", "reversionary_potential"): "Reversionary Potential — estimated rental value as a percentage of gross market value.",
    ("asset_quarterly", "lifecycle"): "Current lifecycle stage (Conversion, Development, Initial Leasing, Operating, Pre-Development, Redevelopment, Sold).",
    ("asset_quarterly", "pct_leased"): "Percent Leased — percentage of net rentable area under lease obligation at quarter-end.",
    ("asset_quarterly", "lease_roll_next12"): "Lease Roll (Next 12 Months) — percentage of leases expiring, weighted by contract rent.",
    ("asset_quarterly", "wa_lease_term_yrs"): "Weighted Average Lease Term (Years) — weighted by contract rent.",
    ("asset_quarterly", "wa_lease_to_break_yrs"): "Weighted Average Lease to Break (Years) — based on contract rent to first tenant break.",
    ("asset_quarterly", "projected_delivery_date"): "Projected Delivery Date — anticipated date tenants begin occupying the asset. Leave blank for operating assets. Format: YYYY-MM-DD.",
    ("asset_quarterly", "projected_stabilized_date"): "Projected Stabilized Date — anticipated date asset reaches stabilization. Leave blank for operating assets. Format: YYYY-MM-DD.",
    ("asset_quarterly", "projected_gmv_at_stab"): "Projected GMV (Fair Value) at Stabilization. Enter whole number without scaling. Report at 100% ownership. Leave blank for operating assets.",
    ("asset_quarterly", "projected_cost_at_stab"): "Projected Gross Cost Basis at Stabilization. Enter whole number without scaling. Report at 100% ownership. Leave blank for operating assets.",
    ("asset_quarterly", "projected_exit_date"): "Projected Exit Date — anticipated date asset is fully realized. Format: YYYY-MM-DD.",
    ("asset_quarterly", "projected_gross_sales"): "Projected Gross Sales Price at Exit. Enter whole number without scaling. Report at 100% ownership.",
    ("asset_quarterly", "projected_gross_irr"): "Projected Leveraged Gross IRR (After Realization) — anticipated gross IRR before fund fees and costs.",
    ("asset_quarterly", "projected_gross_tvpi"): "Projected Gross Total Value to Paid-in Capital Multiple (TVPI, After Realization).",

    # ===================== ASSET DEBT =====================
    ("asset_debt", "asset_id"): "The UUID of the asset. See 'Existing Records' tab.",
    ("asset_debt", "fund_id"): "The UUID of the fund. See 'Existing Records' tab.",
    ("asset_debt", "reporting_quarter"): "The reporting quarter end date. Format: YYYY-MM-DD.",
    ("asset_debt", "lender"): "The name of the firm originating the loan (if syndicated, use the lead arranger).",
    ("asset_debt", "loan_type"): "Debt Payable Loan Type — type of interest rate (e.g., Fixed - No Hedging, Floating - IR Swap, etc.).",
    ("asset_debt", "paydown_type"): "Debt Payable Paydown — the type of paydown (Amortization, Interest Only).",
    ("asset_debt", "loan_rate"): "Debt Payable Loan Rate — if fixed, provide the rate. If floating, provide reference rate + margin (exclude hedging).",
    ("asset_debt", "interest_rate"): "Debt Payable Interest Rate — the actual interest rate for the period (including any impact from hedging).",
    ("asset_debt", "origination_date"): "Debt Payable Origination Date. Format: YYYY-MM-DD.",
    ("asset_debt", "maturity_date"): "Debt Payable Maturity Date — excluding elective extensions. Format: YYYY-MM-DD.",
    ("asset_debt", "fully_extended_maturity"): "Debt Payable Fully Extended Maturity Date — including all available/elective extensions. Format: YYYY-MM-DD.",
    ("asset_debt", "derivative_maturity"): "Debt Payable Derivative Maturity Date — for related derivative (Cap, Swap, etc.). Format: YYYY-MM-DD.",
    ("asset_debt", "book_value"): "Debt Payable Book Value (Principal Balance Outstanding). Enter whole number without scaling. Report at 100% ownership.",
    ("asset_debt", "market_value"): "Debt Payable Market Value (Fair Value). Enter whole number without scaling. Report at 100% ownership.",
    ("asset_debt", "principal_payment"): "Debt Payable Principal Payment (Qtr.) — scheduled amortization payments. Enter whole number without scaling. Report at 100% ownership.",
    ("asset_debt", "interest_expense"): "Debt Payable Interest Expense (Qtr.) — accrual basis. Enter whole number without scaling. Report at 100% ownership.",
    ("asset_debt", "debt_service"): "Debt Payable Debt Service (Paid, Qtr.) — interest expense plus scheduled principal payments. Enter whole number without scaling. Report at 100% ownership.",

    # ===================== LOAN INVESTMENT (Static Data) =====================
    ("loan_investment", "fund_id"): "The UUID of the fund. See 'Existing Records' tab.",
    ("loan_investment", "manager_asset_id"): "The unique ID used by the sponsor/general partner to identify the asset.",
    ("loan_investment", "asset_name"): "The name of the asset used by the sponsor/general partner.",
    ("loan_investment", "reporting_currency"): "The reporting currency. Use ISO 4217 currency code.",
    ("loan_investment", "investment_structure"): "The investment structure of the asset (Wholly-owned Asset, Joint Venture Asset, Mezzanine Debt, Senior Debt, Whole Loan, etc.).",
    ("loan_investment", "property_type"): "The property/asset type (Industrial, Office, Residential, Retail, etc.).",
    ("loan_investment", "property_subtype_id"): "The property/asset subtype ID. See 'Existing Records' tab.",
    ("loan_investment", "street_address"): "The full street address of the asset.",
    ("loan_investment", "city"): "The city or town where the asset is located.",
    ("loan_investment", "state_province"): "The state or province where the asset is located.",
    ("loan_investment", "zip_postal_code"): "The zip or postal code where the asset is located.",
    ("loan_investment", "country_code"): "The country where the asset is located. Use ISO 3166 country code.",

    # ===================== LOAN INVESTMENT QUARTERLY =====================
    ("loan_investment_quarterly", "loan_investment_id"): "The UUID of the loan investment. See 'Existing Records' tab.",
    ("loan_investment_quarterly", "fund_id"): "The UUID of the fund. See 'Existing Records' tab.",
    ("loan_investment_quarterly", "reporting_quarter"): "The reporting quarter end date. Format: YYYY-MM-DD.",
    ("loan_investment_quarterly", "is_new_asset"): "Is the asset new to the fund this reporting period? TRUE or FALSE.",
    ("loan_investment_quarterly", "effective_ownership_share"): "Effective Ownership Share (Economic Share) based on current period hypothetical liquidation.",
    ("loan_investment_quarterly", "committed_capital"): "Cumulative asset paid-in capital plus unfunded commitments. Enter whole number without scaling. Report at economic ownership %.",
    ("loan_investment_quarterly", "paid_in_capital"): "Cumulative drawdown amount. Enter whole number without scaling. Report at economic ownership %.",
    ("loan_investment_quarterly", "total_distributions"): "Aggregate distributions paid since inception. Enter whole number without scaling. Report at economic ownership %.",
    ("loan_investment_quarterly", "nav"): "Net Asset Value (Unrealized Value). Enter whole number without scaling. Report at economic ownership %.",
    ("loan_investment_quarterly", "unlev_total_return_qtr"): "Asset Unleveraged Property Level Total Return (Qtr.).",
    ("loan_investment_quarterly", "unlev_total_return_si"): "Asset Unleveraged Property Level Total Return (Since Inception).",
    ("loan_investment_quarterly", "leveraged_gross_irr_si"): "Leveraged Gross IRR (Since Inception) — before fund fees and costs.",
    ("loan_investment_quarterly", "gross_tvpi_si"): "Gross Total Value to Paid-in Capital Multiple (TVPI, Since Inception).",
    ("loan_investment_quarterly", "loan_lifecycle"): "Loan Investment Lifecycle (Stabilized, Transitional, Development, Pre-Development, Realized).",
    ("loan_investment_quarterly", "event_of_default"): "Loan Investment Event of Default status (Not in Default, In Default).",
    ("loan_investment_quarterly", "loan_type"): "Loan Investment Loan Type — type of interest rate (Fixed - No Hedging, Floating - IR Swap, etc.).",
    ("loan_investment_quarterly", "paydown_type"): "Loan Investment Paydown type (Amortization, Interest Only).",
    ("loan_investment_quarterly", "loan_rate"): "Loan Investment Loan Rate — if fixed, provide the rate. If floating, provide reference rate + margin.",
    ("loan_investment_quarterly", "interest_rate"): "Loan Investment Interest Rate — actual interest rate including hedging impact.",
    ("loan_investment_quarterly", "origination_date"): "Loan Investment Origination Date (Entry Date). Format: YYYY-MM-DD.",
    ("loan_investment_quarterly", "maturity_date"): "Loan Investment Maturity Date — excluding extensions not exercised. Format: YYYY-MM-DD.",
    ("loan_investment_quarterly", "fully_extended_maturity"): "Loan Investment Fully Extended Maturity Date — regardless of whether exercised. Format: YYYY-MM-DD.",
    ("loan_investment_quarterly", "book_value"): "Loan Investment Book Value (Principal Balance Outstanding). Enter whole number without scaling. Report at 100% ownership.",
    ("loan_investment_quarterly", "market_value"): "Loan Investment Market Value (Fair Value). Enter whole number without scaling. Report at 100% ownership.",
    ("loan_investment_quarterly", "principal_receipt"): "Loan Investment Principal Receipt (Qtr.) — scheduled amortization receipts. Enter whole number without scaling. Report at 100% ownership.",
    ("loan_investment_quarterly", "interest_income"): "Loan Investment Interest Income (Qtr.) — accrual basis. Enter whole number without scaling. Report at 100% ownership.",
    ("loan_investment_quarterly", "debt_service_received"): "Loan Investment Debt Service (Received, Qtr.) — interest income plus principal payments. Enter whole number without scaling. Report at 100% ownership.",
    ("loan_investment_quarterly", "first_dollar_ltv"): "First Dollar Risk LTV % (Attachment Point) — senior loans at principal balance outstanding / GMV of underlying collateral.",
    ("loan_investment_quarterly", "last_dollar_ltv"): "Last Dollar Risk LTV % (Detachment Point) — loan investment plus senior loans at principal balance / GMV of underlying collateral.",
    ("loan_investment_quarterly", "projected_gross_irr"): "Projected Leveraged Gross IRR (After Realization).",
    ("loan_investment_quarterly", "projected_gross_tvpi"): "Projected Gross TVPI (After Realization).",
    ("loan_investment_quarterly", "collateral_gmv"): "Collateral Asset Gross Market Value (Fair Value). Enter whole number without scaling. Report at 100% ownership.",
    ("loan_investment_quarterly", "collateral_noi"): "Collateral Asset Net Operating Income (Qtr.). Enter whole number without scaling. Report at 100% ownership.",
    ("loan_investment_quarterly", "collateral_pct_leased"): "Collateral Asset Percent Leased — percentage of net rentable area under lease obligation.",

    # ===================== LOAN INVESTMENT DEBT =====================
    ("loan_investment_debt", "loan_investment_id"): "The UUID of the loan investment. See 'Existing Records' tab.",
    ("loan_investment_debt", "fund_id"): "The UUID of the fund. See 'Existing Records' tab.",
    ("loan_investment_debt", "reporting_quarter"): "The reporting quarter end date. Format: YYYY-MM-DD.",
    ("loan_investment_debt", "lender"): "The name of the firm originating the loan (if syndicated, use the lead arranger).",
    ("loan_investment_debt", "loan_type"): "Debt Payable Loan Type — type of interest rate (e.g., Fixed - No Hedging, Floating - IR Swap, etc.).",
    ("loan_investment_debt", "paydown_type"): "Debt Payable Paydown (Amortization, Interest Only).",
    ("loan_investment_debt", "loan_rate"): "Debt Payable Loan Rate — if fixed, provide the rate. If floating, provide reference rate + margin.",
    ("loan_investment_debt", "interest_rate"): "Debt Payable Interest Rate — actual rate including hedging impact.",
    ("loan_investment_debt", "origination_date"): "Debt Payable Origination Date. Format: YYYY-MM-DD.",
    ("loan_investment_debt", "maturity_date"): "Debt Payable Maturity Date — excluding elective extensions. Format: YYYY-MM-DD.",
    ("loan_investment_debt", "fully_extended_maturity"): "Debt Payable Fully Extended Maturity Date. Format: YYYY-MM-DD.",
    ("loan_investment_debt", "derivative_maturity"): "Debt Payable Derivative Maturity Date. Format: YYYY-MM-DD.",
    ("loan_investment_debt", "book_value"): "Debt Payable Book Value (Principal Balance Outstanding). Enter whole number without scaling. Report at 100% ownership.",
    ("loan_investment_debt", "market_value"): "Debt Payable Market Value (Fair Value). Enter whole number without scaling. Report at 100% ownership.",
    ("loan_investment_debt", "principal_payment"): "Debt Payable Principal Payment (Qtr.). Enter whole number without scaling. Report at 100% ownership.",
    ("loan_investment_debt", "interest_expense"): "Debt Payable Interest Expense (Qtr.) — accrual basis. Enter whole number without scaling. Report at 100% ownership.",
    ("loan_investment_debt", "debt_service"): "Debt Payable Debt Service (Paid, Qtr.). Enter whole number without scaling. Report at 100% ownership.",

    # ===================== PORTFOLIO ASSET (Static Data) =====================
    ("portfolio_asset", "parent_asset_id"): "The UUID of the parent asset this portfolio asset belongs to. See 'Existing Records' tab.",
    ("portfolio_asset", "fund_id"): "The UUID of the fund. See 'Existing Records' tab.",
    ("portfolio_asset", "manager_portfolio_asset_id"): "The unique ID used by the manager to identify the portfolio asset.",
    ("portfolio_asset", "portfolio_asset_name"): "The name of the portfolio asset used by the manager.",
    ("portfolio_asset", "reporting_currency"): "The reporting currency. Use ISO 4217 currency code.",
    ("portfolio_asset", "investment_structure"): "The investment structure (Wholly-owned Asset, Joint Venture Asset, etc.).",
    ("portfolio_asset", "property_type"): "The property/asset type (Industrial, Office, Residential, Retail, etc.).",
    ("portfolio_asset", "property_subtype_id"): "The property/asset subtype ID. See 'Existing Records' tab.",
    ("portfolio_asset", "street_address"): "The full street address of the asset.",
    ("portfolio_asset", "city"): "The city or town where the asset is located.",
    ("portfolio_asset", "zip_postal_code"): "The zip or postal code.",
    ("portfolio_asset", "state_province"): "The state or province.",
    ("portfolio_asset", "country_code"): "The country. Use ISO 3166 country code.",
    ("portfolio_asset", "area_unit"): "Unit of measurement (Square Foot, Square Meter). Required where a physical structure exists.",
    ("portfolio_asset", "gross_area"): "Total area including common areas. Report at 100% ownership.",
    ("portfolio_asset", "num_units"): "Number of units that may be leased. Required for residential and senior housing. Report at 100% ownership.",
    ("portfolio_asset", "other_area_unit"): "Other unit of measurement (Beds, Keys, Acres, MW, Homes, Lots, Pads, Sites, Spaces, Dock Doors).",
    ("portfolio_asset", "other_area"): "Number associated with other area unit. Report at 100% ownership.",
    ("portfolio_asset", "entry_date"): "Date the original investment was made (first acquisition date if multiple). Format: YYYY-MM-DD.",
    ("portfolio_asset", "gross_purchase_price"): "Gross purchase price before costs. Enter whole number without scaling. Report at 100% ownership.",
    ("portfolio_asset", "exit_date"): "Date the asset was fully realized (final disposition date). Format: YYYY-MM-DD.",
    ("portfolio_asset", "gross_sales_price"): "Gross sales price before deduction of costs. Enter whole number without scaling. Report at 100% ownership.",

    # ===================== PORTFOLIO ASSET QUARTERLY =====================
    ("portfolio_asset_quarterly", "portfolio_asset_id"): "The UUID of the portfolio asset. See 'Existing Records' tab.",
    ("portfolio_asset_quarterly", "fund_id"): "The UUID of the fund. See 'Existing Records' tab.",
    ("portfolio_asset_quarterly", "reporting_quarter"): "The reporting quarter end date. Format: YYYY-MM-DD.",
    ("portfolio_asset_quarterly", "is_new_asset"): "Is the asset new to the fund this reporting period? TRUE or FALSE.",
    ("portfolio_asset_quarterly", "effective_ownership_share"): "Effective Ownership Share (Economic Share) based on current period hypothetical liquidation.",
    ("portfolio_asset_quarterly", "nav"): "Net Asset Value (Unrealized Value). Enter whole number without scaling. Report at economic ownership %.",
    ("portfolio_asset_quarterly", "gross_market_value"): "Gross Market Value (Fair Value). Enter whole number without scaling. Report at 100% ownership.",
    ("portfolio_asset_quarterly", "lifecycle"): "Current lifecycle stage (Conversion, Development, Initial Leasing, Operating, Pre-Development, Redevelopment, Sold).",
}


# ---- Importable table definitions ----
# (sheet_name, db_table, pk_col, columns_for_import)
# columns_for_import excludes pk + system cols (created_at, updated_at, created_by)

IMPORT_TABLES = [
    ("Funds", "fund", "fund_id", [
        "fund_name", "fund_sponsor", "portfolio_manager", "deputy_pm",
        "contact_name", "contact_email", "dedicated_professionals", "investment_strategy",
        "vehicle_structure", "investment_type", "risk_profile", "region",
        "fund_jurisdiction", "reporting_currency",
        "valuation_policy_desc", "property_valuation_standard", "third_party_val_reviewer",
        "accounting_standard", "fund_benchmark", "asset_twr_methodology",
        "fund_leverage_limit", "deal_leverage_limit", "derivative_instruments",
        "inrev_sdds_submitted",
        "vintage_year", "initial_closing_date", "final_closing_date",
        "investment_period_start", "investment_period_end", "max_extendable_term_end",
        "target_fund_size", "target_gross_twr", "target_net_twr",
        "target_gross_irr", "target_net_irr", "target_distributed_income",
        "target_pct_non_income", "target_leverage",
        "mgmt_fee_formula", "incentive_fee_formula",
        "contribution_price_basis", "contribution_policy_type", "contribution_notification",
        "redemption_price_basis", "redemption_policy_type", "redemption_notification_days",
        "redemption_realization_req", "redemption_process_desc",
        "redemption_policy_limits", "fund_redemption_amt_limits", "investor_redemption_limits",
        "gresb_reporting", "sfdr_categorization", "esg_categorization", "inrev_esg_sdds_submitted",
    ]),
    ("Assets", "asset", "asset_id", [
        "fund_id", "manager_asset_id", "asset_name",
        "is_portfolio_asset", "num_properties", "asset_description",
        "reporting_currency", "legal_ownership_share", "jv_partner",
        "ownership_type", "investment_structure", "property_type", "property_subtype_id",
        "street_address", "city", "zip_postal_code", "state_province", "country_code",
        "year_built", "last_renovated_year", "area_unit", "gross_area", "net_rentable_area",
        "num_units", "other_area_unit", "other_area", "clear_height", "cross_dock",
        "strategy_at_entry", "entry_date", "gross_purchase_price", "net_purchase_price",
        "initial_equity_balance", "exit_date", "gross_sales_price", "net_sales_price",
    ]),
    ("Fund Quarterly", "fund_quarterly", "fund_quarterly_id", [
        "fund_id", "reporting_quarter", "reporting_currency",
        "num_investors", "num_shares_units", "committed_capital", "paid_in_capital",
        "unfunded_commitments", "total_distributions", "total_investments",
        "active_investments", "gresb_score",
        "fund_gav", "fund_nav", "nav_per_share", "inrev_nav",
        "issuance_trading_nav", "redemption_trading_nav",
        "re_investments_gmv", "re_investments_nav",
        "asset_debt_book_value", "asset_debt_market_value",
        "fund_debt_book_value", "fund_debt_market_value",
        "cash_equivalents", "other_assets", "other_liabilities",
        "derivatives_notional", "leverage_ltv_pct",
        "net_investment_income_bf", "mgmt_fees_accrued", "appreciation_bf",
        "re_appreciation_bf", "debt_appreciation_bf",
        "incentive_fees_accrued", "incentive_fees_paid",
        "accrued_incentive_bop", "accrued_incentive_eop",
        "distributed_income", "distributed_income_reinvested", "tax_expenses",
        "weighted_avg_equity",
        "gross_twr_total", "gross_twr_total_prefx", "gross_twr_income",
        "gross_twr_income_prefx", "gross_twr_appr", "gross_twr_appr_prefx",
        "gross_twr_appr_re", "gross_twr_appr_debt",
        "net_twr_total", "net_twr_total_prefx", "net_twr_income",
        "net_twr_income_prefx", "net_twr_appr", "net_twr_appr_prefx",
        "unlev_prop_total_return", "unlev_prop_income_return", "unlev_prop_appr_return",
        "gross_irr_si", "net_irr_si",
        "gross_tvpi_si", "net_tvpi_si", "pic_si", "dpi_si", "rvpi_si",
        "pct_leased_all", "pct_leased_operating",
        "wa_cost_of_debt", "wa_years_to_maturity",
        "new_commitments", "cancelled_commitments", "capital_contributions",
        "contribution_queue", "contribution_queue_period", "contribution_gate",
        "new_redemption_requests", "cancelled_redemptions", "redemptions_paid",
        "redemption_queue", "redemption_queue_period", "redemption_gate",
        "secondary_market_trades",
        "projected_gross_irr", "projected_net_irr",
        "projected_net_tvpi", "projected_gross_tvpi",
    ]),
    ("Fund Level Debt", "fund_level_debt", "fund_debt_id", [
        "fund_id", "reporting_quarter", "loan_name", "lender", "reporting_currency",
        "facility_type", "loan_type", "paydown_type",
        "loan_rate", "interest_rate",
        "origination_date", "maturity_date", "fully_extended_maturity", "derivative_maturity",
        "facility_size", "book_value", "market_value",
        "principal_payment", "interest_expense", "debt_service",
    ]),
    ("Fund Historical", "fund_historical", "fund_historical_id", [
        "fund_id", "reporting_quarter",
        "fund_gav", "fund_nav",
        "re_investments_gmv", "re_investments_nav", "leverage_ltv_pct",
        "net_investment_income_bf", "mgmt_fees_accrued",
        "appreciation_bf", "debt_appreciation_bf", "re_appreciation_bf",
        "incentive_fees_accrued", "distributed_income", "weighted_avg_equity",
        "gross_twr_total", "gross_twr_total_prefx",
        "gross_twr_income", "gross_twr_income_prefx",
        "gross_twr_appr", "gross_twr_appr_prefx",
        "gross_twr_appr_re", "gross_twr_appr_debt",
        "net_twr_total", "net_twr_total_prefx",
        "net_twr_income", "net_twr_income_prefx",
        "net_twr_appr", "net_twr_appr_prefx",
        "going_in_cap_rate", "discount_rate", "terminal_cap_rate", "stabilized_cap_rate",
        "net_initial_yield", "reversionary_potential",
        "pct_leased_all", "pct_leased_operating",
        "contribution_queue", "redemption_queue",
    ]),
    ("Asset Quarterly", "asset_quarterly", "asset_quarterly_id", [
        "asset_id", "fund_id", "reporting_quarter",
        "is_new_asset", "effective_ownership_share",
        "committed_capital", "paid_in_capital", "total_distributions", "nav",
        "unlev_total_return_qtr", "unlev_total_return_si",
        "leveraged_gross_irr_si", "gross_tvpi_si",
        "gross_market_value", "gross_cost_basis", "capital_expenditures", "noi",
        "contract_rent_qtr", "market_rent_qtr",
        "appraisal_type", "appraisal_date",
        "contract_rent_next12", "market_rent_next12",
        "going_in_cap_rate", "discount_rate", "terminal_cap_rate", "stabilized_cap_rate",
        "rent_growth_3yr", "rent_growth_10yr",
        "net_initial_yield", "reversionary_potential",
        "lifecycle", "pct_leased", "lease_roll_next12",
        "wa_lease_term_yrs", "wa_lease_to_break_yrs",
        "projected_delivery_date", "projected_stabilized_date",
        "projected_gmv_at_stab", "projected_cost_at_stab",
        "projected_exit_date", "projected_gross_sales",
        "projected_gross_irr", "projected_gross_tvpi",
    ]),
    ("Asset Debt", "asset_debt", "asset_debt_id", [
        "asset_id", "fund_id", "reporting_quarter",
        "lender", "loan_type", "paydown_type",
        "loan_rate", "interest_rate",
        "origination_date", "maturity_date", "fully_extended_maturity", "derivative_maturity",
        "book_value", "market_value",
        "principal_payment", "interest_expense", "debt_service",
    ]),
    ("Loan Investments", "loan_investment", "loan_investment_id", [
        "fund_id", "manager_asset_id", "asset_name",
        "reporting_currency", "investment_structure", "property_type", "property_subtype_id",
        "street_address", "city", "state_province", "zip_postal_code", "country_code",
    ]),
    ("Loan Inv Quarterly", "loan_investment_quarterly", "loan_inv_quarterly_id", [
        "loan_investment_id", "fund_id", "reporting_quarter",
        "is_new_asset", "effective_ownership_share",
        "committed_capital", "paid_in_capital", "total_distributions", "nav",
        "unlev_total_return_qtr", "unlev_total_return_si",
        "leveraged_gross_irr_si", "gross_tvpi_si",
        "loan_lifecycle", "event_of_default",
        "loan_type", "paydown_type", "loan_rate", "interest_rate",
        "origination_date", "maturity_date", "fully_extended_maturity",
        "book_value", "market_value",
        "principal_receipt", "interest_income", "debt_service_received",
        "first_dollar_ltv", "last_dollar_ltv",
        "projected_gross_irr", "projected_gross_tvpi",
        "collateral_gmv", "collateral_noi", "collateral_pct_leased",
    ]),
    ("Loan Inv Debt", "loan_investment_debt", "loan_inv_debt_id", [
        "loan_investment_id", "fund_id", "reporting_quarter",
        "lender", "loan_type", "paydown_type",
        "loan_rate", "interest_rate",
        "origination_date", "maturity_date", "fully_extended_maturity", "derivative_maturity",
        "book_value", "market_value",
        "principal_payment", "interest_expense", "debt_service",
    ]),
    ("Portfolio Assets", "portfolio_asset", "portfolio_asset_id", [
        "parent_asset_id", "fund_id",
        "manager_portfolio_asset_id", "portfolio_asset_name",
        "reporting_currency", "investment_structure", "property_type", "property_subtype_id",
        "street_address", "city", "zip_postal_code", "state_province", "country_code",
        "area_unit", "gross_area", "num_units", "other_area_unit", "other_area",
        "entry_date", "gross_purchase_price", "exit_date", "gross_sales_price",
    ]),
    ("Portfolio Asset Qtly", "portfolio_asset_quarterly", "pa_quarterly_id", [
        "portfolio_asset_id", "fund_id", "reporting_quarter",
        "is_new_asset", "effective_ownership_share",
        "nav", "gross_market_value", "lifecycle",
    ]),
]

# Map sheet name -> (db_table, pk_col, columns) for quick lookup
_SHEET_MAP = {t[0]: (t[1], t[2], t[3]) for t in IMPORT_TABLES}


def _style_header(ws):
    for cell in ws[1]:
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = HEADER_ALIGNMENT
        cell.border = Border(
            bottom=HEADER_BORDER, top=HEADER_BORDER,
            left=HEADER_BORDER, right=HEADER_BORDER,
        )


def _auto_width(ws):
    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            val = str(cell.value) if cell.value is not None else ""
            max_len = max(max_len, len(val))
        ws.column_dimensions[col_letter].width = min(max(max_len + 2, 12), 50)


def _get_enum_values():
    """Fetch all enum values from the database, keyed by fully-qualified type name."""
    rows = db.fetch_rows("""
        SELECT 'redi.' || t.typname AS enum_name,
               array_agg(e.enumlabel ORDER BY e.enumsortorder) AS values
        FROM pg_type t
        JOIN pg_enum e ON t.oid = e.enumtypid
        JOIN pg_namespace n ON t.typnamespace = n.oid
        WHERE n.nspname = 'redi'
        GROUP BY t.typname
    """)
    return {r["enum_name"]: r["values"] for r in rows}


def _add_list_validation(ws, col_idx, formula, error_msg="Please select a valid option from the dropdown.", num_rows=1000):
    """Add a dropdown data-validation for a column."""
    dv = DataValidation(type="list", formula1=formula, allow_blank=True)
    dv.error = error_msg
    dv.errorTitle = "Invalid Value"
    col_letter = get_column_letter(col_idx)
    dv.sqref = f"{col_letter}2:{col_letter}{num_rows}"
    ws.add_data_validation(dv)


def _add_enum_validation(ws, col_idx, enum_values, num_rows=1000):
    """Add a dropdown data-validation for an enum column."""
    if not enum_values or len(enum_values) == 0:
        return
    formula = '"' + ",".join(enum_values) + '"'
    _add_list_validation(ws, col_idx, formula, num_rows=num_rows)


# Boolean columns: (table_name, column_name)
BOOLEAN_COLUMNS = {
    ("fund", "inrev_sdds_submitted"),
    ("fund", "redemption_policy_limits"),
    ("fund", "fund_redemption_amt_limits"),
    ("fund", "investor_redemption_limits"),
    ("fund", "gresb_reporting"),
    ("fund", "inrev_esg_sdds_submitted"),
    ("fund_quarterly", "contribution_gate"),
    ("fund_quarterly", "redemption_gate"),
    ("fund_quarterly", "secondary_market_trades"),
    ("asset", "is_portfolio_asset"),
    ("asset", "cross_dock"),
    ("asset_quarterly", "is_new_asset"),
    ("loan_investment_quarterly", "is_new_asset"),
    ("portfolio_asset_quarterly", "is_new_asset"),
}

# Columns that reference ref_currency
CURRENCY_COLUMNS = {
    ("fund", "reporting_currency"),
    ("fund_quarterly", "reporting_currency"),
    ("fund_level_debt", "reporting_currency"),
    ("asset", "reporting_currency"),
    ("loan_investment", "reporting_currency"),
    ("portfolio_asset", "reporting_currency"),
}

# Columns that reference ref_country
COUNTRY_COLUMNS = {
    ("asset", "country_code"),
    ("loan_investment", "country_code"),
    ("portfolio_asset", "country_code"),
}

# Columns that reference ref_property_subtype (uses hidden lookup sheet)
SUBTYPE_COLUMNS = {
    ("asset", "property_subtype_id"),
    ("loan_investment", "property_subtype_id"),
    ("portfolio_asset", "property_subtype_id"),
}


@bp.route("/template")
def download_template():
    """Generate a blank import template with headers, enum dropdowns, and a reference sheet."""
    enum_values = _get_enum_values()

    # Fetch reference lists for dropdowns
    currency_codes = [r["currency_code"] for r in db.fetch_rows(
        "SELECT currency_code FROM redi.ref_currency ORDER BY currency_code")]
    country_codes = [r["country_code"] for r in db.fetch_rows(
        "SELECT country_code FROM redi.ref_country ORDER BY country_code")]
    subtypes = db.fetch_rows(
        "SELECT subtype_id, subtype_code FROM redi.ref_property_subtype ORDER BY parent_type, subtype_code")

    wb = Workbook()
    wb.remove(wb.active)

    # -- Hidden lookup sheet for property subtypes (too many for inline formula) --
    # Column A = subtype_id, Column B = subtype_code (display label)
    ws_lookup = wb.create_sheet(title="_Lookups")
    ws_lookup.append(["subtype_id", "subtype_code"])
    for row in subtypes:
        ws_lookup.append([row["subtype_id"], row["subtype_code"]])
    ws_lookup.sheet_state = "hidden"
    subtype_count = len(subtypes)
    # Dropdown shows the human-readable subtype_code (column B)
    subtype_formula = f"'_Lookups'!$B$2:$B${subtype_count + 1}" if subtype_count > 0 else None

    # -- Instructions sheet --
    ws_info = wb.create_sheet(title="Instructions")
    instructions = [
        ["REDI Import Template"],
        [""],
        ["How to use this template:"],
        ["1. Each tab corresponds to a database table you can import into."],
        ["2. Fill in rows starting from row 2 (row 1 is the header — do not modify it)."],
        ["3. Columns with dropdowns are enum fields — only use values from the dropdown."],
        ["4. Leave optional columns blank if you don't have data for them."],
        ["5. For foreign key columns (fund_id, asset_id, etc.), use the UUIDs from the"],
        ["   'Existing Records' tab, or from records you have already created in the app."],
        ["6. Date columns should use YYYY-MM-DD format (e.g. 2024-12-31)."],
        ["7. Boolean columns (is_portfolio_asset, cross_dock, etc.) use TRUE or FALSE."],
        ["8. You do not need to fill in every tab — only the ones you want to import."],
        ["9. Upload the completed file at the Export & Import page in the REDI app."],
        [""],
        ["Notes:"],
        ["- Primary keys (IDs) are auto-generated — do not include them."],
        ["- Timestamps (created_at, updated_at) are set automatically."],
        ["- The 'Existing Records' tab shows current funds, assets, and other IDs for reference."],
    ]
    for row in instructions:
        ws_info.append(row)
    ws_info["A1"].font = Font(bold=True, size=16, color="1F2933")
    ws_info["A3"].font = Font(bold=True, size=12)
    ws_info["A15"].font = Font(bold=True, size=12)
    ws_info.column_dimensions["A"].width = 90

    # -- Data sheets --
    for sheet_name, table_name, pk_col, columns in IMPORT_TABLES:
        ws = wb.create_sheet(title=sheet_name)
        ws.append(columns)
        _style_header(ws)

        # Add comments and dropdowns to header cells
        for col_idx, col_name in enumerate(columns, start=1):
            # Add field description comment from REDI Data Model 1.0
            comment_text = FIELD_COMMENTS.get((table_name, col_name))
            if comment_text:
                cell = ws.cell(row=1, column=col_idx)
                cell.comment = Comment(comment_text, "REDI Data Model 1.0")

            key = (table_name, col_name)

            # PostgreSQL enum dropdowns
            enum_type = ENUM_COLUMNS.get(key)
            if enum_type and enum_type in enum_values:
                _add_enum_validation(ws, col_idx, enum_values[enum_type])
            # Boolean dropdowns
            elif key in BOOLEAN_COLUMNS:
                _add_list_validation(ws, col_idx, '"TRUE,FALSE"',
                                     error_msg="Enter TRUE or FALSE.")
            # Currency code dropdowns
            elif key in CURRENCY_COLUMNS and currency_codes:
                formula = '"' + ",".join(currency_codes) + '"'
                _add_list_validation(ws, col_idx, formula,
                                     error_msg="Use a valid ISO 4217 currency code.")
            # Country code dropdowns
            elif key in COUNTRY_COLUMNS and country_codes:
                formula = '"' + ",".join(country_codes) + '"'
                _add_list_validation(ws, col_idx, formula,
                                     error_msg="Use a valid ISO 3166 country code.")
            # Property subtype dropdowns (from hidden lookup sheet)
            elif key in SUBTYPE_COLUMNS and subtype_formula:
                _add_list_validation(ws, col_idx, subtype_formula,
                                     error_msg="Use a valid property subtype ID. See 'Existing Records' tab.")

        _auto_width(ws)
        ws.freeze_panes = "A2"

    # -- Existing Records reference sheet --
    ws_ref = wb.create_sheet(title="Existing Records")
    ref_sections = [
        ("Funds", "SELECT fund_id, fund_name FROM redi.fund ORDER BY fund_name"),
        ("Assets", "SELECT asset_id, fund_id, asset_name FROM redi.asset ORDER BY asset_name"),
        ("Loan Investments", "SELECT loan_investment_id, fund_id, asset_name FROM redi.loan_investment ORDER BY asset_name"),
        ("Portfolio Assets", "SELECT portfolio_asset_id, parent_asset_id, fund_id, portfolio_asset_name FROM redi.portfolio_asset ORDER BY portfolio_asset_name"),
        ("Currencies", "SELECT currency_code, currency_name FROM redi.ref_currency ORDER BY currency_code"),
        ("Countries", "SELECT country_code, country_name FROM redi.ref_country ORDER BY country_code"),
        ("Property Subtypes", "SELECT subtype_id, parent_type::text, subtype_code, description FROM redi.ref_property_subtype ORDER BY parent_type, subtype_code"),
    ]

    current_row = 1
    for section_title, sql in ref_sections:
        ws_ref.cell(row=current_row, column=1, value=section_title).font = Font(
            bold=True, size=12, color="9A3412"
        )
        current_row += 1
        rows = db.fetch_rows(sql)
        if rows:
            headers = list(rows[0].keys())
            for ci, h in enumerate(headers, start=1):
                cell = ws_ref.cell(row=current_row, column=ci, value=h)
                cell.font = Font(bold=True, size=10)
            current_row += 1
            for row in rows:
                for ci, h in enumerate(headers, start=1):
                    v = row[h]
                    ws_ref.cell(row=current_row, column=ci, value=str(v) if v is not None else "")
                current_row += 1
        else:
            ws_ref.cell(row=current_row, column=1, value="(no records)").font = NOTE_FONT
            current_row += 1
        current_row += 1  # blank row between sections

    _auto_width(ws_ref)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)

    return send_file(
        buf,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="REDI_Import_Template.xlsx",
    )


@bp.route("/upload", methods=["POST"])
def upload():
    """Import data from an uploaded Excel file.

    Reads each sheet whose name matches a known import table,
    inserts every non-empty row, and returns a summary of results.
    """
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded. Send as multipart with field name 'file'."}), 400

    f = request.files["file"]
    if not f.filename.endswith((".xlsx", ".xlsm")):
        return jsonify({"error": "Only .xlsx files are supported."}), 400

    wb = load_workbook(f, data_only=True)

    # Build subtype lookups for resolving names and validating type/subtype pairs
    subtype_rows = db.fetch_rows(
        "SELECT subtype_id, subtype_code, parent_type::text AS parent_type FROM redi.ref_property_subtype")
    # subtype_code (lowercase) -> subtype_id
    subtype_lookup = {r["subtype_code"].strip().lower(): r["subtype_id"] for r in subtype_rows}
    # subtype_id -> parent_type (for validating property_type matches)
    subtype_parent = {r["subtype_id"]: r["parent_type"] for r in subtype_rows}
    # set of all valid subtype_ids
    valid_subtype_ids = set(subtype_parent.keys())

    results = []
    total_inserted = 0
    total_errors = 0

    for sheet_name in wb.sheetnames:
        if sheet_name not in _SHEET_MAP:
            continue

        table_name, pk_col, valid_columns = _SHEET_MAP[sheet_name]
        ws = wb[sheet_name]

        # Read header row
        header_row = [cell.value for cell in ws[1]]
        if not header_row or header_row[0] is None:
            continue

        # Validate headers match expected columns
        header_map = {}
        unknown_cols = []
        for idx, h in enumerate(header_row):
            if h is None:
                continue
            h_clean = str(h).strip()
            if h_clean in valid_columns:
                header_map[idx] = h_clean
            else:
                unknown_cols.append(h_clean)

        sheet_result = {
            "sheet": sheet_name,
            "table": table_name,
            "inserted": 0,
            "errors": [],
        }

        if unknown_cols:
            sheet_result["warnings"] = [f"Ignored unknown columns: {', '.join(unknown_cols)}"]

        # Process data rows
        for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            # Skip fully blank rows
            if all(v is None or (isinstance(v, str) and v.strip() == "") for v in row):
                continue

            # Build payload from row
            payload = {}
            for col_idx, val in enumerate(row):
                if col_idx not in header_map:
                    continue
                col_name = header_map[col_idx]
                # Normalize values
                if isinstance(val, datetime.datetime):
                    val = val.date().isoformat()
                elif isinstance(val, datetime.date):
                    val = val.isoformat()
                elif val is None:
                    val = ""
                else:
                    val = str(val).strip()
                    # Handle Excel booleans
                    if val.upper() == "TRUE":
                        val = True
                    elif val.upper() == "FALSE":
                        val = False
                payload[col_name] = val

            # Resolve and validate property_subtype_id
            if "property_subtype_id" in payload and (table_name, "property_subtype_id") in SUBTYPE_COLUMNS:
                raw = payload["property_subtype_id"]
                if raw and raw is not True and raw is not False:
                    raw_str = str(raw).strip()
                    resolved_id = None

                    if raw_str.isdigit():
                        # Numeric ID — verify it exists
                        resolved_id = int(raw_str)
                        if resolved_id not in valid_subtype_ids:
                            sheet_result["errors"].append(
                                f"Row {row_num}: Property subtype ID {resolved_id} does not exist in the database")
                            if len(sheet_result["errors"]) >= 50:
                                sheet_result["errors"].append("(additional errors truncated)")
                                break
                            continue
                    else:
                        # Text name — look up the subtype_code
                        resolved_id = subtype_lookup.get(raw_str.lower())
                        if resolved_id is None:
                            sheet_result["errors"].append(
                                f"Row {row_num}: Unknown property subtype '{raw_str}'")
                            if len(sheet_result["errors"]) >= 50:
                                sheet_result["errors"].append("(additional errors truncated)")
                                break
                            continue
                        payload["property_subtype_id"] = str(resolved_id)

                    # Validate property_type matches the subtype's parent_type
                    row_property_type = payload.get("property_type", "")
                    if row_property_type and resolved_id is not None:
                        expected_parent = subtype_parent.get(resolved_id)
                        prop_type_str = str(row_property_type).strip()
                        if expected_parent and prop_type_str != expected_parent:
                            sheet_result["errors"].append(
                                f"Row {row_num}: Property subtype '{raw_str}' belongs to "
                                f"'{expected_parent}', not '{prop_type_str}'")
                            if len(sheet_result["errors"]) >= 50:
                                sheet_result["errors"].append("(additional errors truncated)")
                                break
                            continue

            # Attempt insert
            try:
                # Include pk_col in valid_columns for build_insert (it will be excluded)
                all_cols = [pk_col] + list(valid_columns)
                sql, params = build_insert(table_name, pk_col, payload, all_cols)
                db.execute(sql, params)
                sheet_result["inserted"] += 1
            except Exception as e:
                err_msg = str(e).split("\n")[0]  # first line only
                sheet_result["errors"].append(f"Row {row_num}: {err_msg}")
                if len(sheet_result["errors"]) >= 50:
                    sheet_result["errors"].append("(additional errors truncated)")
                    break

        total_inserted += sheet_result["inserted"]
        total_errors += len(sheet_result["errors"])
        results.append(sheet_result)

    return jsonify({
        "ok": total_errors == 0,
        "total_inserted": total_inserted,
        "total_errors": total_errors,
        "sheets": results,
    })
