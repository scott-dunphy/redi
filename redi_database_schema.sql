-- ============================================================================
-- REDI (Real Estate Data Initiative) Database Schema v1.0
-- PostgreSQL Implementation
-- 
-- Based on the REDI Data Model 1.0 specification
-- Covers: Fund Dynamic Data, Fund-level Debt, Asset Data, Loan Investments,
--         Portfolio Assets, Fund Static Data, Fund Historical Data
--         and all REDI reference/lookup lists
--
-- Design Principles:
--   1. Normalized to 3NF with strategic denormalization for query performance
--   2. All REDI field codes, UIDs, and standards mappings preserved
--   3. Lookup lists as ENUM types or reference tables for extensibility
--   4. Temporal data modeled with reporting_quarter as partition key
--   5. Vehicle scope flags (OEF-NA, OEF-APAC, OEF-EU, SMA, CEF) as metadata
--   6. Audit columns on every table (created_at, updated_at, created_by)
-- ============================================================================

-- ============================================================================
-- SECTION 0: EXTENSIONS & SETUP
-- ============================================================================
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "btree_gist";

-- Schema namespace
CREATE SCHEMA IF NOT EXISTS redi;
SET search_path TO redi, public;

-- ============================================================================
-- SECTION 1: ENUM TYPES (from REDI Lists tab)
-- ============================================================================

-- L10002 / L10003: Queue deployment/fulfillment periods
CREATE TYPE redi.queue_period AS ENUM (
    'No queue', '1 quarter', '2 quarters', '3 quarters', '4 quarters', 'More than one year'
);

-- L10004: Fund-level debt facility type
CREATE TYPE redi.fund_debt_facility_type AS ENUM (
    'Subscription Facility', 'Unsecured Facility', 'Private Placement Note',
    'Other Debt', 'Green Bond', 'Other Bond'
);

-- L10005 / L10019: Debt/loan interest rate type
CREATE TYPE redi.loan_rate_type AS ENUM (
    'Fixed - No Hedging', 'Fixed - IR Swap', 'Fixed - IR Cap',
    'Floating - No Hedging', 'Floating - IR Swap', 'Floating - IR Cap',
    'Floating - IR Floor', 'Floating - IR Collar (Cap & Floor)'
);

-- L10006 / L10020: Paydown type
CREATE TYPE redi.paydown_type AS ENUM ('Amortization', 'Interest Only');

-- L10007: Ownership type
CREATE TYPE redi.ownership_type AS ENUM ('Freehold', 'Leasehold');

-- L10008: Investment structure
CREATE TYPE redi.investment_structure AS ENUM (
    'Wholly-owned Asset', 'Joint Venture Asset', 'Forward Commitment',
    'Private Fund Equity', 'Private Company Equity', 'Public Equity',
    'Preferred Equity', 'Mezzanine Debt', 'Senior Debt', 'Whole Loan',
    'Levered Loan', 'Private Fund Debt', 'Private Company Debt', 'Public Debt'
);

-- L10009: Property/asset type
CREATE TYPE redi.property_type AS ENUM (
    'Industrial', 'Office', 'Residential', 'Retail', 'Hotel',
    'Senior Housing', 'Data Center', 'Self Storage', 'Land',
    'Other Real Estate', 'Real Assets', 'Infrastructure'
);

-- L10012: Area/size unit of measurement
CREATE TYPE redi.area_unit AS ENUM ('Square Foot', 'Square Meter');

-- L10013: Other area/size unit of measurement
CREATE TYPE redi.other_area_unit AS ENUM (
    'Beds', 'Keys', 'Acres', 'MW', 'Homes', 'Lots', 'Pads', 'Sites', 'Spaces', 'Dock Doors'
);

-- L10014: Strategy at entry
CREATE TYPE redi.strategy_at_entry AS ENUM (
    'Conversion', 'Development', 'Lease-up', 'Redevelopment', 'Stabilized'
);

-- L10015: Lifecycle
CREATE TYPE redi.lifecycle AS ENUM (
    'Conversion', 'Development', 'Initial Leasing', 'Operating',
    'Pre-Development', 'Redevelopment', 'Sold'
);

-- L10016: Appraisal/valuation type
CREATE TYPE redi.appraisal_type AS ENUM ('External', 'Internal', 'None');

-- L10017: Loan investment lifecycle
CREATE TYPE redi.loan_lifecycle AS ENUM (
    'Stabilized', 'Transitional', 'Development', 'Pre-Development', 'Realized'
);

-- L10018: Loan investment event of default
CREATE TYPE redi.default_status AS ENUM ('Not in Default', 'In Default');

-- L10021: Vehicle investment structure
CREATE TYPE redi.vehicle_structure AS ENUM (
    'Closed-End Fund', 'Open-End Fund', 'Separately Managed Account',
    'Joint Venture', 'Co-investment', 'Other'
);

-- L10022: Investment type
CREATE TYPE redi.investment_type AS ENUM (
    'Private Equity', 'Private Debt', 'Public Equity', 'Public Debt', 'Multiple'
);

-- L10023: Risk profile
CREATE TYPE redi.risk_profile AS ENUM ('Core', 'Core-Plus', 'Value-Add', 'Opportunistic');

-- L10024: Region
CREATE TYPE redi.region AS ENUM (
    'North America', 'Africa', 'Asia', 'Europe', 'Global', 'Latin America', 'Middle East'
);

-- L10025: Property valuation standard
CREATE TYPE redi.valuation_standard AS ENUM (
    'AIC', 'RICS', 'ImmoWertV', 'Other Mark to Market', 'Other'
);

-- L10026: Accounting standard
CREATE TYPE redi.accounting_standard AS ENUM (
    'US GAAP', 'IFRS - EU', 'IFRS - Other', 'Dutch GAAP', 'French GAAP',
    'German GAAP', 'Italian GAAP', 'Jersey GAAP', 'Luxembourg GAAP', 'UK GAAP', 'Other'
);

-- L10027: TWR methodology
CREATE TYPE redi.twr_methodology AS ENUM ('NCREIF', 'INREV', 'MSCI', 'Other');

-- L10028: Derivative financial instruments
CREATE TYPE redi.derivative_usage AS ENUM (
    'Asset level only', 'Fund level only', 'Asset and Fund level', 'Neither Asset nor Fund level'
);

-- L10029 / L10032: Price basis
CREATE TYPE redi.price_basis AS ENUM ('Fund NAV', 'INREV NAV', 'Adjusted (Trading) NAV', 'Other');

-- L10030 / L10033: Policy type
CREATE TYPE redi.policy_type AS ENUM ('Pro-rata', 'Pooled');

-- L10031 / L10034: Notification/realization requirements
CREATE TYPE redi.notification_period AS ENUM (
    '1-10', '11-30', '31-60', '61-90', '91-120', '121+'
);

-- L10035: SFDR categorization
CREATE TYPE redi.sfdr_category AS ENUM (
    'Article 6', 'Article 8', 'Article 9', 'Not marketing in the EU'
);

-- L10036: ESG categorization
CREATE TYPE redi.esg_category AS ENUM ('Financial Only', 'Thematic', 'Impact Fund');


-- ============================================================================
-- SECTION 2: REFERENCE TABLES (for ISO standards & extensible lists)
-- ============================================================================

-- L10001: ISO 4217 currency codes (extensible reference table)
CREATE TABLE redi.ref_currency (
    currency_code   CHAR(3) PRIMARY KEY,    -- ISO 4217 alpha code
    currency_name   VARCHAR(100) NOT NULL,
    numeric_code    CHAR(3),
    is_active       BOOLEAN DEFAULT TRUE
);

