#!/usr/bin/env python3
"""Generate a visual ER diagram of the REDI database schema."""

import graphviz

dot = graphviz.Digraph(
    "REDI Database Schema",
    format="png",
    engine="dot",
    graph_attr={
        "rankdir": "TB",
        "bgcolor": "#f8f6f1",
        "fontname": "Helvetica",
        "label": "REDI Database Schema v1.0\nReal Estate Data Initiative — 16 tables · 4 views · 27 enums",
        "labelloc": "t",
        "fontsize": "24",
        "fontcolor": "#1f2933",
        "pad": "0.5",
        "nodesep": "0.6",
        "ranksep": "0.9",
        "splines": "true",
        "dpi": "150",
    },
    node_attr={
        "fontname": "Helvetica",
        "fontsize": "10",
        "shape": "plain",
    },
    edge_attr={
        "fontname": "Helvetica",
        "fontsize": "8",
        "color": "#9a3412",
        "arrowsize": "0.7",
    },
)


def table_html(name, pk, columns, header_bg="#9a3412", col_count=None):
    count_label = f"  ({col_count} cols)" if col_count else ""
    rows = ""
    for col_name, col_type, is_fk in columns:
        prefix = '<FONT COLOR="#9a3412">FK </FONT>' if is_fk else "    "
        rows += (
            f'<TR><TD ALIGN="LEFT" BGCOLOR="white">'
            f'{prefix}{col_name}'
            f'</TD><TD ALIGN="LEFT" BGCOLOR="white">'
            f'<FONT COLOR="#94a3b8"><I>{col_type}</I></FONT></TD></TR>'
        )
    return (
        f'<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="4">'
        f'<TR><TD COLSPAN="2" BGCOLOR="{header_bg}">'
        f'<FONT COLOR="white"><B>{name}</B>{count_label}</FONT></TD></TR>'
        f'<TR><TD ALIGN="LEFT" BGCOLOR="#fff8f1">'
        f'<FONT COLOR="{header_bg}"><B>PK</B></FONT> <B>{pk}</B>'
        f'</TD><TD ALIGN="LEFT" BGCOLOR="#fff8f1">'
        f'<FONT COLOR="#94a3b8"><I>UUID</I></FONT></TD></TR>'
        f'{rows}</TABLE>>'
    )


def ref_table_html(name, pk, columns, pk_type="CHAR", col_count=None):
    count_label = f"  ({col_count} cols)" if col_count else ""
    rows = ""
    for col_name, col_type in columns:
        rows += (
            f'<TR><TD ALIGN="LEFT" BGCOLOR="white">'
            f'    {col_name}'
            f'</TD><TD ALIGN="LEFT" BGCOLOR="white">'
            f'<FONT COLOR="#94a3b8"><I>{col_type}</I></FONT></TD></TR>'
        )
    return (
        f'<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="4">'
        f'<TR><TD COLSPAN="2" BGCOLOR="#4a6741">'
        f'<FONT COLOR="white"><B>{name}</B>{count_label}</FONT></TD></TR>'
        f'<TR><TD ALIGN="LEFT" BGCOLOR="#f0fdf4">'
        f'<FONT COLOR="#4a6741"><B>PK</B></FONT> <B>{pk}</B>'
        f'</TD><TD ALIGN="LEFT" BGCOLOR="#f0fdf4">'
        f'<FONT COLOR="#94a3b8"><I>{pk_type}</I></FONT></TD></TR>'
        f'{rows}</TABLE>>'
    )


def view_html(name, description, col_count=None):
    count_label = f" ({col_count} cols)" if col_count else ""
    return (
        f'<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="6">'
        f'<TR><TD BGCOLOR="#334155">'
        f'<FONT COLOR="white"><B>{name}</B>{count_label}</FONT></TD></TR>'
        f'<TR><TD BGCOLOR="white"><FONT COLOR="#6b7280"><I>{description}</I></FONT></TD></TR>'
        f'</TABLE>>'
    )


