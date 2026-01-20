"""
APP.PY - Main entry point for the Mortgage Calculator Streamlit app

=============================================================================
AI ASSISTANT GUIDE - THIS FILE OVERVIEW:
=============================================================================
This is the main orchestration file. It:
1. Sets up the Streamlit page config
2. Renders the sidebar (ui_sidebar.py)
3. Runs the simulation (simulation.py)
4. Composes the main page layout using charts and components

WHEN TO MODIFY THIS FILE:
- Changing the overall page layout or section order
- Adding new major sections to the app
- Modifying which components appear where

FOR OTHER CHANGES, LOOK IN:
- config.py: Constants, rates, defaults, colors
- simulation.py: Core calculation logic
- ui_sidebar.py: Sidebar controls
- ui_charts.py: Chart appearance and data
- ui_components.py: Cards, insights, tables
=============================================================================

FILE STRUCTURE SUMMARY:
├── config.py          - All constants and configuration
├── simulation.py      - Core simulation engine
├── ui_sidebar.py      - Sidebar controls (returns UserInputs)
├── ui_charts.py       - Plotly chart builders
├── ui_components.py   - UI components (cards, insights, tables)
└── app.py             - THIS FILE (main entry point)
=============================================================================
"""

import streamlit as st

# Page config must be first Streamlit command
st.set_page_config(
    page_title="Mortgage vs Investment Calculator",
    page_icon="🏠",
    layout="wide"
)

# Now import everything else
from simulation import run_simulation, run_monte_carlo
from ui_sidebar import render_sidebar
from ui_charts import (
    build_main_comparison_chart,
    build_capital_vs_value_chart,
    build_annual_investment_chart,
    INTERACTIVE_CHART_CONFIG,
    STATIC_CHART_CONFIG
)
from ui_components import (
    render_header,
    render_winner_cards,
    render_key_insights,
    render_capital_breakdown_table,
    render_historical_mapping_table
)