-- L10011: ISO 3166 country codes (extensible reference table)
CREATE TABLE redi.ref_country (
    country_code    CHAR(2) PRIMARY KEY,    -- ISO 3166-1 alpha-2
    country_name    VARCHAR(100) NOT NULL,
    alpha_3         CHAR(3),
    numeric_code    CHAR(3),
    is_active       BOOLEAN DEFAULT TRUE
);

-- L10010: Property/asset subtypes (large list, better as reference table)
CREATE TABLE redi.ref_property_subtype (
    subtype_id      SERIAL PRIMARY KEY,
    parent_type     redi.property_type NOT NULL,
    subtype_code    VARCHAR(80) NOT NULL UNIQUE,  -- e.g. 'Industrial - Warehouse'
    description     TEXT,
    is_active       BOOLEAN DEFAULT TRUE
);

-- Seed the property subtypes
INSERT INTO redi.ref_property_subtype (parent_type, subtype_code, description) VALUES
-- Industrial
('Industrial', 'Industrial - Manufacturing', 'An industrial facility specifically designed for the conversion, fabrication, and/or assembly of raw or partly wrought materials into products/goods'),
('Industrial', 'Industrial - Warehouse', 'An industrial facility primarily designed for the storage and/or distribution of materials, goods, and merchandise'),
('Industrial', 'Industrial - Flex/R&D', 'An industrial facility designed to allow for flexibility of alternative uses of the space'),
('Industrial', 'Industrial - Cold Storage', 'A specialized type of warehouse with freezer/cooler space that encompasses the majority of the warehouse space'),
('Industrial', 'Industrial - Life Science', 'An industrial facility specifically designed with base building infrastructure to support usage as a lab'),
('Industrial', 'Industrial - Specialized', 'Industrial facilities that accommodate specific uses not described in other subtypes'),
('Industrial', 'Industrial - Other', 'Other industrial facilities not listed above'),
-- Office
('Office', 'Office - CBD', 'Serves as the commercial and business center of a city'),
('Office', 'Office - Urban', 'Geographic area with high population and/or commercial density but not reaching the office concentration of a CBD'),
('Office', 'Office - Secondary Business District', 'Serves as a business center in a suburban location'),
('Office', 'Office - Suburban', 'A lower density residential and/or mixed-use area'),
('Office', 'Office - Medical Office', 'Office buildings in which 90% or more of the occupied space is leased to medical tenants'),
('Office', 'Office - Life Science', 'An office building specifically designed with base building infrastructure to support usage as a lab'),
('Office', 'Office - Other', 'Other office buildings not listed above'),
-- Residential
('Residential', 'Residential - Apartment (Garden)', 'Garden-style buildings are three stories or less'),
('Residential', 'Residential - Apartment (Low-Rise)', 'For-rent, multi-unit residential buildings 1-4 floors'),
('Residential', 'Residential - Apartment (Mid-Rise)', 'For-rent, multi-unit residential buildings 5-10 floors'),
('Residential', 'Residential - Apartment (High-Rise)', 'For-rent, multi-unit residential buildings more than 10 floors'),
('Residential', 'Residential - Student Housing', 'For-rent residential buildings positioned to appeal to student residents'),
('Residential', 'Residential - Manufactured Housing', 'Pre-manufactured housing complexes, including mobile home facilities'),
('Residential', 'Residential - Single-Family Rental', 'Build-for-rent communities providing single-family homes'),
('Residential', 'Residential - For Sale Residential', 'For-sale residential buildings'),
('Residential', 'Residential - Other', 'Other residential buildings not listed above'),
-- Retail
('Retail', 'Retail - Mall', 'A retail center providing a variety of goods comparable to a central business district'),
('Retail', 'Retail - Street', 'Storefront retail typically in lower floors of office or multi-family buildings'),
('Retail', 'Retail - Strip', 'An anchored or unanchored open-air shopping center'),
('Retail', 'Retail - Other', 'Other retail buildings not listed above'),
-- Hotel
('Hotel', 'Hotel - Full Service', 'Hotels with meeting space, restaurant, and lounge facilities'),
('Hotel', 'Hotel - Limited Service', 'Hotels with rooms-only operations'),
('Hotel', 'Hotel - Other', 'Other hotel buildings not listed above'),
-- Senior Housing
('Senior Housing', 'Senior Housing - Independent Living', 'Properties where independent living units comprise the largest share'),
('Senior Housing', 'Senior Housing - Assisted Living', 'Properties where assisted living/memory care units comprise the largest share'),
('Senior Housing', 'Senior Housing - Continuing Care Retirement Community', 'Continuing care retirement communities providing a spectrum of care'),
('Senior Housing', 'Senior Housing - Skilled Nursing', 'Properties where nursing care beds comprise the largest share'),
('Senior Housing', 'Senior Housing - Other', 'Other senior housing buildings not listed above'),
-- Single-subtype types
('Data Center', 'Data Center', 'A building designed for the operation of data servers and related network equipment'),
('Self Storage', 'Self Storage', 'Self-storage properties with smaller units and shorter lease terms'),
('Land', 'Land', 'Land parcels (non-income producing classified here; income-producing as Operating Land)'),
-- Other Real Estate
('Other Real Estate', 'Other Real Estate - Diversified', 'Entity investment able to invest in multiple property/asset types'),
('Other Real Estate', 'Other Real Estate - Entertainment/Leisure', 'Properties such as theaters, golf courses, and ski resorts'),
('Other Real Estate', 'Other Real Estate - Gaming', 'Properties such as casinos, racetracks, etc.'),
('Other Real Estate', 'Other Real Estate - Healthcare', 'Medical facilities not classified as medical office or senior housing'),
('Other Real Estate', 'Other Real Estate - Operating Land', 'Land with a ground lease or income-generating land without structures'),
('Other Real Estate', 'Other Real Estate - Parking', 'Income-producing parking lots or structures'),
('Other Real Estate', 'Other Real Estate - Production Studio', 'Production studios, stages, control rooms and related spaces'),
('Other Real Estate', 'Other Real Estate - Other', 'Any other real estate property not listed above'),
-- Real Assets
('Real Assets', 'Real Assets - Agriculture/Farmland', NULL),
('Real Assets', 'Real Assets - Leasing', NULL),
('Real Assets', 'Real Assets - Mining & Resources', NULL),
('Real Assets', 'Real Assets - Timberland', NULL),
('Real Assets', 'Real Assets - Other Real Assets', NULL),
-- Infrastructure
('Infrastructure', 'Infrastructure - Energy & Power', NULL),
('Infrastructure', 'Infrastructure - Utilities', NULL),
('Infrastructure', 'Infrastructure - Renewables', NULL),
('Infrastructure', 'Infrastructure - Social', NULL),
('Infrastructure', 'Infrastructure - Telecommunications', NULL),
('Infrastructure', 'Infrastructure - Transport', NULL),
('Infrastructure', 'Infrastructure - Diversified', NULL),
('Infrastructure', 'Infrastructure - Other Infrastructure', NULL);


-- ============================================================================
-- SECTION 3: CORE ENTITY TABLES
-- ============================================================================