# ========== REFERENCE TABLES ==========
with dot.subgraph(name="cluster_ref") as ref:
    ref.attr(label="Reference Tables", style="dashed", color="#4a6741", fontcolor="#4a6741", fontsize="14")

    ref.node("ref_currency", ref_table_html("ref_currency", "currency_code", [
        ("currency_name", "VARCHAR(100)"),
        ("numeric_code", "CHAR(3)"),
        ("is_active", "BOOLEAN"),
    ], pk_type="CHAR(3)", col_count=4))

    ref.node("ref_country", ref_table_html("ref_country", "country_code", [
        ("country_name", "VARCHAR(100)"),
        ("alpha_3", "CHAR(3)"),
        ("numeric_code", "CHAR(3)"),
        ("is_active", "BOOLEAN"),
    ], pk_type="CHAR(2)", col_count=5))

    ref.node("ref_property_subtype", ref_table_html("ref_property_subtype", "subtype_id", [
        ("parent_type", "property_type ENUM"),
        ("subtype_code", "VARCHAR(80)"),
        ("description", "TEXT"),
        ("is_active", "BOOLEAN"),
    ], pk_type="SERIAL", col_count=5))


# ========== FUND (center) ==========
dot.node("fund", table_html("fund", "fund_id", [
    ("fund_name", "VARCHAR(255)", False),
    ("fund_sponsor", "VARCHAR(255)", False),
    ("reporting_currency", "CHAR(3)", True),
    ("vehicle_structure", "ENUM", False),
    ("investment_type", "ENUM", False),
    ("risk_profile", "ENUM", False),
    ("region", "ENUM", False),
    ("valuation / accounting", "ENUMs", False),
    ("leverage limits (4)", "mixed", False),
    ("key dates (6)", "DATE", False),
    ("targets (8)", "VARCHAR", False),
    ("terms (13)", "mixed", False),
    ("ESG (4)", "mixed", False),
], col_count=59, header_bg="#7c2d12"))


# ========== FUND CHILDREN ==========
with dot.subgraph(name="cluster_fund_rpt") as fc:
    fc.attr(label="Fund Reporting", style="dashed", color="#9a3412", fontcolor="#9a3412", fontsize="14")

    fc.node("fund_quarterly", table_html("fund_quarterly", "fund_quarterly_id", [
        ("fund_id", "UUID", True),
        ("reporting_quarter", "DATE", False),
        ("reporting_currency", "CHAR(3)", True),
        ("informational (9)", "mixed", False),
        ("balance sheet (17)", "NUMERIC", False),
        ("income statement (12)", "NUMERIC", False),
        ("performance (25)", "NUMERIC", False),
        ("operations (2)", "NUMERIC", False),
        ("financing (2)", "NUMERIC", False),
        ("capital flows (13)", "mixed", False),
        ("business plan (4)", "NUMERIC", False),
    ], col_count=91))

    fc.node("fund_level_debt", table_html("fund_level_debt", "fund_debt_id", [
        ("fund_id", "UUID", True),
        ("reporting_quarter", "DATE", False),
        ("loan_name / lender", "VARCHAR", False),
        ("facility_type", "ENUM", False),
        ("loan_type / paydown", "ENUM", False),
        ("rates / dates (6)", "NUMERIC/DATE", False),
        ("book / market value", "NUMERIC", False),
        ("principal / interest", "NUMERIC", False),
    ], col_count=24))

    fc.node("fund_historical", table_html("fund_historical", "fund_historical_id", [
        ("fund_id", "UUID", True),
        ("reporting_quarter", "DATE", False),
        ("balance sheet (5)", "NUMERIC", False),
        ("income statement (7)", "NUMERIC", False),
        ("performance (15)", "NUMERIC", False),
        ("valuation (6)", "NUMERIC", False),
        ("operations / capital (4)", "NUMERIC", False),
    ], col_count=43))