def main():
    """Main application entry point."""
    
    # ==========================================================================
    # SIDEBAR - User Inputs
    # ==========================================================================
    inputs = render_sidebar()
    
    # ==========================================================================
    # RUN SIMULATION
    # ==========================================================================
    # DEBUG: Show simulation parameters (remove after fixing)
    if inputs.market_mode != "Flat Assumption":
        st.caption(f"🔧 DEBUG: slider={inputs.market_return}%, shift={inputs.historical_scale:.4f}, mode={inputs.market_mode}")
        if inputs.shuffled_returns:
            # Show first 3 years' raw values to verify shuffle is working
            sample = [(y, inputs.shuffled_returns[y]) for y in [2026, 2027, 2028]]
            st.caption(f"Raw shuffled: {sample}")
            # Show what they become after shift
            adjusted = [(y, v + inputs.historical_scale * 100) for y, v in sample]
            st.caption(f"After shift: {[(y, f'{v:.1f}%') for y, v in adjusted]}")
    
    df_full, scenarios, final_home_value = run_simulation(
        market_mode=inputs.market_mode,
        annual_invest_return=inputs.annual_invest_return,
        historical_scale=inputs.historical_scale,
        annual_home_appreciation=inputs.annual_home_appreciation,
        initial_rent=inputs.initial_rent,
        annual_rent_increase=inputs.annual_rent_increase,
        monthly_budget_base=inputs.monthly_budget_base,
        annual_budget_increase=inputs.annual_budget_increase,
        shuffled_returns=inputs.shuffled_returns,
        post_payoff_budget=inputs.post_payoff_budget,
        annual_post_payoff_increase=inputs.annual_post_payoff_increase
    )
    
    # ==========================================================================
    # FILTER BY VIEW RANGE
    # ==========================================================================
    start_cal_year = 2025 + inputs.view_start_year  # Convert to calendar year
    end_cal_year = 2025 + inputs.view_end_year
    
    # Filter dataframe to view range
    df = df_full[(df_full["Year"] >= start_cal_year) & (df_full["Year"] <= end_cal_year)].copy()
    
    # Calculate view-specific home value (at end of view range)
    view_end_row = df_full[df_full["Year"] == end_cal_year].iloc[0] if end_cal_year <= 2055 else df_full.iloc[-1]
    view_home_value = view_end_row["Home Value"]
    
    # ==========================================================================
    # MAIN CONTENT
    # ==========================================================================
    render_header()
    
    # --------------------------------------------------------------------------
    # SECTION 1: Main Comparison Chart
    # --------------------------------------------------------------------------
    year_range_text = f"Year {inputs.view_start_year} to Year {inputs.view_end_year}" if inputs.view_start_year > 0 or inputs.view_end_year < 30 else "30 Years"
    st.markdown(f"## 📈 Comparison Over {year_range_text}")
    
    # Chart controls
    col_left, col_right = st.columns([1, 1])
    
    with col_left:
        st.markdown("##### 📊 Metric & View")
        ctrl_cols = st.columns([2, 1])
        with ctrl_cols[0]:
            metric_choice = st.radio(
                "Metric:",
                ["Net Worth", "Home Equity", "Stocks Value", "Total Cash Invested"],
                horizontal=False,
                label_visibility="collapsed",
                help="Net Worth = Stocks + Home Equity. Home Equity = Home Value - Remaining Mortgage. Stocks Value = Investment portfolio value. Total Cash Invested = All money put in (housing + investments)."
            )
            # Metric explanations
            metric_help = {
                "Net Worth": "Stocks + Home Equity (total wealth)",
                "Home Equity": "Home Value minus remaining mortgage",
                "Stocks Value": "Investment portfolio value only",
                "Total Cash Invested": "All money spent (ranked by ROI %)"
            }
            st.caption(f"ℹ️ {metric_help[metric_choice]}")
        with ctrl_cols[1]:
            view_mode = st.radio(
                "View:",
                ["Total", "Yearly"],
                horizontal=False,
                help="Total = Cumulative value over time. Yearly = Year-over-year change."
            )
    
    with col_right:
        st.markdown("##### 📈 Scenarios")
        # Tighter columns with gap spec (order matches cards: 5-Yr, 15-Yr, 30-Yr, Rent)
        sc_cols = st.columns([1, 1, 1, 1, 2], gap="small")
        show_5yr = sc_cols[0].checkbox("5-Yr", value=True)
        show_15yr = sc_cols[1].checkbox("15-Yr", value=True)
        show_30yr = sc_cols[2].checkbox("30-Yr", value=True)
        show_rent = sc_cols[3].checkbox("Rent", value=True)
        st.caption("🖱️ Scroll to zoom • Drag to pan • Double-click to reset")
    
    # Build list of scenarios to show (order: 5-Year, 15-Year, 30-Year, Rent - matches cards)
    scenarios_to_show = []
    if show_5yr:
        scenarios_to_show.append("5-Year Payoff")
    if show_15yr:
        scenarios_to_show.append("15-Year Mortgage")
    if show_30yr:
        scenarios_to_show.append("30-Year Mortgage")
    if show_rent:
        scenarios_to_show.append("Rent Only")
    
    if not scenarios_to_show:
        st.warning("Please select at least one scenario to display.")
    else:
        # Build and display main chart
        fig = build_main_comparison_chart(df, metric_choice, view_mode, scenarios_to_show)
        st.plotly_chart(fig, use_container_width=True, config=INTERACTIVE_CHART_CONFIG)
    
    # --------------------------------------------------------------------------
    # SECTION 2: Winner Cards (at end of view range, based on selected metric)
    # Only shown in Total view (Yearly doesn't make sense for rankings)
    # --------------------------------------------------------------------------
    monte_carlo_results = None
    if inputs.market_mode == "Historical Random":
        # Run Monte Carlo in background (500 simulations)
        monte_carlo_results = run_monte_carlo(
            num_simulations=500,
            annual_invest_return=inputs.annual_invest_return,
            historical_scale=inputs.historical_scale,
            annual_home_appreciation=inputs.annual_home_appreciation,
            initial_rent=inputs.initial_rent,
            annual_rent_increase=inputs.annual_rent_increase,
            monthly_budget_base=inputs.monthly_budget_base,
            annual_budget_increase=inputs.annual_budget_increase,
            view_end_year=inputs.view_end_year
        )
    
    if view_mode == "Total":
        render_winner_cards(df, scenarios, inputs.view_start_year, inputs.view_end_year, metric_choice, monte_carlo_results)
    else:
        st.caption("📊 *Winner cards show cumulative totals - switch to 'Total' view to see rankings*")
    
    # --------------------------------------------------------------------------
    # SECTION 3: Capital Invested vs Final Value
    # --------------------------------------------------------------------------
    st.markdown("<br><br>", unsafe_allow_html=True)  # Add spacing
    st.markdown("## 💰 Capital Invested vs Final Value")
    
    # Toggle for what to show in the chart
    value_type = st.radio(
        "Show Final Value As:",
        ["📊 Net Worth (Stocks + Equity)", "📈 Stocks Only", "🏠 Home Equity Only"],
        horizontal=True,
        help="Choose what 'Final Value' represents in the chart"
    )
    
    capital_df = render_capital_breakdown_table(scenarios, final_home_value)
    
    fig2 = build_capital_vs_value_chart(capital_df, value_type)
    st.plotly_chart(fig2, use_container_width=True, config=STATIC_CHART_CONFIG)
    
    st.subheader("📋 Detailed Breakdown")
    # Table already rendered by render_capital_breakdown_table above
    
    # --------------------------------------------------------------------------
    # SECTION 4: Annual Investment Chart
    # --------------------------------------------------------------------------
    st.markdown("<br>", unsafe_allow_html=True)  # Add spacing
    st.markdown("## 📅 Annual Investment by Scenario")
    st.caption("🖱️ Scroll to zoom • Drag to pan • Double-click to reset")
    
    fig3 = build_annual_investment_chart(
        inputs.monthly_budget_base,
        inputs.annual_budget_increase,
        inputs.initial_rent,
        inputs.annual_rent_increase,
        inputs.view_start_year,
        inputs.view_end_year
    )
    st.plotly_chart(fig3, use_container_width=True, config=INTERACTIVE_CHART_CONFIG)
    
    # --------------------------------------------------------------------------
    # SECTION 5: Key Insights
    # --------------------------------------------------------------------------
    render_key_insights(
        df=df,
        scenarios=scenarios,
        market_return=inputs.market_return,
        market_mode=inputs.market_mode,
        monthly_budget_base=inputs.monthly_budget_base,
        annual_budget_increase=inputs.annual_budget_increase,
        post_payoff_monthly_budget=inputs.post_payoff_budget,
        post_payoff_budget_increase=inputs.annual_post_payoff_increase,
        initial_rent=inputs.initial_rent,
        annual_rent_increase=inputs.annual_rent_increase,
        home_appreciation=inputs.annual_home_appreciation,
        view_end_year=inputs.view_end_year
    )
    
    # --------------------------------------------------------------------------
    # SECTION 6: Historical Mapping Reference (if applicable)
    # --------------------------------------------------------------------------
    render_historical_mapping_table(inputs.market_mode, inputs.market_return, inputs.historical_scale, inputs.shuffled_returns)


if __name__ == "__main__":
    main()