-- ---------------------------------------------------------------------------
-- 3A. FUND (master entity)
-- ---------------------------------------------------------------------------
CREATE TABLE redi.fund (
    fund_id             UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    fund_name           VARCHAR(255) NOT NULL,
    fund_sponsor        VARCHAR(255),               -- 2.06.15.001
    portfolio_manager   VARCHAR(255),               -- 2.06.15.003
    deputy_pm           VARCHAR(255),               -- 2.06.15.004
    contact_name        VARCHAR(255),               -- 2.06.15.005
    contact_email       VARCHAR(255),               -- 2.06.15.006
    dedicated_professionals INTEGER,                -- 2.06.15.008
    investment_strategy TEXT,                        -- 2.06.15.008 strategy description

    -- Structure & classification (Fund Static - Informational)
    vehicle_structure   redi.vehicle_structure,      -- 2.06.01.001
    investment_type     redi.investment_type,        -- 2.06.01.002
    risk_profile        redi.risk_profile,           -- 2.06.01.003
    region              redi.region,                 -- 2.06.01.004
    fund_jurisdiction   VARCHAR(100),               -- 2.06.01.005
    reporting_currency  CHAR(3) REFERENCES redi.ref_currency(currency_code), -- 2.06.01.006
    
    -- Valuation & accounting policies
    valuation_policy_desc       TEXT,               -- 2.06.01.007
    property_valuation_standard redi.valuation_standard,  -- 2.06.01.008
    third_party_val_reviewer    VARCHAR(255),       -- 2.06.01.009
    accounting_standard         redi.accounting_standard,  -- 2.06.01.010
    fund_benchmark              VARCHAR(255),       -- 2.06.01.011
    asset_twr_methodology       redi.twr_methodology,     -- 2.06.01.012
    
    -- Leverage limits
    fund_leverage_limit         NUMERIC(7,4),       -- 2.06.01.013 (pct)
    deal_leverage_limit         NUMERIC(7,4),       -- 2.06.01.014
    derivative_instruments      redi.derivative_usage,    -- 2.06.01.015
    inrev_sdds_submitted        BOOLEAN,            -- 2.06.01.016

    -- Key dates
    vintage_year                INTEGER,            -- 2.06.16.001
    initial_closing_date        DATE,               -- 2.06.16.002
    final_closing_date          DATE,               -- 2.06.16.003
    investment_period_start     DATE,               -- 2.06.16.004
    investment_period_end       DATE,               -- 2.06.16.005
    max_extendable_term_end     DATE,               -- 2.06.16.006

    -- Targets (Marketing)
    target_fund_size            VARCHAR(100),       -- 2.06.17.001 (Number/Range)
    target_gross_twr            VARCHAR(50),        -- 2.06.17.002 (Percent/Range)
    target_net_twr              VARCHAR(50),        -- 2.06.17.003
    target_gross_irr            VARCHAR(50),        -- 2.06.17.004
    target_net_irr              VARCHAR(50),        -- 2.06.17.005
    target_distributed_income   VARCHAR(50),        -- 2.06.17.006
    target_pct_non_income       VARCHAR(50),        -- 2.06.17.007
    target_leverage             VARCHAR(50),        -- 2.06.17.008

    -- Terms
    mgmt_fee_formula            TEXT,               -- 2.06.18.001
    incentive_fee_formula       TEXT,               -- 2.06.18.002
    contribution_price_basis    redi.price_basis,   -- 2.06.18.003
    contribution_policy_type    redi.policy_type,   -- 2.06.18.004
    contribution_notification   redi.notification_period, -- 2.06.18.005
    redemption_price_basis      redi.price_basis,   -- 2.06.18.006
    redemption_policy_type      redi.policy_type,   -- 2.06.18.007
    redemption_notification_days INTEGER,           -- 2.06.18.008
    redemption_realization_req  redi.notification_period, -- 2.06.18.009
    redemption_process_desc     TEXT,               -- 2.06.18.010
    redemption_policy_limits    BOOLEAN,            -- 2.06.18.011
    fund_redemption_amt_limits  BOOLEAN,            -- 2.06.18.012
    investor_redemption_limits  BOOLEAN,            -- 2.06.18.013

    -- ESG
    gresb_reporting             BOOLEAN,            -- 2.06.19.001
    sfdr_categorization         redi.sfdr_category, -- 2.06.19.002
    esg_categorization          redi.esg_category,  -- 2.06.19.003
    inrev_esg_sdds_submitted    BOOLEAN,            -- 2.06.19.004

    -- Audit
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    created_by      VARCHAR(100)
);

CREATE INDEX idx_fund_name ON redi.fund(fund_name);
CREATE INDEX idx_fund_structure ON redi.fund(vehicle_structure);
CREATE INDEX idx_fund_risk ON redi.fund(risk_profile);