# ========== ASSET CLUSTER ==========
with dot.subgraph(name="cluster_asset") as ac:
    ac.attr(label="Asset Management", style="dashed", color="#1e40af", fontcolor="#1e40af", fontsize="14")

    ac.node("asset", table_html("asset", "asset_id", [
        ("fund_id", "UUID", True),
        ("manager_asset_id", "VARCHAR(100)", False),
        ("asset_name", "VARCHAR(255)", False),
        ("reporting_currency", "CHAR(3)", True),
        ("ownership_type", "ENUM", False),
        ("investment_structure", "ENUM", False),
        ("property_type", "ENUM", False),
        ("property_subtype_id", "INTEGER", True),
        ("country_code", "CHAR(2)", True),
        ("location (5)", "VARCHAR", False),
        ("physical (10)", "mixed", False),
        ("transaction (8)", "mixed", False),
    ], col_count=40, header_bg="#1e40af"))

    ac.node("asset_quarterly", table_html("asset_quarterly", "asset_quarterly_id", [
        ("asset_id / fund_id", "UUID", True),
        ("reporting_quarter", "DATE", False),
        ("financial vehicle (5)", "NUMERIC", False),
        ("performance (4)", "NUMERIC", False),
        ("financial 100% (6)", "NUMERIC", False),
        ("valuation (12)", "NUMERIC", False),
        ("operations (5)", "mixed", False),
        ("business plan (8)", "mixed", False),
    ], col_count=48, header_bg="#1e40af"))

    ac.node("asset_debt", table_html("asset_debt", "asset_debt_id", [
        ("asset_id / fund_id", "UUID", True),
        ("reporting_quarter", "DATE", False),
        ("lender", "VARCHAR", False),
        ("loan_type / paydown", "ENUM", False),
        ("rates / dates (6)", "NUMERIC/DATE", False),
        ("book / market value", "NUMERIC", False),
    ], col_count=21, header_bg="#1e40af"))


# ========== PORTFOLIO ASSET CLUSTER ==========
with dot.subgraph(name="cluster_portfolio") as pc:
    pc.attr(label="Portfolio Assets", style="dashed", color="#7e22ce", fontcolor="#7e22ce", fontsize="14")

    pc.node("portfolio_asset", table_html("portfolio_asset", "portfolio_asset_id", [
        ("parent_asset_id", "UUID", True),
        ("fund_id", "UUID", True),
        ("manager_pa_id / name", "VARCHAR", False),
        ("classification (4)", "mixed", False),
        ("location (5)", "VARCHAR", False),
        ("physical (5)", "mixed", False),
        ("transaction (4)", "mixed", False),
    ], col_count=26, header_bg="#7e22ce"))

    pc.node("portfolio_asset_quarterly", table_html("portfolio_asset_quarterly", "pa_quarterly_id", [
        ("portfolio_asset_id", "UUID", True),
        ("fund_id", "UUID", True),
        ("reporting_quarter", "DATE", False),
        ("nav / GMV", "NUMERIC", False),
        ("lifecycle", "ENUM", False),
    ], col_count=12, header_bg="#7e22ce"))


# ========== LOAN INVESTMENT CLUSTER ==========
with dot.subgraph(name="cluster_loan") as lc:
    lc.attr(label="Loan Investments (Debt Receivable)", style="dashed", color="#b45309", fontcolor="#b45309", fontsize="14")

    lc.node("loan_investment", table_html("loan_investment", "loan_investment_id", [
        ("fund_id", "UUID", True),
        ("manager_asset_id", "VARCHAR(100)", False),
        ("asset_name", "VARCHAR(255)", False),
        ("reporting_currency", "CHAR(3)", True),
        ("investment_structure", "ENUM", False),
        ("property_type", "ENUM", False),
        ("property_subtype_id", "INTEGER", True),
        ("country_code", "CHAR(2)", True),
        ("location (4)", "VARCHAR", False),
    ], col_count=16, header_bg="#b45309"))

    lc.node("loan_investment_quarterly", table_html("loan_investment_quarterly", "loan_inv_quarterly_id", [
        ("loan_investment_id", "UUID", True),
        ("fund_id", "UUID", True),
        ("reporting_quarter", "DATE", False),
        ("financial (5)", "NUMERIC", False),
        ("performance (4)", "NUMERIC", False),
        ("loan details (16)", "mixed", False),
        ("business plan (2)", "NUMERIC", False),
        ("collateral (3)", "NUMERIC", False),
    ], col_count=38, header_bg="#b45309"))

    lc.node("loan_investment_debt", table_html("loan_investment_debt", "loan_inv_debt_id", [
        ("loan_investment_id", "UUID", True),
        ("fund_id", "UUID", True),
        ("reporting_quarter", "DATE", False),
        ("lender", "VARCHAR", False),
        ("loan_type / paydown", "ENUM", False),
        ("rates / dates (6)", "NUMERIC/DATE", False),
        ("book / market value", "NUMERIC", False),
    ], col_count=21, header_bg="#b45309"))


