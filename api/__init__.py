from flask import Blueprint

from api.meta import bp as meta_bp
from api.dashboard import bp as dashboard_bp
from api.reference import bp as reference_bp
from api.funds import bp as funds_bp
from api.fund_quarterly import bp as fund_quarterly_bp
from api.fund_level_debt import bp as fund_level_debt_bp
from api.fund_historical import bp as fund_historical_bp
from api.assets import bp as assets_bp
from api.asset_quarterly import bp as asset_quarterly_bp
from api.asset_debt import bp as asset_debt_bp
from api.loan_investments import bp as loan_investments_bp
from api.loan_investment_quarterly import bp as loan_investment_quarterly_bp
from api.loan_investment_debt import bp as loan_investment_debt_bp
from api.portfolio_assets import bp as portfolio_assets_bp
from api.portfolio_asset_quarterly import bp as portfolio_asset_quarterly_bp
from api.field_registry import bp as field_registry_bp
from api.views import bp as views_bp
from api.export import bp as export_bp
from api.import_data import bp as import_bp

all_blueprints = [
    meta_bp,
    dashboard_bp,
    reference_bp,
    funds_bp,
    fund_quarterly_bp,
    fund_level_debt_bp,
    fund_historical_bp,
    assets_bp,
    asset_quarterly_bp,
    asset_debt_bp,
    loan_investments_bp,
    loan_investment_quarterly_bp,
    loan_investment_debt_bp,
    portfolio_assets_bp,
    portfolio_asset_quarterly_bp,
    field_registry_bp,
    views_bp,
    export_bp,
    import_bp,
]