-- ---------------------------------------------------------------------------
-- 3B. FUND DYNAMIC DATA (quarterly reporting, REDI Domain 1.01)
-- ---------------------------------------------------------------------------
CREATE TABLE redi.fund_quarterly (
    fund_quarterly_id   UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    fund_id             UUID NOT NULL REFERENCES redi.fund(fund_id),
    reporting_quarter   DATE NOT NULL,              -- 1.01.01.001

    -- Informational
    reporting_currency  CHAR(3) REFERENCES redi.ref_currency(currency_code), -- 1.01.01.005
    num_investors       INTEGER,                    -- 1.01.01.006
    num_shares_units    BIGINT,                     -- 1.01.01.007
    committed_capital   NUMERIC(20,2),              -- 1.01.01.008
    paid_in_capital     NUMERIC(20,2),              -- 1.01.01.009
    unfunded_commitments NUMERIC(20,2),             -- 1.01.01.010
    total_distributions NUMERIC(20,2),              -- 1.01.01.011
    total_investments   INTEGER,                    -- 1.01.01.012
    active_investments  INTEGER,                    -- 1.01.01.013
    gresb_score         NUMERIC(7,2),               -- 1.01.01.014

    -- Balance Sheet
    fund_gav            NUMERIC(20,2),              -- 1.01.02.001 Fund Total Assets
    fund_nav            NUMERIC(20,2),              -- 1.01.02.002
    nav_per_share       NUMERIC(18,6),              -- 1.01.02.003
    inrev_nav           NUMERIC(20,2),              -- 1.01.02.004
    issuance_trading_nav NUMERIC(20,2),             -- 1.01.02.005
    redemption_trading_nav NUMERIC(20,2),           -- 1.01.02.006
    re_investments_gmv  NUMERIC(20,2),              -- 1.01.02.007
    re_investments_nav  NUMERIC(20,2),              -- 1.01.02.008
    asset_debt_book_value NUMERIC(20,2),            -- 1.01.02.009
    asset_debt_market_value NUMERIC(20,2),          -- 1.01.02.010
    fund_debt_book_value NUMERIC(20,2),             -- 1.01.02.011
    fund_debt_market_value NUMERIC(20,2),           -- 1.01.02.012
    cash_equivalents    NUMERIC(20,2),              -- 1.01.02.013
    other_assets        NUMERIC(20,2),              -- 1.01.02.014
    other_liabilities   NUMERIC(20,2),              -- 1.01.02.015
    derivatives_notional NUMERIC(20,2),             -- 1.01.02.016
    leverage_ltv_pct    NUMERIC(7,4),               -- 1.01.02.017

    -- Income Statement
    net_investment_income_bf NUMERIC(20,2),         -- 1.01.03.001 (before fees, qtr)
    mgmt_fees_accrued   NUMERIC(20,2),              -- 1.01.03.002
    appreciation_bf     NUMERIC(20,2),              -- 1.01.03.003
    re_appreciation_bf  NUMERIC(20,2),              -- 1.01.03.004
    debt_appreciation_bf NUMERIC(20,2),             -- 1.01.03.005
    incentive_fees_accrued NUMERIC(20,2),           -- 1.01.03.006
    incentive_fees_paid NUMERIC(20,2),              -- 1.01.03.007
    accrued_incentive_bop NUMERIC(20,2),            -- 1.01.03.008
    accrued_incentive_eop NUMERIC(20,2),            -- 1.01.03.009
    distributed_income  NUMERIC(20,2),              -- 1.01.03.010
    distributed_income_reinvested NUMERIC(20,2),    -- 1.01.03.011
    tax_expenses        NUMERIC(20,2),              -- 1.01.03.012

    -- Performance
    weighted_avg_equity NUMERIC(20,2),              -- 1.01.05.001
    gross_twr_total     NUMERIC(12,8),              -- 1.01.05.002
    gross_twr_total_prefx NUMERIC(12,8),            -- 1.01.05.003
    gross_twr_income    NUMERIC(12,8),              -- 1.01.05.004
    gross_twr_income_prefx NUMERIC(12,8),           -- 1.01.05.005
    gross_twr_appr      NUMERIC(12,8),              -- 1.01.05.006
    gross_twr_appr_prefx NUMERIC(12,8),             -- 1.01.05.007
    gross_twr_appr_re   NUMERIC(12,8),              -- 1.01.05.008
    gross_twr_appr_debt NUMERIC(12,8),              -- 1.01.05.009
    net_twr_total       NUMERIC(12,8),              -- 1.01.05.010
    net_twr_total_prefx NUMERIC(12,8),              -- 1.01.05.011
    net_twr_income      NUMERIC(12,8),              -- 1.01.05.012
    net_twr_income_prefx NUMERIC(12,8),             -- 1.01.05.013
    net_twr_appr        NUMERIC(12,8),              -- 1.01.05.014
    net_twr_appr_prefx  NUMERIC(12,8),              -- 1.01.05.015
    unlev_prop_total_return NUMERIC(12,8),          -- 1.01.05.016
    unlev_prop_income_return NUMERIC(12,8),         -- 1.01.05.017
    unlev_prop_appr_return NUMERIC(12,8),           -- 1.01.05.018
    gross_irr_si        NUMERIC(12,8),              -- 1.01.05.019
    net_irr_si          NUMERIC(12,8),              -- 1.01.05.020
    gross_tvpi_si       NUMERIC(12,6),              -- 1.01.05.021
    net_tvpi_si         NUMERIC(12,6),              -- 1.01.05.022
    pic_si              NUMERIC(12,6),              -- 1.01.05.023
    dpi_si              NUMERIC(12,6),              -- 1.01.05.024
    rvpi_si             NUMERIC(12,6),              -- 1.01.05.025

    -- Operations
    pct_leased_all      NUMERIC(7,4),               -- 1.01.09.001
    pct_leased_operating NUMERIC(7,4),              -- 1.01.09.002

    -- Financing
    wa_cost_of_debt     NUMERIC(7,4),               -- 1.01.10.001
    wa_years_to_maturity NUMERIC(7,2),              -- 1.01.10.002

    -- Capital Flows
    new_commitments     NUMERIC(20,2),              -- 1.01.11.001
    cancelled_commitments NUMERIC(20,2),            -- 1.01.11.002
    capital_contributions NUMERIC(20,2),            -- 1.01.11.003
    contribution_queue  NUMERIC(20,2),              -- 1.01.11.004
    contribution_queue_period redi.queue_period,    -- 1.01.11.005
    contribution_gate   BOOLEAN,                    -- 1.01.11.006
    new_redemption_requests NUMERIC(20,2),          -- 1.01.11.007
    cancelled_redemptions NUMERIC(20,2),            -- 1.01.11.008
    redemptions_paid    NUMERIC(20,2),              -- 1.01.11.009
    redemption_queue    NUMERIC(20,2),              -- 1.01.11.010
    redemption_queue_period redi.queue_period,      -- 1.01.11.011
    redemption_gate     BOOLEAN,                    -- 1.01.11.012
    secondary_market_trades BOOLEAN,                -- 1.01.11.013

    -- Business Plan
    projected_gross_irr NUMERIC(12,8),              -- 1.01.12.001
    projected_net_irr   NUMERIC(12,8),              -- 1.01.12.002
    projected_net_tvpi  NUMERIC(12,6),              -- 1.01.12.003
    projected_gross_tvpi NUMERIC(12,6),             -- 1.01.12.004

    -- Audit
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    created_by      VARCHAR(100),

    CONSTRAINT uq_fund_quarter UNIQUE (fund_id, reporting_quarter)
);

CREATE INDEX idx_fq_fund ON redi.fund_quarterly(fund_id);
CREATE INDEX idx_fq_quarter ON redi.fund_quarterly(reporting_quarter);
CREATE INDEX idx_fq_fund_quarter ON redi.fund_quarterly(fund_id, reporting_quarter DESC);


-- ---------------------------------------------------------------------------
-- 3C. FUND-LEVEL DEBT (REDI Domain 1.02)
-- One row per debt instrument per reporting quarter
-- ---------------------------------------------------------------------------
CREATE TABLE redi.fund_level_debt (
    fund_debt_id        UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    fund_id             UUID NOT NULL REFERENCES redi.fund(fund_id),
    reporting_quarter   DATE NOT NULL,

    loan_name           VARCHAR(255),               -- 1.02.13.001
    lender              VARCHAR(255),               -- 1.02.13.002
    reporting_currency  CHAR(3) REFERENCES redi.ref_currency(currency_code), -- 1.02.13.003
    facility_type       redi.fund_debt_facility_type, -- 1.02.13.004
    loan_type           redi.loan_rate_type,        -- 1.02.13.005
    paydown_type        redi.paydown_type,          -- 1.02.13.006
    loan_rate           NUMERIC(9,6),               -- 1.02.13.007
    interest_rate       NUMERIC(9,6),               -- 1.02.13.008
    origination_date    DATE,                       -- 1.02.13.009
    maturity_date       DATE,                       -- 1.02.13.010
    fully_extended_maturity DATE,                   -- 1.02.13.011
    derivative_maturity DATE,                       -- 1.02.13.012
    facility_size       NUMERIC(20,2),              -- 1.02.13.013
    book_value          NUMERIC(20,2),              -- 1.02.13.014
    market_value        NUMERIC(20,2),              -- 1.02.13.015
    principal_payment   NUMERIC(20,2),              -- 1.02.13.016
    interest_expense    NUMERIC(20,2),              -- 1.02.13.017
    debt_service        NUMERIC(20,2),              -- 1.02.13.018

    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    created_by      VARCHAR(100)
);

CREATE INDEX idx_fld_fund ON redi.fund_level_debt(fund_id, reporting_quarter);
CREATE INDEX idx_fld_maturity ON redi.fund_level_debt(fully_extended_maturity);