# ========== METADATA ==========
with dot.subgraph(name="cluster_meta") as mc:
    mc.attr(label="Metadata", style="dashed", color="#64748b", fontcolor="#64748b", fontsize="14")

    mc.node("field_registry", table_html("field_registry", "redi_field_uid", [
        ("redi_field_code", "VARCHAR(20)", False),
        ("redi_field_name", "VARCHAR(255)", False),
        ("domain / sub_domain", "VARCHAR", False),
        ("data_type / field_type", "VARCHAR", False),
        ("db_table / db_column", "VARCHAR", False),
        ("scope flags (5)", "BOOLEAN", False),
    ], col_count=19, header_bg="#64748b"))


# ========== VIEWS ==========
with dot.subgraph(name="cluster_views") as vc:
    vc.attr(label="Database Views (read-only)", style="dashed", color="#334155", fontcolor="#334155", fontsize="14")
    vc.node("v_fund_latest", view_html("v_fund_latest", "Fund + latest quarter snapshot", 17))
    vc.node("v_asset_detail", view_html("v_asset_detail", "Asset + fund context + latest quarter", 22))
    vc.node("v_fund_performance_ts", view_html("v_fund_performance_ts", "Fund performance time series", 13))
    vc.node("v_debt_maturity_schedule", view_html("v_debt_maturity_schedule", "Fund + asset debt maturity", 13))


# ========== RELATIONSHIPS ==========

# Fund -> children (bold, primary color)
dot.edge("fund", "fund_quarterly", xlabel="1:N", style="bold")
dot.edge("fund", "fund_level_debt", xlabel="1:N", style="bold")
dot.edge("fund", "fund_historical", xlabel="1:N", style="bold")
dot.edge("fund", "asset", xlabel="1:N", style="bold")
dot.edge("fund", "loan_investment", xlabel="1:N", style="bold")

# Asset -> children
dot.edge("asset", "asset_quarterly", xlabel="1:N", color="#1e40af", style="bold")
dot.edge("asset", "asset_debt", xlabel="1:N", color="#1e40af", style="bold")
dot.edge("asset", "portfolio_asset", xlabel="1:N", color="#7e22ce", style="bold")

# Portfolio asset -> quarterly
dot.edge("portfolio_asset", "portfolio_asset_quarterly", xlabel="1:N", color="#7e22ce", style="bold")

# Loan investment -> children
dot.edge("loan_investment", "loan_investment_quarterly", xlabel="1:N", color="#b45309", style="bold")
dot.edge("loan_investment", "loan_investment_debt", xlabel="1:N", color="#b45309", style="bold")

# Reference table relationships (dashed, green)
ref_style = {"style": "dashed", "color": "#4a6741", "arrowsize": "0.5", "constraint": "false"}
dot.edge("ref_currency", "fund", **ref_style)
dot.edge("ref_currency", "asset", **ref_style)
dot.edge("ref_currency", "loan_investment", **ref_style)
dot.edge("ref_country", "asset", **ref_style)
dot.edge("ref_country", "loan_investment", **ref_style)
dot.edge("ref_property_subtype", "asset", **ref_style)
dot.edge("ref_property_subtype", "loan_investment", **ref_style)

# View dependencies (dotted, light)
view_style = {"style": "dotted", "color": "#94a3b8", "arrowsize": "0.4", "constraint": "false"}
dot.edge("fund", "v_fund_latest", **view_style)
dot.edge("fund_quarterly", "v_fund_latest", **view_style)
dot.edge("asset", "v_asset_detail", **view_style)
dot.edge("asset_quarterly", "v_asset_detail", **view_style)
dot.edge("fund_quarterly", "v_fund_performance_ts", **view_style)
dot.edge("fund_level_debt", "v_debt_maturity_schedule", **view_style)
dot.edge("asset_debt", "v_debt_maturity_schedule", **view_style)


# ========== RENDER ==========
output_path = dot.render("/Users/scottdunphy/PycharmProjects/REDI/redi_schema_diagram", cleanup=True)
print(f"Diagram saved to: {output_path}")
