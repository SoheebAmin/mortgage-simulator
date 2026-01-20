# UI components for Streamlit app
from .sidebar import render_sidebar, UserInputs
from .charts import (
    build_main_comparison_chart,
    build_capital_vs_value_chart,
    build_annual_investment_chart,
    INTERACTIVE_CHART_CONFIG,
    STATIC_CHART_CONFIG
)
from .components import (
    render_header,
    render_winner_cards,
    render_key_insights,
    render_capital_breakdown_table,
    render_historical_mapping_table
)