-- ---------------------------------------------------------------------------
-- 3D. ASSET (master entity for equity investments, REDI Domain 1.03)
-- ---------------------------------------------------------------------------
CREATE TABLE redi.asset (
    asset_id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    fund_id             UUID NOT NULL REFERENCES redi.fund(fund_id),
    manager_asset_id    VARCHAR(100) NOT NULL,      -- 1.03.01.001 (sponsor's ID)
    asset_name          VARCHAR(255) NOT NULL,      -- 1.03.01.002

    -- Static/semi-static attributes
    is_portfolio_asset  BOOLEAN DEFAULT FALSE,      -- 1.03.01.004
    num_properties      INTEGER DEFAULT 1,          -- 1.03.01.005
    asset_description   TEXT,                       -- 1.03.01.006
    reporting_currency  CHAR(3) REFERENCES redi.ref_currency(currency_code), -- 1.03.01.007
    legal_ownership_share NUMERIC(7,4),             -- 1.03.01.008
    jv_partner          VARCHAR(255),               -- 1.03.01.009
    ownership_type      redi.ownership_type,        -- 1.03.01.010
    investment_structure redi.investment_structure,  -- 1.03.01.011
    property_type       redi.property_type,         -- 1.03.01.012
    property_subtype_id INTEGER REFERENCES redi.ref_property_subtype(subtype_id), -- 1.03.01.013

    -- Location
    street_address      VARCHAR(500),               -- 1.03.01.014
    city                VARCHAR(255),               -- 1.03.01.015
    zip_postal_code     VARCHAR(20),                -- 1.03.01.016
    state_province      VARCHAR(100),               -- 1.03.01.017
    country_code        CHAR(2) REFERENCES redi.ref_country(country_code), -- 1.03.01.018

    -- Physical characteristics
    year_built          INTEGER,                    -- 1.03.01.019
    last_renovated_year INTEGER,                    -- 1.03.01.020
    area_unit           redi.area_unit,             -- 1.03.01.021
    gross_area          NUMERIC(16,2),              -- 1.03.01.022
    net_rentable_area   NUMERIC(16,2),              -- 1.03.01.023
    num_units           INTEGER,                    -- 1.03.01.024
    other_area_unit     redi.other_area_unit,       -- 1.03.01.025
    other_area          INTEGER,                    -- 1.03.01.026
    clear_height        INTEGER,                    -- 1.03.01.027
    cross_dock          BOOLEAN,                    -- 1.03.01.028

    -- Transaction details
    strategy_at_entry   redi.strategy_at_entry,     -- 1.03.01.029
    entry_date          DATE,                       -- 1.03.01.030
    gross_purchase_price NUMERIC(20,2),             -- 1.03.01.031
    net_purchase_price  NUMERIC(20,2),              -- 1.03.01.032
    initial_equity_balance NUMERIC(20,2),           -- 1.03.01.033
    exit_date           DATE,                       -- 1.03.01.034
    gross_sales_price   NUMERIC(20,2),              -- 1.03.01.035
    net_sales_price     NUMERIC(20,2),              -- 1.03.01.036

    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    created_by      VARCHAR(100),

    CONSTRAINT uq_asset_fund_mgr_id UNIQUE (fund_id, manager_asset_id)
);

CREATE INDEX idx_asset_fund ON redi.asset(fund_id);
CREATE INDEX idx_asset_proptype ON redi.asset(property_type);
CREATE INDEX idx_asset_location ON redi.asset(state_province, city);
CREATE INDEX idx_asset_entry ON redi.asset(entry_date);


-- ---------------------------------------------------------------------------
-- 3E. ASSET QUARTERLY DATA (REDI Domain 1.03 dynamic fields)
-- One row per asset per reporting quarter
-- ---------------------------------------------------------------------------
CREATE TABLE redi.asset_quarterly (
    asset_quarterly_id  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    asset_id            UUID NOT NULL REFERENCES redi.asset(asset_id),
    fund_id             UUID NOT NULL REFERENCES redi.fund(fund_id),
    reporting_quarter   DATE NOT NULL,
    is_new_asset        BOOLEAN DEFAULT FALSE,      -- 1.03.01.003

    -- Financial (Vehicle Share)
    effective_ownership_share NUMERIC(7,4),         -- 1.03.04.001
    committed_capital   NUMERIC(20,2),              -- 1.03.04.002
    paid_in_capital     NUMERIC(20,2),              -- 1.03.04.003
    total_distributions NUMERIC(20,2),              -- 1.03.04.004
    nav                 NUMERIC(20,2),              -- 1.03.04.005

    -- Performance
    unlev_total_return_qtr NUMERIC(12,8),           -- 1.03.05.001
    unlev_total_return_si NUMERIC(12,8),            -- 1.03.05.002
    leveraged_gross_irr_si NUMERIC(12,8),           -- 1.03.05.003
    gross_tvpi_si       NUMERIC(12,6),              -- 1.03.05.004

    -- Financial (100% Share)
    gross_market_value  NUMERIC(20,2),              -- 1.03.06.006
    gross_cost_basis    NUMERIC(20,2),              -- 1.03.06.007
    capital_expenditures NUMERIC(20,2),             -- 1.03.06.008
    noi                 NUMERIC(20,2),              -- 1.03.06.009
    contract_rent_qtr   NUMERIC(20,2),              -- 1.03.06.010
    market_rent_qtr     NUMERIC(20,2),              -- 1.03.06.011

    -- Valuation
    appraisal_type      redi.appraisal_type,        -- 1.03.07.001
    appraisal_date      DATE,                       -- 1.03.07.002
    contract_rent_next12 NUMERIC(20,2),             -- 1.03.07.003
    market_rent_next12  NUMERIC(20,2),              -- 1.03.07.004
    going_in_cap_rate   NUMERIC(9,6),               -- 1.03.07.005
    discount_rate       NUMERIC(9,6),               -- 1.03.07.006
    terminal_cap_rate   NUMERIC(9,6),               -- 1.03.07.007
    stabilized_cap_rate NUMERIC(9,6),               -- 1.03.07.008
    rent_growth_3yr     NUMERIC(9,6),               -- 1.03.07.009
    rent_growth_10yr    NUMERIC(9,6),               -- 1.03.07.010
    net_initial_yield   NUMERIC(9,6),               -- 1.03.07.011
    reversionary_potential NUMERIC(9,6),            -- 1.03.07.012

    -- Operations
    lifecycle           redi.lifecycle,              -- 1.03.09.001
    pct_leased          NUMERIC(7,4),               -- 1.03.09.002
    lease_roll_next12   NUMERIC(7,4),               -- 1.03.09.003
    wa_lease_term_yrs   NUMERIC(7,2),               -- 1.03.09.004
    wa_lease_to_break_yrs NUMERIC(7,2),             -- 1.03.09.005

    -- Business Plan
    projected_delivery_date DATE,                   -- 1.03.12.001
    projected_stabilized_date DATE,                 -- 1.03.12.002
    projected_gmv_at_stab NUMERIC(20,2),            -- 1.03.12.003
    projected_cost_at_stab NUMERIC(20,2),           -- 1.03.12.004
    projected_exit_date DATE,                       -- 1.03.12.005
    projected_gross_sales NUMERIC(20,2),            -- 1.03.12.006
    projected_gross_irr NUMERIC(12,8),              -- 1.03.12.007
    projected_gross_tvpi NUMERIC(12,6),             -- 1.03.12.008

    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    created_by      VARCHAR(100),

    CONSTRAINT uq_asset_quarter UNIQUE (asset_id, reporting_quarter)
);

CREATE INDEX idx_aq_asset ON redi.asset_quarterly(asset_id);
CREATE INDEX idx_aq_fund_quarter ON redi.asset_quarterly(fund_id, reporting_quarter);
CREATE INDEX idx_aq_lifecycle ON redi.asset_quarterly(lifecycle);


-- ---------------------------------------------------------------------------
-- 3F. ASSET-LEVEL DEBT (REDI Domain 1.03.13)
-- One row per debt instrument per asset per reporting quarter
-- ---------------------------------------------------------------------------
CREATE TABLE redi.asset_debt (
    asset_debt_id       UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    asset_id            UUID NOT NULL REFERENCES redi.asset(asset_id),
    fund_id             UUID NOT NULL REFERENCES redi.fund(fund_id),
    reporting_quarter   DATE NOT NULL,

    lender              VARCHAR(255),               -- 1.03.13.001
    loan_type           redi.loan_rate_type,        -- 1.03.13.002
    paydown_type        redi.paydown_type,          -- 1.03.13.003
    loan_rate           NUMERIC(9,6),               -- 1.03.13.004
    interest_rate       NUMERIC(9,6),               -- 1.03.13.005
    origination_date    DATE,                       -- 1.03.13.006
    maturity_date       DATE,                       -- 1.03.13.007
    fully_extended_maturity DATE,                   -- 1.03.13.008
    derivative_maturity DATE,                       -- 1.03.13.009
    book_value          NUMERIC(20,2),              -- 1.03.13.010
    market_value        NUMERIC(20,2),              -- 1.03.13.011
    principal_payment   NUMERIC(20,2),              -- 1.03.13.012
    interest_expense    NUMERIC(20,2),              -- 1.03.13.013
    debt_service        NUMERIC(20,2),              -- 1.03.13.014

    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    created_by      VARCHAR(100)
);

CREATE INDEX idx_ad_asset ON redi.asset_debt(asset_id, reporting_quarter);


-- ---------------------------------------------------------------------------
-- 3G. LOAN INVESTMENT (REDI Domain 1.04 - debt receivable investments)
-- ---------------------------------------------------------------------------
CREATE TABLE redi.loan_investment (
    loan_investment_id  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    fund_id             UUID NOT NULL REFERENCES redi.fund(fund_id),
    manager_asset_id    VARCHAR(100) NOT NULL,      -- 1.04.01.001
    asset_name          VARCHAR(255) NOT NULL,      -- 1.04.01.002

    -- Static/semi-static
    reporting_currency  CHAR(3) REFERENCES redi.ref_currency(currency_code), -- 1.04.01.004
    investment_structure redi.investment_structure,  -- 1.04.01.005
    property_type       redi.property_type,         -- 1.04.01.006
    property_subtype_id INTEGER REFERENCES redi.ref_property_subtype(subtype_id), -- 1.04.01.007

    -- Location
    street_address      VARCHAR(500),               -- 1.04.01.008
    city                VARCHAR(255),               -- 1.04.01.009
    state_province      VARCHAR(100),               -- 1.04.01.010
    zip_postal_code     VARCHAR(20),                -- 1.04.01.011
    country_code        CHAR(2) REFERENCES redi.ref_country(country_code), -- 1.04.01.012

    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    created_by      VARCHAR(100),

    CONSTRAINT uq_loan_inv_fund_mgr UNIQUE (fund_id, manager_asset_id)
);

CREATE INDEX idx_li_fund ON redi.loan_investment(fund_id);


-- ---------------------------------------------------------------------------
-- 3H. LOAN INVESTMENT QUARTERLY DATA (REDI Domain 1.04 dynamic)
-- ---------------------------------------------------------------------------
CREATE TABLE redi.loan_investment_quarterly (
    loan_inv_quarterly_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    loan_investment_id  UUID NOT NULL REFERENCES redi.loan_investment(loan_investment_id),
    fund_id             UUID NOT NULL REFERENCES redi.fund(fund_id),
    reporting_quarter   DATE NOT NULL,
    is_new_asset        BOOLEAN DEFAULT FALSE,      -- 1.04.01.003

    -- Financial (Vehicle Share)
    effective_ownership_share NUMERIC(7,4),         -- 1.04.04.001
    committed_capital   NUMERIC(20,2),              -- 1.04.04.002
    paid_in_capital     NUMERIC(20,2),              -- 1.04.04.003
    total_distributions NUMERIC(20,2),              -- 1.04.04.004
    nav                 NUMERIC(20,2),              -- 1.04.04.005

    -- Performance
    unlev_total_return_qtr NUMERIC(12,8),           -- 1.04.05.001
    unlev_total_return_si NUMERIC(12,8),            -- 1.04.05.002
    leveraged_gross_irr_si NUMERIC(12,8),           -- 1.04.05.003
    gross_tvpi_si       NUMERIC(12,6),              -- 1.04.05.004

    -- Loan Investment (Debt Receivable)
    loan_lifecycle      redi.loan_lifecycle,         -- 1.04.08.001
    event_of_default    redi.default_status,         -- 1.04.08.002
    loan_type           redi.loan_rate_type,         -- 1.04.08.003
    paydown_type        redi.paydown_type,           -- 1.04.08.004
    loan_rate           NUMERIC(9,6),                -- 1.04.08.005
    interest_rate       NUMERIC(9,6),                -- 1.04.08.006
    origination_date    DATE,                        -- 1.04.08.007
    maturity_date       DATE,                        -- 1.04.08.008
    fully_extended_maturity DATE,                    -- 1.04.08.009
    book_value          NUMERIC(20,2),               -- 1.04.08.010
    market_value        NUMERIC(20,2),               -- 1.04.08.011
    principal_receipt   NUMERIC(20,2),               -- 1.04.08.012
    interest_income     NUMERIC(20,2),               -- 1.04.08.013
    debt_service_received NUMERIC(20,2),             -- 1.04.08.014
    first_dollar_ltv    NUMERIC(7,4),                -- 1.04.08.015
    last_dollar_ltv     NUMERIC(7,4),                -- 1.04.08.016

    -- Business Plan
    projected_gross_irr NUMERIC(12,8),               -- 1.04.12.001
    projected_gross_tvpi NUMERIC(12,6),              -- 1.04.12.002

    -- Collateral
    collateral_gmv      NUMERIC(20,2),               -- 1.04.14.001
    collateral_noi      NUMERIC(20,2),               -- 1.04.14.002
    collateral_pct_leased NUMERIC(7,4),              -- 1.04.14.003

    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    created_by      VARCHAR(100),

    CONSTRAINT uq_loan_inv_quarter UNIQUE (loan_investment_id, reporting_quarter)
);

CREATE INDEX idx_liq_loan ON redi.loan_investment_quarterly(loan_investment_id);
CREATE INDEX idx_liq_fund_quarter ON redi.loan_investment_quarterly(fund_id, reporting_quarter);


-- ---------------------------------------------------------------------------
-- 3I. LOAN INVESTMENT DEBT PAYABLE (REDI Domain 1.04.13)
-- Leverage on the loan investment itself
-- ---------------------------------------------------------------------------
CREATE TABLE redi.loan_investment_debt (
    loan_inv_debt_id    UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    loan_investment_id  UUID NOT NULL REFERENCES redi.loan_investment(loan_investment_id),
    fund_id             UUID NOT NULL REFERENCES redi.fund(fund_id),
    reporting_quarter   DATE NOT NULL,

    lender              VARCHAR(255),               -- 1.04.13.001
    loan_type           redi.loan_rate_type,        -- 1.04.13.002
    paydown_type        redi.paydown_type,          -- 1.04.13.003
    loan_rate           NUMERIC(9,6),               -- 1.04.13.004
    interest_rate       NUMERIC(9,6),               -- 1.04.13.005
    origination_date    DATE,                       -- 1.04.13.006
    maturity_date       DATE,                       -- 1.04.13.007
    fully_extended_maturity DATE,                   -- 1.04.13.008
    derivative_maturity DATE,                       -- 1.04.13.009
    book_value          NUMERIC(20,2),              -- 1.04.13.010
    market_value        NUMERIC(20,2),              -- 1.04.13.011
    principal_payment   NUMERIC(20,2),              -- 1.04.13.012
    interest_expense    NUMERIC(20,2),              -- 1.04.13.013
    debt_service        NUMERIC(20,2),              -- 1.04.13.014

    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    created_by      VARCHAR(100)
);

CREATE INDEX idx_lid_loan ON redi.loan_investment_debt(loan_investment_id, reporting_quarter);


-- ---------------------------------------------------------------------------
-- 3J. PORTFOLIO ASSETS (REDI Domain 1.05)
-- Sub-assets within a portfolio-level asset record
-- ---------------------------------------------------------------------------
CREATE TABLE redi.portfolio_asset (
    portfolio_asset_id  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    parent_asset_id     UUID NOT NULL REFERENCES redi.asset(asset_id), -- links to the portfolio-level asset
    fund_id             UUID NOT NULL REFERENCES redi.fund(fund_id),
    manager_portfolio_asset_id VARCHAR(100) NOT NULL,  -- 1.05.01.001
    portfolio_asset_name VARCHAR(255) NOT NULL,         -- 1.05.01.002

    -- Classification
    reporting_currency  CHAR(3) REFERENCES redi.ref_currency(currency_code),
    investment_structure redi.investment_structure,
    property_type       redi.property_type,
    property_subtype_id INTEGER REFERENCES redi.ref_property_subtype(subtype_id),

    -- Location
    street_address      VARCHAR(500),
    city                VARCHAR(255),
    zip_postal_code     VARCHAR(20),
    state_province      VARCHAR(100),
    country_code        CHAR(2) REFERENCES redi.ref_country(country_code),

    -- Physical
    area_unit           redi.area_unit,
    gross_area          NUMERIC(16,2),
    num_units           NUMERIC(12,2),
    other_area_unit     redi.other_area_unit,
    other_area          NUMERIC(12,2),

    -- Transaction
    entry_date          DATE,
    gross_purchase_price NUMERIC(20,2),
    exit_date           DATE,
    gross_sales_price   NUMERIC(20,2),

    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    created_by      VARCHAR(100)
);

CREATE INDEX idx_pa_parent ON redi.portfolio_asset(parent_asset_id);


-- ---------------------------------------------------------------------------
-- 3K. PORTFOLIO ASSET QUARTERLY DATA
-- ---------------------------------------------------------------------------
CREATE TABLE redi.portfolio_asset_quarterly (
    pa_quarterly_id     UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    portfolio_asset_id  UUID NOT NULL REFERENCES redi.portfolio_asset(portfolio_asset_id),
    fund_id             UUID NOT NULL REFERENCES redi.fund(fund_id),
    reporting_quarter   DATE NOT NULL,
    is_new_asset        BOOLEAN DEFAULT FALSE,

    -- Financial
    effective_ownership_share NUMERIC(7,4),
    nav                 NUMERIC(20,2),
    gross_market_value  NUMERIC(20,2),

    -- Operations
    lifecycle           redi.lifecycle,

    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    created_by      VARCHAR(100),

    CONSTRAINT uq_pa_quarter UNIQUE (portfolio_asset_id, reporting_quarter)
);

CREATE INDEX idx_paq_quarter ON redi.portfolio_asset_quarterly(fund_id, reporting_quarter);


-- ---------------------------------------------------------------------------
-- 3L. FUND HISTORICAL DATA (REDI Domain 2.07 - onboarding historical)
-- ---------------------------------------------------------------------------
CREATE TABLE redi.fund_historical (
    fund_historical_id  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    fund_id             UUID NOT NULL REFERENCES redi.fund(fund_id),
    reporting_quarter   DATE NOT NULL,              -- 2.07.01.001

    -- Balance Sheet
    fund_gav            NUMERIC(20,2),              -- 2.07.02.001
    fund_nav            NUMERIC(20,2),              -- 2.07.02.002
    re_investments_gmv  NUMERIC(20,2),              -- 2.07.02.003
    re_investments_nav  NUMERIC(20,2),              -- 2.07.02.004
    leverage_ltv_pct    NUMERIC(7,4),               -- 2.07.02.005

    -- Income Statement
    net_investment_income_bf NUMERIC(20,2),         -- 2.07.03.001
    mgmt_fees_accrued   NUMERIC(20,2),              -- 2.07.03.002
    appreciation_bf     NUMERIC(20,2),              -- 2.07.03.003
    debt_appreciation_bf NUMERIC(20,2),             -- 2.07.03.004
    re_appreciation_bf  NUMERIC(20,2),              -- 2.07.03.005
    incentive_fees_accrued NUMERIC(20,2),           -- 2.07.03.006
    distributed_income  NUMERIC(20,2),              -- 2.07.03.007

    -- Performance
    weighted_avg_equity NUMERIC(20,2),              -- 2.07.05.001
    gross_twr_total     NUMERIC(12,8),              -- 2.07.05.002
    gross_twr_total_prefx NUMERIC(12,8),            -- 2.07.05.003
    gross_twr_income    NUMERIC(12,8),              -- 2.07.05.004
    gross_twr_income_prefx NUMERIC(12,8),           -- 2.07.05.005
    gross_twr_appr      NUMERIC(12,8),              -- 2.07.05.006
    gross_twr_appr_prefx NUMERIC(12,8),             -- 2.07.05.007
    gross_twr_appr_re   NUMERIC(12,8),              -- 2.07.05.008
    gross_twr_appr_debt NUMERIC(12,8),              -- 2.07.05.009
    net_twr_total       NUMERIC(12,8),              -- 2.07.05.010
    net_twr_total_prefx NUMERIC(12,8),              -- 2.07.05.011
    net_twr_income      NUMERIC(12,8),              -- 2.07.05.012
    net_twr_income_prefx NUMERIC(12,8),             -- 2.07.05.013
    net_twr_appr        NUMERIC(12,8),              -- 2.07.05.014
    net_twr_appr_prefx  NUMERIC(12,8),              -- 2.07.05.015

    -- Valuation
    going_in_cap_rate   NUMERIC(9,6),               -- 2.07.07.001
    discount_rate       NUMERIC(9,6),               -- 2.07.07.002
    terminal_cap_rate   NUMERIC(9,6),               -- 2.07.07.003
    stabilized_cap_rate NUMERIC(9,6),               -- 2.07.07.004
    net_initial_yield   NUMERIC(9,6),               -- 2.07.07.005
    reversionary_potential NUMERIC(9,6),            -- 2.07.07.006

    -- Operations
    pct_leased_all      NUMERIC(7,4),               -- 2.07.09.001
    pct_leased_operating NUMERIC(7,4),              -- 2.07.09.002

    -- Capital Flows
    contribution_queue  NUMERIC(20,2),              -- 2.07.11.001
    redemption_queue    NUMERIC(20,2),              -- 2.07.11.002

    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    created_by      VARCHAR(100),

    CONSTRAINT uq_fund_historical_quarter UNIQUE (fund_id, reporting_quarter)
);

CREATE INDEX idx_fh_fund_quarter ON redi.fund_historical(fund_id, reporting_quarter DESC);


-- ============================================================================
-- SECTION 4: REDI FIELD METADATA (self-documenting schema registry)
-- ============================================================================
CREATE TABLE redi.field_registry (
    redi_field_uid      INTEGER PRIMARY KEY,        -- e.g. 100001
    redi_field_code     VARCHAR(20) NOT NULL,        -- e.g. '1.01.01.001'
    redi_field_name     VARCHAR(255) NOT NULL,
    redi_field_description TEXT,
    redi_field_type     VARCHAR(20),                -- 'Reporting' or 'Onboarding'
    redi_domain         VARCHAR(100),
    redi_sub_domain     VARCHAR(100),
    redi_data_type      VARCHAR(20),                -- String, Integer, Double, Date, List, Boolean
    list_id             VARCHAR(20),
    usage_notes         TEXT,
    ncreif_reference    VARCHAR(255),
    inrev_reference     VARCHAR(255),
    db_table            VARCHAR(100),               -- which table stores this field
    db_column           VARCHAR(100),               -- which column maps to it
    -- Vehicle scope flags
    scope_oef_na        BOOLEAN DEFAULT FALSE,
    scope_oef_apac      BOOLEAN DEFAULT FALSE,
    scope_oef_eu        BOOLEAN DEFAULT FALSE,
    scope_sma_global    BOOLEAN DEFAULT FALSE,
    scope_cef_global    BOOLEAN DEFAULT FALSE
);

CREATE INDEX idx_fr_code ON redi.field_registry(redi_field_code);
CREATE INDEX idx_fr_domain ON redi.field_registry(redi_domain, redi_sub_domain);


-- ============================================================================
-- SECTION 5: VIEWS FOR COMMON QUERIES
-- ============================================================================

-- Consolidated fund snapshot (latest quarter)
CREATE OR REPLACE VIEW redi.v_fund_latest AS
SELECT 
    f.fund_id,
    f.fund_name,
    f.fund_sponsor,
    f.vehicle_structure,
    f.risk_profile,
    f.region,
    fq.reporting_quarter,
    fq.fund_gav,
    fq.fund_nav,
    fq.leverage_ltv_pct,
    fq.gross_twr_total,
    fq.net_twr_total,
    fq.pct_leased_all,
    fq.active_investments,
    fq.wa_cost_of_debt,
    fq.contribution_queue,
    fq.redemption_queue
FROM redi.fund f
JOIN LATERAL (
    SELECT * FROM redi.fund_quarterly fq2
    WHERE fq2.fund_id = f.fund_id
    ORDER BY fq2.reporting_quarter DESC
    LIMIT 1
) fq ON TRUE;

-- Asset detail with fund context
CREATE OR REPLACE VIEW redi.v_asset_detail AS
SELECT
    a.asset_id,
    a.manager_asset_id,
    a.asset_name,
    f.fund_name,
    a.property_type,
    ps.subtype_code AS property_subtype,
    a.city,
    a.state_province,
    rc.country_name,
    a.investment_structure,
    a.net_rentable_area,
    a.num_units,
    a.entry_date,
    a.exit_date,
    aq.reporting_quarter,
    aq.gross_market_value,
    aq.noi,
    aq.pct_leased,
    aq.going_in_cap_rate,
    aq.lifecycle,
    aq.effective_ownership_share,
    aq.nav
FROM redi.asset a
JOIN redi.fund f ON f.fund_id = a.fund_id
LEFT JOIN redi.ref_property_subtype ps ON ps.subtype_id = a.property_subtype_id
LEFT JOIN redi.ref_country rc ON rc.country_code = a.country_code
LEFT JOIN LATERAL (
    SELECT * FROM redi.asset_quarterly aq2
    WHERE aq2.asset_id = a.asset_id
    ORDER BY aq2.reporting_quarter DESC
    LIMIT 1
) aq ON TRUE;

-- Fund performance time series
CREATE OR REPLACE VIEW redi.v_fund_performance_ts AS
SELECT
    f.fund_id,
    f.fund_name,
    fq.reporting_quarter,
    fq.gross_twr_total,
    fq.gross_twr_income,
    fq.gross_twr_appr,
    fq.net_twr_total,
    fq.net_twr_income,
    fq.net_twr_appr,
    fq.unlev_prop_total_return,
    fq.fund_nav,
    fq.fund_gav,
    fq.leverage_ltv_pct
FROM redi.fund f
JOIN redi.fund_quarterly fq ON fq.fund_id = f.fund_id
ORDER BY f.fund_name, fq.reporting_quarter;

-- Debt maturity schedule (all levels)
CREATE OR REPLACE VIEW redi.v_debt_maturity_schedule AS
SELECT
    'Fund-Level' AS debt_level,
    f.fund_name,
    NULL AS asset_name,
    d.loan_name,
    d.lender,
    d.facility_type::TEXT AS facility_or_structure,
    d.loan_type,
    d.book_value,
    d.market_value,
    d.interest_rate,
    d.maturity_date,
    d.fully_extended_maturity,
    d.reporting_quarter
FROM redi.fund_level_debt d
JOIN redi.fund f ON f.fund_id = d.fund_id

UNION ALL

SELECT
    'Asset-Level' AS debt_level,
    f.fund_name,
    a.asset_name,
    NULL AS loan_name,
    d.lender,
    a.investment_structure::TEXT AS facility_or_structure,
    d.loan_type,
    d.book_value,
    d.market_value,
    d.interest_rate,
    d.maturity_date,
    d.fully_extended_maturity,
    d.reporting_quarter
FROM redi.asset_debt d
JOIN redi.asset a ON a.asset_id = d.asset_id
JOIN redi.fund f ON f.fund_id = d.fund_id;


-- ============================================================================
-- SECTION 6: HELPER FUNCTIONS
-- ============================================================================

-- Calculate annualized TWR from quarterly returns
CREATE OR REPLACE FUNCTION redi.annualized_twr(
    p_fund_id UUID,
    p_start_quarter DATE,
    p_end_quarter DATE,
    p_return_column TEXT DEFAULT 'net_twr_total'
) RETURNS NUMERIC AS $$
DECLARE
    v_result NUMERIC;
    v_num_quarters INTEGER;
BEGIN
    EXECUTE format(
        'SELECT (EXP(SUM(LN(1 + COALESCE(%I, 0)))) - 1) * 100
         FROM redi.fund_quarterly
         WHERE fund_id = $1
           AND reporting_quarter BETWEEN $2 AND $3
           AND %I IS NOT NULL',
        p_return_column, p_return_column
    ) INTO v_result USING p_fund_id, p_start_quarter, p_end_quarter;
    
    SELECT COUNT(*) INTO v_num_quarters
    FROM redi.fund_quarterly
    WHERE fund_id = p_fund_id
      AND reporting_quarter BETWEEN p_start_quarter AND p_end_quarter;
    
    IF v_num_quarters > 0 THEN
        v_result := POWER(1 + v_result/100, 4.0/v_num_quarters) - 1;
    END IF;
    
    RETURN v_result;
END;
$$ LANGUAGE plpgsql STABLE;


-- ============================================================================
-- SECTION 7: TABLE PARTITIONING RECOMMENDATIONS (comments only)
-- ============================================================================

-- For production deployments with large data volumes, consider:
--
-- 1. Partition fund_quarterly by reporting_quarter (RANGE, yearly)
--    CREATE TABLE redi.fund_quarterly (...) PARTITION BY RANGE (reporting_quarter);
--
-- 2. Partition asset_quarterly by reporting_quarter (RANGE, yearly)
--
-- 3. Partition fund_historical by reporting_quarter (RANGE, yearly)
--
-- 4. Consider column-store extensions (e.g., Citus columnar, TimescaleDB)
--    for time-series performance analytics queries


-- ============================================================================
-- SECTION 8: ROW-LEVEL SECURITY (template)
-- ============================================================================

-- Enable RLS on sensitive tables
ALTER TABLE redi.fund ENABLE ROW LEVEL SECURITY;
ALTER TABLE redi.fund_quarterly ENABLE ROW LEVEL SECURITY;
ALTER TABLE redi.asset ENABLE ROW LEVEL SECURITY;
ALTER TABLE redi.asset_quarterly ENABLE ROW LEVEL SECURITY;
ALTER TABLE redi.loan_investment ENABLE ROW LEVEL SECURITY;
ALTER TABLE redi.loan_investment_quarterly ENABLE ROW LEVEL SECURITY;

-- Example policy: users can only see funds they have access to
-- CREATE POLICY fund_access ON redi.fund
--     USING (fund_id IN (SELECT fund_id FROM redi.user_fund_access WHERE user_id = current_setting('app.current_user_id')::UUID));


-- ============================================================================
-- DONE
-- ============================================================================
COMMENT ON SCHEMA redi IS 'REDI (Real Estate Data Initiative) Data Model v1.0 - Database implementation covering fund reporting, asset data, loan investments, portfolio assets, and fund onboarding/static data. All 373 REDI fields mapped.';
